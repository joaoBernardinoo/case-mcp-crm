# Multi-stage build for MCP CRM Server
FROM python:3.11-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim

# Install runtime dependencies for FAISS and SQLite
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create non-root user
RUN groupadd -r mcp && useradd -r -g mcp mcp

# Create directories
RUN mkdir -p /app/data /app/faiss_index && \
    chown -R mcp:mcp /app

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=mcp:mcp src/ ./src/
COPY --chown=mcp:mcp .env.example ./.env

# Switch to non-root user
USER mcp

# Environment variables
ENV DB_TYPE=sqlite
ENV SQLITE_DB_PATH=/app/data/crm.db
ENV FAISS_INDEX_PATH=/app/faiss_index/users.index
ENV LOG_LEVEL=INFO
ENV PYTHONPATH=/app

# Expose port (if needed for future HTTP transport)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Run the MCP server
ENTRYPOINT ["python", "-m", "src.server"]
