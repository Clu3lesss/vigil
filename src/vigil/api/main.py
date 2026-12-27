from fastapi import FastAPI
from vigil.utils.logging_config import get_logger

logger = get_logger(__name__)
app = FastAPI(title="Opportunity Triage API")

@app.get("/health")
def health():
    logger.info("Health check requested")
    return {"status": "ok"}

def main():
    import uvicorn
    uvicorn.run("vigil.api.main:app", host="0.0.0.0", port=8000)
