import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "MedInsight - Self-RAG Medical Literature Assistant"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    
    # LLM Settings
    LLM_PROVIDER: str = "gemini"  # "gemini", "groq", or "nvidia"
    
    # Groq Settings
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama3-70b-8192"
    
    # Gemini Settings
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"
    
    # NVIDIA AI Settings
    NVIDIA_API_KEY: Optional[str] = None
    NVIDIA_MODEL: str = "minimaxai/minimax-m2.7"
    
    # Agent MoE (Mixture of Experts) Specializations
    # We assign each agent task to its optimal LLM engine for high-speed & quality
    AGENT_GENERATOR_PROVIDER: str = "gemini"      # Best factual citation instruction following
    AGENT_CRITIC_PROVIDER: str = "nvidia"        # Best clinical auditing & critique reasoning
    AGENT_GROUNDEDNESS_PROVIDER: str = "groq"     # Blazing-fast LPU semantic backing checks
    AGENT_HALLUCINATION_PROVIDER: str = "groq"    # Blazing-fast factual mismatch audits
    AGENT_REFLECTION_PROVIDER: str = "groq"       # Blazing-fast decision routing maths
    AGENT_EVALUATOR_PROVIDER: str = "groq"        # High-speed general metric judges




    
    # Embeddings Settings
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    
    # Vector DB Settings
    CHROMA_DB_PATH: str = "./chroma_db"
    CHROMA_COLLECTION_NAME: str = "medical_literature"
    
    # Relational Database Settings
    DATABASE_URL: str = "sqlite+aiosqlite:///./medinsight.db"
    SYNC_DATABASE_URL: str = "sqlite:///./medinsight.db"

    
    # JWT Authentication Security Settings
    SECRET_KEY: str = "SUPER_SECRET_MEDINSIGHT_TOKEN_KEY_552631526"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Self-RAG Configuration
    CONFIDENCE_THRESHOLD: float = 80.0  # Min confidence before finalizing
    MAX_RETRIES: int = 3                # Max number of retrieval retries
    
    # Evaluation Metric Weights
    WEIGHT_RETRIEVAL: float = 0.30
    WEIGHT_GROUNDEDNESS: float = 0.25
    WEIGHT_FAITHFULNESS: float = 0.25
    WEIGHT_RELEVANCE: float = 0.20
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
