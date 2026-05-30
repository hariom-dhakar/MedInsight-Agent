import time
import logging
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config.settings import settings
from app.database.connection import engine, Base
from app.api.routes import router as api_router

# Setup structured logging config
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("medinsight.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events, executing DB schema setup."""
    logger.info("Initializing MedInsight application service...")
    try:
        # Create all tables in SQLite asynchronously on startup
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Successfully established SQLite schemas and tables.")
    except Exception as e:
        logger.critical(f"Failed to run database startup migrations: {e}", exc_info=True)
        
    yield
    logger.info("Shutting down MedInsight application service...")
    await engine.dispose()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Self-RAG Medical Literature Assistant with built-in DeepEval/RAGAS evaluation loops.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware to prevent abuse
class SimpleRateLimiterMiddleware:
    """A lightweight token-bucket rate limiter to protect clinical resources."""
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.clients: dict = {}
        self.last_cleanup = time.time()

    async def __call__(self, request: Request, call_next):
        # Ignore health check
        if request.url.path == f"{settings.API_V1_STR}/health":
            return await call_next(request)
            
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        
        # Memory Leak Fix: Cleanup expired IPs every 5 minutes
        if now - self.last_cleanup > 300:
            active_clients = {}
            for ip, timestamps in self.clients.items():
                recent = [t for t in timestamps if now - t < 60]
                if recent:
                    active_clients[ip] = recent
            self.clients = active_clients
            self.last_cleanup = now
        
        # Initialize client tracking
        if client_ip not in self.clients:
            self.clients[client_ip] = []
            
        # Filter requests within the last 60 seconds
        self.clients[client_ip] = [t for t in self.clients[client_ip] if now - t < 60]
        
        if len(self.clients[client_ip]) >= self.requests_per_minute:
            logger.warning(f"Rate Limit Exceeded: IP {client_ip} has sent too many requests.")
            return Response(
                content='{"detail": "Rate Limit Exceeded: Too many clinical requests. Please wait a minute."}',
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                media_type="application/json"
            )
            
        self.clients[client_ip].append(now)
        return await call_next(request)

# Add our rate limiter
app.middleware("http")(SimpleRateLimiterMiddleware(requests_per_minute=100))

# Include routers
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/", tags=["Root"])
def root_endpoint():
    return {
        "message": "Welcome to MedInsight - Self-RAG Clinical Assistant API",
        "docs": "/docs",
        "health": f"{settings.API_V1_STR}/health"
    }
