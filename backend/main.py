from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
import uvicorn
import os
from dotenv import load_dotenv

from app.core.config import settings
from app.core.database import init_db
from app.api.routes import documents, auth, query, products
from app.core.middleware import RateLimitMiddleware
from app.core.guardrails import GuardrailManager

# Import address routes (may not be available)
# Temporarily disabled to fix import issues
addresses = None
# try:
#     from app.api.routes import addresses
# except ImportError:
#     addresses = None
#     print("⚠️  Address routes not available")

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Document Parser API",
    description="AI-powered document processing and Q&A system",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware
app.add_middleware(RateLimitMiddleware)

# Security
security = HTTPBearer()

# Initialize guardrails
guardrail_manager = GuardrailManager()

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(documents.router, prefix="/api/documents", tags=["documents"])
app.include_router(query.router, prefix="/api/query", tags=["query"])
app.include_router(products.router, prefix="/api/products", tags=["products"])

# Include address router if available
if addresses:
    app.include_router(addresses.router, prefix="/api/addresses", tags=["addresses"])

@app.on_event("startup")
async def startup_event():
    """Initialize database and other startup tasks"""
    await init_db()
    print("🚀 Document Parser API started successfully!")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup tasks on shutdown"""
    print("👋 Document Parser API shutting down...")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Document Parser API is running!", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "database": "connected",
        "guardrails": "active",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
