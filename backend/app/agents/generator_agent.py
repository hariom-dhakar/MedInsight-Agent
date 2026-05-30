import logging
from typing import Dict, Any
from app.generation.generator import medical_generator

logger = logging.getLogger("medinsight.agents.generator")

async def generator_agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Generator Node.
    Extracts documents and user inquiries from the state, runs 
    the clinical synthesizer, and saves the answer and references.
    """
    logger.info("Starting generator agent node")
    question = state.get("question", "")
    documents = state.get("documents", [])
    retry_count = state.get("retry_count", 0)
    
    is_gk = False
    if not documents:
        is_gk = True
    elif len(documents) == 1 and documents[0].get("id") == "system_fallback_clinical":
        is_gk = True
    else:
        max_score = max([doc.get("score", 0.0) for doc in documents])
        if max_score < 68.0:
            is_gk = True
            
    if is_gk:
        logger.info("Low similarity/missing contexts detected. Operating under General Medical Knowledge mode.")
        
    answer, citations = await medical_generator.generate_response(question, documents)
    
    execution_trace = state.get("execution_trace", [])
    execution_trace.append({
        "step": "generate",
        "retry_count": retry_count,
        "citation_count": len(citations),
        "is_general_knowledge": is_gk
    })
    
    logger.info(f"Response synthesized. Citations produced: {len(citations)} | General Knowledge: {is_gk}")
    
    return {
        "answer": answer,
        "citations": citations,
        "is_general_knowledge": is_gk,
        "execution_trace": execution_trace
    }
