"""
PDF Processing Service
Handles PDF upload, text extraction, and section detection
"""

import fitz  # PyMuPDF
import pdfplumber
from typing import List, Dict, Any, Tuple, Optional
import logging
import re
from pathlib import Path
import json
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class BoundingBox:
    x: float
    y: float
    width: float
    height: float

@dataclass
class TextBlock:
    text: str
    page_number: int
    font_size: float
    font_weight: str
    bbox: BoundingBox
    is_title: bool = False

@dataclass
class DocumentSection:
    section_number: int
    title: Optional[str]
    content: str
    page_number: int
    font_size: Optional[float]
    font_weight: Optional[str]
    bbox: Optional[BoundingBox]

class PDFProcessor:
    """PDF processing service for text extraction and section detection"""
    
    def __init__(self):
        self.min_section_length = 50  # Minimum characters for a section
        self.title_font_size_threshold = 1.2  # Title font size multiplier
        
    async def process_pdf(self, file_path: Path) -> Dict[str, Any]:
        """
        Process a PDF file and extract structured content
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Dictionary containing extracted sections and metadata
        """
        try:
            logger.info(f"Processing PDF: {file_path}")
            
            # Extract text blocks with formatting information
            text_blocks = await self._extract_text_blocks(file_path)
            
            # Detect sections based on font size and layout
            sections = await self._detect_sections(text_blocks)
            
            # Extract metadata
            metadata = await self._extract_metadata(file_path)
            
            result = {
                "sections": [self._section_to_dict(section) for section in sections],
                "metadata": metadata,
                "total_pages": len(set(block.page_number for block in text_blocks)),
                "total_sections": len(sections)
            }
            
            logger.info(f"Successfully processed PDF: {len(sections)} sections found")
            return result
            
        except Exception as e:
            logger.error(f"Error processing PDF {file_path}: {e}")
            raise
    
    async def _extract_text_blocks(self, file_path: Path) -> List[TextBlock]:
        """Extract text blocks with formatting information using PyMuPDF"""
        text_blocks = []
        
        try:
            # Open PDF with PyMuPDF for detailed formatting info
            doc = fitz.open(str(file_path))
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                
                # Get text blocks with formatting
                blocks = page.get_text("dict")
                
                for block in blocks["blocks"]:
                    if "lines" not in block:
                        continue
                        
                    for line in block["lines"]:
                        line_text = ""
                        font_sizes = []
                        font_weights = []
                        
                        for span in line["spans"]:
                            line_text += span["text"]
                            font_sizes.append(span["size"])
                            font_weights.append("bold" if span["flags"] & 2**4 else "normal")
                        
                        if line_text.strip():
                            # Calculate average font size and most common weight
                            avg_font_size = sum(font_sizes) / len(font_sizes) if font_sizes else 12
                            font_weight = max(set(font_weights), key=font_weights.count) if font_weights else "normal"
                            
                            # Get bounding box
                            bbox = BoundingBox(
                                x=block["bbox"][0],
                                y=block["bbox"][1],
                                width=block["bbox"][2] - block["bbox"][0],
                                height=block["bbox"][3] - block["bbox"][1]
                            )
                            
                            text_blocks.append(TextBlock(
                                text=line_text.strip(),
                                page_number=page_num + 1,
                                font_size=avg_font_size,
                                font_weight=font_weight,
                                bbox=bbox
                            ))
            
            doc.close()
            
        except Exception as e:
            logger.warning(f"PyMuPDF extraction failed: {e}, falling back to pdfplumber")
            # Fallback to pdfplumber
            text_blocks = await self._extract_text_blocks_fallback(file_path)
        
        return text_blocks
    
    async def _extract_text_blocks_fallback(self, file_path: Path) -> List[TextBlock]:
        """Fallback text extraction using pdfplumber"""
        text_blocks = []
        
        with pdfplumber.open(str(file_path)) as pdf:
            for page_num, page in enumerate(pdf.pages):
                # Extract text with basic formatting
                text = page.extract_text()
                if text:
                    # Split into paragraphs
                    paragraphs = text.split('\n\n')
                    
                    for para in paragraphs:
                        if para.strip():
                            # Estimate font size based on text characteristics
                            font_size = self._estimate_font_size(para)
                            font_weight = "bold" if para.isupper() or len(para) < 100 else "normal"
                            
                            text_blocks.append(TextBlock(
                                text=para.strip(),
                                page_number=page_num + 1,
                                font_size=font_size,
                                font_weight=font_weight,
                                bbox=BoundingBox(0, 0, 0, 0)  # No bbox info available
                            ))
        
        return text_blocks
    
    def _estimate_font_size(self, text: str) -> float:
        """Estimate font size based on text characteristics"""
        # Simple heuristic: shorter text with caps likely to be titles
        if len(text) < 50 and (text.isupper() or text.istitle()):
            return 16.0
        elif len(text) < 100:
            return 14.0
        else:
            return 12.0
    
    async def _detect_sections(self, text_blocks: List[TextBlock]) -> List[DocumentSection]:
        """Detect document sections based on font size and layout patterns"""
        if not text_blocks:
            return []
        
        # Calculate average font size
        avg_font_size = sum(block.font_size for block in text_blocks) / len(text_blocks)
        title_threshold = avg_font_size * self.title_font_size_threshold
        
        sections = []
        current_section_blocks = []
        current_title = None
        section_number = 1
        
        for block in text_blocks:
            # Check if this block is likely a title
            is_title = (
                block.font_size > title_threshold or
                block.font_weight == "bold" or
                len(block.text) < 100 and block.text.istitle() or
                self._is_section_header(block.text)
            )
            
            if is_title and current_section_blocks:
                # Save current section
                section = self._create_section(
                    section_number, current_title, current_section_blocks
                )
                if section:
                    sections.append(section)
                    section_number += 1
                
                # Start new section
                current_title = block.text
                current_section_blocks = []
            else:
                if is_title and not current_title:
                    current_title = block.text
                else:
                    current_section_blocks.append(block)
        
        # Add final section
        if current_section_blocks:
            section = self._create_section(
                section_number, current_title, current_section_blocks
            )
            if section:
                sections.append(section)
        
        # If no sections detected, create one section per page
        if not sections:
            sections = self._create_page_based_sections(text_blocks)
        
        return sections
    
    def _is_section_header(self, text: str) -> bool:
        """Check if text looks like a section header"""
        # Common section header patterns
        patterns = [
            r'^\d+\.\s+',  # "1. Introduction"
            r'^Chapter\s+\d+',  # "Chapter 1"
            r'^Section\s+\d+',  # "Section 1"
            r'^[A-Z][A-Z\s]+$',  # ALL CAPS
            r'^\d+\.\d+\s+',  # "1.1 Subsection"
        ]
        
        for pattern in patterns:
            if re.match(pattern, text.strip()):
                return True
        
        return False
    
    def _create_section(
        self, 
        section_number: int, 
        title: Optional[str], 
        blocks: List[TextBlock]
    ) -> Optional[DocumentSection]:
        """Create a document section from text blocks"""
        if not blocks:
            return None
        
        # Combine text from all blocks
        content = '\n'.join(block.text for block in blocks)
        
        # Skip very short sections
        if len(content.strip()) < self.min_section_length:
            return None
        
        # Get representative page number and formatting
        page_number = blocks[0].page_number
        font_size = sum(block.font_size for block in blocks) / len(blocks)
        font_weight = max(
            set(block.font_weight for block in blocks),
            key=[block.font_weight for block in blocks].count
        )
        
        # Get bounding box (first block's bbox)
        bbox = blocks[0].bbox if blocks[0].bbox.width > 0 else None
        
        return DocumentSection(
            section_number=section_number,
            title=title,
            content=content.strip(),
            page_number=page_number,
            font_size=font_size,
            font_weight=font_weight,
            bbox=bbox
        )
    
    def _create_page_based_sections(self, text_blocks: List[TextBlock]) -> List[DocumentSection]:
        """Create sections based on pages when no clear structure is found"""
        sections = []
        pages = {}
        
        # Group blocks by page
        for block in text_blocks:
            if block.page_number not in pages:
                pages[block.page_number] = []
            pages[block.page_number].append(block)
        
        # Create one section per page
        for page_num, blocks in sorted(pages.items()):
            content = '\n'.join(block.text for block in blocks)
            if len(content.strip()) >= self.min_section_length:
                sections.append(DocumentSection(
                    section_number=len(sections) + 1,
                    title=f"Page {page_num}",
                    content=content.strip(),
                    page_number=page_num,
                    font_size=sum(block.font_size for block in blocks) / len(blocks),
                    font_weight="normal",
                    bbox=blocks[0].bbox if blocks else None
                ))
        
        return sections
    
    async def _extract_metadata(self, file_path: Path) -> Dict[str, Any]:
        """Extract PDF metadata"""
        metadata = {}
        
        try:
            doc = fitz.open(str(file_path))
            pdf_metadata = doc.metadata
            
            metadata.update({
                "title": pdf_metadata.get("title", ""),
                "author": pdf_metadata.get("author", ""),
                "subject": pdf_metadata.get("subject", ""),
                "creator": pdf_metadata.get("creator", ""),
                "producer": pdf_metadata.get("producer", ""),
                "creation_date": pdf_metadata.get("creationDate", ""),
                "modification_date": pdf_metadata.get("modDate", ""),
                "page_count": len(doc)
            })
            
            doc.close()
            
        except Exception as e:
            logger.warning(f"Could not extract metadata: {e}")
        
        return metadata
    
    def _section_to_dict(self, section: DocumentSection) -> Dict[str, Any]:
        """Convert DocumentSection to dictionary"""
        return {
            "section_number": section.section_number,
            "title": section.title,
            "content": section.content,
            "page_number": section.page_number,
            "font_size": section.font_size,
            "font_weight": section.font_weight,
            "bbox": {
                "x": section.bbox.x,
                "y": section.bbox.y,
                "width": section.bbox.width,
                "height": section.bbox.height
            } if section.bbox else None
        }
