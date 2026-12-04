import logging
import threading
from typing import TYPE_CHECKING, Any, Optional

import typesense

from config.settings import SearchStrategy
from utils.text_preprocessing import QueryPreprocessor

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

QUERY_BY = "question,answer,hospital_name,city,province"
QUERY_BY_WEIGHTS = "question:4,answer:3,hospital_name:1,city:1,province:1"
TEXT_SEARCH_PARAMS: dict[str, Any] = {
    "query_by": QUERY_BY,
    "query_by_weights": QUERY_BY_WEIGHTS,
    "sort_by": "_text_match:desc",
    "typo_tokens_threshold": 1,
    "prefix": True,
    "highlight_fields": "question,answer",
    "enable_synonyms": True,
}


class EmbeddingModel:
    """Lazily loaded SentenceTransformer that returns embeddings truncated to `dim`."""

    def __init__(self, model_name: str, dim: int) -> None:
        self._model_name = model_name
        self._dim = dim
        self._model: Optional["SentenceTransformer"] = None
        self._lock = threading.Lock()

    @property
    def dim(self) -> int:
        return self._dim

    def encode(self, text: str) -> list[float]:
        embedding = self._get_model().encode(
            sentences=text,
            task="retrieval",
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        # jina-embeddings-v4 is Matryoshka-trained, so a prefix is still a usable embedding.
        return embedding[: self._dim].tolist()

    def _get_model(self) -> "SentenceTransformer":
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading embedding model '%s'", self._model_name)
                self._model = SentenceTransformer(self._model_name, trust_remote_code=True)
            return self._model


class FAQSearchService:
    """Runs keyword, vector or hybrid queries against the FAQ collection."""

    def __init__(
        self,
        client: typesense.Client,
        collection_name: str,
        preprocessor: QueryPreprocessor,
        embedder: EmbeddingModel,
    ) -> None:
        self.client = client
        self.collection_name = collection_name
        self.preprocessor = preprocessor
        self.embedder = embedder

    def search(self, query: str, max_results: int, strategy: SearchStrategy) -> dict[str, Any]:
        if strategy == "keyword":
            return self._keyword_search(query, max_results)

        keywords = self.preprocessor.extract_keywords(query)
        if strategy == "vector":
            return self._vector_search(keywords, max_results)
        return self._hybrid_search(keywords, max_results)

    def _vector_query(self, text: str, k: int) -> str:
        embedding = self.embedder.encode(text)
        return f"question_embedding:([{','.join(map(str, embedding))}], k:{k})"

    def _multi_search(self, params: dict[str, Any]) -> dict[str, Any]:
        # multi_search sends parameters in the POST body, avoiding the GET query length limit
        # that a long embedding vector would otherwise exceed.
        response = self.client.multi_search.perform(
            {"searches": [{"collection": self.collection_name, **params}]}, {}
        )
        return response["results"][0]

    def _keyword_search(self, query: str, max_results: int) -> dict[str, Any]:
        logger.info("Keyword search: %s", query)
        params = {"q": query, "limit": max_results, **TEXT_SEARCH_PARAMS}
        return self.client.collections[self.collection_name].documents.search(params)

    def _vector_search(self, query: str, max_results: int) -> dict[str, Any]:
        logger.info("Vector search: %s", query)
        return self._multi_search(
            {"q": "*", "vector_query": self._vector_query(query, max_results), "limit": max_results}
        )

    def _hybrid_search(self, query: str, max_results: int) -> dict[str, Any]:
        logger.info("Hybrid search: %s", query)
        return self._multi_search(
            {
                "q": query,
                "vector_query": self._vector_query(query, max_results),
                "limit": max_results,
                **TEXT_SEARCH_PARAMS,
            }
        )
