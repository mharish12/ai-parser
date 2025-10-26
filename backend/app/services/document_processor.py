import os
import uuid
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import fitz  # PyMuPDF
import pdfplumber
from docx import Document as DocxDocument
from PIL import Image
import pytesseract
import cv2
import numpy as np
import re
from datetime import datetime

from backend.app.core.config import settings
from backend.app.models.document import Document
from backend.app.models.chunk import Chunk

class DocumentProcessor:
    """Handles document processing, text extraction, and chunking"""
    
    def __init__(self):
        self.supported_types = {
            'pdf': self._process_pdf,
            'docx': self._process_docx,
            'doc': self._process_docx,
            'txt': self._process_txt,
            'png': self._process_image,
            'jpg': self._process_image,
            'jpeg': self._process_image
        }
    
    async def process_document(self, file_path: str, file_type: str, document_id: str) -> Dict[str, Any]:
        """Main document processing pipeline"""
        try:
            # Extract text based on file type
            if file_type not in self.supported_types:
                raise ValueError(f"Unsupported file type: {file_type}")
            
            raw_text, metadata = await self.supported_types[file_type](file_path)
            
            # Clean and preprocess text
            processed_text = self._clean_text(raw_text)
            
            # Generate chunks
            chunks = self._create_chunks(processed_text, document_id)
            
            # Generate summary
            summary = await self._generate_summary(processed_text)
            
            return {
                "raw_text": raw_text,
                "processed_text": processed_text,
                "chunks": chunks,
                "summary": summary,
                "metadata": metadata,
                "page_count": metadata.get("page_count", 1),
                "word_count": len(processed_text.split()),
                "character_count": len(processed_text)
            }
            
        except Exception as e:
            raise Exception(f"Document processing failed: {str(e)}")
    
    async def _process_pdf(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Process PDF files using PyMuPDF and pdfplumber"""
        text = ""
        metadata = {}
        
        try:
            # Try PyMuPDF first for better text extraction
            doc = fitz.open(file_path)
            metadata["page_count"] = len(doc)
            metadata["title"] = doc.metadata.get("title", "")
            metadata["author"] = doc.metadata.get("author", "")
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                page_text = page.get_text()
                
                # If page has little text, try OCR
                if len(page_text.strip()) < 50:
                    pix = page.get_pixmap()
                    img_data = pix.tobytes("png")
                    ocr_text = self._perform_ocr(img_data)
                    page_text = ocr_text if ocr_text else page_text
                
                text += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
            
            doc.close()
            
        except Exception as e:
            # Fallback to pdfplumber
            try:
                with pdfplumber.open(file_path) as pdf:
                    metadata["page_count"] = len(pdf.pages)
                    for page_num, page in enumerate(pdf.pages):
                        page_text = page.extract_text() or ""
                        text += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
            except Exception as fallback_error:
                raise Exception(f"Both PyMuPDF and pdfplumber failed: {str(e)}, {str(fallback_error)}")
        
        return text, metadata
    
    async def _process_docx(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Process DOCX files"""
        try:
            doc = DocxDocument(file_path)
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            metadata = {
                "title": doc.core_properties.title or "",
                "author": doc.core_properties.author or "",
                "page_count": len(doc.paragraphs) // 20  # Rough estimate
            }
            
            return text, metadata
            
        except Exception as e:
            raise Exception(f"DOCX processing failed: {str(e)}")
    
    async def _process_txt(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Process plain text files"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            
            metadata = {
                "title": Path(file_path).stem,
                "author": "",
                "page_count": 1
            }
            
            return text, metadata
            
        except Exception as e:
            raise Exception(f"TXT processing failed: {str(e)}")
    
    async def _process_image(self, file_path: str) -> Tuple[str, Dict[str, Any]]:
        """Process image files using OCR"""
        try:
            # Load image
            image = cv2.imread(file_path)
            
            # Preprocess image for better OCR
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            processed = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
            
            # Perform OCR
            text = pytesseract.image_to_string(processed, config='--psm 6')
            
            metadata = {
                "title": Path(file_path).stem,
                "author": "",
                "page_count": 1
            }
            
            return text, metadata
            
        except Exception as e:
            raise Exception(f"Image processing failed: {str(e)}")
    
    def _perform_ocr(self, image_data: bytes) -> str:
        """Perform OCR on image data"""
        try:
            import io
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to OpenCV format
            opencv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Preprocess
            gray = cv2.cvtColor(opencv_image, cv2.COLOR_BGR2GRAY)
            processed = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
            
            # OCR
            text = pytesseract.image_to_string(processed, config='--psm 6')
            return text
            
        except Exception as e:
            print(f"OCR failed: {e}")
            return ""
    
    def _clean_text(self, text: str) -> str:
        """Clean and preprocess extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page headers/footers (common patterns)
        text = re.sub(r'Page \d+ of \d+', '', text)
        text = re.sub(r'--- Page \d+ ---', '', text)
        
        # Remove excessive newlines
        text = re.sub(r'\n\s*\n', '\n\n', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s.,!?;:()\-]', '', text)
        
        return text.strip()
    
    def _create_chunks(self, text: str, document_id: str) -> List[Dict[str, Any]]:
        """Split text into overlapping chunks"""
        chunks = []
        words = text.split()
        chunk_size = settings.chunk_size
        overlap = settings.chunk_overlap
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk_words = words[i:i + chunk_size]
            chunk_text = ' '.join(chunk_words)
            
            if len(chunk_text.strip()) > 0:
                chunk_data = {
                    "id": str(uuid.uuid4()),
                    "document_id": document_id,
                    "text": chunk_text,
                    "chunk_index": len(chunks),
                    "token_count": len(chunk_words),
                    "character_count": len(chunk_text),
                    "page_number": self._estimate_page_number(i, len(words)),
                    "keywords": self._extract_keywords(chunk_text),
                    "entities": self._extract_entities(chunk_text)
                }
                chunks.append(chunk_data)
        
        return chunks
    
    def _estimate_page_number(self, word_index: int, total_words: int) -> int:
        """Estimate page number based on word position"""
        # Rough estimate: 250 words per page
        words_per_page = 250
        return (word_index // words_per_page) + 1
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text chunk"""
        # Simple keyword extraction (can be enhanced with NLP libraries)
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Return top 5 most frequent words
        return sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract named entities from text chunk"""
        # Simple entity extraction (can be enhanced with spaCy or similar)
        entities = []
        
        # Email addresses
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        entities.extend(emails)
        
        # Phone numbers
        phones = re.findall(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', text)
        entities.extend(phones)
        
        # URLs
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)
        entities.extend(urls)
        
        return entities
    
    async def _generate_summary(self, text: str) -> str:
        """Generate summary using OpenAI API"""
        try:
            # This would integrate with OpenAI API
            # For now, return a simple extractive summary
            sentences = text.split('.')
            if len(sentences) <= 3:
                return text
            
            # Take first 3 sentences as summary
            summary_sentences = sentences[:3]
            return '. '.join(summary_sentences) + '.'
            
        except Exception as e:
            print(f"Summary generation failed: {e}")
            return "Summary not available"
