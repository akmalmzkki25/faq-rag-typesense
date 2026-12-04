from fastapi import Request

from core.rag_engine import RAGEngine


def get_rag_engine(request: Request) -> RAGEngine:
    """Return the engine created once in the application lifespan."""
    return request.app.state.rag_engine
