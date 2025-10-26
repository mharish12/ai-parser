from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import uuid
from datetime import datetime
from pathlib import Path
import json

from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.user import User
from backend.app.models.product import Product, ProductTrainingData, ExtractionSession
from backend.app.api.routes.auth import get_current_user
from backend.app.services.product_extractor import ProductExtractor
from pydantic import BaseModel

router = APIRouter()
product_extractor = ProductExtractor()

# Pydantic models
class MultiFileUploadRequest(BaseModel):
    chat_messages: List[str] = []
    session_name: Optional[str] = None

class ProductResponse(BaseModel):
    id: str
    name: str
    sku: Optional[str]
    description: Optional[str]
    price: Optional[float]
    category: Optional[str]
    brand: Optional[str]
    quantity: Optional[int]
    unit: Optional[str]
    confidence_score: float
    extraction_method: str
    raw_text: Optional[str]
    bounding_box: Optional[dict]
    created_at: datetime

class ExtractionSessionResponse(BaseModel):
    id: str
    session_name: str
    extraction_status: str
    total_files: int
    processed_files: int
    total_products_found: int
    confidence_avg: float
    created_at: datetime
    completed_at: Optional[datetime]

class ProductTrainingRequest(BaseModel):
    product_id: str
    corrected_name: Optional[str] = None
    corrected_sku: Optional[str] = None
    corrected_description: Optional[str] = None
    corrected_price: Optional[float] = None
    corrected_category: Optional[str] = None
    corrected_brand: Optional[str] = None
    corrected_quantity: Optional[int] = None
    corrected_unit: Optional[str] = None
    verification_notes: Optional[str] = None

class TrainingDataResponse(BaseModel):
    id: str
    product_id: str
    raw_text: str
    image_path: Optional[str]
    corrected_name: Optional[str]
    corrected_sku: Optional[str]
    corrected_description: Optional[str]
    corrected_price: Optional[float]
    corrected_category: Optional[str]
    corrected_brand: Optional[str]
    corrected_quantity: Optional[int]
    corrected_unit: Optional[str]
    is_verified: int
    verification_notes: Optional[str]
    created_at: datetime

