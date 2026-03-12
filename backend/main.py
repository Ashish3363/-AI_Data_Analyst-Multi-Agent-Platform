"""
AI Data Analyst Multi-Agent Platform - FastAPI Backend
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.controllers.upload_controller import router as upload_router
from app.controllers.analysis_controller import router as analysis_router
from app.controllers.results_controller import router as results_router
from app.database.mongodb import connect_to_mongo, close_mongo_connection

app = FastAPI(
    title="AI Data Analyst Multi-Agent Platform",
    description="Full-stack AI-powered data analysis platform using multi-agent architecture",
    version="1.0.0",
)

# CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lifecycle events
@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()

# Include routers
app.include_router(upload_router, prefix="/api", tags=["Upload"])
app.include_router(analysis_router, prefix="/api", tags=["Analysis"])
app.include_router(results_router, prefix="/api", tags=["Results"])

@app.get("/")
async def root():
    return {"message": "AI Data Analyst Multi-Agent Platform API is running."}
