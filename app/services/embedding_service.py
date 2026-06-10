"""Embedding service — generates embeddings using Gemini API."""

from google import genai
from google.genai import types

from app.core.config import settings

# Initialize the Gemini client
_client = genai.Client(api_key=settings.GEMINI_API_KEY)


def generate_embedding(text: str) -> list[float]:
    """
    Generate a 768-dimensional embedding for the given text
    using Gemini embedding model.
    """
    result = _client.models.embed_content(
        model=settings.EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            output_dimensionality=settings.EMBEDDING_DIMENSION
        ),
    )
    return result.embeddings[0].values
