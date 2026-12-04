import asyncio
from typing import Any

from models.schemas import ChatResponse, SearchResult
from services.gemini_service import GeminiService
from services.typesense_service import TypesenseService


class RAGEngine:
    """Retrieves FAQ entries from Typesense and asks Gemini to answer from them."""

    def __init__(self) -> None:
        self.typesense_service = TypesenseService()
        self.gemini_service = GeminiService()

    @property
    def collection_name(self) -> str:
        return self.typesense_service.collection_name

    # The Typesense client and the embedding models are blocking, so they run in a thread.
    async def create_collection(self) -> dict[str, Any]:
        return await asyncio.to_thread(self.typesense_service.create_collection)

    async def index_faq_data(self, faq_data: list[dict[str, Any]]) -> int:
        return await asyncio.to_thread(self.typesense_service.index_documents_embeddings, faq_data)

    async def search_faq(self, query: str, max_results: int) -> list[SearchResult]:
        return await asyncio.to_thread(self.typesense_service.search, query, max_results)

    async def chat(self, question: str, max_results: int) -> ChatResponse:
        search_results = await self.search_faq(question, max_results)
        answer, context_used = await self.gemini_service.generate_answer(question, search_results)
        return ChatResponse(
            answer=answer,
            search_results=search_results,
            context_used=context_used,
            query_processed=question,
        )

    async def health_check(self) -> dict[str, str]:
        return {
            "typesense": await asyncio.to_thread(self.typesense_service.health_check),
            "gemini": self.gemini_service.health_check(),
        }
