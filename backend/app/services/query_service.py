import logging
import time
import hashlib
from typing import Dict, Any, List, Optional
from collections import OrderedDict
from sqlalchemy.ext.asyncio import AsyncSession
from app.graph.workflow import execute_medical_query
from app.database.models import Question, Answer, RetrievalRun, EvaluationResult, AgentExecution

logger = logging.getLogger("medinsight.services.query")


class QueryLRUCache:
    """
    Simple in-memory LRU cache for exact-match query results.
    Avoids re-running the full Self-RAG pipeline for identical questions.
    Cache hit = <10ms instead of ~4-7s.
    """
    def __init__(self, max_size: int = 128):
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._max_size = max_size
        self._hits = 0
        self._misses = 0
    
    def _hash_key(self, question: str) -> str:
        return hashlib.md5(question.strip().lower().encode("utf-8")).hexdigest()
    
    def get(self, question: str) -> Optional[Dict[str, Any]]:
        key = self._hash_key(question)
        if key in self._cache:
            self._hits += 1
            self._cache.move_to_end(key)
            logger.info(f"Cache HIT for query (hits={self._hits}, misses={self._misses})")
            return self._cache[key]
        self._misses += 1
        return None
    
    def put(self, question: str, result: Dict[str, Any]):
        key = self._hash_key(question)
        if key in self._cache:
            self._cache.move_to_end(key)
        else:
            if len(self._cache) >= self._max_size:
                self._cache.popitem(last=False)
        self._cache[key] = result


# Singleton cache
_query_cache = QueryLRUCache(max_size=256)


class QueryService:
    """
    Coordinates LangGraph agent run execution and captures/persists 
    every granular retrieval score, LLM critique step, and validation metric.
    
    Optimized with:
    - LRU cache for exact-match query deduplication
    - Per-node latency timing in AgentExecution records
    """
    async def process_question(self, user_id: str, question_content: str, db: AsyncSession) -> Dict[str, Any]:
        pipeline_start = time.perf_counter()
        
        # 0. Check LRU cache for exact match
        cached = _query_cache.get(question_content)
        if cached:
            # Still persist the question record for history tracking
            question_obj = Question(user_id=user_id, content=question_content)
            db.add(question_obj)
            await db.flush()
            
            # Clone answer record from cache
            answer_obj = Answer(
                question_id=question_obj.id,
                content=cached["answer"],
                citations=cached["citations"],
                confidence_score=cached["confidence"],
                groundedness_score=cached["metrics"].get("groundedness", 0.0),
                faithfulness_score=cached["metrics"].get("faithfulness", 0.0),
                relevance_score=cached["metrics"].get("answer_relevance", 0.0),
                hallucination_rate=cached["metrics"].get("hallucination_rate", 0.0),
                total_retries=cached["retries"]
            )
            db.add(answer_obj)
            await db.commit()
            
            latency = int((time.perf_counter() - pipeline_start) * 1000)
            logger.info(f"Cache hit response committed in {latency}ms")
            
            return {
                **cached,
                "query_id": question_obj.id,
                "cached": True
            }
        
        # 1. Store the initial question row
        question_obj = Question(
            user_id=user_id,
            content=question_content
        )
        db.add(question_obj)
        await db.flush() # Generate question ID
        
        question_id = question_obj.id
        logger.info(f"Saved Question record. ID: {question_id}")
        
        # 2. Execute the self-correcting RAG workflow
        logger.info("Executing LangGraph agent loop.")
        workflow_start = time.perf_counter()
        graph_state = await execute_medical_query(question_content)
        workflow_ms = int((time.perf_counter() - workflow_start) * 1000)
        logger.info(f"LangGraph workflow completed in {workflow_ms}ms")
        
        # 3. Store every step in execution trace as AgentExecution logs
        trace_list = graph_state.get("execution_trace", [])
        for index, trace in enumerate(trace_list):
            agent_execution = AgentExecution(
                question_id=question_id,
                node_name=trace.get("step", "unknown_node"),
                inputs={"attempt_index": trace.get("retry_count", 0)},
                outputs={k: v for k, v in trace.items() if k not in ["step", "retry_count"]},
                latency_ms=trace.get("latency_ms")  # Now populated with real timing data
            )
            db.add(agent_execution)
            
        # 4. Record any document retrieval logs
        documents = graph_state.get("documents", [])
        retrieval_score = graph_state.get("retrieval_score", 0.0)
        query_history = graph_state.get("query_history", [question_content])
        
        doc_references = [{
            "document_id": doc.get("id"),
            "title": doc.get("title"),
            "score": doc.get("score")
        } for doc in documents]
        
        retrieval_run = RetrievalRun(
            question_id=question_id,
            query_string=query_history[-1], # The latest query executed
            documents_retrieved=doc_references,
            retrieval_score=retrieval_score
        )
        db.add(retrieval_run)
        
        # 5. Save the final Answer
        answer_content = graph_state.get("answer", "Synthesis Failed.")
        citations = graph_state.get("citations", [])
        confidence = graph_state.get("confidence", 0.0)
        groundedness = graph_state.get("groundedness", 0.0)
        faithfulness = graph_state.get("faithfulness", 0.0)
        relevance = graph_state.get("relevance", 0.0)
        hallucination_rate = graph_state.get("hallucination_rate", 0.0)
        retry_count = graph_state.get("retry_count", 0)
        
        answer_obj = Answer(
            question_id=question_id,
            content=answer_content,
            citations=citations,
            confidence_score=confidence,
            groundedness_score=groundedness,
            faithfulness_score=faithfulness,
            relevance_score=relevance,
            hallucination_rate=hallucination_rate,
            total_retries=retry_count
        )
        db.add(answer_obj)
        await db.flush() # Generate answer ID
        
        answer_id = answer_obj.id
        
        # 6. Save distinct EvaluationResult items for dashboard charts
        eval_metrics = {
            "retrieval_quality": retrieval_score,
            "groundedness": groundedness,
            "faithfulness": faithfulness,
            "answer_relevance": relevance,
            "hallucination_rate": hallucination_rate
        }
        
        for name, score in eval_metrics.items():
            eval_result = EvaluationResult(
                answer_id=answer_id,
                metric_name=name,
                score=score,
                reason=f"Automated evaluation score compiled by LLM-as-a-Judge inside agent loop."
            )
            db.add(eval_result)
            
        await db.commit()
        
        total_latency = int((time.perf_counter() - pipeline_start) * 1000)
        logger.info(f"Query process committed successfully. Answer ID: {answer_id} | Total: {total_latency}ms (workflow: {workflow_ms}ms)")
        
        result = {
            "query_id": question_id,
            "question": question_content,
            "answer": answer_content,
            "citations": citations,
            "confidence": confidence,
            "metrics": eval_metrics,
            "retries": retry_count,
            "execution_trace": trace_list
        }
        
        # 7. Cache the result for future identical queries
        _query_cache.put(question_content, result)
        
        return result

# Singleton query service
query_service = QueryService()
