#!/usr/bin/env python3
"""
Simple script to start the backend server
"""
import os
import sys
import subprocess

# Set the PYTHONPATH to include the backend directory
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
sys.path.insert(0, backend_path)

# Set environment variables
os.environ['PYTHONPATH'] = backend_path

try:
    # Import and run the app
    from backend.main import app
    import uvicorn
    
    print("🚀 Starting Document Parser Backend...")
    print("📱 Frontend: http://localhost:3000")
    print("🔧 Backend API: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
    
except Exception as e:
    print(f"❌ Error starting backend: {e}")
    sys.exit(1)
