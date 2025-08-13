"""
Database models for PDF Insights Platform
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from database import metadata
import uuid
from datetime import datetime

# Documents table
documents = sa.Table(
    "documents",
    metadata,
    sa.Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    sa.Column("filename", sa.String(255), nullable=False),
    sa.Column("original_filename", sa.String(255), nullable=False),
    sa.Column("file_path", sa.Text, nullable=False),
    sa.Column("file_size", sa.BigInteger, nullable=False),
    sa.Column("mime_type", sa.String(100), nullable=False),
    sa.Column("upload_date", sa.DateTime(timezone=True), default=datetime.utcnow),
    sa.Column("processed", sa.Boolean, default=False),
    sa.Column("processing_error", sa.Text, nullable=True),
    sa.Column("metadata", JSONB, default={}),
    sa.Column("created_at", sa.DateTime(timezone=True), default=datetime.utcnow),
    sa.Column("updated_at", sa.DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow),
)

# Document sections table
document_sections = sa.Table(
    "document_sections",
    metadata,
    sa.Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
    sa.Column("section_number", sa.Integer, nullable=False),
    sa.Column("title", sa.Text, nullable=True),
    sa.Column("content", sa.Text, nullable=False),
    sa.Column("page_number", sa.Integer, nullable=True),
    sa.Column("font_size", sa.Float, nullable=True),
    sa.Column("font_weight", sa.String(50), nullable=True),
    sa.Column("bbox", JSONB, nullable=True),  # bounding box coordinates
    sa.Column("embedding", sa.Text, nullable=True),  # JSON string of embedding vector
    sa.Column("created_at", sa.DateTime(timezone=True), default=datetime.utcnow),
)

# Query history table
query_history = sa.Table(
    "query_history",
    metadata,
    sa.Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    sa.Column("session_id", sa.String(255), nullable=True),
    sa.Column("query_text", sa.Text, nullable=False),
    sa.Column("query_type", sa.String(50), nullable=False),
    sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="SET NULL"), nullable=True),
    sa.Column("response_data", JSONB, nullable=True),
    sa.Column("response_time_ms", sa.Integer, nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), default=datetime.utcnow),
)

# Related sections cache table
related_sections_cache = sa.Table(
    "related_sections_cache",
    metadata,
    sa.Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    sa.Column("source_section_id", UUID(as_uuid=True), sa.ForeignKey("document_sections.id", ondelete="CASCADE"), nullable=False),
    sa.Column("related_section_id", UUID(as_uuid=True), sa.ForeignKey("document_sections.id", ondelete="CASCADE"), nullable=False),
    sa.Column("similarity_score", sa.Float, nullable=False),
    sa.Column("snippet", sa.Text, nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), default=datetime.utcnow),
)

# Insights cache table
insights_cache = sa.Table(
    "insights_cache",
    metadata,
    sa.Column("id", UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
    sa.Column("section_id", UUID(as_uuid=True), sa.ForeignKey("document_sections.id", ondelete="CASCADE"), nullable=False),
    sa.Column("insight_type", sa.String(50), nullable=False),
    sa.Column("content", sa.Text, nullable=False),
    sa.Column("confidence_score", sa.Float, nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), default=datetime.utcnow),
    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
)
