"""
Analytics Router
Handles query history, reading analytics, and performance metrics
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
import logging
from datetime import datetime, timedelta

from database import get_database
from models import query_history, documents, document_sections
from services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/history")
async def get_query_history(
    session_id: Optional[str] = None,
    document_id: Optional[str] = None,
    limit: int = 50,
    db = Depends(get_database)
):
    """Get query history"""
    try:
        query = query_history.select().order_by(query_history.c.created_at.desc()).limit(limit)
        
        if session_id:
            query = query.where(query_history.c.session_id == session_id)
        
        if document_id:
            query = query.where(query_history.c.document_id == document_id)
        
        results = await db.fetch_all(query)
        
        return [dict(row) for row in results]
        
    except Exception as e:
        logger.error(f"Error getting query history: {e}")
        raise HTTPException(status_code=500, detail="Failed to get query history")

@router.get("/analytics/{document_id}")
async def get_reading_analytics(
    document_id: str,
    db = Depends(get_database)
):
    """Get reading analytics for a document"""
    try:
        # Check if document exists
        doc_query = documents.select().where(documents.c.id == document_id)
        doc_result = await db.fetch_one(doc_query)
        
        if not doc_result:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Get query statistics
        queries_query = query_history.select().where(
            query_history.c.document_id == document_id
        )
        queries = await db.fetch_all(queries_query)
        
        # Calculate analytics
        total_queries = len(queries)
        query_types = {}
        avg_response_time = 0
        
        if queries:
            for query in queries:
                query_type = query.query_type
                query_types[query_type] = query_types.get(query_type, 0) + 1
            
            avg_response_time = sum(q.response_time_ms for q in queries if q.response_time_ms) / len(queries)
        
        # Get sections count
        sections_query = document_sections.select().where(
            document_sections.c.document_id == document_id
        )
        sections = await db.fetch_all(sections_query)
        
        return {
            "document_id": document_id,
            "total_queries": total_queries,
            "query_types": query_types,
            "avg_response_time_ms": avg_response_time,
            "sections_count": len(sections),
            "upload_date": doc_result.upload_date,
            "last_accessed": max([q.created_at for q in queries]) if queries else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analytics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get analytics")

@router.get("/stats")
async def get_system_stats(
    db = Depends(get_database)
):
    """Get system-wide statistics"""
    try:
        # Get document count
        docs_query = documents.select()
        docs = await db.fetch_all(docs_query)
        
        # Get sections count
        sections_query = document_sections.select()
        sections = await db.fetch_all(sections_query)
        
        # Get recent queries
        recent_queries_query = query_history.select().where(
            query_history.c.created_at >= datetime.utcnow() - timedelta(days=7)
        )
        recent_queries = await db.fetch_all(recent_queries_query)
        
        # Calculate processing stats
        processed_docs = [doc for doc in docs if doc.processed]
        avg_file_size = sum(doc.file_size for doc in docs) / len(docs) if docs else 0
        
        return {
            "total_documents": len(docs),
            "processed_documents": len(processed_docs),
            "total_sections": len(sections),
            "queries_last_7_days": len(recent_queries),
            "avg_file_size_bytes": avg_file_size,
            "avg_sections_per_doc": len(sections) / len(docs) if docs else 0
        }
        
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system stats")
