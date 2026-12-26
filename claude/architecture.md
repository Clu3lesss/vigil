# Serverless opportunity triage and ranking

A single-user pipeline in AWS Mumbai (`ap-south-1`) ranks incoming opportunities, sends alerts on arrival and serves a private dashboard. Production runs unattended. Gmail forwards matching mail over SMTP. The pipeline needs no Gmail API, OAuth token, browser automation or always-on computer.

## System design

```mermaid
flowchart TD
    G["Gmail filter"] -->|SMTP| SES["SES receipt rule"]
    SES --> RAW[("Private S3 · raw-mails/ · 30 days")]
    RAW -->|ObjectCreated| ING["Ingest Lambda"]
    ING -->|Conditional write| DB[("DynamoDB · score index")]
    ING -->|After commit| AL["Telegram, Discord or SNS"]
    ING -.->|Optional summary| LLM["LLM API"]
    ING -->|Exhausted retries| DLQ[("SQS dead-letter queue")]

    SITE[("Private S3 · static site")] --> CF["CloudFront"]
    CF --> B["Browser dashboard"]
    B -->|HTTPS + bearer token| GW["API Gateway HTTP API"]
    GW --> API["API Lambda"]
    API -->|Query and update| DB
```

Terraform owns all AWS resources, policies, triggers, lifecycle rules, deployment settings and alarms. Keep DNS records under Terraform where the zone provider supports it. Gmail forwarding verification and external provider credentials require one-time setup.

## Mail delivery and ingestion

