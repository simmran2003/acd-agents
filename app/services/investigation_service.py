
from functools import lru_cache
from pathlib import Path

from app.agents.bug_detection import BugDetectionAgent
from app.agents.patch_generation import PatchGenerationAgent
from app.agents.patch_validation import PatchValidationAgent
from app.agents.repository_understanding import RepositoryUnderstandingAgent
from app.agents.root_cause_analysis import RootCauseAnalysisAgent
from app.llm.gemini_provider import GeminiProvider
from app.orchestrator.investigation_graph import build_investigation_graph


@lru_cache(maxsize=1)
def get_investigation_service() -> "InvestigationService":
    return InvestigationService()


class InvestigationService:
    def __init__(self) -> None:
        llm_provider = GeminiProvider()

        self.graph = build_investigation_graph(
            repository_understanding_agent=RepositoryUnderstandingAgent(
                llm_provider
            ),
            bug_detection_agent=BugDetectionAgent(llm_provider),
            root_cause_analysis_agent=RootCauseAnalysisAgent(llm_provider),
            patch_generation_agent=PatchGenerationAgent(llm_provider),
            patch_validation_agent=PatchValidationAgent(),
        )

    async def run_investigation(
        self,
        investigation_id: str,
        repository_path: str,
        repository_url: str = "",
    ) -> dict:
        repository = Path(repository_path).resolve()

        if not repository.is_dir():
            raise ValueError("Repository directory does not exist")

        initial_state = {
            "investigation_id": investigation_id,
            "repository_url": repository_url,
            "repository_path": str(repository),
            "repository_name": repository.name,
            "status": "pending",
            "current_stage": "pending",
            "repository_understanding": None,
            "bugs": [],
            "root_cause_analysis": [],
            "proposed_patches": [],
            "validation_results": [],
            "error": None,
        }

        return await self.graph.ainvoke(initial_state)
