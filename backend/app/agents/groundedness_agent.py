import time
import logging
from typing import Dict, Any
from app.evaluation.metrics import metric_evaluator

logger = logging.getLogger("medinsight.agents.groundedness")

async def groundedness_agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Groundedness Node.
    Extracts contexts and answer, computes grounding score via async MetricEvaluator.
    """
    logger.info("--- STARTING GROUNDEDNESS AGENT NODE ---")
    t_start = time.perf_counter()
    documents = state.get("documents", [])
    answer = state.get("answer", "")
    retry_count = state.get("retry_count", 0)
    
    is_gk = state.get("is_general_knowledge", False)
    if is_gk:
        logger.info("Bypassing Groundedness Node evaluations under General Medical Knowledge mode.")
        execution_trace = state.get("execution_trace", [])
        execution_trace.append({
            "step": "groundedness",
            "retry_count": retry_count,
            "groundedness_score": 95.0,
            "latency_ms": 0,
            "reason": "Groundedness bypassed under General Medical Knowledge mode."
        })
        return {
            "groundedness": 95.0,
            "execution_trace": execution_trace
        }
        
    contexts = [d.get("text", "") for d in documents]
    
    # Run async evaluation
    groundedness_score, reason = await metric_evaluator.evaluate_groundedness(contexts, answer)
    
    latency_ms = int((time.perf_counter() - t_start) * 1000)
    
    execution_trace = state.get("execution_trace", [])
    execution_trace.append({
        "step": "groundedness",
        "retry_count": retry_count,
        "groundedness_score": groundedness_score,
        "latency_ms": latency_ms,
        "reason": reason[:150] + "..." if len(reason) > 150 else reason
    })
    
    logger.info(f"Groundedness check complete. Score: {groundedness_score:.2f}% ({latency_ms}ms)")
    
    return {
        "groundedness": groundedness_score,
        "execution_trace": execution_trace
    }
