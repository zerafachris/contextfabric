# ContextFabric

Enterprise-grade Model Context Protocol (MCP) server designed to solve the "Context Drift" and "Inheritance Cascade" problems in multi-agent engineering environments.

## Overview

ContextFabric replaces distributed static configuration files (`AGENTS.md`, `.cursorrules`) with a centralized, dynamic control plane. It acts as a middleware layer that authenticates users, resolves conflicting instructions deterministically, and enforces security policies on tool execution in real-time.

## Features

- **Context Resolution Engine**: Dynamic compilation of context from multiple sources
- **Identity-Aware Context (RBAC)**: Role-based access control and context masking
- **Tool Firewall**: Interception and blocking of dangerous tool calls
- **Mission Control Dashboard**: Web-based UI for governance and monitoring

## Installation

```bash
pip install -r requirements.txt
```

## Development

### Using Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Remove volumes and start fresh (fixes PostgreSQL user issues)
docker-compose down -v
docker-compose up -d
```

### Using Podman Compose

If you're using Podman instead of Docker:

```bash
# Start all services
podman-compose up -d

# Remove volumes and start fresh
podman-compose down -v
podman-compose up -d postgres redis
# Wait a few seconds, then:
podman-compose up -d
```

### Database Setup

After starting PostgreSQL for the first time, run migrations:

```bash
# Using Docker
docker-compose exec api alembic upgrade head

# Using Podman
podman-compose exec api alembic upgrade head
```

Or use the Makefile:

```bash
make docker-clean  # Remove volumes and start fresh
make migrate       # Run database migrations
```

## Services

- **MCP Server**: Runs on stdio (for IDE integration)
- **API Server**: FastAPI REST API on port 8001
- **Dashboard**: Gradio UI on port 7860
- **PostgreSQL**: Database on port 5432
- **Redis**: Cache on port 6379

## License

MIT
