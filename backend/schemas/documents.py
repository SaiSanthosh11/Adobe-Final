"""
Pydantic schemas for document-related API endpoints
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

class BoundingBoxSchema(BaseModel):
    x: float
    y: float
    width: float
    height: float

class DocumentCreate(BaseModel):
    filename: str
    original_filename: str
    file_size: int
    mime_type: str

class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    mime_type: str
    upload_date: datetime
    processed: bool
    processing_error: Optional[str] = None
    metadata: Dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class DocumentSectionCreate(BaseModel):
    document_id: str
    section_number: int
    title: Optional[str] = None
    content: str
    page_number: Optional[int] = None
    font_size: Optional[float] = None
    font_weight: Optional[str] = None
    bbox: Optional[BoundingBoxSchema] = None

class DocumentSectionResponse(BaseModel):
    id: str
    document_id: str
    section_number: int
    title: Optional[str] = None
    content: str
    page_number: Optional[int] = None
    font_size: Optional[float] = None
    font_weight: Optional[str] = None
    bbox: Optional[BoundingBoxSchema] = None
    created_at: datetime

    class Config:
        from_attributes = True

class RelatedSectionRequest(BaseModel):
    document_id: str
    section_id: Optional[str] = None
    query_text: Optional[str] = None
    max_results: int = Field(default=5, ge=1, le=20)
    min_similarity: float = Field(default=0.3, ge=0.0, le=1.0)

class RelatedSectionResponse(BaseModel):
    section: DocumentSectionResponse
    similarity_score: float
    snippet: str
    document: DocumentResponse

class RelatedSectionsResponse(BaseModel):
    related_sections: List[RelatedSectionResponse]
    total_found: int
    processing_time: float
    query_text: str

class DocumentStatusResponse(BaseModel):
    document_id: str
    processed: bool
    processing_error: Optional[str] = None
    sections_count: int
    upload_date: datetime
    file_size: int
