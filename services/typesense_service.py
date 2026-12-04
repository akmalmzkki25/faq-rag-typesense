import logging
from typing import Any

import requests
import typesense
from typesense.exceptions import ObjectNotFound, TypesenseClientError

from config.settings import settings
from core.errors import UpstreamServiceError
from models.schemas import SearchResult
from utils.text_preprocessing import QueryPreprocessor
from utils.vector_embedding import EmbeddingModel, FAQSearchService

logger = logging.getLogger(__name__)

CONNECTION_TIMEOUT_SECONDS = 10
PROGRESS_LOG_EVERY = 10
OPTIONAL_FIELDS = ("hospital_name", "hospital_slug", "city", "province", "address")
TYPESENSE_ERRORS = (TypesenseClientError, requests.RequestException)


def _collection_schema(name: str, embedding_dim: int) -> dict[str, Any]:
    return {
        "name": name,
        "fields": [
            {"name": "question", "type": "string"},
            {"name": "answer", "type": "string"},
            {"name": "source", "type": "string", "facet": True},
            {"name": "hospital_name", "type": "string", "optional": True, "facet": True},
            {"name": "hospital_slug", "type": "string", "optional": True},
            {"name": "city", "type": "string", "optional": True, "facet": True},
            {"name": "province", "type": "string", "optional": True, "facet": True},
            {"name": "address", "type": "string", "optional": True},
            {
                "name": "question_embedding",
                "type": "float[]",
                "num_dim": embedding_dim,
                "optional": True,
            },
        ],
    }


def _to_search_result(hit: dict[str, Any]) -> SearchResult:
    doc = hit["document"]
    return SearchResult(
        question=doc.get("question", ""),
        answer=doc.get("answer", ""),
        source=doc.get("source", ""),
        hospital_name=doc.get("hospital_name"),
        city=doc.get("city"),
        province=doc.get("province"),
        address=doc.get("address"),
        score=hit.get("text_match", 0),
    )


class TypesenseService:
    """Collection management, indexing and search on Typesense. All methods are blocking."""

    def __init__(self) -> None:
        self.collection_name = settings.COLLECTION_NAME
        self.client = typesense.Client(
            {
                "nodes": [
                    {
                        "host": settings.TYPESENSE_HOST,
                        "port": settings.TYPESENSE_PORT,
                        "protocol": settings.TYPESENSE_PROTOCOL,
                    }
                ],
                "api_key": settings.TYPESENSE_API_KEY,
                "connection_timeout_seconds": CONNECTION_TIMEOUT_SECONDS,
            }
        )
        self.embedder = EmbeddingModel(settings.EMBEDDING_MODEL, settings.EMBEDDING_DIM)
        self.faq_search = FAQSearchService(
            self.client, self.collection_name, QueryPreprocessor(), self.embedder
        )

    def create_collection(self) -> dict[str, Any]:
        """Drop the collection if it exists and recreate it."""
        try:
            try:
                self.client.collections[self.collection_name].delete()
                logger.info("Deleted existing collection '%s'", self.collection_name)
            except ObjectNotFound:
                pass

            schema = _collection_schema(self.collection_name, self.embedder.dim)
            collection = self.client.collections.create(schema)
        except TYPESENSE_ERRORS as exc:
            raise UpstreamServiceError(f"Typesense error while creating collection: {exc}") from exc

        logger.info("Created collection '%s'", self.collection_name)
        return collection

    def index_documents_embeddings(self, faq_data: list[dict[str, Any]]) -> int:
        """Embed each question and upsert the documents. Returns the number indexed."""
        documents = []
        for idx, item in enumerate(faq_data, start=1):
            document = {
                "id": str(idx),
                "question": item["question"],
                "answer": item["answer"],
                "source": item.get("source") or "",
                "question_embedding": self.embedder.encode(item["question"]),
            }
            document.update(
                {field: item[field] for field in OPTIONAL_FIELDS if item.get(field) is not None}
            )
            documents.append(document)

            if idx % PROGRESS_LOG_EVERY == 0:
                logger.info("Embedded %d/%d documents", idx, len(faq_data))

        try:
            results = self.client.collections[self.collection_name].documents.import_(
                documents, {"action": "upsert"}
            )
        except TYPESENSE_ERRORS as exc:
            raise UpstreamServiceError(f"Typesense error while indexing: {exc}") from exc

        failures = [result for result in results if not result.get("success")]
        if failures:
            raise UpstreamServiceError(
                f"{len(failures)} of {len(documents)} documents failed to index; "
                f"first error: {failures[0].get('error')}"
            )

        logger.info("Indexed %d documents into '%s'", len(documents), self.collection_name)
        return len(documents)

    def search(self, query: str, max_results: int) -> list[SearchResult]:
        try:
            response = self.faq_search.search(query, max_results, settings.SEARCH_STRATEGY)
        except TYPESENSE_ERRORS as exc:
            raise UpstreamServiceError(f"Typesense search failed: {exc}") from exc

        # multi_search reports per-query failures in the body instead of raising.
        if "error" in response:
            raise UpstreamServiceError(f"Typesense search failed: {response['error']}")

        results = [_to_search_result(hit) for hit in response.get("hits", [])]
        logger.info("Found %d results for query: %s", len(results), query)
        return results

    def health_check(self) -> str:
        try:
            self.client.collections.retrieve()
        except TYPESENSE_ERRORS as exc:
            logger.warning("Typesense health check failed: %s", exc)
            return "disconnected"
        return "connected"
