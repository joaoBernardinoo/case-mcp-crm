# MCP CRM Server

Servidor MCP (Model Context Protocol) com persistência e busca vetorial para assistente inteligente de CRM.

## Funcionalidades

- **Criar usuários** com armazenamento em banco de dados e embeddings vetoriais
- **Busca semântica** de usuários usando similaridade vetorial (FAISS)
- **Buscar usuário por ID** para recuperação direta
- **Listar usuários** com paginação
- **Recomendar proxima oferta PicPay** com ranking semantico e controle de risco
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

### 6. recommend_next_picpay_offer

Recomenda a proxima oferta PicPay para um usuario com base no perfil semantico e no objetivo atual.

**Parâmetros:**
- `user_id` (int): ID do usuario
- `goal` (string): Objetivo financeiro atual
- `top_k` (int): Quantidade de recomendacoes (padrao: 3)
- `include_high_risk` (bool): Se true, reduz penalizacao de ofertas de alto risco

**Retorno:**
```json
[
  {
    "offer_id": "pix_parcelado",
    "offer_name": "Pix e Boleto Parcelado",
    "category": "pagamento",
    "risk_level": "medium",
    "fit_score": 0.9123,
    "why": "Perfil e objetivo indicam aderencia...",
    "cta": "Oferecer simulacao de parcelamento...",
    "safety_note": "Mostrar simulacao de custos totais...",
    "eligibility_criteria": ["conta_ativa", "cartao_credito_aprovado"]
  }
]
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

## Entrega

- Link do repositorio: `https://github.com/seu-usuario/mcp-crm-server`
- Instrucoes para rodar o projeto: ver secoes `Instalacao` e `Configuracao` neste README
- Exemplos de uso: abaixo

## Exemplos de uso

### Exemplo 1: create_user

Entrada:

```json
{
  "name": "Maria Silva",
  "email": "maria.silva@example.com",
  "description": "Gerente de produto com experiencia em tecnologia, discovery e lideranca de times multidisciplinares."
}
```

Saida esperada:

```json
{
  "id": 1,
  "success": true
}
```

### Exemplo 2: search_users

Entrada:

```json
{
  "query": "gerente de produto tecnologia",
  "top_k": 3
}
```

Saida esperada:

```json
[
  {
    "id": 1,
    "name": "Maria Silva",
    "email": "maria.silva@example.com",
    "description": "Gerente de produto com experiencia em tecnologia, discovery e lideranca de times multidisciplinares.",
    "score": 0.88
  }
]
```

### Exemplo 3: get_user

Entrada:

```json
{
  "user_id": 1
}
```

Saida esperada:

```json
{
  "id": 1,
  "name": "Maria Silva",
  "email": "maria.silva@example.com",
  "description": "Gerente de produto com experiencia em tecnologia, discovery e lideranca de times multidisciplinares."
}
```

### Exemplo 4: health_check

Saida esperada:

```json
{
  "status": "healthy",
  "database_type": "sqlite",
  "total_users": 10,
  "vector_stats": {
    "total_vectors": 10,
    "dimension": 384,
    "index_path": "faiss_index/users.index"
  }
}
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
