"""
Causal RAG PoC - Main Application Entry
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from .config import config
from .api.routes import router


# Configure logging
logger.remove()
logger.add(sys.stdout, level="DEBUG" if config.debug else "INFO")

# Create FastAPI app
app = FastAPI(
    title=config.app_name,
    description="Causal-enhanced RAG System PoC",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    """Application startup"""
    logger.info(f"Starting {config.app_name}")
    logger.info(f"LLM Provider: {config.llm.provider}")
    logger.info(f"Vector Store: {config.vector_store.provider}")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown"""
    logger.info(f"Shutting down {config.app_name}")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": config.app_name,
        "version": "1.0.0",
        "description": "Causal-enhanced RAG System with SCM integration",
        "endpoints": {
            "docs": "/docs",
            "health": "/api/v1/health",
            "build_graph": "/api/v1/graph/build",
            "intervention_query": "/api/v1/query/intervention",
            "counterfactual_query": "/api/v1/query/counterfactual"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
