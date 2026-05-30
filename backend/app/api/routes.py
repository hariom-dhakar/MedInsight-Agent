import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from sqlalchemy.orm import selectinload

from app.config.settings import settings
from app.database.connection import get_db
from app.database.models import User, Document, Question, Answer, EvaluationResult, RetrievalRun
from app.database import schemas
from app.api.auth import (
    get_current_user, 
    require_admin, 
    get_password_hash, 
    verify_password, 
    create_access_token
)
from app.retrieval.retriever import medical_retriever
from app.services.query_service import query_service

logger = logging.getLogger("medinsight.api.routes")
router = APIRouter()

# Auth endpoints

@router.post("/auth/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
async def register_user(user_in: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    """Registers a new system user or admin account."""
    query = select(User).where(User.email == user_in.email)
    result = await db.execute(query)
    existing_user = result.scalars().first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered.")
        
    hashed_pwd = get_password_hash(user_in.password)
    # Force standard 'user' role for all public self-registrations to prevent administrative escalation
    new_user = User(
        email=user_in.email,
        hashed_password=hashed_pwd,
        role="user"
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    logger.info(f"Registered user: {new_user.email} (Role: {new_user.role})")
    return new_user

@router.post(
    "/auth/login", 
    response_model=schemas.Token,
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": {
                        "$ref": "#/components/schemas/UserLogin"
                    }
                },
                "application/x-www-form-urlencoded": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "username": {"type": "string", "format": "email", "description": "Email address"},
                            "password": {"type": "string", "format": "password", "description": "Password key"}
                        },
                        "required": ["username", "password"]
                    }
                }
            }
        }
    }
)
async def login_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Authenticates credentials and returns a JWT access token."""
    from fastapi import Request
    
    content_type = request.headers.get("content-type", "")
    email = None
    password = None
    
    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form_data = await request.form()
        email = form_data.get("username")
        password = form_data.get("password")
    else:
        try:
            json_data = await request.json()
            email = json_data.get("email")
            password = json_data.get("password")
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Request body must be a valid JSON or Form-data"
            )
            
    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required"
        )
        
    query = select(User).where(User.email == email)
    result = await db.execute(query)
    user = result.scalars().first()
    
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token = create_access_token(data={"sub": user.email})
    logger.info(f"Logged in user: {user.email}")
    return {"access_token": access_token, "token_type": "bearer", "role": user.role}





# Agent query and evaluation endpoints

@router.post("/query", response_model=schemas.QueryResponse)
async def query_assistant(
    request: schemas.QueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Submits a medical inquiry to trigger the self-correcting RAG workflow,
    auditing and persisting the trace details.
    """
    try:
        logger.info(f"Routing query request for user {current_user.email}")
        result = await query_service.process_question(current_user.id, request.question, db)
        return result
    except Exception as e:
        logger.error(f"Error processing medical inquiry: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while evaluating the query: {str(e)}"
        )

@router.get("/query/history", response_model=List[schemas.QuestionOut])
async def get_query_history(
    limit: int = 15,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves all query/answer history for the authenticated user."""
    # Build query
    query = (
        select(Question)
        .where(Question.user_id == current_user.id)
        .options(selectinload(Question.answers))
        .order_by(Question.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(query)
    questions = result.scalars().all()
    return questions

@router.get("/evaluation/{query_id}", response_model=Dict[str, Any])
async def get_evaluation_metrics(
    query_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Fetches full evaluation metric scores and execution logs for a specific query."""
    query_stmt = select(Question).where(Question.id == query_id)
    query_res = await db.execute(query_stmt)
    question = query_res.scalars().first()
    
    if not question:
        raise HTTPException(status_code=404, detail="Inquiry log not found.")
        
    # Check authorization (only admin or the owner can view)
    if current_user.role != "admin" and question.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view these records.")
        
    # Load Answer & EvaluationResults
    ans_stmt = select(Answer).where(Answer.question_id == query_id).order_by(Answer.created_at.desc())
    ans_res = await db.execute(ans_stmt)
    answer = ans_res.scalars().first()
    
    if not answer:
        return {"query_id": query_id, "question": question.content, "answer": None, "evaluations": []}
        
    eval_stmt = select(EvaluationResult).where(EvaluationResult.answer_id == answer.id)
    eval_res = await db.execute(eval_stmt)
    evals = eval_res.scalars().all()
    
    return {
        "query_id": query_id,
        "question": question.content,
        "answer": {
            "content": answer.content,
            "citations": answer.citations,
            "confidence_score": answer.confidence_score,
            "groundedness_score": answer.groundedness_score,
            "faithfulness_score": answer.faithfulness_score,
            "relevance_score": answer.relevance_score,
            "hallucination_rate": answer.hallucination_rate,
            "retries": answer.total_retries,
            "created_at": answer.created_at
        },
        "evaluations": [
            {"metric": e.metric_name, "score": e.score, "reason": e.reason} for e in evals
        ]
    }


# Dashboard telemetry & metrics endpoint

@router.get("/metrics", response_model=Dict[str, Any])
async def get_system_metrics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Computes system-wide performance statistics (average scores,
    retries frequency, hallucination rates over time) for the Dashboard charts.
    """
    # Average scores
    stmt = select(
        func.avg(Answer.confidence_score).label("avg_confidence"),
        func.avg(Answer.groundedness_score).label("avg_groundedness"),
        func.avg(Answer.faithfulness_score).label("avg_faithfulness"),
        func.avg(Answer.relevance_score).label("avg_relevance"),
        func.avg(Answer.hallucination_rate).label("avg_hallucinations"),
        func.avg(Answer.total_retries).label("avg_retries"),
        func.count(Answer.id).label("total_answers")
    )
    result = await db.execute(stmt)
    metrics = result.fetchone()
    
    if not metrics or metrics.total_answers == 0:
        return {
            "avg_confidence": 0.0,
            "avg_groundedness": 0.0,
            "avg_faithfulness": 0.0,
            "avg_relevance": 0.0,
            "avg_hallucination_rate": 0.0,
            "avg_retries": 0.0,
            "total_queries_processed": 0
        }
        
    return {
        "avg_confidence": float(metrics.avg_confidence or 0.0),
        "avg_groundedness": float(metrics.avg_groundedness or 0.0),
        "avg_faithfulness": float(metrics.avg_faithfulness or 0.0),
        "avg_relevance": float(metrics.avg_relevance or 0.0),
        "avg_hallucination_rate": float(metrics.avg_hallucinations or 0.0),
        "avg_retries": float(metrics.avg_retries or 0.0),
        "total_queries_processed": int(metrics.total_answers or 0)
    }


# Service health check endpoint

@router.get("/health", response_model=Dict[str, Any])
async def health_check(db: AsyncSession = Depends(get_db)):
    """Verifies relational database and ChromaDB search status."""
    db_status = "healthy"
    chroma_status = "healthy"
    
    try:
        # Test postgres connection
        await db.execute(select(1))
    except Exception as e:
        logger.error(f"Health Check: Postgres DB unreachable: {e}")
        db_status = f"unhealthy: {str(e)}"
        
    try:
        # Test ChromaDB connection via helper
        from app.retrieval.vector_store import vector_store_manager
        # simple check
        vector_store_manager.initialize_store()
    except Exception as e:
        logger.error(f"Health Check: ChromaDB unreachable: {e}")
        chroma_status = f"unhealthy: {str(e)}"
        
    return {
        "status": "healthy" if db_status == "healthy" and chroma_status == "healthy" else "degraded",
        "services": {
            "postgres": db_status,
            "chromadb": chroma_status
        }
    }
