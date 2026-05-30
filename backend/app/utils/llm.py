import logging
import warnings
from typing import Optional, Any
from functools import lru_cache
from app.config.settings import settings

# Suppress harmless model type warning checks on unrecognized partner NIMs
warnings.filterwarnings(
    "ignore", 
    category=UserWarning, 
    module="langchain_nvidia_ai_endpoints"
)

logger = logging.getLogger("medinsight.llm_factory")


@lru_cache(maxsize=16)
def get_llm(
    provider: Optional[str] = None, 
    model_name: Optional[str] = None, 
    temperature: float = 0.0
) -> Any:
    """
    Unified factory to get a LangChain Chat Model instance.
    Results are cached by (provider, model_name, temperature) to avoid
    re-instantiating clients on every agent call — saves ~100ms per cold init.
    """
    provider = provider or settings.LLM_PROVIDER
    provider = provider.lower()
    
    if provider == "gemini":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            model = model_name or settings.GEMINI_MODEL
            logger.info(f"Loading native Google Gemini Chat Model: {model}")
            return ChatGoogleGenerativeAI(
                model=model,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=temperature
            )
        except ImportError as e:
            logger.error("Failed to import ChatGoogleGenerativeAI. Ensure langchain-google-genai is installed.")
            raise e
            
    elif provider == "groq":
        try:
            from langchain_groq import ChatGroq
            model = model_name or settings.GROQ_MODEL
            logger.info(f"Loading native Groq Chat Model: {model}")
            return ChatGroq(
                groq_api_key=settings.GROQ_API_KEY,
                model_name=model,
                temperature=temperature
            )
        except ImportError as e:
            logger.error("Failed to import ChatGroq. Ensure langchain-groq is installed.")
            raise e
            
    elif provider == "nvidia":
        try:
            if not settings.NVIDIA_API_KEY or "nvapi-" not in settings.NVIDIA_API_KEY:
                raise ValueError("NVIDIA API Key is missing or invalid.")
            from langchain_nvidia_ai_endpoints import ChatNVIDIA
            model = model_name or settings.NVIDIA_MODEL
            logger.info(f"Loading native NVIDIA Chat Model: {model}")
            return ChatNVIDIA(
                model=model,
                api_key=settings.NVIDIA_API_KEY,
                temperature=temperature,
                top_p=0.95,
                max_tokens=8192
            )
        except Exception as e:
            logger.warning(f"NVIDIA Chat Model initialization failed: {e}. Falling back to Groq LPU engine.")
            try:
                from langchain_groq import ChatGroq
                return ChatGroq(
                    groq_api_key=settings.GROQ_API_KEY,
                    model_name=settings.GROQ_MODEL,
                    temperature=temperature
                )
            except Exception as ex:
                logger.error(f"Groq fallback failed: {ex}. Falling back to native Google Gemini.")
                from langchain_google_genai import ChatGoogleGenerativeAI
                return ChatGoogleGenerativeAI(
                    model=settings.GEMINI_MODEL,
                    google_api_key=settings.GEMINI_API_KEY,
                    temperature=temperature
                )

            
    else:
        # Graceful fallback to native Google Gemini
        logger.warning(f"Unknown or unsupported LLM provider: '{provider}'. Falling back to native Google Gemini.")
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            model = settings.GEMINI_MODEL
            return ChatGoogleGenerativeAI(
                model=model,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=temperature
            )
        except ImportError as e:
            logger.error("Fallback to Gemini failed. Ensure langchain-google-genai is installed.")
            raise e