# Create uploads directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@router.post("/extract", response_model=ExtractionSessionResponse)
async def extract_products_from_files_and_chat(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    chat_messages: str = Form("[]"),  # JSON string
    session_name: str = Form("Product Extraction Session"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Extract products from multiple files and chat messages"""
    try:
        # Parse chat messages
        try:
            chat_messages_list = json.loads(chat_messages) if chat_messages else []
        except json.JSONDecodeError:
            chat_messages_list = []
        
        # Validate files
        if len(files) > 10:  # Limit to 10 files per request
            raise HTTPException(
                status_code=400,
                detail="Maximum 10 files allowed per request"
            )
        
        # Create extraction session
        session = ExtractionSession(
            user_id=current_user.id,
            session_name=session_name,
            uploaded_files=[],
            chat_messages=chat_messages_list,
            total_files=len(files),
            extraction_status="pending"
        )
        
        db.add(session)
        db.commit()
        db.refresh(session)
        
        # Process files in background
        background_tasks.add_task(
            process_extraction_background,
            str(session.id),
            files,
            chat_messages_list,
            db
        )
        
        return ExtractionSessionResponse(
            id=str(session.id),
            session_name=session.session_name,
            extraction_status=session.extraction_status,
            total_files=session.total_files,
            processed_files=session.processed_files,
            total_products_found=session.total_products_found,
            confidence_avg=session.confidence_avg,
            created_at=session.created_at,
            completed_at=session.completed_at
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")

async def process_extraction_background(
    session_id: str,
    files: List[UploadFile],
    chat_messages: List[str],
    db_session
):
    """Background task to process files and extract products"""
    from backend.app.core.database import SessionLocal
    
    db = SessionLocal()
    try:
        # Update session status
        session = db.query(ExtractionSession).filter(ExtractionSession.id == session_id).first()
        if not session:
            return
        
        session.extraction_status = "processing"
        db.commit()
        
        # Save files and get paths
        file_paths = []
        for file in files:
            # Validate file type
            file_extension = file.filename.split('.')[-1].lower()
            if file_extension not in settings.allowed_file_types:
                continue
            
            # Save file
            file_id = str(uuid.uuid4())
            filename = f"{file_id}.{file_extension}"
            file_path = UPLOAD_DIR / filename
            
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            file_paths.append(str(file_path))
        
        # Update session with file paths
        session.uploaded_files = file_paths
        db.commit()
        
        # Extract products
        extraction_result = await product_extractor.extract_from_files_and_text(
            file_paths, chat_messages
        )
        
        # Save products to database
        product_ids = []
        for product_data in extraction_result["products"]:
            product = Product(
                name=product_data["name"],
                sku=product_data.get("sku"),
                description=product_data.get("description"),
                price=product_data.get("price"),
                quantity=product_data.get("quantity"),
                confidence_score=product_data.get("confidence_score", 0.0),
                extraction_method=product_data.get("extraction_method", "ocr"),
                raw_text=product_data.get("raw_text"),
                bounding_box=product_data.get("bounding_box")
            )
            
            db.add(product)
            db.flush()  # Get the ID
            product_ids.append(str(product.id))
        
        # Update session with results
        session.extracted_products = product_ids
        session.processed_files = len(file_paths)
        session.total_products_found = len(product_ids)
        session.confidence_avg = extraction_result["statistics"]["confidence_avg"]
        session.extraction_status = "completed"
        session.completed_at = datetime.utcnow()
        
        db.commit()
        
    except Exception as e:
        # Update session with error
        session = db.query(ExtractionSession).filter(ExtractionSession.id == session_id).first()
        if session:
            session.extraction_status = "failed"
            session.error_message = str(e)
            db.commit()
        print(f"Product extraction failed: {e}")
    finally:
        db.close()

@router.get("/sessions", response_model=List[ExtractionSessionResponse])
async def list_extraction_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List user's extraction sessions"""
    try:
        sessions = db.query(ExtractionSession).filter(
            ExtractionSession.user_id == current_user.id
        ).order_by(ExtractionSession.created_at.desc()).all()
        
        return [
            ExtractionSessionResponse(
                id=str(session.id),
                session_name=session.session_name,
                extraction_status=session.extraction_status,
                total_files=session.total_files,
                processed_files=session.processed_files,
                total_products_found=session.total_products_found,
                confidence_avg=session.confidence_avg,
                created_at=session.created_at,
                completed_at=session.completed_at
            )
            for session in sessions
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list sessions: {str(e)}")

@router.get("/sessions/{session_id}/products", response_model=List[ProductResponse])
async def get_session_products(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get products from a specific extraction session"""
    try:
        # Verify session belongs to user
        session = db.query(ExtractionSession).filter(
            ExtractionSession.id == session_id,
            ExtractionSession.user_id == current_user.id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get products
        products = db.query(Product).filter(
            Product.id.in_(session.extracted_products)
        ).all()
        
        return [
            ProductResponse(
                id=str(product.id),
                name=product.name,
                sku=product.sku,
                description=product.description,
                price=product.price,
                category=product.category,
                brand=product.brand,
                quantity=product.quantity,
                unit=product.unit,
                confidence_score=product.confidence_score,
                extraction_method=product.extraction_method,
                raw_text=product.raw_text,
                bounding_box=product.bounding_box,
                created_at=product.created_at
            )
            for product in products
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get products: {str(e)}")

@router.post("/train", response_model=dict)
async def submit_training_data(
    training_request: ProductTrainingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit training data to improve model accuracy"""
    try:
        # Verify product exists
        product = db.query(Product).filter(Product.id == training_request.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        # Create training data entry
        training_data = ProductTrainingData(
            product_id=training_request.product_id,
            raw_text=product.raw_text,
            corrected_name=training_request.corrected_name,
            corrected_sku=training_request.corrected_sku,
            corrected_description=training_request.corrected_description,
            corrected_price=training_request.corrected_price,
            corrected_category=training_request.corrected_category,
            corrected_brand=training_request.corrected_brand,
            corrected_quantity=training_request.corrected_quantity,
            corrected_unit=training_request.corrected_unit,
            is_verified=1,  # Mark as verified
            verified_by=current_user.email,
            verification_notes=training_request.verification_notes
        )
        
        db.add(training_data)
        db.commit()
        
        # Update product with corrected data if provided
        if training_request.corrected_name:
            product.name = training_request.corrected_name
        if training_request.corrected_sku:
            product.sku = training_request.corrected_sku
        if training_request.corrected_description:
            product.description = training_request.corrected_description
        if training_request.corrected_price is not None:
            product.price = training_request.corrected_price
        if training_request.corrected_category:
            product.category = training_request.corrected_category
        if training_request.corrected_brand:
            product.brand = training_request.corrected_brand
        if training_request.corrected_quantity is not None:
            product.quantity = training_request.corrected_quantity
        if training_request.corrected_unit:
            product.unit = training_request.corrected_unit
        
        product.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            "message": "Training data submitted successfully",
            "training_data_id": str(training_data.id),
            "product_updated": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to submit training data: {str(e)}")

@router.get("/training-data", response_model=List[TrainingDataResponse])
async def get_training_data(
    page: int = 1,
    page_size: int = 10,
    is_verified: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get training data for review"""
    try:
        query = db.query(ProductTrainingData).join(Product).filter(
            Product.id == ProductTrainingData.product_id
        )
        
        if is_verified is not None:
            query = query.filter(ProductTrainingData.is_verified == is_verified)
        
        # Pagination
        offset = (page - 1) * page_size
        training_data = query.offset(offset).limit(page_size).all()
        
        return [
            TrainingDataResponse(
                id=str(td.id),
                product_id=str(td.product_id),
                raw_text=td.raw_text,
                image_path=td.image_path,
                corrected_name=td.corrected_name,
                corrected_sku=td.corrected_sku,
                corrected_description=td.corrected_description,
                corrected_price=td.corrected_price,
                corrected_category=td.corrected_category,
                corrected_brand=td.corrected_brand,
                corrected_quantity=td.corrected_quantity,
                corrected_unit=td.corrected_unit,
                is_verified=td.is_verified,
                verification_notes=td.verification_notes,
                created_at=td.created_at
            )
            for td in training_data
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get training data: {str(e)}")

@router.get("/products", response_model=List[ProductResponse])
async def list_products(
    page: int = 1,
    page_size: int = 10,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all products with optional search"""
    try:
        query = db.query(Product)
        
        if search:
            query = query.filter(
                Product.name.ilike(f"%{search}%") |
                Product.sku.ilike(f"%{search}%") |
                Product.description.ilike(f"%{search}%")
            )
        
        # Pagination
        offset = (page - 1) * page_size
        products = query.offset(offset).limit(page_size).all()
        
        return [
            ProductResponse(
                id=str(product.id),
                name=product.name,
                sku=product.sku,
                description=product.description,
                price=product.price,
                category=product.category,
                brand=product.brand,
                quantity=product.quantity,
                unit=product.unit,
                confidence_score=product.confidence_score,
                extraction_method=product.extraction_method,
                raw_text=product.raw_text,
                bounding_box=product.bounding_box,
                created_at=product.created_at
            )
            for product in products
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list products: {str(e)}")

@router.delete("/products/{product_id}")
async def delete_product(
    product_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a product"""
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        db.delete(product)
        db.commit()
        
        return {"message": "Product deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete product: {str(e)}")
