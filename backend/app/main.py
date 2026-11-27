from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app import config
from app.database import init_db
from app.routes.health import router as health_router
from app.routes.voice import router as voice_router
from app.routes.transactions import router as transactions_router
from app.routes.customers import router as customers_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on startup
    init_db()
    yield


app = FastAPI(
    title=config.APP_NAME,
    version="1.0.0",
    description="Telugu-English voice-first bookkeeping assistant for kirana stores.",
    lifespan=lifespan,
)

# Enable CORS for local development and reverse proxy
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "*",  # Allow internal docker network requests
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(health_router)
app.include_router(voice_router)
app.include_router(transactions_router)
app.include_router(customers_router)


@app.get("/")
def root():
    return {
        "app": config.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "health": "/api/health",
        "voice_parse": "/api/voice/parse",
        "voice_query": "/api/voice/query",
        "transactions_confirm": "/api/transactions/confirm",
        "customers": "/api/customers",
    }
