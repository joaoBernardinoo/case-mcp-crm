# MCP CRM Server

Servidor MCP (Model Context Protocol) com persistência e busca vetorial para assistente inteligente de CRM.

## Funcionalidades

- **Criar usuários** com armazenamento em banco de dados e embeddings vetoriais
- **Busca semântica** de usuários usando similaridade vetorial (FAISS)
- **Buscar usuário por ID** para recuperação direta
- **Listar usuários** com paginação
- **Validação de email** completa
- **Logging estruturado** para monitoramento
- **Suporte a múltiplos bancos de dados**: SQLite (padrão) e PostgreSQL

## Arquitetura

```
project/
├── src/
│   ├── __init__.py
│   ├── server.py          # Servidor MCP com ferramentas
│   ├── database.py        # Abstração de banco (SQLite/PostgreSQL)
│   ├── embeddings.py      # Geração de embeddings
│   ├── vector_store.py    # Armazenamento vetorial FAISS
│   ├── models.py          # Modelos de dados
│   ├── validators.py      # Validação de entrada
│   ├── config.py          # Configurações
│   └── logger.py          # Logging estruturado
├── tests/                 # Testes automatizados
├── faiss_index/          # Índice FAISS persistido
├── data/                 # Dados SQLite (volume Docker)
├── Dockerfile            # Containerização
├── docker-compose.yml    # Orquestração
├── requirements.txt      # Dependências
└── README.md            # Documentação
```

## Ferramentas MCP

### 1. create_user

Cria um novo usuário com embedding vetorial.

**Parâmetros:**
- `name` (string): Nome do usuário
- `email` (string): Email do usuário (validado)
- `description` (string): Descrição para busca semântica

**Retorno:**
```json
{"id": 1, "success": true}
```

### 2. search_users

Busca usuários semanticamente usando similaridade vetorial.

**Parâmetros:**
- `query` (string): Texto de busca
- `top_k` (int): Número de resultados (1-100)

**Retorno:**
```json
[
  {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com",
    "description": "Software developer",
    "score": 0.8956
  }
]
```

### 3. get_user

Busca um usuário pelo ID.

**Parâmetros:**
- `user_id` (int): ID do usuário

**Retorno:**
```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "description": "Software developer"
}
```

### 4. list_users

Lista todos os usuários.

**Parâmetros:**
- `limit` (int): Máximo de usuários (padrão: 100)

**Retorno:**
```json
[
  {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com",
    "description": "Software developer"
  }
]
```

### 5. health_check

Verifica saúde do servidor e retorna estatísticas.

**Retorno:**
```json
{
  "status": "healthy",
  "database_type": "sqlite",
  "total_users": 10,
  "vector_stats": {
    "total_vectors": 10,
    "dimension": 384
  }
}
```

## Instalação

### Requisitos

- Python 3.11+
- pip
- Docker (opcional)

### Instalação Local

1. Clone o repositório:
```bash
git clone <repository-url>
cd mcp-crm-server
```

2. Crie um ambiente virtual:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

3. Instale as dependências:
```bash
pip install -r requirements.txt
```

4. Configure as variáveis de ambiente:
```bash
cp .env.example .env
# Edite .env conforme necessário
```

5. Execute o servidor:
```bash
python -m src.server
```

### Instalação com Docker

#### SQLite (padrão)

```bash
docker-compose up mcp-crm-sqlite
```

#### PostgreSQL

```bash
docker-compose up mcp-crm-postgres
```

#### Build manual

```bash
docker build -t mcp-crm-server .
docker run -i --rm \
  -e DB_TYPE=sqlite \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/faiss_index:/app/faiss_index \
  mcp-crm-server
```

## Configuração

### Variáveis de Ambiente

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `DB_TYPE` | Tipo de banco: `sqlite` ou `postgresql` | `sqlite` |
| `SQLITE_DB_PATH` | Caminho do banco SQLite | `./data/crm.db` |
| `POSTGRES_HOST` | Host do PostgreSQL | `localhost` |
| `POSTGRES_PORT` | Porta do PostgreSQL | `5432` |
| `POSTGRES_DB` | Nome do banco PostgreSQL | `mcp_crm` |
| `POSTGRES_USER` | Usuário PostgreSQL | `postgres` |
| `POSTGRES_PASSWORD` | Senha PostgreSQL | `postgres` |
| `EMBEDDING_MODEL` | Modelo de embeddings | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| `FAISS_INDEX_PATH` | Caminho do índice FAISS | `./faiss_index/users.index` |
| `LOG_LEVEL` | Nível de log | `INFO` |

## Testes

### Executar todos os testes:

```bash
pytest
```

### Com cobertura:

```bash
pytest --cov=src --cov-report=html
```

### Testes específicos:

```bash
pytest tests/test_validators.py
pytest tests/test_database.py
pytest tests/test_vector_store.py
```

## Exemplos de Uso

### Usando com Claude Desktop

Adicione ao arquivo `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "crm": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/caminho/para/mcp-crm-server",
      "env": {
        "DB_TYPE": "sqlite",
        "SQLITE_DB_PATH": "./data/crm.db"
      }
    }
  }
}
```

### Usando com Docker

```json
{
  "mcpServers": {
    "crm": {
      "command": "docker",
      "args": [
        "run",
        "-i",
        "--rm",
        "-e", "DB_TYPE=sqlite",
        "-v", "/caminho/data:/app/data",
        "-v", "/caminho/faiss_index:/app/faiss_index",
        "mcp-crm-server"
      ]
    }
  }
}
```

### Exemplos de Interação

**Criar usuário:**
```
Crie um usuário chamado "Maria Silva" com email "maria@empresa.com" 
e descrição "Gerente de produto com 5 anos de experiência em tecnologia"
```

**Buscar usuários:**
```
Encontre usuários relacionados a "gestão de produto"
```

**Buscar por ID:**
```
Busque o usuário com ID 1
```

**Listar usuários:**
```
Liste todos os usuários cadastrados
```

## Diferenciais Implementados

**Suporte a ambos os bancos**: SQLite (MVP) e PostgreSQL (produção)  
**Listar usuários**: Endpoint adicional para listagem  
**Validação de email**: Validação completa com normalização  
**Dockerfile**: Containerização completa  
**Testes automatizados**: Cobertura de validadores, database e vector store  
**Logging estruturado**: Logs JSON para monitoramento  

## Tecnologias

- **Python 3.11+**
- **FastMCP**: Framework MCP
- **FAISS**: Busca vetorial eficiente
- **Sentence Transformers**: Geração de embeddings
- **SQLite/PostgreSQL**: Persistência
- **structlog**: Logging estruturado
- **pytest**: Testes
- **Docker**: Containerização

## Licença

MIT
