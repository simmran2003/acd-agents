from langgraph.graph import END, START, StateGraph

from app.agents.bug_detection import BugDetectionAgent
from app.agents.patch_generation import PatchGenerationAgent
from app.agents.patch_validation import PatchValidationAgent
from app.agents.repository_understanding import (
    RepositoryUnderstandingAgent,
)
from app.agents.root_cause_analysis import RootCauseAnalysisAgent
from app.models.investigation import InvestigationState


def start_investigation(
    state: InvestigationState,
) -> dict:
    return {
        "status": "in_progress",
        "current_stage": "repository_understanding",
    }


def build_investigation_graph(
    repository_understanding_agent: RepositoryUnderstandingAgent,
    bug_detection_agent: BugDetectionAgent,
    root_cause_analysis_agent: RootCauseAnalysisAgent,
    patch_generation_agent: PatchGenerationAgent,
    patch_validation_agent: PatchValidationAgent,
):
    async def understand_repository(
        state: InvestigationState,
    ) -> dict:
        understanding = await repository_understanding_agent.understand(
            state["repository_path"]
        )

        return {
            "repository_understanding": understanding,
            "current_stage": "bug_detection",
        }

    async def detect_bugs(
        state: InvestigationState,
    ) -> dict:
        understanding = state["repository_understanding"]

        if understanding is None:
            raise ValueError(
                "Repository understanding is required before bug detection"
            )

        detection_result = await bug_detection_agent.detect(
            repository_path=state["repository_path"],
            repository_understanding=understanding,
        )

        return {
            "bugs": detection_result.bugs,
            "current_stage": "root_cause_analysis",
        }

    async def analyze_root_cause(
        state: InvestigationState,
    ) -> dict:
        understanding = state["repository_understanding"]

        if understanding is None:
            raise ValueError(
                "Repository understanding is required before root cause analysis"
            )

        analyses = []

        for bug in state["bugs"]:
            analysis = await root_cause_analysis_agent.analyze(
                repository_path=state["repository_path"],
                bug=bug,
                repository_understanding=understanding,
            )

            analyses.append(analysis)

        return {
            "root_cause_analysis": analyses,
            "current_stage": "patch_generation",
        }

    async def generate_patches(
        state: InvestigationState,
    ) -> dict:
        understanding = state["repository_understanding"]

        if understanding is None:
            raise ValueError(
                "Repository understanding is required before patch generation"
            )

        if len(state["bugs"]) != len(state["root_cause_analysis"]):
            raise ValueError(
                "Every detected bug must have a corresponding root-cause analysis"
            )

        patches = []

        for bug, root_cause in zip(
            state["bugs"],
            state["root_cause_analysis"],
            strict=True,
        ):
            patch = await patch_generation_agent.generate(
                repository_path=state["repository_path"],
                bug=bug,
                root_cause=root_cause,
                repository_understanding=understanding,
            )

            patches.append(patch)

        return {
            "proposed_patches": patches,
            "current_stage": "patch_validation",
        }

    async def validate_patches(
        state: InvestigationState,
            ) -> dict:
                if len(state["bugs"]) != len(state["proposed_patches"]):
                    raise ValueError(
                        "Every detected bug must have a corresponding proposed patch"
                    )

                results = []

                for bug, patch in zip(
                    state["bugs"],
                    state["proposed_patches"],
                    strict=True,
                ):
                    result = await patch_validation_agent.validate(
                    repository_path=state["repository_path"],
                    bug=bug,
                    patch=patch,
                    test_commands=state["repository_understanding"].test_commands,
                )

                    results.append(result)

                has_validation_failures = any(
                    not result.passed for result in results
                )

                return {
                    "validation_results": results,
                    "status": (
                        "completed_with_issues"
                        if has_validation_failures
                        else "completed"
                    ),
                    "current_stage": "completed",
                }

    builder = StateGraph(InvestigationState)

    builder.add_node("start_investigation", start_investigation)
    builder.add_node("repository_understanding", understand_repository)
    builder.add_node("bug_detection", detect_bugs)
    builder.add_node("root_cause_analysis", analyze_root_cause)
    builder.add_node("patch_generation", generate_patches)
    builder.add_node("patch_validation", validate_patches)

    builder.add_edge(START, "start_investigation")
    builder.add_edge("start_investigation", "repository_understanding")
    builder.add_edge("repository_understanding", "bug_detection")
    builder.add_edge("bug_detection", "root_cause_analysis")
    builder.add_edge("root_cause_analysis", "patch_generation")
    builder.add_edge("patch_generation", "patch_validation")
    builder.add_edge("patch_validation", END)

    return builder.compile()
