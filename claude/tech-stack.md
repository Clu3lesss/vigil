# Serverless Opportunity Triage — Tech Stack

| Layer | Technology |
| --- | --- |
| Email filtering worker | Gmail native server-side filters and automatic forwarding; no custom worker |
| Mail transport and receiving | SMTP, DNS MX, AWS SES inbound |
| Backend and MIME parsing | Python 3.12, standard-library email package |
| Event-driven compute | AWS Lambda, S3 ObjectCreated notifications |
| Storage | AWS S3, DynamoDB on-demand and GSIs |
| API | API Gateway HTTP API, Python Lambda, HTTPS bearer authentication |
| Dashboard | React, TypeScript, Vite, plain CSS |
| Browser extension | WXT, React, TypeScript, plain CSS, Manifest V3 |
| Extension worker | Chrome service worker, Alarms, Notifications, Storage and Action APIs |
| Hosting | CloudFront, private S3, OAC |
| Alerts | Telegram Bot API; optional Discord or SNS; browser desktop notifications |
| Infrastructure | Terraform, IAM, SSM Parameter Store, SQS, CloudWatch, AWS Budgets |
| Local development | Fedora, Podman, LocalStack, pytest, moto, Vitest |
| ML | NumPy, pandas, scikit-learn, TF-IDF, Ridge, skl2onnx, ONNX Runtime, NDCG@10; optional LightGBM |
| CI/CD | GitHub Actions |

## Email filtering worker

Gmail itself is the managed, always-on filtering worker. In Gmail settings, add and verify the SES forwarding address, leave global forwarding disabled, then create a filter with `{internship hackathon placement scholarship}` in the Has the words field and select Forward it to the verified address. The braces express OR. New matching messages are forwarded by Gmail over SMTP; no polling process, Gmail API, OAuth credentials or browser extension access to Gmail is needed. The AWS ingest worker performs the more precise classification and ranking after delivery. The keyword filter can miss opportunities that do not contain those terms; tune it with real mail.

## Browser extension implementation

| Component | Technology / responsibility |
| --- | --- |
| Background worker | Manifest V3 service worker |
| Scheduled polling | `chrome.alarms`, configurable five-minute default |
| Desktop notifications | `chrome.notifications` |
| Unread badge | `chrome.action` |
| Checkpoint and deduplication | `chrome.storage.local` |
| API integration | HTTPS, bearer token, `GET /notifications`, existing opportunity GET/PATCH routes |
| Supported browsers | Chrome, Brave, Edge |

## Deployment and constraints

- AWS region: `ap-south-1` (Mumbai).
- Terraform manages AWS resources; Gmail forwarding verification is a one-time manual setup.
- Browser alerts require a running browser; Telegram provides independent cloud-side alerts.
- Optional LLM API for summaries, disabled by default.
- No Tailwind CSS, Gmail API, Gmail OAuth, browser scraping or always-on laptop/server.
- Stack follows `architecture.md`; implementation and deployment are not yet verified.
