import os
import logging
from typing import List, Dict, Any, Tuple
from langchain_community.vectorstores import Chroma
from app.config.settings import settings
from app.retrieval.embedding import embeddings_generator

logger = logging.getLogger("medinsight.vector_store")

class VectorStoreManager:
    """
    Manages semantic search indexes inside ChromaDB,
    encapsulating insertions, queries, and persistence.
    """
    def __init__(self):
        self.persist_directory = settings.CHROMA_DB_PATH
        self.collection_name = settings.CHROMA_COLLECTION_NAME
        self.vector_store = None
        self.initialize_store()
        
    def initialize_store(self):
        """Initializes or connects to the ChromaDB vector store."""
        try:
            # Create path if not existing
            os.makedirs(self.persist_directory, exist_ok=True)
            
            self.vector_store = Chroma(
                collection_name=self.collection_name,
                embedding_function=embeddings_generator,
                persist_directory=self.persist_directory
            )
            logger.info(f"Initialized ChromaDB vector store at: {self.persist_directory}")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}", exc_info=True)
            raise e

    def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]], ids: List[str]):
        """Adds text chunks with metadata and IDs to the vector store."""
        if not self.vector_store:
            self.initialize_store()
            
        try:
            self.vector_store.add_texts(
                texts=texts,
                metadatas=metadatas,
                ids=ids
            )
            # ChromaDB auto-persists documents, so explicit persist() is not required
            logger.info(f"Indexed {len(texts)} chunks in ChromaDB collection '{self.collection_name}'.")
        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {e}", exc_info=True)
            raise e

    def similarity_search(self, query: str, k: int = 5) -> List[Tuple[Any, float]]:
        """
        Performs semantic similarity search.
        Returns a list of tuples containing (Document, relevance_score).
        """
        if not self.vector_store:
            self.initialize_store()
            
        try:
            # search with raw score (cosine distance or L2 distance)
            results = self.vector_store.similarity_search_with_score(query, k=k)
            logger.info(f"ChromaDB search retrieved {len(results)} matches for: '{query}'")
            return results
        except Exception as e:
            logger.error(f"Similarity search failed: {e}", exc_info=True)
            # Safe empty fallback
            return []

    def reset_store(self):
        """Resets the collection by deleting and re-creating it."""
        try:
            if self.vector_store:
                self.vector_store.delete_collection()
                logger.warning(f"Deleted ChromaDB collection '{self.collection_name}'.")
            self.initialize_store()
        except Exception as e:
            logger.error(f"Failed to reset vector store: {e}", exc_info=True)
            raise e

# Singleton vector store manager
vector_store_manager = VectorStoreManager()
