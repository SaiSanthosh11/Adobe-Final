"""
AI Features Router
Handles related sections, insights, podcast mode, and voice queries
"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.responses import FileResponse
from typing import List, Optional
import time
import logging
import tempfile
from pathlib import Path

from database import get_database
from models import documents, document_sections, query_history
from services.embedding_service import EmbeddingService
from services.llm_service import LLMService
from services.tts_service import TTSService
from schemas.documents import RelatedSectionRequest, RelatedSectionsResponse

logger = logging.getLogger(__name__)
router = APIRouter()

async def get_embedding_service() -> EmbeddingService:
    """Dependency to get embedding service"""
    service = EmbeddingService()
    if not service.model:
        await service.initialize()
    return service

async def get_llm_service() -> LLMService:
    """Dependency to get LLM service"""
    return LLMService()

async def get_tts_service() -> TTSService:
    """Dependency to get TTS service"""
    return TTSService()

@router.post("/related-sections", response_model=RelatedSectionsResponse)
async def get_related_sections(
    request: RelatedSectionRequest,
    db = Depends(get_database),
    embedding_service: EmbeddingService = Depends(get_embedding_service)
):
    """Get related sections for a given section or query text"""
    start_time = time.time()
    
    try:
        # Get query text
        query_text = request.query_text
        
        if not query_text and request.section_id:
            # Get section content as query
            section_query = document_sections.select().where(
                document_sections.c.id == request.section_id
            )
            section_result = await db.fetch_one(section_query)
            
            if not section_result:
                raise HTTPException(status_code=404, detail="Section not found")
            
            query_text = section_result.content
        
        if not query_text:
            raise HTTPException(status_code=400, detail="Either section_id or query_text must be provided")
        
        # Find related sections
        related_sections = await embedding_service.find_related_sections(
            query_text=query_text,
            max_results=request.max_results,
            min_similarity=request.min_similarity,
            exclude_document_id=request.document_id if request.section_id else None
        )
        
        # Get full section and document details
        response_sections = []
        for related in related_sections:
            section_metadata = related["section_metadata"]
            
            # Get full section details
            section_query = document_sections.select().where(
                document_sections.c.id == section_metadata["section_id"]
            )
            section_result = await db.fetch_one(section_query)
            
            # Get document details
            doc_query = documents.select().where(
                documents.c.id == section_metadata["document_id"]
            )
            doc_result = await db.fetch_one(doc_query)
            
            if section_result and doc_result:
                response_sections.append({
                    "section": dict(section_result),
                    "similarity_score": related["similarity_score"],
                    "snippet": related["snippet"],
                    "document": dict(doc_result)
                })
        
        processing_time = time.time() - start_time
        
        # Log query for history
        await _log_query(
            db, 
            query_text, 
            "related_sections", 
            request.document_id,
            {"results_count": len(response_sections)},
            int(processing_time * 1000)
        )
        
        return RelatedSectionsResponse(
            related_sections=response_sections,
            total_found=len(response_sections),
            processing_time=processing_time,
            query_text=query_text
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting related sections: {e}")
        raise HTTPException(status_code=500, detail="Failed to get related sections")

@router.post("/insights")
async def generate_insights(
    document_id: str,
    section_id: str,
    insight_types: Optional[List[str]] = None,
    db = Depends(get_database),
    llm_service: LLMService = Depends(get_llm_service)
):
    """Generate AI insights for a document section"""
    start_time = time.time()
    
    try:
        # Get section content
        section_query = document_sections.select().where(
            document_sections.c.id == section_id
        )
        section_result = await db.fetch_one(section_query)
        
        if not section_result:
            raise HTTPException(status_code=404, detail="Section not found")
        
        # Generate insights
        insights = await llm_service.generate_insights(
            content=section_result.content,
            insight_types=insight_types
        )
        
        processing_time = time.time() - start_time
        
        # Log query
        await _log_query(
            db,
            f"Generate insights for section {section_id}",
            "insights",
            document_id,
            {"insights_count": len(insights)},
            int(processing_time * 1000)
        )
        
        return {
            "insights": insights,
            "processing_time": processing_time,
            "section_id": section_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating insights: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate insights")

@router.post("/podcast")
async def generate_podcast(
    document_id: str,
    section_id: Optional[str] = None,
    include_related: bool = True,
    db = Depends(get_database),
    llm_service: LLMService = Depends(get_llm_service),
    tts_service: TTSService = Depends(get_tts_service)
):
    """Generate podcast audio for document content"""
    start_time = time.time()
    
    try:
        # Get document
        doc_query = documents.select().where(documents.c.id == document_id)
        doc_result = await db.fetch_one(doc_query)
        
        if not doc_result:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Get content
        if section_id:
            # Single section
            section_query = document_sections.select().where(
                document_sections.c.id == section_id
            )
            section_result = await db.fetch_one(section_query)
            
            if not section_result:
                raise HTTPException(status_code=404, detail="Section not found")
            
            content = section_result.content
            title = section_result.title or f"Section {section_result.section_number}"
        else:
            # Entire document summary
            sections_query = document_sections.select().where(
                document_sections.c.document_id == document_id
            ).order_by(document_sections.c.section_number).limit(5)  # First 5 sections
            
            sections_results = await db.fetch_all(sections_query)
            content = "\n\n".join([section.content for section in sections_results])
            title = doc_result.original_filename
        
        # Generate script
        script = await llm_service.generate_podcast_script(content, title)
        
        if not script:
            raise HTTPException(status_code=500, detail="Failed to generate podcast script")
        
        # Generate audio
        audio_path = await tts_service.generate_podcast_audio(script, title)
        
        if not audio_path:
            raise HTTPException(status_code=500, detail="Failed to generate audio")
        
        processing_time = time.time() - start_time
        
        # Log query
        await _log_query(
            db,
            f"Generate podcast for document {document_id}",
            "podcast",
            document_id,
            {"script_length": len(script)},
            int(processing_time * 1000)
        )
        
        return {
            "title": title,
            "script": script,
            "audio_url": f"/api/audio/{audio_path.name}",
            "processing_time": processing_time
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating podcast: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate podcast")

@router.post("/voice-query")
async def process_voice_query(
    audio: UploadFile = File(...),
    document_id: Optional[str] = None,
    db = Depends(get_database),
    llm_service: LLMService = Depends(get_llm_service),
    tts_service: TTSService = Depends(get_tts_service)
):
    """Process voice query and return audio response"""
    start_time = time.time()
    
    try:
        # For now, return a placeholder response
        # In a full implementation, you would:
        # 1. Convert audio to text using STT
        # 2. Process the query with LLM
        # 3. Convert response to audio using TTS
        
        query_text = "What is this document about?"  # Placeholder
        response_text = "This appears to be a document about AI and machine learning concepts."  # Placeholder
        
        # Generate audio response
        audio_path = await tts_service.text_to_speech(response_text)
        
        processing_time = time.time() - start_time
        
        # Log query
        await _log_query(
            db,
            query_text,
            "voice_query",
            document_id,
            {"response_length": len(response_text)},
            int(processing_time * 1000)
        )
        
        return {
            "query": query_text,
            "response": response_text,
            "audio_url": f"/api/audio/{audio_path.name}" if audio_path else None,
            "processing_time": processing_time
        }
        
    except Exception as e:
        logger.error(f"Error processing voice query: {e}")
        raise HTTPException(status_code=500, detail="Failed to process voice query")

@router.get("/mindmap/{document_id}")
async def get_mind_map(
    document_id: str,
    db = Depends(get_database)
):
    """Generate mind map data for document"""
    try:
        # Get document sections
        sections_query = document_sections.select().where(
            document_sections.c.document_id == document_id
        ).order_by(document_sections.c.section_number)
        
        sections = await db.fetch_all(sections_query)
        
        if not sections:
            raise HTTPException(status_code=404, detail="No sections found for document")
        
        # Generate simple mind map structure
        nodes = []
        edges = []
        
        # Add document root node
        nodes.append({
            "id": f"doc_{document_id}",
            "label": "Document",
            "type": "document",
            "x": 0,
            "y": 0
        })
        
        # Add section nodes
        for i, section in enumerate(sections):
            angle = (i * 2 * 3.14159) / len(sections)
            x = 200 * math.cos(angle)
            y = 200 * math.sin(angle)
            
            nodes.append({
                "id": f"section_{section.id}",
                "label": section.title or f"Section {section.section_number}",
                "type": "section",
                "section_id": section.id,
                "x": x,
                "y": y
            })
            
            # Connect to document
            edges.append({
                "id": f"edge_{i}",
                "source": f"doc_{document_id}",
                "target": f"section_{section.id}",
                "type": "contains",
                "weight": 1.0
            })
        
        return {
            "nodes": nodes,
            "edges": edges
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating mind map: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate mind map")

async def _log_query(
    db,
    query_text: str,
    query_type: str,
    document_id: Optional[str],
    response_data: dict,
    response_time_ms: int
):
    """Log query to history"""
    try:
        query = query_history.insert().values(
            query_text=query_text,
            query_type=query_type,
            document_id=document_id,
            response_data=response_data,
            response_time_ms=response_time_ms
        )
        await db.execute(query)
    except Exception as e:
        logger.error(f"Error logging query: {e}")

# Import math for mind map calculations
import math
