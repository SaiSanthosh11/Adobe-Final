"""
Document management router
Handles PDF upload, processing, and document CRUD operations
"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from typing import List, Optional
import uuid
import shutil
from pathlib import Path
import logging
import time
import asyncio

from database import get_database, database
from models import documents, document_sections
from services.pdf_processor import PDFProcessor
from services.embedding_service import EmbeddingService
from config import settings
from schemas.documents import DocumentResponse, DocumentCreate, DocumentSectionResponse

logger = logging.getLogger(__name__)
router = APIRouter()

# Upload directory
UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(exist_ok=True)

async def get_pdf_processor() -> PDFProcessor:
    """Dependency to get PDF processor"""
    return PDFProcessor()

async def get_embedding_service() -> EmbeddingService:
    """Dependency to get embedding service"""
    service = EmbeddingService()
    if not service.model:
        await service.initialize()
    return service

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db = Depends(get_database),
    pdf_processor: PDFProcessor = Depends(get_pdf_processor),
    embedding_service: EmbeddingService = Depends(get_embedding_service)
):
    """Upload and process a PDF document"""
    
    # Validate file type
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Validate file size
    if file.size and file.size > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400, 
            detail=f"File size exceeds maximum limit of {settings.MAX_FILE_SIZE} bytes"
        )
    
    try:
        # Generate unique filename
        document_id = str(uuid.uuid4())
        file_extension = Path(file.filename).suffix
        filename = f"{document_id}{file_extension}"
        file_path = UPLOAD_DIR / filename
        
        # Save uploaded file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Create document record
        document_data = {
            "id": document_id,
            "filename": filename,
            "original_filename": file.filename,
            "file_path": str(file_path),
            "file_size": file_path.stat().st_size,
            "mime_type": file.content_type,
            "processed": False,
            "metadata": {}
        }
        
        query = documents.insert().values(**document_data)
        await db.execute(query)
        
        # Process document in background
        background_tasks.add_task(
            process_document_background,
            document_id,
            file_path,
            pdf_processor,
            embedding_service
        )
        
        logger.info(f"Document uploaded: {document_id}")
        
        return DocumentResponse(**document_data)
        
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        # Clean up file if it was created
        if 'file_path' in locals() and file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail="Failed to upload document")

async def process_document_background(
    document_id: str,
    file_path: Path,
    pdf_processor: PDFProcessor,
    embedding_service: EmbeddingService
):
    """Background task to process uploaded document"""
    try:
        logger.info(f"Starting background processing for document {document_id}")
        
        # Process PDF
        processing_result = await pdf_processor.process_pdf(file_path)
        
        # Save sections to database
        sections_data = []
        for section_data in processing_result["sections"]:
            section_id = str(uuid.uuid4())
            section_record = {
                "id": section_id,
                "document_id": document_id,
                "section_number": section_data["section_number"],
                "title": section_data.get("title"),
                "content": section_data["content"],
                "page_number": section_data.get("page_number"),
                "font_size": section_data.get("font_size"),
                "font_weight": section_data.get("font_weight"),
                "bbox": section_data.get("bbox")
            }
            sections_data.append(section_record)
        
        # Insert sections
        if sections_data:
            query = document_sections.insert()
            await database.execute_many(query, sections_data)
        
        # Add to embedding index
        sections_for_embedding = [
            {**section, "id": sections_data[i]["id"]}
            for i, section in enumerate(processing_result["sections"])
        ]
        await embedding_service.add_document_sections(document_id, sections_for_embedding)
        
        # Update document as processed
        update_query = documents.update().where(
            documents.c.id == document_id
        ).values(
            processed=True,
            metadata=processing_result["metadata"]
        )
        await database.execute(update_query)
        
        logger.info(f"Successfully processed document {document_id}")
        
    except Exception as e:
        logger.error(f"Error processing document {document_id}: {e}")
        
        # Update document with error
        update_query = documents.update().where(
            documents.c.id == document_id
        ).values(
            processed=False,
            processing_error=str(e)
        )
        await database.execute(update_query)

@router.get("/documents", response_model=List[DocumentResponse])
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    db = Depends(get_database)
):
    """List all documents"""
    query = documents.select().offset(skip).limit(limit).order_by(documents.c.upload_date.desc())
    results = await db.fetch_all(query)
    return [DocumentResponse(**dict(row)) for row in results]

@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db = Depends(get_database)
):
    """Get a specific document"""
    query = documents.select().where(documents.c.id == document_id)
    result = await db.fetch_one(query)
    
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return DocumentResponse(**dict(result))

@router.get("/documents/{document_id}/sections", response_model=List[DocumentSectionResponse])
async def get_document_sections(
    document_id: str,
    db = Depends(get_database)
):
    """Get all sections for a document"""
    # Check if document exists
    doc_query = documents.select().where(documents.c.id == document_id)
    doc_result = await db.fetch_one(doc_query)
    
    if not doc_result:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get sections
    query = document_sections.select().where(
        document_sections.c.document_id == document_id
    ).order_by(document_sections.c.section_number)
    
    results = await db.fetch_all(query)
    return [DocumentSectionResponse(**dict(row)) for row in results]

@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    db = Depends(get_database)
):
    """Download the original PDF file"""
    query = documents.select().where(documents.c.id == document_id)
    result = await db.fetch_one(query)
    
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    
    file_path = Path(result.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    return FileResponse(
        path=file_path,
        filename=result.original_filename,
        media_type="application/pdf"
    )

@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    db = Depends(get_database),
    embedding_service: EmbeddingService = Depends(get_embedding_service)
):
    """Delete a document and its sections"""
    # Check if document exists
    query = documents.select().where(documents.c.id == document_id)
    result = await db.fetch_one(query)
    
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        # Remove from embedding index
        await embedding_service.remove_document_sections(document_id)
        
        # Delete sections (cascade will handle this, but explicit is better)
        sections_query = document_sections.delete().where(
            document_sections.c.document_id == document_id
        )
        await db.execute(sections_query)
        
        # Delete document record
        doc_query = documents.delete().where(documents.c.id == document_id)
        await db.execute(doc_query)
        
        # Delete file from disk
        file_path = Path(result.file_path)
        if file_path.exists():
            file_path.unlink()
        
        logger.info(f"Deleted document {document_id}")
        
        return {"message": "Document deleted successfully"}
        
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete document")

@router.get("/documents/{document_id}/status")
async def get_document_status(
    document_id: str,
    db = Depends(get_database)
):
    """Get document processing status"""
    query = documents.select().where(documents.c.id == document_id)
    result = await db.fetch_one(query)
    
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Count sections
    sections_query = document_sections.select().where(
        document_sections.c.document_id == document_id
    )
    sections = await db.fetch_all(sections_query)
    
    return {
        "document_id": document_id,
        "processed": result.processed,
        "processing_error": result.processing_error,
        "sections_count": len(sections),
        "upload_date": result.upload_date,
        "file_size": result.file_size
    }
