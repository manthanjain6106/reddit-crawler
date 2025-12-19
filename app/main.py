from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as api_router
from app.database.connection import connect_to_mongo, close_mongo_connection, health_check


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="Reddit Post+Comment Crawler")
    
    # Configure CORS for Next.js
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    
    # Include routers
    app.include_router(api_router)
    from app.api.chat_routes import router as chat_router
    app.include_router(chat_router)
    
    # MongoDB lifecycle events
    @app.on_event("startup")
    async def startup_event():
        """Initialize MongoDB connection on startup."""
        await connect_to_mongo()
    
    @app.on_event("shutdown")
    async def shutdown_event():
        """Close MongoDB connection on shutdown."""
        await close_mongo_connection()
    
    # Health check endpoint
    @app.get("/health")
    async def health():
        """Health check endpoint."""
        db_healthy = await health_check()
        return {
            "status": "healthy" if db_healthy else "unhealthy",
            "database": "connected" if db_healthy else "disconnected"
        }
    
    return app


app = create_app()
