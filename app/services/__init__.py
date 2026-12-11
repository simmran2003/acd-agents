from app.agents.bug_detection import BugDetectionAgent
from app.agents.patch_generation import PatchGenerationAgent
from app.agents.patch_validation import PatchValidationAgent
from app.agents.repository_understanding import RepositoryUnderstandingAgent
from app.agents.root_cause_analysis import RootCauseAnalysisAgent
from app.llm.gemini_provider import GeminiProvider
from app.orchestrator.investigation_graph import build_investigation_graph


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