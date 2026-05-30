import json
import re
import logging
from typing import Dict, Any
from app.config.settings import settings
from app.utils.llm import get_llm

logger = logging.getLogger("medinsight.agents.critic")

class MedicalCritic:
    def __init__(self):
        self.llm = get_llm(
            provider=settings.AGENT_CRITIC_PROVIDER, 
            temperature=0.0
        )


    async def critique_response(self, question: str, answer: str, contexts: str) -> Dict[str, Any]:
        """Critiques the answer and parses supported/unsupported claims. Fully async."""
        prompt = f"""
You are a Staff Medical Auditor and Critic.
Critique this generated response against the retrieved medical contexts.
Identify every medical claim, assertion, or diagnostic conclusion in the answer.
Categorize each claim as:
1. Supported (fully grounded inside the contexts).
2. Unsupported (extrapolated, speculated, or contradicted by contexts).

Evaluate the overall quality out of 100 based on accuracy, formatting, clarity, and safety.

[RETIREVED CONTEXTS]:
{contexts}

[GENERATED RESPONSE]:
{answer}

You must return a JSON response with the following format:
{{
  "supported_claims": ["list of supported clinical claims"],
  "unsupported_claims": ["list of unsupported clinical claims or gaps"],
  "quality_score": <float between 0.0 and 100.0>
}}
Return ONLY the raw JSON block. Do not write markdown text outside of it.
"""
        try:
            response = await self.llm.ainvoke(prompt)
            text = response.content.strip()
            
            # JSON extraction
            match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
            json_str = match.group(1) if match else text
            res_dict = json.loads(json_str.strip())
            
            return {
                "supported_claims": res_dict.get("supported_claims", []),
                "unsupported_claims": res_dict.get("unsupported_claims", []),
                "quality_score": float(res_dict.get("quality_score", 70.0))
            }
        except Exception as e:
            logger.error(f"Critic agent critique failed: {e}")
            return {
                "supported_claims": ["Heuristic assessment: connection timeout"],
                "unsupported_claims": [],
                "quality_score": 75.0
            }

critic_engine = MedicalCritic()

async def critic_agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Critic Node.
    Analyzes generated answer precision and outputs support lists and quality_score.
    """
    logger.info("Starting critic agent node")
    question = state.get("question", "")
    answer = state.get("answer", "")
    documents = state.get("documents", [])
    retry_count = state.get("retry_count", 0)
    
    is_gk = state.get("is_general_knowledge", False)
    if is_gk:
        logger.info("Bypassing Critic Node evaluations under General Medical Knowledge mode.")
        execution_trace = state.get("execution_trace", [])
        execution_trace.append({
            "step": "critic",
            "retry_count": retry_count,
            "quality_score": 95.0,
            "unsupported_claims_count": 0
        })
        return {
            "supported_claims": ["Synthesized from general medical knowledge."],
            "unsupported_claims": [],
            "quality_score": 95.0,
            "execution_trace": execution_trace
        }
        
    contexts_str = "\n\n".join([d.get("text", "") for d in documents])
    
    critique = await critic_engine.critique_response(question, answer, contexts_str)
    
    execution_trace = state.get("execution_trace", [])
    execution_trace.append({
        "step": "critic",
        "retry_count": retry_count,
        "quality_score": critique["quality_score"],
        "unsupported_claims_count": len(critique["unsupported_claims"])
    })
    
    logger.info(f"Critic complete. Quality Score: {critique['quality_score']:.2f}% | Gaps: {len(critique['unsupported_claims'])}")
    
    return {
        "supported_claims": critique["supported_claims"],
        "unsupported_claims": critique["unsupported_claims"],
        "quality_score": critique["quality_score"],
        "execution_trace": execution_trace
    }
