from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import uuid
from datetime import datetime
from pathlib import Path

from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.user import User
from backend.app.models.document import Document
from backend.app.models.chunk import Chunk
from backend.app.api.routes.auth import get_current_user
from backend.app.services.document_processor import DocumentProcessor
from backend.app.services.vector_search import VectorSearchService
from backend.app.core.guardrails import GuardrailManager
from pydantic import BaseModel

router = APIRouter()
document_processor = DocumentProcessor()
vector_search = VectorSearchService()
guardrail_manager = GuardrailManager()

# Pydantic models
class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    title: Optional[str]
    author: Optional[str]
    page_count: Optional[int]
    is_processed: bool
    processing_status: str
    created_at: datetime
    processed_at: Optional[datetime]

class DocumentUploadResponse(BaseModel):
    document_id: str
    message: str
    processing_status: str

class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int

# Create uploads directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and process a document"""
    try:
        # Validate file type
        file_extension = file.filename.split('.')[-1].lower()
        if file_extension not in settings.allowed_file_types:
            raise HTTPException(
                status_code=400,
                detail=f"File type {file_extension} not allowed. Allowed types: {', '.join(settings.allowed_file_types)}"
            )
        
        # Validate file size
        file_content = await file.read()
        file_size_mb = len(file_content) / (1024 * 1024)
        if file_size_mb > settings.max_file_size_mb:
            raise HTTPException(
                status_code=400,
                detail=f"File size {file_size_mb:.2f}MB exceeds maximum allowed size of {settings.max_file_size_mb}MB"
            )
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        file_extension = file.filename.split('.')[-1]
        filename = f"{file_id}.{file_extension}"
        file_path = UPLOAD_DIR / filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            buffer.write(file_content)
        
        # Create document record
        document = Document(
            filename=filename,
            original_filename=file.filename,
            file_type=file_extension,
            file_size=len(file_content),
            file_path=str(file_path),
            owner_id=current_user.id,
            processing_status="pending"
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Process document in background
        background_tasks.add_task(process_document_background, str(document.id), str(file_path), file_extension, db)
        
        return DocumentUploadResponse(
            document_id=str(document.id),
            message="Document uploaded successfully. Processing started.",
            processing_status="pending"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

async def process_document_background(document_id: str, file_path: str, file_type: str, db_session):
    """Background task to process document"""
    from backend.app.core.database import SessionLocal
    
    db = SessionLocal()
    try:
        # Update status to processing
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return
        
        document.processing_status = "processing"
        db.commit()
        
        # Process document
        result = await document_processor.process_document(file_path, file_type, document_id)
        
        # Update document with processed data
        document.raw_text = result["raw_text"]
        document.processed_text = result["processed_text"]
        document.summary = result["summary"]
        document.title = result["metadata"].get("title", "")
        document.author = result["metadata"].get("author", "")
        document.page_count = result["page_count"]
        document.is_processed = True
        document.processing_status = "completed"
        document.processed_at = datetime.utcnow()
        
        # Create chunks
        for chunk_data in result["chunks"]:
            chunk = Chunk(
                id=chunk_data["id"],
                document_id=document_id,
                text=chunk_data["text"],
                chunk_index=chunk_data["chunk_index"],
                page_number=chunk_data["page_number"],
                token_count=chunk_data["token_count"],
                character_count=chunk_data["character_count"],
                keywords=chunk_data["keywords"],
                entities=chunk_data["entities"]
            )
            db.add(chunk)
        
        db.commit()
        
        # Generate embeddings for chunks
        await vector_search.process_document_chunks(db, document_id)
        
    except Exception as e:
        # Update status to failed
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.processing_status = "failed"
            document.error_message = str(e)
            db.commit()
        print(f"Document processing failed: {e}")
    finally:
        db.close()

@router.get("/", response_model=DocumentListResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List user's documents"""
    try:
        # Calculate offset
        offset = (page - 1) * page_size
        
        # Get documents
        documents_query = db.query(Document).filter(Document.owner_id == current_user.id)
        total = documents_query.count()
        documents = documents_query.offset(offset).limit(page_size).all()
        
        # Convert to response format
        document_responses = []
        for doc in documents:
            document_responses.append(DocumentResponse(
                id=str(doc.id),
                filename=doc.filename,
                original_filename=doc.original_filename,
                file_type=doc.file_type,
                file_size=doc.file_size,
                title=doc.title,
                author=doc.author,
                page_count=doc.page_count,
                is_processed=doc.is_processed,
                processing_status=doc.processing_status,
                created_at=doc.created_at,
                processed_at=doc.processed_at
            ))
        
        return DocumentListResponse(
            documents=document_responses,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")

@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific document"""
    try:
        document = db.query(Document).filter(
            Document.id == document_id,
            Document.owner_id == current_user.id
        ).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return DocumentResponse(
            id=str(document.id),
            filename=document.filename,
            original_filename=document.original_filename,
            file_type=document.file_type,
            file_size=document.file_size,
            title=document.title,
            author=document.author,
            page_count=document.page_count,
            is_processed=document.is_processed,
            processing_status=document.processing_status,
            created_at=document.created_at,
            processed_at=document.processed_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get document: {str(e)}")

@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a document"""
    try:
        document = db.query(Document).filter(
            Document.id == document_id,
            Document.owner_id == current_user.id
        ).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete file from filesystem
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # Delete from database (cascade will handle chunks and queries)
        db.delete(document)
        db.commit()
        
        return {"message": "Document deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")

@router.get("/{document_id}/summary")
async def get_document_summary(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get document summary"""
    try:
        document = db.query(Document).filter(
            Document.id == document_id,
            Document.owner_id == current_user.id
        ).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if not document.is_processed:
            raise HTTPException(status_code=400, detail="Document not yet processed")
        
        # Apply guardrails to summary
        validation_result = await guardrail_manager.validate_content(document.summary)
        
        return {
            "summary": validation_result["redacted_content"],
            "pii_detected": validation_result["pii_detected"],
            "warnings": validation_result["warnings"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")
