from pydantic import BaseModel, EmailStr, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str

class TokenData(BaseModel):
    email: Optional[str] = None

# User Schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters")
    role: str = "user"  # "admin" or "user"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Citation Schema
class CitationOut(BaseModel):
    document_id: str
    title: str
    text_snippet: str
    page_number: Optional[int] = None

# Answer Schema
class AnswerOut(BaseModel):
    id: str
    question_id: str
    content: str
    citations: Optional[List[Dict[str, Any]]] = None
    confidence_score: float
    groundedness_score: float
    faithfulness_score: float
    relevance_score: float
    hallucination_rate: float
    total_retries: int
    created_at: datetime
    
    class Config:
        from_attributes = True

# Question Schemas
class QuestionCreate(BaseModel):
    content: str = Field(..., min_length=5, description="The medical query to execute")

class QuestionOut(BaseModel):
    id: str
    user_id: str
    content: str
    created_at: datetime
    answers: List[AnswerOut] = []
    
    class Config:
        from_attributes = True

# Document Ingestion
class DocumentOut(BaseModel):
    id: str
    title: str
    file_path: Optional[str] = None
    file_hash: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# Retrieval Runs
class RetrievalRunOut(BaseModel):
    id: str
    question_id: str
    query_string: str
    documents_retrieved: List[Dict[str, Any]]
    retrieval_score: float
    created_at: datetime
    
    class Config:
        from_attributes = True

# Evaluation Results
class EvaluationResultOut(BaseModel):
    id: str
    answer_id: str
    metric_name: str
    score: float
    reason: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

# Agent Executions
class AgentExecutionOut(BaseModel):
    id: str
    question_id: str
    node_name: str
    inputs: Optional[Dict[str, Any]] = None
    outputs: Optional[Dict[str, Any]] = None
    latency_ms: Optional[int] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

# Search Query Request/Response
class QueryRequest(BaseModel):
    question: str = Field(..., min_length=5, description="Medical search query")
    llm_provider: Optional[str] = None  # Override settings if wanted
    llm_model: Optional[str] = None     # Override settings if wanted

class QueryResponse(BaseModel):
    query_id: str
    question: str
    answer: str
    citations: List[Dict[str, Any]]
    confidence: float
    metrics: Dict[str, float]  # groundedness, faithfulness, relevance, hallucination
    retries: int
    execution_trace: List[Dict[str, Any]]
