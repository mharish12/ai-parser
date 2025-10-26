from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.models.shipping_address import ShippingAddress
from app.services.address_matcher import AddressMatcherService

router = APIRouter()
address_matcher = AddressMatcherService()


# Pydantic models for request/response
class AddressCreate(BaseModel):
    street_address: str
    street_address_2: Optional[str] = None
    city: str
    state: Optional[str] = None
    postal_code: str
    country: Optional[str] = "US"
    name: Optional[str] = None
    company: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    source_document_id: Optional[str] = None


class AddressMatch(BaseModel):
    query: str
    city: Optional[str] = None
    state: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)


class AddressFuzzyMatch(BaseModel):
    street_address: Optional[str] = None
    street_address_2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    name: Optional[str] = None
    company: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=20)


@router.post("/create", response_model=Dict[str, Any])
async def create_address(
    address: AddressCreate,
    db: Session = Depends(get_db)
):
    """Create a new shipping address"""
    try:
        address_data = address.dict(exclude_none=True)
        
        # Validate address
        validation = await address_matcher.validate_address(address_data)
        if not validation["is_valid"]:
            raise HTTPException(
                status_code=400,
                detail={"errors": validation["errors"], "warnings": validation["warnings"]}
            )
        
        # Create address
        created_address = await address_matcher.create_address(db, address_data)
        
        # Enrich address
        enriched_address = await address_matcher.enrich_address(db, created_address)
        
        return {
            "success": True,
            "data": enriched_address.to_dict(),
            "warnings": validation["warnings"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/match", response_model=Dict[str, Any])
async def match_address(
    match_request: AddressMatch,
    db: Session = Depends(get_db)
):
    """Match addresses using AI vector search"""
    try:
        matches = await address_matcher.match_address(
            db=db,
            query=match_request.query,
            city=match_request.city,
            state=match_request.state,
            top_k=match_request.top_k,
            similarity_threshold=match_request.similarity_threshold
        )
        
        return {
            "success": True,
            "count": len(matches),
            "matches": matches
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/match-fuzzy", response_model=Dict[str, Any])
async def match_address_fuzzy(
    match_request: AddressFuzzyMatch,
    db: Session = Depends(get_db)
):
    """Match addresses using fuzzy matching (handles typos and variations)"""
    try:
        address_data = match_request.dict(exclude_none=True)
        
        matches = await address_matcher.match_address_fuzzy(
            db=db,
            address_data=address_data,
            top_k=match_request.top_k
        )
        
        return {
            "success": True,
            "count": len(matches),
            "matches": matches
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=Dict[str, Any])
async def list_addresses(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """List all addresses"""
    try:
        addresses = db.query(ShippingAddress).offset(skip).limit(limit).all()
        total = db.query(ShippingAddress).count()
        
        return {
            "success": True,
            "count": len(addresses),
            "total": total,
            "data": [addr.to_dict() for addr in addresses]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{address_id}", response_model=Dict[str, Any])
async def get_address(
    address_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific address by ID"""
    try:
        address = db.query(ShippingAddress).filter(ShippingAddress.id == address_id).first()
        
        if not address:
            raise HTTPException(status_code=404, detail="Address not found")
        
        return {
            "success": True,
            "data": address.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{address_id}", response_model=Dict[str, Any])
async def update_address(
    address_id: str,
    address: AddressCreate,
    db: Session = Depends(get_db)
):
    """Update an existing address"""
    try:
        existing_address = db.query(ShippingAddress).filter(ShippingAddress.id == address_id).first()
        
        if not existing_address:
            raise HTTPException(status_code=404, detail="Address not found")
        
        # Update fields
        address_data = address.dict(exclude_none=True)
        for key, value in address_data.items():
            setattr(existing_address, key, value)
        
        # Update embedding to reflect changes
        await address_matcher.update_entity_embedding(db, existing_address)
        
        # Enrich address
        enriched_address = await address_matcher.enrich_address(db, existing_address)
        
        return {
            "success": True,
            "data": enriched_address.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{address_id}", response_model=Dict[str, Any])
async def delete_address(
    address_id: str,
    db: Session = Depends(get_db)
):
    """Delete an address"""
    try:
        address = db.query(ShippingAddress).filter(ShippingAddress.id == address_id).first()
        
        if not address:
            raise HTTPException(status_code=404, detail="Address not found")
        
        db.delete(address)
        db.commit()
        
        return {
            "success": True,
            "message": "Address deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/validate", response_model=Dict[str, Any])
async def validate_address(
    address: AddressCreate,
    db: Session = Depends(get_db)
):
    """Validate address structure"""
    try:
        address_data = address.dict(exclude_none=True)
        validation = await address_matcher.validate_address(address_data)
        
        return {
            "success": True,
            "validation": validation
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch-create", response_model=Dict[str, Any])
async def batch_create_addresses(
    addresses: List[AddressCreate],
    db: Session = Depends(get_db)
):
    """Create multiple addresses in batch"""
    try:
        created_addresses = []
        errors = []
        
        for idx, address in enumerate(addresses):
            try:
                address_data = address.dict(exclude_none=True)
                validation = await address_matcher.validate_address(address_data)
                
                if not validation["is_valid"]:
                    errors.append({
                        "index": idx,
                        "errors": validation["errors"]
                    })
                    continue
                
                created_address = await address_matcher.create_address(db, address_data)
                enriched_address = await address_matcher.enrich_address(db, created_address)
                created_addresses.append(enriched_address.to_dict())
                
            except Exception as e:
                errors.append({
                    "index": idx,
                    "error": str(e)
                })
        
        return {
            "success": True,
            "created": len(created_addresses),
            "failed": len(errors),
            "data": created_addresses,
            "errors": errors
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
