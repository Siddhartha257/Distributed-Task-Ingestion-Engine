from fastapi import APIRouter
from app.api.v1.endpoints import documents, chat, sessions

api_router = APIRouter()

# Mount session workspace endpoints under /sessions prefix
api_router.include_router(
    sessions.router,
    prefix="/sessions",
    tags=["sessions"]
)

# Mount document endpoints under /documents prefix
api_router.include_router(
    documents.router,
    prefix="/documents",
    tags=["documents"]
)

# Mount chat endpoints under /chat prefix
api_router.include_router(
    chat.router,
    prefix="/chat",
    tags=["chat"]
)
