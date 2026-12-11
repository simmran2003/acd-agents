
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.services.investigation_service import InvestigationService


class InvestigationRequest(BaseModel):
    investigation_id: str = Field(min_length=1)
    repository_path: str = Field(min_length=1)
    repository_url: str = ""


def register_investigation_endpoints(app: FastAPI) -> None:

    @app.post("/investigations")
    async def create_investigation(
        request: InvestigationRequest,
    ) -> dict:
        try:
            service = InvestigationService()

            return await service.run_investigation(
                investigation_id=request.investigation_id,
                repository_path=request.repository_path,
                repository_url=request.repository_url,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            ) from exc
