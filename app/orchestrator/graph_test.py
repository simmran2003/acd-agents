from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class InvestigationState(TypedDict):
    repository: str
    status: str


def understand_repository(state: InvestigationState) -> dict:
    print(f"Understanding repository: {state['repository']}")

    return {
        "status": "repository_understood",
    }


def detect_bugs(state: InvestigationState) -> dict:
    print(f"Starting bug detection: {state['status']}")

    return {
        "status": "bug_detection_completed",
    }


builder = StateGraph(InvestigationState)

builder.add_node("repository_understanding", understand_repository)
builder.add_node("bug_detection", detect_bugs)

builder.add_edge(START, "repository_understanding")
builder.add_edge("repository_understanding", "bug_detection")
builder.add_edge("bug_detection", END)

graph = builder.compile()

result = graph.invoke(
    {
        "repository": "payment-service",
        "status": "started",
    }
)

print("\nFinal investigation state:")
print(result)