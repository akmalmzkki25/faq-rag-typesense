import logging
import threading
from typing import TYPE_CHECKING, Optional

from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

if TYPE_CHECKING:
    from keybert import KeyBERT

logger = logging.getLogger(__name__)

KEYWORD_MODEL = "all-MiniLM-L6-v2"
TOP_N_KEYWORDS = 5


class QueryPreprocessor:
    """Lowercases queries, drops Indonesian stopwords and extracts keywords with KeyBERT."""

    def __init__(self, keyword_model: str = KEYWORD_MODEL) -> None:
        self._stopwords = frozenset(StopWordRemoverFactory().get_stop_words())
        self._keyword_model_name = keyword_model
        self._keyword_model: Optional["KeyBERT"] = None
        self._lock = threading.Lock()

    def remove_stopwords(self, text: str) -> str:
        return " ".join(word for word in text.lower().split() if word not in self._stopwords)

    def extract_keywords(self, text: str) -> str:
        keywords = self._get_keyword_model().extract_keywords(
            self.remove_stopwords(text),
            keyphrase_ngram_range=(1, 1),
            stop_words="english",
            top_n=TOP_N_KEYWORDS,
        )
        logger.debug("Extracted keywords: %s", keywords)
        return " ".join(keyword for keyword, _score in keywords)

    def _get_keyword_model(self) -> "KeyBERT":
        # Loaded on first use so keyword-only search never pays the model load cost.
        with self._lock:
            if self._keyword_model is None:
                from keybert import KeyBERT

                logger.info("Loading KeyBERT model '%s'", self._keyword_model_name)
                self._keyword_model = KeyBERT(model=self._keyword_model_name)
            return self._keyword_model
