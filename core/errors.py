class UpstreamServiceError(RuntimeError):
    """Raised when an external dependency (Typesense or Gemini) fails."""
