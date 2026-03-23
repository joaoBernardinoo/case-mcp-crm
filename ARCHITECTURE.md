# Arquitetura — MCP CRM Server

## Visão Geral

O MCP CRM Server é uma aplicação modular que implementa um servidor [Model Context Protocol](https://modelcontextprotocol.io/) para gerenciar usuários e realizar buscas semânticas usando inteligência artificial.

**Stack Tecnológico:**
- **Language:** Python 3.10+
- **MCP Framework:** FastMCP
- **Database:** SQLite ou PostgreSQL
- **Vector DB:** FAISS (Facebook AI Similarity Search)
- **Embeddings:** SentenceTransformers (Hugging Face)
- **Logging:** structlog + stdlib logging

---

## Componentes Principais

### 1. Server (`src/server.py`)

**Responsabilidade:** Servidor MCP principal com 5 ferramentas expostas.

**Componentes:**
- `FastMCP` instance com lifespan management
- 5 MCP tools: `create_user`, `search_users`, `get_user`, `list_users`, `health_check`
- Gerenciamento de contexto de request

**Fluxo de Lifespan:**
```
Application Startup
    ↓
@app_lifespan (contexto assíncrono)
    ├─ Load config
    ├─ Initialize database
    ├─ Initialize embedding generator
    ├─ Initialize vector store (FAISS)
    ├─ Log initialization stats
    └─ Yield resources dict
        
Application Running
    └─ Tools MCP recebem contexto com recursos
        
Application Shutdown
    ├─ Save FAISS index to disk
    ├─ Close database connection
    └─ Log shutdown
```

---

### 2. Database (`src/database.py`)

**Responsabilidade:** Abstração de banco de dados com suporte a múltiplas implementações.

**Arquitetura:**

```
DatabaseInterface (ABC)
    ├─ SQLiteDatabase
    │   ├─ _get_connection() → sqlite3.Connection
    │   ├─ initialize()
    │   ├─ create_user()
    │   ├─ get_user()
    │   ├─ list_users()
    │   ├─ email_exists()
    │   ├─ get_users_by_ids()
    │   ├─ count_users()  ← Novo: O(1) count
    │   └─ close()
    │
    └─ PostgreSQLDatabase
        ├─ _get_connection() → psycopg2.connection
        ├─ ... (mesmos métodos que SQLite)
        └─ count_users()  ← Novo
```

**Schema SQLite:**
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
```

**Factory Pattern:**
```python
def create_database(config: DatabaseConfig) -> DatabaseInterface:
    if config.db_type == "sqlite":
        return SQLiteDatabase(config)
    elif config.db_type == "postgres":
        return PostgreSQLDatabase(config)
    else:
        raise ValueError(f"Unknown db_type: {config.db_type}")
```

---

### 3. Embeddings (`src/embeddings.py`)

**Responsabilidade:** Geração de embeddings vetoriais usando SentenceTransformers.

**Arquitetura:**

```
EmbeddingGenerator
    ├─ __init__(config: EmbeddingConfig)
    │   └─ _model: Optional[SentenceTransformer]
    │
    ├─ _get_model() → SentenceTransformer  ← Lazy loading
    │
    ├─ generate(text: str) → np.ndarray (384-dim)
    │
    └─ generate_batch(texts: list[str]) → np.ndarray (n, 384)
```

**Modelo Padrão:**
- `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- Dimensão: 384
- Multilíngue (14+ idiomas)
- Rápido (~50ms por texto em CPU)

**Processo:**
```
texto "João é especialista em Python"
    ↓
SentenceTransformer.encode(
    text,
    convert_to_numpy=True,
    normalize_embeddings=True  ← Normaliza para cosine similarity
)
    ↓
numpy.ndarray (shape: (384,))
```

---

### 4. Vector Store (`src/vector_store.py`)

**Responsabilidade:** Persistência e busca vetorial com FAISS.

**Arquitetura:**

```
VectorStore (thread-safe com RLock)
    ├─ _index: IndexIDMap(IndexFlatIP)        ← Índice FAISS
    ├─ _id_map: dict[internal_id → user_id]   ← Mapping FAISS → DB
    ├─ _reverse_id_map: dict[user_id → internal_id]
    ├─ _lock: threading.RLock()  ← Novo: thread-safety
    │
    ├─ initialize()
    │   ├─ Load from disk se existir
    │   └─ Criar novo se não existir
    │
    ├─ add(user_id: int, embedding: np.ndarray)  ← Com lock
    │   ├─ Validar dimensão
    │   ├─ Remover ID antigo se existe
    │   └─ Adicionar com novo ID interno
    │
    ├─ search(query_embedding, top_k) → List[(user_id, score)]  ← Com lock
    │   └─ Retorna pares (ID de usuário, score de similaridade)
    │
    ├─ save() → salva em disk  ← Com lock
    │   ├─ faiss.write_index() → .index file
    │   └─ pickle.dump() → .map file
    │
    ├─ load() → carrega do disk  ← Com lock
    │   ├─ faiss.read_index() ← .index file
    │   └─ pickle.load() ← .map file
    │
    └─ get_stats() → estatísticas do índice
```

**Índice FAISS:**

```
┌─────────────────────────────────────┐
│ IndexIDMap(IndexFlatIP)             │
├─────────────────────────────────────┤
│                                     │
│  Vector Storage:                    │
│  [embedding_0]  (384-dim vector)    │
│  [embedding_1]  (384-dim vector)    │
│  [embedding_2]  (384-dim vector)    │
│  ...                                │
│                                     │
│  ID Mapping:                        │
│  {0 → user_id_42}                   │
│  {1 → user_id_7}                    │
│  {2 → user_id_89}                   │
│                                     │
└─────────────────────────────────────┘

                   ↓
            search query_embedding
                   ↓
         IndexFlatIP.search(query, k=5)
                   ↓
        Compute cosine similarity (IP)
                   ↓
      Return top-k most similar vectors
```

**Memory Layout:**
- Embeddings: 384 floats × 4 bytes = 1,536 bytes per user
- 100k users ≈ 154 MB (memória RAM)
- Índice salvo em disk: ~150 MB (comprimido: ~50 MB)

---

### 5. Validators (`src/validators.py`)

**Responsabilidade:** Validação de entrada com mensagens de erro claras.

**Estrutura:**

```
ValidationError (Exception)

validate_email_address(email: str) → str
    ├─ isinstance check
    ├─ not empty
    ├─ email-validator library
    └─ return normalized email

validate_name(nome: str) → str
    ├─ isinstance check
    ├─ 2-100 characters
    └─ return stripped

validate_description(desc: str) → str
    ├─ isinstance check
    ├─ 10-2000 characters
    └─ return stripped

validate_top_k(k: int) → int
    ├─ isinstance check
    ├─ 1-100 range
    └─ return int

validate_user_id(id: int) → int
    ├─ isinstance check
    ├─ > 0
    └─ return int

validate_query(query: str) → str  ← Novo
    ├─ isinstance check
    ├─ 2-500 characters
    └─ return stripped
```

---

### 6. Models (`src/models.py`)

**Responsabilidade:** Definições de modelos de dados com dataclasses.

```
@dataclass User
    ├─ id: Optional[int]
    ├─ name: str
    ├─ email: str
    ├─ description: str
    └─ to_dict() → dict

@dataclass APIResponse  ← Novo
    ├─ success: bool
    ├─ data: Optional[Union[dict, list]]
    ├─ error: Optional[str]
    └─ to_json() → str

@dataclass UserSearchResult
    ├─ id: int
    ├─ name: str
    ├─ email: str
    ├─ description: str
    ├─ score: float
    └─ to_dict() → dict
```

---

### 7. Config (`src/config.py`)

**Responsabilidade:** Carregamento de configuração baseado em variáveis de ambiente.

```
Config
    ├─ DatabaseConfig
    │   ├─ db_type: "sqlite" | "postgres"
    │   ├─ sqlite_path: "./data/crm.db"
    │   ├─ postgres_*: host, port, db, user, password
    │
    ├─ EmbeddingConfig
    │   ├─ model_name: "sentence-transformers/..."
    │   └─ vector_dimension: 384
    │
    ├─ VectorStoreConfig
    │   └─ index_path: "./faiss_index/users.index"
    │
    └─ log_level: "INFO" | "DEBUG" | etc.

load_config() → Config
    ├─ Load from .env
    ├─ Create directories if needed
    └─ Return Config instance
```

---

### 8. Logger (`src/logger.py`)

**Responsabilidade:** Logging estruturado com structlog.

```
configure_logging(log_level: str)
    ├─ stdlib logging (baseline)
    └─ structlog configuration
        ├─ JSON output (production)
        └─ Console output (development)

get_logger(name: str) → structlog.BoundLogger
    └─ structlog.get_logger(name)

Usage:
    logger.info("User created", user_id=42, email="...")
    logger.warning("Email exists", email="...")
    logger.error("Database error", error=str(e))
```

---

## Fluxo de Dados

### Criação de Usuário

```
┌──────────────────────────────────────────────────────────────┐
│ create_user(name, email, description)                        │
└──────────────────────────────────────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Validation                 │
            ├────────────────────────────┤
            │ validate_name()            │
            │ validate_email()           │
            │ validate_description()     │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Database Check             │
            ├────────────────────────────┤
            │ db.email_exists()         │
            │ (prevent duplicates)       │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ User Creation              │
            ├────────────────────────────┤
            │ user_id = db.create_user() │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Embedding Generation       │
            ├────────────────────────────┤
            │ embedding =                │
            │ embedding_gen.generate(    │
            │   description              │
            │ ) → 384-dim vector         │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Vector Storage             │
            ├────────────────────────────┤
            │ vector_store.add(          │
            │   user_id,                 │
            │   embedding                │
            │ )                          │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Persistence                │
            ├────────────────────────────┤
            │ vector_store.save()        │
            │ (write FAISS index)        │
            └────────────────────────────┘
                         ↓
        ┌─────────────────────────────────┐
        │ Return: {"id": user_id}          │
        └─────────────────────────────────┘
```

### Busca Semântica

```
┌──────────────────────────────────────────────────────────┐
│ search_users(query, top_k)                               │
└──────────────────────────────────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Validation                 │
            ├────────────────────────────┤
            │ validate_query(query)      │
            │ validate_top_k(top_k)      │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Query Embedding            │
            ├────────────────────────────┤
            │ query_embedding =          │
            │ embedding_gen.generate(    │
            │   query                    │
            │ ) → 384-dim vector         │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ FAISS Search               │
            ├────────────────────────────┤
            │ results =                  │
            │ vector_store.search(       │
            │   query_embedding,         │
            │   top_k                    │
            │ )                          │
            │ → [(user_id_1, 0.95),     │
            │    (user_id_2, 0.87)]     │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Fetch User Details         │
            ├────────────────────────────┤
            │ user_ids = [1, 2, ...]     │
            │ users =                    │
            │ db.get_users_by_ids(       │
            │   user_ids                 │
            │ )                          │
            └────────────────────────────┘
                         ↓
            ┌────────────────────────────┐
            │ Format Results             │
            ├────────────────────────────┤
            │ Combine users + scores     │
            │ Return JSON                │
            └────────────────────────────┘
                         ↓
        ┌─────────────────────────────────────┐
        │ Return: [                            │
        │   {id, name, email, desc, score},   │
        │   ...                                │
        │ ]                                    │
        └─────────────────────────────────────┘
```

---

## Thread Safety

Implementado com `threading.RLock()` no VectorStore:

```python
class VectorStore:
    def __init__(self, ...):
        self._lock = threading.RLock()
    
    # Todas as operações envolvidas com index
    def add(self, user_id, embedding):
        with self._lock:
            # ... operação thread-safe
    
    def search(self, query, top_k):
        with self._lock:
            # ... operação thread-safe
    
    def save(self):
        with self._lock:
            # ... operação thread-safe
```

**Proteção contra:**
- Race conditions em add/search simultâneos
- Corrupção do índice FAISS
- Estado inconsistente do ID mapping

---

## Design Patterns

| Pattern | Uso | Implementação |
|---------|-----|----------------|
| **Factory** | Criar database correto | `create_database()` |
| **Abstract Interface** | Suporte SQLite/PostgreSQL | `DatabaseInterface` |
| **Context Manager** | Lifespan management | `@asynccontextmanager` |
| **Dataclass** | Modelos de dados | `@dataclass` |
| **Decorator** | MCP tools | `@mcp.tool()` |
| **Thread Safe** | Concorrência | `threading.RLock()` |
| **Lazy Loading** | Performance | `EmbeddingGenerator._get_model()` |

---

## Performance Considerations

### O(1) vs O(n) Operations

| Operação | Antes | Depois | Ganho |
|----------|-------|--------|-------|
| Health check count | `O(n)` - lista 10k users | `O(1)` - COUNT(*) | 100x+ |
| Email lookup | `O(n)` | `O(log n)` - indexed | 10x+ |
| User by ID | `O(n)` | `O(log n)` - indexed | 10x+ |

### Escalabilidade

- **Embeddings:** 100k+ usuarios = ~154 MB RAM
- **Index FAISS:** IndexFlatIP linear search `O(n*d)` por query
  - Para 100k+: considere migrar para IndexIVF `O(log n)`
- **Database:** SQLite suficiente até ~1 GB, depois migrar PostgreSQL

### Caching

- Embedding model carregado once (lazy loading)
- FAISS index na memória (rápido)
- Database connections pooled (se usar PostgreSQL)

---

## Limitações Conhecidas

1. **FAISS IndexFlatIP:**
   - O(n) complexity para search
   - Para 100k+: considere IndexIVF

2. **SQLite:**
   - Não ideal para muitas escritas simultâneas
   - Para produção: use PostgreSQL

3. **Embedding Model:**
   - Modelo multilíngue pode ser lento
   - Considere modelo mais específico para seu caso

---

## Futuras Melhorias

- [ ] Adicionar IndexIVF para FAISS (melhor performance em large scale)
- [ ] Implementar rate limiting
- [ ] Adicionar caching layer (Redis)
- [ ] Suporte para batch embeddings
- [ ] Metrics collection (Prometheus)
- [ ] Database connection pooling
- [ ] API HTTP wrapper
- [ ] Webhooks para eventos de usuário

---

**Documento atualizado:** Março 2024
