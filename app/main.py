from fastapi import FastAPI

from app.api.endpoints.health import register_health_endpoints
from app.api.endpoints.investigations import register_investigation_endpoints

app = FastAPI(
    title="AI Code Detective - Agents",
    description="Multi-agent AI engine for functional bug detection and patching.",
    version="0.1.0",
)

register_health_endpoints(app)
register_investigation_endpoints(app)