import logging
from typing import TypedDict, List, Dict, Any, Literal
from langgraph.graph import StateGraph, END

# Import the nodes
from app.agents.retrieval_agent import retrieval_agent_node
from app.agents.generator_agent import generator_agent_node
from app.agents.critic_agent import critic_agent_node
from app.agents.hallucination_agent import hallucination_agent_node
from app.agents.reflection_agent import reflection_agent_node

logger = logging.getLogger("medinsight.workflow")

class AgentState(TypedDict):
    """LangGraph workflow shared state representation."""
    question: str
    query_history: List[str]
    documents: List[Dict[str, Any]]
    retrieval_score: float
    answer: str
    citations: List[Dict[str, Any]]
    supported_claims: List[str]
    unsupported_claims: List[str]
    quality_score: float
    groundedness: float
    faithfulness: float
    relevance: float
    hallucination_rate: float
    confidence: float
    retrieve_again: bool
    retry_count: int
    execution_trace: List[Dict[str, Any]]
    is_general_knowledge: bool

def route_after_reflection(state: AgentState) -> Literal["retrieve", "__end__"]:
    """Conditional edge decision maker."""
    if state.get("retrieve_again", False):
        logger.info("Routing: Reflection recommended RETRY. Branching back to Retrieval node.")
        return "retrieve"
    else:
        logger.info("Routing: Reflection recommended FINALIZATION. Compiling response.")
        return END

# Initialize Graph Builder
workflow_builder = StateGraph(AgentState)

# Add Nodes
workflow_builder.add_node("retrieve", retrieval_agent_node)
workflow_builder.add_node("generate", generator_agent_node)
workflow_builder.add_node("critic", critic_agent_node)
workflow_builder.add_node("evaluate", hallucination_agent_node)  # Runs audits in parallel
workflow_builder.add_node("reflection", reflection_agent_node)

# Set entry point
workflow_builder.set_entry_point("retrieve")

# Define sequential edges
workflow_builder.add_edge("retrieve", "generate")
workflow_builder.add_edge("generate", "critic")
workflow_builder.add_edge("critic", "evaluate")
workflow_builder.add_edge("evaluate", "reflection")


# Define conditional branch from reflection
workflow_builder.add_conditional_edges(
    "reflection",
    route_after_reflection,
    {
        "retrieve": "retrieve",
        END: END
    }
)

# Compile executable state graph
compiled_workflow = workflow_builder.compile()
logger.info("LangGraph Self-RAG Workflow compiled successfully (optimized: 5-node pipeline).")

async def execute_medical_query(question: str) -> Dict[str, Any]:
    """
    Asynchronously executes the self-correcting RAG agent loop
    for a given medical inquiry.
    """
    initial_state = AgentState(
        question=question,
        query_history=[],
        documents=[],
        retrieval_score=0.0,
        answer="",
        citations=[],
        supported_claims=[],
        unsupported_claims=[],
        quality_score=0.0,
        groundedness=0.0,
        faithfulness=0.0,
        relevance=0.0,
        hallucination_rate=0.0,
        confidence=0.0,
        retrieve_again=False,
        retry_count=0,
        execution_trace=[],
        is_general_knowledge=False
    )
    
    try:
        logger.info(f"Initiating optimized agent flow execution for question: '{question}'")
        final_state = await compiled_workflow.ainvoke(initial_state, config={"recursion_limit": 50})
        return final_state
    except Exception as e:
        logger.error(f"Failed to execute workflow: {e}", exc_info=True)
        raise e
