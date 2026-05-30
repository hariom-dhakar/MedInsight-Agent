import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, ForeignKey, DateTime, Text, JSON, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database.connection import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user") # "admin" or "user"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    questions = relationship("Question", back_populates="user", cascade="all, delete-orphan")

class Question(Base):
    __tablename__ = "questions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="questions")
    answers = relationship("Answer", back_populates="question", cascade="all, delete-orphan")
    retrieval_runs = relationship("RetrievalRun", back_populates="question", cascade="all, delete-orphan")
    agent_executions = relationship("AgentExecution", back_populates="question", cascade="all, delete-orphan")

class Answer(Base):
    __tablename__ = "answers"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    question_id = Column(String, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    citations = Column(JSON, nullable=True) # List of dictionaries containing citations
    confidence_score = Column(Float, nullable=False)
    groundedness_score = Column(Float, nullable=False)
    faithfulness_score = Column(Float, nullable=False)
    relevance_score = Column(Float, nullable=False)
    hallucination_rate = Column(Float, nullable=False)
    total_retries = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    question = relationship("Question", back_populates="answers")
    evaluations = relationship("EvaluationResult", back_populates="answer", cascade="all, delete-orphan")

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    title = Column(String, nullable=False)
    file_path = Column(String, nullable=True)
    content = Column(Text, nullable=False)
    file_hash = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class RetrievalRun(Base):
    __tablename__ = "retrieval_runs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    question_id = Column(String, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    query_string = Column(Text, nullable=False)
    documents_retrieved = Column(JSON, nullable=False) # List of dicts representing document IDs and similarity scores
    retrieval_score = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    question = relationship("Question", back_populates="retrieval_runs")

class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    answer_id = Column(String, ForeignKey("answers.id", ondelete="CASCADE"), nullable=False)
    metric_name = Column(String, nullable=False) # e.g. "faithfulness", "groundedness", "hallucination", etc.
    score = Column(Float, nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    answer = relationship("Answer", back_populates="evaluations")

class AgentExecution(Base):
    __tablename__ = "agent_executions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    question_id = Column(String, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    node_name = Column(String, nullable=False) # e.g. "retrieve", "generate", "critic"
    inputs = Column(JSON, nullable=True)
    outputs = Column(JSON, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    question = relationship("Question", back_populates="agent_executions")
