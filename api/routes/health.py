from fastapi import APIRouter, Depends

from api.deps import get_rag_engine
from core.rag_engine import RAGEngine
from models.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(rag_engine: RAGEngine = Depends(get_rag_engine)) -> HealthResponse:
    """Report Typesense connectivity and whether a Gemini key is configured."""
    return HealthResponse(status="healthy", services=await rag_engine.health_check())
