import logging
from typing import List, Dict, Any, Tuple
from app.config.settings import settings
from app.utils.llm import get_llm

logger = logging.getLogger("medinsight.generator")

class MedicalGenerator:
    """
    Synthesizes expert medical responses grounded strictly inside retrieved evidence,
    generating clear inline bracketed citation links.
    All LLM calls use async ainvoke() to avoid blocking the event loop.
    """
    def __init__(self):
        self.llm = get_llm(
            provider=settings.AGENT_GENERATOR_PROVIDER, 
            temperature=0.2
        )


    async def generate_response(self, question: str, documents: List[Dict[str, Any]]) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Synthesizes grounded responses and returns the response string 
        along with list of references cited in the answer.
        """
        # Check if we should use general medical knowledge fallback:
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
            prompt = f"""
You are an expert Staff Medical Literature Synthesis Assistant.
The user has submitted a general medical inquiry: "{question}"

No specific matching articles were found in the local RAG clinical database for this query. 
However, as an expert medical assistant, you MUST synthesize a highly accurate, professional, and comprehensive clinical response using your general medical knowledge.

[RULES]:
1. Address the user's inquiry directly, clearly, and comprehensively.
2. Begin your response with EXACTLY this disclaimer on the first line:
"**Note: No specific matching literature was found in the local database. The following explanation is synthesized from general medical knowledge:**"
3. Do NOT generate any bracketed citations (like [1], [2]) since no local documents were cited.

Synthesize your general clinical response now.
"""
            try:
                logger.info("Invoking LLM (async) for general medical knowledge answer generation.")
                response = await self.llm.ainvoke(prompt)
                answer = response.content.strip()
                return answer, []
            except Exception as e:
                logger.error(f"Failed to generate general medical answer: {e}", exc_info=True)
                fallback_answer = "Due to LLM generation issues, we could not synthesize a medical response. Please ensure connection keys are configured."
                return fallback_answer, []

        # Format the contexts
        context_blocks = []
        for index, doc in enumerate(documents):
            context_blocks.append(
                f"Source [{index + 1}]:\n"
                f"Document ID: {doc.get('id')}\n"
                f"Title: {doc.get('title')}\n"
                f"Content: {doc.get('text')}\n"
            )
        context_str = "\n---\n".join(context_blocks)
        
        prompt = f"""
You are a Staff Medical Literature Synthesis Assistant.
Generate a highly accurate, evidence-based, clinical response to the medical inquiry below.

[RULES]:
1. You MUST rely ONLY on the provided clinical contexts below.
2. For each clinical claim or fact you assert, you MUST insert a bracketed citation tag matching the source index, e.g. [1] or [2].
3. Do NOT make any claims that cannot be directly supported by the text below. If you need more information, state it clearly.

[CLINICAL CONTEXTS]:
{context_str}

[USER INQUIRY]:
{question}

Synthesize your clinical response with strict citations.
"""
        try:
            logger.info("Invoking LLM (async) for clinical answer generation.")
            response = await self.llm.ainvoke(prompt)
            answer = response.content.strip()
            
            # Extract citations that are present in the answer
            citations = []
            for index, doc in enumerate(documents):
                citation_tag = f"[{index + 1}]"
                if citation_tag in answer:
                    citations.append({
                        "tag": citation_tag,
                        "document_id": doc.get("id"),
                        "title": doc.get("title"),
                        "text_snippet": doc.get("text")[:200] + "..." if len(doc.get("text")) > 200 else doc.get("text")
                    })
                    
            logger.info(f"Successfully generated answer with {len(citations)} citations.")
            return answer, citations
        except Exception as e:
            logger.error(f"Failed to generate clinical answer: {e}", exc_info=True)
            fallback_answer = "Due to LLM generation issues, we could not synthesize a medical response. Please ensure connection keys are configured."
            return fallback_answer, []

# Singleton generator
medical_generator = MedicalGenerator()
