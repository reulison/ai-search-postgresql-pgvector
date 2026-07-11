# AI Search com PostgreSQL + pgvector

Aplicação básica de **busca semântica** usando:

- PostgreSQL com extensão `pgvector`
- FastAPI
- OpenAI embeddings (`text-embedding-3-small`)

Baseada no fluxo do artigo: gerar embeddings, armazenar em coluna vetorial e consultar por similaridade com SQL.

## Pré-requisitos

- Docker e Docker Compose
- Python 3.11+
- Chave da API da OpenAI

## Estrutura

```text
.
├── docker-compose.yml
├── .env.example
├── requirements.txt
├── sql/
│   └── init.sql
└── src/
    ├── db.py
    ├── embeddings.py
    ├── main.py
    └── models.py
```

## 1. Subir o PostgreSQL com pgvector

```bash
docker compose up -d
```

O script `sql/init.sql` já cria:

- extensão `vector`
- tabela `documents`
- índice vetorial HNSW

## 2. Configurar ambiente

Copie `.env.example` para `.env` e ajuste:

```env
OPENAI_API_KEY=sua_chave
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_search
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSION=1536
```

## 3. Instalar dependências

```bash
pip install -r requirements.txt
```

## 4. Rodar a API

```bash
uvicorn src.main:app --reload
```

## Endpoints

### Health check

`GET /health`

### Inserir documento

`POST /documents`

```json
{
  "content": "Um drama de ficção científica sobre sobrevivência em Marte.",
  "category": "filmes"
}
```

### Buscar por similaridade semântica

`POST /search`

```json
{
  "query": "filme de astronauta preso em outro planeta",
  "limit": 5,
  "category": "filmes"
}
```

Resposta:

```json
{
  "query": "filme de astronauta preso em outro planeta",
  "results": [
    {
      "id": 1,
      "content": "Um drama de ficção científica sobre sobrevivência em Marte.",
      "category": "filmes",
      "distance": 0.2318
    }
  ]
}
```

## SQL principal usado na busca

```sql
SELECT id, content, category, embedding <-> %s AS distance
FROM documents
ORDER BY embedding <-> %s
LIMIT %s;
```

Com filtro opcional por categoria para busca híbrida:

```sql
WHERE category = %s
```

