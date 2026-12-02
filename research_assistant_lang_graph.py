from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

# the graph shared state
class ResearchState(TypedDict):
    topic: str
    concepts: list[str]
    available_concepts: list[str]
    target_number: int
    summary: str


# Nodes (simply functions)
# They receive the full state but return only the fields to modify
# LangGraph handles the merging.
# Node 1
def collect_concepts(state: ResearchState) -> ResearchState:
    # retreive 2 concepts at a time to simulate search
    concepts = state['available_concepts'][:2]
    remaining = state['available_concepts'][2:]
    return {
        "concepts": state['concepts'] + concepts,
        "available_concepts": remaining
    }

# Node 2
def summarize(state: ResearchState) -> ResearchState:
    summary = (
        f"Research topic: {state['topic']}\n"
        f"Concepts collected: {len(state['concepts'])}\n"
        f"Concepts: {', '.join(state['concepts'])}"
    )
    return {
        "summary": summary
    }

def decide_next_node(state: ResearchState) -> str:
    # collected the target number of concepts
    if len(state['concepts']) >= state['target_number']:
        return "summarize"
    # no more available results
    if not state['available_concepts']:
        return "summarize"
    return "collect_concepts"
    
# build the graph
builder = StateGraph(ResearchState) # graph builder
builder.add_node("collect_concepts", collect_concepts)
builder.add_node("summarize", summarize)

# connect the nodes
builder.add_edge(START, "collect_concepts")
builder.add_conditional_edges("collect_concepts",
                             decide_next_node, {
                                 "summarize": "summarize",
                                 "collect_concepts": "collect_concepts"
                             })
builder.add_edge("summarize", END)

# compile the graph
graph = builder.compile()

initial_state = {
    "topic": "Agentic AI",
    "concepts": [],
    "available_concepts": [
        "Tool calling",
        "Agentic workflows",
        "State management",
        "Memory",
        "Planning"
    ],
    "target_number": 5,
    "summary": ""
}
result = graph.invoke(initial_state)
print(result)