import json
import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import TypeAdapter, ValidationError

from api.deps import get_rag_engine
from core.errors import UpstreamServiceError
from core.rag_engine import RAGEngine
from models.schemas import FAQItem, SetupResponse

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DATASET = "data/faq_dataset.json"
FAQ_LIST = TypeAdapter(list[FAQItem])

router = APIRouter(prefix="/setup", tags=["setup"])


def _upstream_error(action: str, exc: UpstreamServiceError) -> HTTPException:
    logger.error("Failed to %s: %s", action, exc)
    return HTTPException(status.HTTP_502_BAD_GATEWAY, f"Failed to {action}: Typesense error")


def _resolve_dataset_path(file_path: str) -> Path:
    """Only allow JSON files inside the project's data/ directory."""
    path = (PROJECT_ROOT / file_path).resolve()
    if not path.is_relative_to(DATA_DIR) or path.suffix != ".json":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "file_path must point to a .json file inside data/"
        )
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"File {file_path} not found")
    return path


def _load_faq_file(path: Path) -> list[dict[str, Any]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = FAQ_LIST.validate_python(raw)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, f"Invalid FAQ dataset: {exc}"
        ) from exc
    return [item.model_dump() for item in items]


@router.post("/create-collection", response_model=SetupResponse)
async def create_collection(rag_engine: RAGEngine = Depends(get_rag_engine)) -> SetupResponse:
    """Drop and recreate the Typesense collection."""
    try:
        await rag_engine.create_collection()
    except UpstreamServiceError as exc:
        raise _upstream_error("create collection", exc) from exc
    return SetupResponse(
        message="Collection created successfully", collection_name=rag_engine.collection_name
    )


@router.post("/index-data", response_model=SetupResponse)
async def index_faq_data(
    faq_items: list[FAQItem],
    rag_engine: RAGEngine = Depends(get_rag_engine),
) -> SetupResponse:
    """Embed and upsert the posted FAQ items into the existing collection."""
    try:
        count = await rag_engine.index_faq_data([item.model_dump() for item in faq_items])
    except UpstreamServiceError as exc:
        raise _upstream_error("index data", exc) from exc
    return SetupResponse(message=f"Successfully indexed {count} FAQ items", indexed_count=count)


@router.post("/load-from-file", response_model=SetupResponse)
async def load_faq_from_file(
    file_path: str = DEFAULT_DATASET,
    rag_engine: RAGEngine = Depends(get_rag_engine),
) -> SetupResponse:
    """Recreate the collection and index a FAQ JSON file from data/."""
    faq_data = _load_faq_file(_resolve_dataset_path(file_path))
    try:
        await rag_engine.create_collection()
        count = await rag_engine.index_faq_data(faq_data)
    except UpstreamServiceError as exc:
        raise _upstream_error("load FAQ data", exc) from exc
    return SetupResponse(
        message=f"Successfully loaded and indexed FAQ data from {file_path}",
        indexed_count=count,
    )