1. Verify `mail.yourdomain.com` in SES. Set its [MX record](https://docs.aws.amazon.com/general/latest/gr/ses.html) to `10 inbound-smtp.ap-south-1.amazonaws.com`. Leave the parent domain’s MX records unchanged.
2. Activate an [SES receipt rule](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-action-s3.html) for `triage@mail.yourdomain.com`. Enable spam and virus scanning. Deliver MIME messages to `raw-mails/` in a private, encrypted S3 bucket with a 30-day expiration rule.
3. Add the address in Gmail. Retrieve the confirmation link or code from the raw object using operator access. Exclude verification mail from processing. Keep global forwarding off and [forward only new matches](https://support.google.com/mail/answer/10957) for `internship OR hackathon OR placement OR scholarship`.
4. For each S3 event record, validate the bucket and prefix, decode the key and read the object. Check [SES scan verdicts](https://docs.aws.amazon.com/ses/latest/dg/receiving-email-concepts.html). Skip failed spam or malware checks. Anyone can email this address directly.
5. Decode MIME headers and charsets. Prefer plain text, otherwise extract visible text and link targets from HTML without executing it or fetching remote content. Ignore attachments. Bound input size, nesting and extracted text.
6. Hash the trimmed Message-ID with SHA-256. If absent, hash a canonical JSON array of normalized sender, subject and body. Use this digest as `id`. Record the S3 creation time as `received_at`.
7. Classify by keyword rules, extract deadline and application links, compute the five ratings and score. Save the complete item and its initial alert state in one `PutItem` with `attribute_not_exists(id)`. A duplicate reloads the existing item and resumes unfinished delivery without overwriting feedback.
8. Send any pending alert, then optionally summarize. A failed summary leaves the stored opportunity usable.

## Ranking contract

```mermaid
flowchart TD
    E["Normalized text and five ratings"] --> M{"Active scorer"}
    M -->|rules| W["Weighted sum"]
    M -->|ridge| R["TF-IDF + ratings → ONNX Ridge"]
    T["Rated mail → train and validate in ml/"] -.-> R
    W --> C["Apply eligibility cap"]
    R --> C
    C --> S[("Store base score · 0–90")]
    S --> U["At read time, add urgency and reapply cap"]
    U --> P["Sort globally, then paginate"]
```

### Stage 1 · Weighted rules

Each rating lies in `[0, 1]`. Version the profile, category preferences, trusted domains, keyword rules and reward thresholds. Tune these starting weights on real mail.

| Rating | Weight | Evidence |
| --- | ---: | --- |
| Skills match | 35 | Share of recognized requested skills present in the profile |
| Eligibility | 20 | Explicit degree, branch, graduation year and location requirements |
| Category | 15 | Preference for the classified opportunity type |
| Stipend or prize | 10 | Stated compensation relative to a configured category target |
| Sender trust | 10 | Authenticated sender domain and trusted-source list |
| **Maximum base score** | **90** | |

Use a neutral eligibility rating of 0.5 when requirements are unclear. Set `ineligible=true` only for a confirmed conflict. Missing evidence alone never triggers the cap.

```text
rules_base = 35*skills + 20*eligibility + 15*category + 10*reward + 10*trust
ridge_base = 0.9 * clamp(prediction, 0, 100)
cap        = 10 if ineligible else 100
score      = min(active_base, cap)
final      = min(score + urgency(deadline, as_of), cap)
```

**Proposed urgency defaults** use time remaining until the application cutoff.

| Remaining time | Points |
| --- | ---: |
| More than 0 and up to 24 hours | 10 |
| Over 24 and up to 72 hours | 7 |
| Over 72 hours and up to 7 days | 4 |
| Later, unknown or expired | 0 |

Honor explicit time zones. For date-only deadlines, assume end of day in `Asia/Kolkata`. Store UTC timestamps and leave ambiguous dates unset. Flag expired items separately. Never persist urgency or rewrite scores on a timer.

### Stage 2 · Ridge regression

- Keep rules active until a candidate improves held-out **NDCG@10**. Use a chronological split, keep duplicate campaigns together and fit TF-IDF only on training text. Evaluate both scorers on the same candidates with identical caps and urgency at the same reference time.
- Train on normalized subject and body plus the five numeric ratings. Map `your_rating` to `25 × (your_rating − 1)`. Exclude unrated items, summaries, status and the label from model features.
- Export preprocessing, TF-IDF, numeric feature concatenation and Ridge as one ONNX graph at `src/ingest/model/ranker.onnx`. Compare predictions with scikit-learn on held-out and edge-case fixtures before deployment.
- Select one scorer per deployment. Record its version per item. Re-score retained items on promotion or rollback without resetting status, feedback or alerts. Consider LightGBM after several hundred labels.
- Package the ONNX runtime and model with ingest. Use a Lambda container image if the [unzipped package including layers exceeds 250 MB](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html). For frequent releases, use versioned S3 artifacts under `models/` and pin the version and checksum.

## Storage and API

Use one on-demand DynamoDB table keyed by `id`. The score GSI uses constant partition key `gsi_pk = OPPORTUNITY` and numeric sort key `score`. This design assumes one low-volume mailbox.

| Attributes | Contract |
| --- | --- |
| `id`, `gsi_pk`, `score` | Stable digest, index partition and capped base score |
| `category` | `internship`, `hackathon`, `placement`, `scholarship` or `other` |
| `ratings`, `ineligible`, `scorer_version` | Five inputs, explicit exclusion flag and scoring provenance |
| `your_rating`, `status` | Optional integer 1–5 and one of `new`, `applied`, `archived` |
| `deadline`, `summary`, `apply_links` | Optional cutoff, optional plain text and validated HTTPS URLs |
| `received_at`, `sender`, `subject`, `s3_raw_key` | Receipt metadata and temporary raw object reference |
| `feature_text` | Bounded, redacted training text retained separately from raw MIME |
| `alert_state`, `lease_until`, `alerted_at` | Delivery decision, claim expiry and successful send time |

Raw S3 expiry does not remove DynamoDB data. Limit `feature_text` to the minimum needed for later training, exclude it from the GSI and API, and delete it with its record. Keep it only if training beyond the 30-day window is desired.

| Route | Behaviour |
| --- | --- |
| `GET /opportunities?category=&status=&limit=&cursor=` | Return matching items with base score, urgency, final score, expiry flag and next cursor. Default limit 25, maximum 100. |
| `PATCH /opportunities/{id}` | Accept only `status` and/or `your_rating`. Validate types and ranges, require `attribute_exists(id)` and return the updated fields. |

**Ranking before pagination.** Read the GSI in descending base-score order. Follow [DynamoDB query pages](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.Pagination.html) through the last key, including empty filtered pages. Filter, compute final scores at one `as_of`, then sort by final score descending, receipt time descending and ID ascending. A base 74 due tomorrow outranks a base 80 with no deadline.

Bind the cursor to the filters, `as_of` and last sort tuple. Exclude newer arrivals until refresh. Index propagation and edits can change results between pages. Refresh after a PATCH. If reads grow, stop early only when the next unseen base-score upper bound plus 10 is **strictly below** the current page cutoff.

## Alerts, summaries and recovery

**Proposed alert policy.** At ingestion, notify for internships and hackathons or any category with `score >= 75`, including placements and scholarships. Make threshold and allowed categories configurable. Suppress confirmed ineligible and expired items. Use the stored base score so dashboard visits never send alerts.

- Persist `pending` or `skipped` with the item. Claim pending or expired work by conditional update with a short lease and unique attempt ID. On provider acceptance, conditionally mark `sent` and set `alerted_at`. Retry known failures. Use the opportunity ID as the provider idempotency key where supported. A crash after provider acceptance can otherwise duplicate an alert.
- For unexpected failures, fail the invocation. Configure [Lambda asynchronous retries](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html) and a [standard SQS dead-letter queue](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-retain-records.html). An active, unfinished lease must remain retryable. Inspect and replay failed S3 events before raw mail expires.
- Keep summaries disabled by default. Send only bounded, redacted text to a fixed endpoint with no tools. Require a short plain-text response matching a strict schema. Reject malformed output, enforce a timeout and update only `summary`. The model cannot change scores, links, status or alert decisions.

## Security and cost controls

- Serve static assets from a separate private S3 origin through [CloudFront OAC](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html). The static shell contains no private data. Restrict CORS to the dashboard origin and disable API response caching.
- For one user, enter a high-entropy bearer token per session and hold it in memory. API Lambda validates it in constant time before data access. Return `401` for missing or invalid credentials, `400` for invalid input and `404` for absent records. Throttle API Gateway routes.
- Render all mail and summaries as plain text. Display destination hosts, reject unsafe URL schemes and disable automatic link previews. Keep message bodies, tokens and confirmation codes out of logs.
- Store API, bot and LLM credentials as [SSM SecureString parameters](https://docs.aws.amazon.com/systems-manager/latest/userguide/example_ssm_GetParameter_section.html). Use write-only secret inputs to keep values out of Terraform state. Scope each role to its own parameters and log group.

| Principal | Minimum access |
| --- | --- |
| SES | Write only to `raw-mails/*` from the designated account and rule |
| Ingest Lambda | Read raw objects, get/put/update opportunities, send to the DLQ, read enabled provider secrets and publish to the selected SNS topic if used |
| API Lambda | Query the score index, update only feedback fields on existing records and read the API credential |
| CloudFront | Read static assets only from the designated distribution |

Use the [AWS Paid plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) for continuous operation. The Free plan ends after six months or credit exhaustion, whichever comes first. Configure a monthly budget notification, finite log retention and alarms for Lambda errors, throttles, failed DLQ writes, queued failures and API 5xx responses. Near-zero cost depends on volume. Budget for the domain, DNS, SES receipt, storage, monitoring and optional LLM usage. A budget notification does not cap spend.

## Repository and verification order

| Step | Location | Exit check |
| ---: | --- | --- |
| 1 | `src/ingest/`, `tests/` | Run pytest on saved `.eml` fixtures covering MIME, HTML, missing IDs, deadlines, ratings and both eligibility caps. |
| 2 | `infra/`, `tests/` | With moto, inject S3 events and mock S3 and DynamoDB. On Fedora, run LocalStack with [Podman](https://docs.localstack.cloud/aws/customization/other-installations/podman/), its compatible socket and a [LocalStack auth token](https://docs.localstack.cloud/aws/getting-started/auth-token/). Upload the same message twice and verify one item through S3 → Lambda → DynamoDB. |
| 3 | `src/api/`, `web/` | Verify authentication, plain-text rendering, cross-page ordering, filters and feedback updates. |
| 4 | `infra/` | Validate Terraform, deploy to AWS, confirm IAM boundaries, verify Gmail forwarding and send one real matching message. |
| 5 | `src/ingest/`, `infra/` | Force an alert failure after persistence. Verify retries, alarm delivery, DLQ replay and preservation of feedback. |
| 6 | `ml/`, `src/ingest/model/` | Simulate LLM timeout and invalid output. Require held-out ranking improvement and ONNX parity before switching scorers. |

Local tests use isolated Terraform state, dummy AWS credentials and stubbed external providers. Real SMTP delivery, deployed permissions and operational alarms require AWS verification.
