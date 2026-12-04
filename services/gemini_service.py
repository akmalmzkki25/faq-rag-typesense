import logging

import google.generativeai as genai

from config.settings import settings
from core.errors import UpstreamServiceError
from models.schemas import SearchResult

logger = logging.getLogger(__name__)

ASSISTANT_ROLE = "Sebagai asisten virtual Rumah Sakit Siloam"
LOCATION_LABELS = (
    ("hospital_name", "Rumah Sakit"),
    ("city", "Kota"),
    ("province", "Provinsi"),
    ("address", "Alamat"),
)


def build_general_prompt(user_question: str) -> str:
    """Prompt used when retrieval returned nothing."""
    return (
        f"{ASSISTANT_ROLE}, tolong jawab pertanyaan berikut dengan sopan dan informatif:\n\n"
        f"Pertanyaan: {user_question}\n\n"
        "Jika Anda tidak memiliki informasi spesifik, berikan jawaban umum yang membantu "
        "dan sarankan pengguna untuk menghubungi rumah sakit secara langsung."
    )


def _format_context_block(index: int, result: SearchResult) -> str:
    lines = [
        f"Konteks {index}:",
        f"Pertanyaan: {result.question}",
        f"Jawaban: {result.answer}",
        f"Sumber: {result.source}",
    ]
    lines.extend(
        f"{label}: {value}"
        for field, label in LOCATION_LABELS
        if (value := getattr(result, field))
    )
    return "\n".join(lines)


def build_context_prompt(user_question: str, search_results: list[SearchResult]) -> str:
    """Prompt that grounds the answer in the retrieved FAQ entries."""
    context = "\n\n".join(
        _format_context_block(i, result) for i, result in enumerate(search_results, start=1)
    )
    return (
        f"{ASSISTANT_ROLE}, gunakan konteks berikut untuk menjawab pertanyaan pengguna "
        "dengan akurat dan informatif:\n\n"
        f"KONTEKS:\n{context}\n\n"
        f"PERTANYAAN PENGGUNA: {user_question}\n\n"
        "INSTRUKSI:\n"
        "1. Berikan jawaban yang akurat berdasarkan konteks yang tersedia\n"
        "2. Jika konteks tidak cukup, maka kamu tidak dapat menjawab pertanyaan tersebut\n"
        "3. Gunakan bahasa yang ramah dan profesional\n"
        "4. Jika relevan, sebutkan nama rumah sakit dan lokasi yang spesifik\n"
        "5. Berikan informasi kontak jika diperlukan\n"
        "6. Jangan menyebut bahwa kamu memiliki konteks yang diberikan, cukup gunakan "
        "informasi tersebut untuk menjawab pertanyaan\n\n"
        "JAWABAN:"
    )


class GeminiService:
    def __init__(self) -> None:
        genai.configure(api_key=settings.GOOGLE_API_KEY)
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        logger.info("Gemini model '%s' configured", settings.GEMINI_MODEL)

    async def generate_answer(
        self, user_question: str, search_results: list[SearchResult]
    ) -> tuple[str, bool]:
        """Return the generated answer and whether retrieved context was used."""
        context_used = bool(search_results)
        prompt = (
            build_context_prompt(user_question, search_results)
            if context_used
            else build_general_prompt(user_question)
        )

        try:
            response = await self.model.generate_content_async(prompt)
            answer = response.text.strip()
        except Exception as exc:  # the SDK raises a variety of google.api_core / ValueError types
            raise UpstreamServiceError(f"Gemini generation failed: {exc}") from exc

        logger.info("Generated answer for question: %.50s", user_question)
        return answer, context_used

    def health_check(self) -> str:
        """Only reports whether a key is configured; no request is sent."""
        return "configured" if settings.GOOGLE_API_KEY else "not_configured"
