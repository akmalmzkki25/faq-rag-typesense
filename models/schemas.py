from typing import Optional

from pydantic import BaseModel, Field

MAX_RESULTS_LIMIT = 20
MAX_QUESTION_LENGTH = 500


class FAQItem(BaseModel):
    question: str
    answer: str
    source: str
    hospital_name: Optional[str] = None
    hospital_slug: Optional[str] = None
    city: Optional[str] = None
    province: Optional[str] = None
    address: Optional[str] = None
    question_embedding: Optional[list[float]] = None


class ChatRequest(BaseModel):
    question: str = Field(
        ..., min_length=1, max_length=MAX_QUESTION_LENGTH, description="Pertanyaan pengguna"
    )
    max_results: int = Field(
        default=3, ge=1, le=MAX_RESULTS_LIMIT, description="Jumlah maksimum hasil pencarian"
    )


class SearchResult(BaseModel):
    question: str
    answer: str
    source: str
    hospital_name: Optional[str] = None
    city: Optional[str] = None
    province: Optional[str] = None
    address: Optional[str] = None
    score: float


class ChatResponse(BaseModel):
    answer: str
    search_results: list[SearchResult]
    context_used: bool
    query_processed: str


class HealthResponse(BaseModel):
    status: str
    services: dict[str, str]


class SetupResponse(BaseModel):
    message: str
    collection_name: Optional[str] = None
    indexed_count: Optional[int] = None
