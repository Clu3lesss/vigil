from fastapi import FastAPI, UploadFile, File, HTTPException
fromvigil.core.logging import get_logger, configure_logging
fromvigil.extractor import extract_features
fromvigil.schemas.profile import UserProfile
fromvigil.schemas.opportunity import ExtractedFeatures

logger = get_logger(__name__)
app = FastAPI(title="Vigil Opportunity Triage API")

# Configure logging on startup
configure_logging(level="INFO")


@app.get("/health")
def health():
    logger.info("Health check requested")
    return {"status": "ok", "service": "vigil"}


@app.post("/extract", response_model=ExtractedFeatures)
async def extract_from_email(file: UploadFile = File(...)):
    """Extract features from an uploaded email file."""
    try:
        contents = await file.read()
        from vigil.preprocessing.parser import parse_email

        parsed = parse_email(contents)
        features = extract_features(parsed)
        return features
    except Exception as e:
        logger.error("Feature extraction failed: %s", str(e))
        raise HTTPException(status_code=400, detail=str(e))

