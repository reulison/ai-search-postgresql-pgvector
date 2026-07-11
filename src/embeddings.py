import os

from openai import OpenAI


class EmbeddingClient:
    def __init__(self) -> None:
        self.model = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY não configurada.")
        self.client = OpenAI(api_key=api_key)

    def create_embedding(self, text: str) -> list[float]:
        response = self.client.embeddings.create(model=self.model, input=text)
        return response.data[0].embedding
