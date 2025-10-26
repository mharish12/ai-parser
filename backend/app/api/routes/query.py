from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import time
from datetime import datetime

from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.user import User
from backend.app.models.document import Document
from backend.app.models.query import Query
from backend.app.api.routes.auth import get_current_user
from backend.app.services.vector_search import VectorSearchService
from backend.app.services.embeddings import EmbeddingService
from backend.app.core.guardrails import GuardrailManager
from pydantic import BaseModel

router = APIRouter()
vector_search = VectorSearchService()
embedding_service = EmbeddingService()
guardrail_manager = GuardrailManager()


# Pydantic models
class QueryRequest(BaseModel):
    question: str
    document_id: Optional[str] = None
    query_type: str = "question"  # question, summarize, extract


class QueryResponse(BaseModel):
    answer: str
    confidence_score: float
    response_time_ms: int
    citations: List[str]
    retrieved_chunks: List[dict]
    pii_detected: bool
    warnings: List[str]


class SummarizeRequest(BaseModel):
    document_id: str
    max_length: Optional[int] = 500


class SummarizeResponse(BaseModel):
    summary: str
    confidence_score: float
    response_time_ms: int
    pii_detected: bool
    warnings: List[str]


@router.post("/ask", response_model=QueryResponse)
async def ask_question(
        query_request: QueryRequest,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """Ask a question about documents"""
    start_time = time.time()

    try:
        # Validate query
        query_validation = await guardrail_manager.validate_query(query_request.question, str(current_user.id))
        if not query_validation["is_safe"]:
            raise HTTPException(
                status_code=400,
                detail=f"Query blocked: {query_validation['block_reason']}"
            )

        # Check if document exists and user has access
        if query_request.document_id:
            document = db.query(Document).filter(
                Document.id == query_request.document_id,
                Document.owner_id == current_user.id
            ).first()

            if not document:
                raise HTTPException(status_code=404, detail="Document not found")

            if not document.is_processed:
                raise HTTPException(status_code=400, detail="Document not yet processed")

        # Search for relevant chunks
        if query_request.document_id:
            chunks = await vector_search.search_similar_chunks(
                db,
                query_request.question,
                query_request.document_id,
                top_k=5
            )
        else:
            chunks = await vector_search.search_similar_chunks(
                db,
                query_request.question,
                top_k=5
            )

        if not chunks:
            return QueryResponse(
                answer="I couldn't find any relevant information in the documents to answer your question.",
                confidence_score=0.0,
                response_time_ms=int((time.time() - start_time) * 1000),
                citations=[],
                retrieved_chunks=[],
                pii_detected=False,
                warnings=["No relevant chunks found"]
            )

        # Generate answer using context
        answer = await generate_answer(query_request.question, chunks)

        # Validate response
        response_validation = await guardrail_manager.validate_response(answer, [chunk["text"] for chunk in chunks])

        # Calculate confidence score
        confidence_score = calculate_confidence_score(chunks, response_validation)

        # Generate citations
        citations = generate_citations(chunks)

        # Check for PII in answer
        content_validation = await guardrail_manager.validate_content(answer)

        # Create query record
        query_record = Query(
            user_id=current_user.id,
            document_id=query_request.document_id,
            question=query_request.question,
            query_type=query_request.query_type,
            answer=content_validation["redacted_content"],
            confidence_score=confidence_score,
            response_time_ms=int((time.time() - start_time) * 1000),
            retrieved_chunk_ids=[chunk["id"] for chunk in chunks],
            context_chunks=[chunk["text"] for chunk in chunks],
            citations=citations,
            pii_detected=content_validation["pii_detected"],
            pii_types=content_validation["pii_types"]
        )

        db.add(query_record)
        db.commit()

        return QueryResponse(
            answer=content_validation["redacted_content"],
            confidence_score=confidence_score,
            response_time_ms=int((time.time() - start_time) * 1000),
            citations=citations,
            retrieved_chunks=chunks,
            pii_detected=content_validation["pii_detected"],
            warnings=content_validation["warnings"] + response_validation["warnings"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_document(
        summarize_request: SummarizeRequest,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """Summarize a document"""
    start_time = time.time()

    try:
        # Check if document exists and user has access
        document = db.query(Document).filter(
            Document.id == summarize_request.document_id,
            Document.owner_id == current_user.id
        ).first()

        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        if not document.is_processed:
            raise HTTPException(status_code=400, detail="Document not yet processed")

        # Use existing summary or generate new one
        if document.summary and len(document.summary) <= summarize_request.max_length:
            summary = document.summary
        else:
            summary = await generate_document_summary(document, summarize_request.max_length)

        # Apply guardrails
        validation_result = await guardrail_manager.validate_content(summary)

        # Calculate confidence score
        confidence_score = 0.9 if document.summary else 0.7

        return SummarizeResponse(
            summary=validation_result["redacted_content"],
            confidence_score=confidence_score,
            response_time_ms=int((time.time() - start_time) * 1000),
            pii_detected=validation_result["pii_detected"],
            warnings=validation_result["warnings"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")


async def generate_answer(question: str, chunks: List[dict]) -> str:
    """Generate answer using retrieved chunks"""
    # This is a simplified implementation
    # In a real system, you would use an LLM like OpenAI GPT-4

    context = "\n\n".join([chunk["text"] for chunk in chunks])

    # Simple rule-based answer generation
    if "what" in question.lower():
        return f"Based on the document content: {context[:500]}..."
    elif "how" in question.lower():
        return f"The process described in the document: {context[:500]}..."
    elif "when" in question.lower():
        return f"According to the document: {context[:500]}..."
    elif "where" in question.lower():
        return f"The location mentioned in the document: {context[:500]}..."
    else:
        return f"Here's what I found in the document: {context[:500]}..."


def calculate_confidence_score(chunks: List[dict], response_validation: dict) -> float:
    """Calculate confidence score for the answer"""
    if not chunks:
        return 0.0

    # Base confidence on similarity scores
    avg_similarity = sum(chunk.get("similarity", 0) for chunk in chunks) / len(chunks)

    # Adjust based on response validation
    confidence = avg_similarity
    if response_validation["confidence_score"] < 0.5:
        confidence *= 0.7

    return min(confidence, 1.0)


def generate_citations(chunks: List[dict]) -> List[str]:
    """Generate citations for retrieved chunks"""
    citations = []
    for chunk in chunks:
        page_info = f"Page {chunk.get('page_number', 'Unknown')}" if chunk.get('page_number') else "Unknown page"
        section_info = f", Section: {chunk['section_title']}" if chunk.get('section_title') else ""
        citations.append(f"{page_info}{section_info}")

    return citations


async def generate_document_summary(document: Document, max_length: int) -> str:
    """Generate a summary for the document"""
    # This is a simplified implementation
    # In a real system, you would use an LLM like OpenAI GPT-4

    if not document.processed_text:
        return "Summary not available"

    # Simple extractive summary (first few sentences)
    sentences = document.processed_text.split('.')
    summary_sentences = sentences[:3]  # Take first 3 sentences
    summary = '. '.join(summary_sentences)

    # Truncate if too long
    if len(summary) > max_length:
        summary = summary[:max_length] + "..."

    return summary


@router.get("/history")
async def get_query_history(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
        page: int = 1,
        page_size: int = 10
):
    """Get user's query history"""
    try:
        offset = (page - 1) * page_size

        queries = db.query(Query).filter(
            Query.user_id == current_user.id
        ).offset(offset).limit(page_size).order_by(Query.created_at.desc()).all()

        query_history = []
        for query in queries:
            query_history.append({
                "id": str(query.id),
                "question": query.question,
                "answer": query.answer,
                "confidence_score": query.confidence_score,
                "response_time_ms": query.response_time_ms,
                "created_at": query.created_at.isoformat(),
                "document_id": str(query.document_id) if query.document_id else None
            })

        return {
            "queries": query_history,
            "page": page,
            "page_size": page_size
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get query history: {str(e)}")
