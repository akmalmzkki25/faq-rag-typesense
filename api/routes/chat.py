import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.deps import get_rag_engine
from core.errors import UpstreamServiceError
from core.rag_engine import RAGEngine
from models.schemas import MAX_RESULTS_LIMIT, ChatRequest, ChatResponse, SearchResult

logger = logging.getLogger(__name__)

MAX_QUERY_LENGTH = 200

router = APIRouter(tags=["chat"])


@router.post("/search", response_model=list[SearchResult])
async def search_faq(
    query: str = Query(..., min_length=1, max_length=MAX_QUERY_LENGTH),
    max_results: int = Query(3, ge=1, le=MAX_RESULTS_LIMIT),
    rag_engine: RAGEngine = Depends(get_rag_engine),
) -> list[SearchResult]:
    """Search the FAQ collection without generating an answer."""
    try:
        return await rag_engine.search_faq(query, max_results)
    except UpstreamServiceError as exc:
        logger.error("Search failed: %s", exc)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Search service unavailable") from exc


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    rag_engine: RAGEngine = Depends(get_rag_engine),
) -> ChatResponse:
    """Retrieve relevant FAQ entries and generate an answer with Gemini."""
    try:
        return await rag_engine.chat(request.question, request.max_results)
    except UpstreamServiceError as exc:
        logger.error("Chat failed: %s", exc)
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Search or answer generation service unavailable"
        ) from exc
