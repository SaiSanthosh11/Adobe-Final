"""
Embedding Service for CPU-friendly vector search
Uses sentence-transformers for local embedding generation
"""

from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
from typing import List, Dict, Any, Tuple, Optional
import logging
import json
import pickle
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor
import time

from config import settings

logger = logging.getLogger(__name__)

class EmbeddingService:
    """CPU-friendly embedding service using sentence-transformers and FAISS"""
    
    def __init__(self):
        self.model_name = settings.EMBEDDING_MODEL
        self.vector_dimension = settings.VECTOR_DIMENSION
        self.model = None
        self.index = None
        self.section_metadata = {}  # Maps index position to section metadata
        self.executor = ThreadPoolExecutor(max_workers=2)  # Limit CPU usage
        
    async def initialize(self):
        """Initialize the embedding model and FAISS index"""
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            
            # Load model in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                self.executor, 
                self._load_model
            )
            
            # Initialize FAISS index
            self.index = faiss.IndexFlatIP(self.vector_dimension)  # Inner product for cosine similarity
            
            logger.info("Embedding service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize embedding service: {e}")
            raise
    
    def _load_model(self) -> SentenceTransformer:
        """Load the sentence transformer model"""
        return SentenceTransformer(self.model_name)
    
    async def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a list of texts
        
        Args:
            texts: List of text strings
            
        Returns:
            NumPy array of embeddings
        """
        if not self.model:
            await self.initialize()
        
        start_time = time.time()
        
        try:
            # Generate embeddings in thread pool
            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                self.executor,
                self._encode_texts,
                texts
            )
            
            # Normalize for cosine similarity
            embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
            
            processing_time = time.time() - start_time
            logger.info(f"Generated {len(texts)} embeddings in {processing_time:.2f}s")
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
    
    def _encode_texts(self, texts: List[str]) -> np.ndarray:
        """Encode texts using the model (runs in thread pool)"""
        return self.model.encode(texts, convert_to_numpy=True)
    
    async def add_document_sections(
        self, 
        document_id: str, 
        sections: List[Dict[str, Any]]
    ) -> None:
        """
        Add document sections to the vector index
        
        Args:
            document_id: Document identifier
            sections: List of section dictionaries
        """
        if not sections:
            return
        
        try:
            # Extract text content for embedding
            texts = [section["content"] for section in sections]
            
            # Generate embeddings
            embeddings = await self.generate_embeddings(texts)
            
            # Add to FAISS index
            start_idx = self.index.ntotal
            self.index.add(embeddings.astype(np.float32))
            
            # Store metadata
            for i, section in enumerate(sections):
                idx = start_idx + i
                self.section_metadata[idx] = {
                    "document_id": document_id,
                    "section_id": section.get("id"),
                    "section_number": section.get("section_number"),
                    "title": section.get("title"),
                    "page_number": section.get("page_number"),
                    "content": section["content"][:200] + "..." if len(section["content"]) > 200 else section["content"]
                }
            
            logger.info(f"Added {len(sections)} sections to index for document {document_id}")
            
        except Exception as e:
            logger.error(f"Error adding sections to index: {e}")
            raise
    
    async def find_related_sections(
        self, 
        query_text: str, 
        max_results: int = 5,
        min_similarity: float = 0.3,
        exclude_document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find sections related to the query text
        
        Args:
            query_text: Text to find related sections for
            max_results: Maximum number of results to return
            min_similarity: Minimum similarity score threshold
            exclude_document_id: Document ID to exclude from results
            
        Returns:
            List of related sections with similarity scores
        """
        if not self.index or self.index.ntotal == 0:
            return []
        
        start_time = time.time()
        
        try:
            # Generate query embedding
            query_embedding = await self.generate_embeddings([query_text])
            
            # Search in FAISS index
            k = min(max_results * 2, self.index.ntotal)  # Get more results to filter
            scores, indices = self.index.search(query_embedding.astype(np.float32), k)
            
            # Process results
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:  # FAISS returns -1 for invalid indices
                    continue
                
                if score < min_similarity:
                    continue
                
                metadata = self.section_metadata.get(idx)
                if not metadata:
                    continue
                
                # Skip sections from excluded document
                if exclude_document_id and metadata["document_id"] == exclude_document_id:
                    continue
                
                results.append({
                    "similarity_score": float(score),
                    "section_metadata": metadata,
                    "snippet": self._generate_snippet(metadata["content"], query_text)
                })
            
            # Sort by similarity and limit results
            results.sort(key=lambda x: x["similarity_score"], reverse=True)
            results = results[:max_results]
            
            processing_time = time.time() - start_time
            logger.info(f"Found {len(results)} related sections in {processing_time:.2f}s")
            
            return results
            
        except Exception as e:
            logger.error(f"Error finding related sections: {e}")
            raise
    
    def _generate_snippet(self, content: str, query_text: str, max_length: int = 150) -> str:
        """
        Generate a relevant snippet from content based on query
        
        Args:
            content: Full content text
            query_text: Query text to find relevant parts
            max_length: Maximum snippet length
            
        Returns:
            Relevant snippet
        """
        # Simple approach: find sentences containing query terms
        query_words = set(query_text.lower().split())
        sentences = content.split('.')
        
        best_sentence = ""
        best_score = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Score sentence based on query word overlap
            sentence_words = set(sentence.lower().split())
            overlap = len(query_words.intersection(sentence_words))
            score = overlap / len(query_words) if query_words else 0
            
            if score > best_score:
                best_score = score
                best_sentence = sentence
        
        # If no good sentence found, use beginning of content
        if not best_sentence:
            best_sentence = content[:max_length]
        
        # Truncate if too long
        if len(best_sentence) > max_length:
            best_sentence = best_sentence[:max_length] + "..."
        
        return best_sentence
    
    async def remove_document_sections(self, document_id: str) -> None:
        """
        Remove all sections for a document from the index
        Note: FAISS doesn't support efficient deletion, so we rebuild the index
        """
        try:
            # Find indices to remove
            indices_to_remove = [
                idx for idx, metadata in self.section_metadata.items()
                if metadata["document_id"] == document_id
            ]
            
            if not indices_to_remove:
                return
            
            # Rebuild index without removed sections
            remaining_metadata = {
                idx: metadata for idx, metadata in self.section_metadata.items()
                if metadata["document_id"] != document_id
            }
            
            if remaining_metadata:
                # Extract embeddings for remaining sections
                # This is a simplified approach - in production, you'd want to store embeddings
                remaining_texts = [metadata["content"] for metadata in remaining_metadata.values()]
                embeddings = await self.generate_embeddings(remaining_texts)
                
                # Rebuild index
                self.index = faiss.IndexFlatIP(self.vector_dimension)
                self.index.add(embeddings.astype(np.float32))
                
                # Update metadata with new indices
                self.section_metadata = {
                    i: metadata for i, metadata in enumerate(remaining_metadata.values())
                }
            else:
                # No sections left, reset index
                self.index = faiss.IndexFlatIP(self.vector_dimension)
                self.section_metadata = {}
            
            logger.info(f"Removed {len(indices_to_remove)} sections for document {document_id}")
            
        except Exception as e:
            logger.error(f"Error removing document sections: {e}")
            raise
    
    async def save_index(self, file_path: Path) -> None:
        """Save the FAISS index and metadata to disk"""
        try:
            # Save FAISS index
            faiss.write_index(self.index, str(file_path.with_suffix('.faiss')))
            
            # Save metadata
            with open(file_path.with_suffix('.metadata'), 'wb') as f:
                pickle.dump(self.section_metadata, f)
            
            logger.info(f"Saved index to {file_path}")
            
        except Exception as e:
            logger.error(f"Error saving index: {e}")
            raise
    
    async def load_index(self, file_path: Path) -> None:
        """Load the FAISS index and metadata from disk"""
        try:
            # Load FAISS index
            if file_path.with_suffix('.faiss').exists():
                self.index = faiss.read_index(str(file_path.with_suffix('.faiss')))
            
            # Load metadata
            if file_path.with_suffix('.metadata').exists():
                with open(file_path.with_suffix('.metadata'), 'rb') as f:
                    self.section_metadata = pickle.load(f)
            
            logger.info(f"Loaded index from {file_path}")
            
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the embedding service"""
        return {
            "model_name": self.model_name,
            "vector_dimension": self.vector_dimension,
            "total_sections": self.index.ntotal if self.index else 0,
            "documents_count": len(set(
                metadata["document_id"] 
                for metadata in self.section_metadata.values()
            )) if self.section_metadata else 0
        }
