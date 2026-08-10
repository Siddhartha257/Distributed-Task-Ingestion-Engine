import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
from fastapi.openapi.utils import get_openapi

from app.core.config import settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.queue import check_redis_connection
from app.services.rag_service import BGERerankerContainer
from app.api.v1.router import api_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("omnidoc.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting OmniDoc engine...")
    await connect_to_mongo()
    
    if check_redis_connection():
        logger.info("Connected to Redis task queue.")
    else:
        logger.warning("Redis connection check failed.")

    BGERerankerContainer.get_model()
    yield

    logger.info("Shutting down OmniDoc engine...")
    await close_mongo_connection()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Distributed Document Ingestion & RAG Engine",
    lifespan=lifespan,
    default_response_class=ORJSONResponse
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION
    }


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="Distributed Task Ingestion Engine & RAG API",
        routes=app.routes,
    )

    for schema_name, s_def in openapi_schema.get("components", {}).get("schemas", {}).items():
        if "properties" in s_def:
            for prop_name, prop_def in s_def["properties"].items():
                if prop_def.get("type") == "array" and "items" in prop_def:
                    prop_def["items"]["format"] = "binary"
                elif prop_def.get("type") == "string":
                    if prop_def.get("contentMediaType") == "application/octet-stream":
                        prop_def["format"] = "binary"

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
