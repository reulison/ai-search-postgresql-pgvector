from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import APIConnectionError, AuthenticationError, RateLimitError
from psycopg import OperationalError

try:
    from src.db import get_connection
    from src.embeddings import EmbeddingClient
    from src.models import DocumentCreate, SearchRequest, SearchResponse, SearchResult
except ModuleNotFoundError:
    from db import get_connection
    from embeddings import EmbeddingClient
    from models import DocumentCreate, SearchRequest, SearchResponse, SearchResult

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=ROOT_DIR / ".env")

app = FastAPI(title="AI Search com PostgreSQL pgvector", version="1.0.0")


@lru_cache(maxsize=1)
def get_embedding_client() -> EmbeddingClient:
    return EmbeddingClient()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/documents")
def create_document(payload: DocumentCreate) -> dict[str, int]:
    try:
        embedding = get_embedding_client().create_embedding(payload.content)
    except RateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail="Falha ao gerar embeddings: cota da OpenAI excedida.",
        ) from exc
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=401,
            detail="Falha ao gerar embeddings: OPENAI_API_KEY inválida.",
        ) from exc
    except APIConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Falha ao gerar embeddings: erro de conexão com a OpenAI.",
        ) from exc

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO documents (content, category, embedding)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (payload.content, payload.category, embedding),
                )
                document_id = cur.fetchone()[0]
                conn.commit()
    except OperationalError as exc:
        raise HTTPException(
            status_code=503,
            detail="Falha ao conectar no PostgreSQL. Revise DATABASE_URL e as credenciais do banco.",
        ) from exc

    return {"id": document_id}


@app.post("/search", response_model=SearchResponse)
def search_documents(payload: SearchRequest) -> SearchResponse:
    try:
        query_embedding = get_embedding_client().create_embedding(payload.query)
    except RateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail="Falha ao gerar embeddings: cota da OpenAI excedida.",
        ) from exc
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=401,
            detail="Falha ao gerar embeddings: OPENAI_API_KEY inválida.",
        ) from exc
    except APIConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Falha ao gerar embeddings: erro de conexão com a OpenAI.",
        ) from exc

    params: list[object] = [query_embedding]
    where_clause = ""
    if payload.category:
        where_clause = "WHERE category = %s"
        params.append(payload.category)

    sql = f"""
        SELECT id, content, category, embedding <-> %s::vector AS distance
        FROM documents
        {where_clause}
        ORDER BY embedding <-> %s::vector
        LIMIT %s
    """

    params.extend([query_embedding, payload.limit])

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = cur.fetchall()
    except OperationalError as exc:
        raise HTTPException(
            status_code=503,
            detail="Falha ao conectar no PostgreSQL. Revise DATABASE_URL e as credenciais do banco.",
        ) from exc

    results = [
        SearchResult(
            id=row[0],
            content=row[1],
            category=row[2],
            distance=float(row[3]),
        )
        for row in rows
    ]

    return SearchResponse(query=payload.query, results=results)
