import logging
from typing import List
from langchain_core.embeddings import Embeddings
from app.config.settings import settings

logger = logging.getLogger("medinsight.embedding")

class RobustEmbeddingGenerator(Embeddings):
    """
    Embeddings generator wrapper that defaults to Gemini API embeddings,
    falling back to local HuggingFace or a simple mock vectorizer if needed.
    """
    def __init__(self):
        self.underlying_embeddings = None
        self.initialize_embeddings()

    def initialize_embeddings(self):
        if settings.GEMINI_API_KEY:
            try:
                from langchain_google_genai import GoogleGenerativeAIEmbeddings
                logger.info("Initializing Gemini embeddings (text-embedding-004)")
                self.underlying_embeddings = GoogleGenerativeAIEmbeddings(
                    model="models/text-embedding-004",
                    google_api_key=settings.GEMINI_API_KEY
                )
                logger.info("Gemini embeddings loaded successfully.")
                return
            except Exception as e:
                logger.error(f"Failed to load Gemini embeddings: {e}")
        
        # Fallback to local HuggingFace model
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            logger.warning("Gemini key missing. Loading local HuggingFace embeddings...")
            self.underlying_embeddings = HuggingFaceEmbeddings(
                model_name=settings.EMBEDDING_MODEL,
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
            logger.info("Local BAAI embeddings loaded successfully.")
        except Exception as ex:
            logger.warning(f"HuggingFace embeddings loading failed: {ex}")
            logger.warning("Using mock vectorizer fallback.")

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # Refresh if key was supplied post-startup
        if not self.underlying_embeddings and settings.GEMINI_API_KEY:
            self.initialize_embeddings()

        if self.underlying_embeddings:
            try:
                return self.underlying_embeddings.embed_documents(texts)
            except Exception as ex:
                logger.error(f"Error in underlying embed_documents: {ex}. Falling back.")
        
        # Fallback: generate a deterministic vector from hash of string (size 768)
        import numpy as np
        logger.debug("Generating lightweight deterministic fallback document embeddings.")
        embeddings = []
        for text in texts:
            np.random.seed(abs(hash(text)) % (2**32))
            vector = np.random.uniform(-1.0, 1.0, 768)
            norm = np.linalg.norm(vector)
            if norm > 0:
                vector = vector / norm
            embeddings.append(vector.tolist())
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        if not self.underlying_embeddings and settings.GEMINI_API_KEY:
            self.initialize_embeddings()

        if self.underlying_embeddings:
            try:
                return self.underlying_embeddings.embed_query(text)
            except Exception as ex:
                logger.error(f"Error in underlying embed_query: {ex}. Falling back.")
        
        import numpy as np
        logger.debug("Generating mock query embedding fallback.")
        np.random.seed(abs(hash(text)) % (2**32))
        vector = np.random.uniform(-1.0, 1.0, 768)
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector.tolist()

# Singleton instance
embeddings_generator = RobustEmbeddingGenerator()
