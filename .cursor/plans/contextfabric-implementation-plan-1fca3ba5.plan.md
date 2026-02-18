<!-- 1fca3ba5-7830-4d47-8bfb-9c18a8066d02 a4203539-db80-4be1-ac5a-a01f885f955d -->
# ContextFabric Implementation Plan

## Architecture Overview

**Tech Stack:**

- **MCP Server**: Python with `mcp` SDK
- **Backend API**: FastAPI for REST endpoints
- **Frontend Dashboard**: Gradio for modern UI
- **Policy Engine**: Custom Python policy evaluator (with OPA integration path)
- **Database**: PostgreSQL (via SQLAlchemy) + Redis (via redis-py)
- **Authentication**: OIDC/SAML via `python-jose` and `python-multipart`
- **VCS Integration**: GitHub/GitLab APIs via `PyGithub` / `python-gitlab`
- **Deployment**: Docker Compose for local dev, Dockerfiles for production

## Project Structure

```
contextfabric/
├── src/
│   ├── mcp_server/          # MCP server im
plementation

│   │   ├── __init__.py
│   │   ├── server.py        # Main MCP server entry point
│   │   ├── handlers/        # MCP tool/resource handlers
│   │   └── auth.py          # Authentication middleware
│   ├── api/                 # FastAPI REST API
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI app
│   │   ├── routes/          # API route handlers
│   │   └── dependencies.py  # Auth dependencies
│   ├── core/                # Core business logic
│   │   ├── context_compiler.py  # Context resolution engine
│   │   ├── policy_engine.py     # Policy evaluation
│   │   ├── firewall.py          # Tool interception
│   │   └── merge.py             # Deep merge algorithm
│   ├── models/              # Database models
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── policy.py
│   │   └── audit.py
│   ├── services/            # Service layer
│   │   ├── vcs_service.py   # GitHub/GitLab integration
│   │   ├── auth_service.py  # OIDC/SAML
│   │   └── cache_service.py # Redis caching
│   ├── dashboard/           # Gradio UI
│   │   ├── __init__.py
│   │   ├── app.py           # Main Gradio app
│   │   ├── components/      # UI components
│   │   └── pages/           # Dashboard pages
│   └── config/              # Configuration
│       ├── settings.py      # Pydantic settings
│       └── database.py      # DB connection
├── tests/
├── docker/
│   ├── Dockerfile.mcp       # MCP server container
│   ├── Dockerfile.api       # API server container
│   └── Dockerfile.dashboard # Dashboard container
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Implementation Phases

### Phase 1: Silent Observer (MVP)

**Goal**: Basic MCP server with logging and passthrough

**Components:**

1. **MCP Server Foundation** (`src/mcp_server/server.py`)

   - Implement MCP server using Python MCP SDK
   - Register basic resources (read `AGENTS.md` files)
   - Register basic tools (passthrough mode)
   - WebSocket/SSE connection handling

2. **Database Setup** (`src/models/`, `src/config/database.py`)

   - SQLAlchemy models for users, audit logs
   - Alembic migrations
   - PostgreSQL connection pooling

3. **Audit Logging** (`src/core/audit.py`)

   - Log all MCP tool calls to database
   - Log all context requests
   - Timestamp, user_id, repo_id tracking

4. **Basic Authentication** (`src/services/auth_service.py`)

   - Simple API key auth for MVP (OIDC in Phase 3)
   - User identity resolution

5. **VCS Integration (Read-only)** (`src/services/vcs_service.py`)

   - GitHub App or PAT integration
   - Read repository files (especially `AGENTS.md`)
   - Cache file contents

6. **Gradio Dashboard (Basic)** (`src/dashboard/app.py`)

   - View audit logs
   - List connected repositories
   - Basic user management

**Key Files:**

- `src/mcp_server/server.py` - Main MCP server
- `src/models/audit.py` - Audit log model
- `src/dashboard/app.py` - Initial Gradio UI

### Phase 2: Context Standardizer

**Goal**: Solve Inheritance Cascade with server-side context compilation

**Components:**

1. **Context Compiler** (`src/core/context_compiler.py`)

   - Multi-source ingestion (global, repo, directory)
   - Deep merge algorithm with restrictive > permissive logic
   - Context optimization (token reduction)

2. **Policy Storage** (`src/models/policy.py`)

   - Database models for global/repo/directory policies
   - Policy versioning
   - Conflict detection

3. **Merge Algorithm** (`src/core/merge.py`)

   - Deterministic policy merging
   - Priority resolution (restrictive overrides)
   - Context fragment composition

4. **Enhanced Dashboard** (`src/dashboard/pages/policy_manager.py`)

   - Policy editor (YAML/JSON)
   - Drift detection visualization
   - Conflict resolution UI
   - Context preview

5. **Caching Layer** (`src/services/cache_service.py`)

   - Redis caching for compiled contexts
   - Cache invalidation on policy updates
   - TTL management

**Key Files:**

- `src/core/context_compiler.py` - Context resolution engine
- `src/core/merge.py` - Deep merge implementation
- `src/dashboard/pages/policy_manager.py` - Policy management UI

### Phase 3: Active Governor (GA)

**Goal**: Full enforcement with RBAC and tool firewall

**Components:**

1. **Tool Firewall** (`src/core/firewall.py`)

   - Intercept MCP tool calls before execution
   - Pattern matching (RegEx) for dangerous commands
   - Allowlist/blocklist evaluation
   - Human-in-the-loop approval workflow

2. **Policy Engine** (`src/core/policy_engine.py`)

   - Rule evaluation engine
   - Severity levels (CRITICAL, WARNING, INFO)
   - Action types (BLOCK, REQUIRE_APPROVAL, ALLOW)

3. **RBAC Implementation** (`src/core/rbac.py`)

   - Role-based context masking
   - Group-based policy application
   - Context redaction for contractors/junior devs

4. **OIDC/SAML Integration** (`src/services/auth_service.py`)

   - Replace API key auth with OIDC
   - Integration with Okta, Entra ID, Google Workspace
   - JWT token validation

5. **Advanced Dashboard** (`src/dashboard/pages/`)

   - Real-time firewall monitoring
   - Approval queue UI
   - Security incident dashboard
   - User role management
   - Policy testing sandbox
   - Generate on-the-fly markdown for a repo

6. **FastAPI REST API** (`src/api/`)

   - REST endpoints for dashboard backend
   - Policy CRUD operations
   - Approval workflow endpoints
   - Analytics endpoints

**Key Files:**

- `src/core/firewall.py` - Tool interception and blocking
- `src/core/policy_engine.py` - Policy evaluation
- `src/core/rbac.py` - Role-based access control
- `src/api/main.py` - REST API server

## Technical Implementation Details

### MCP Server Implementation

- Use `mcp` Python SDK for protocol compliance
- Implement `resources` capability for context delivery
- Implement `tools` capability with interception layer
- Support both WebSocket and SSE transports

### Policy Format

- YAML-based policy definitions (as shown in context.md)
- JSON schema validation
- Policy inheritance and override rules

### Database Schema

- `users` table: id, email, role, groups, created_at
- `repositories` table: id, vcs_type, repo_path, connected_at
- `policies` table: id, scope (global/repo/dir), content, priority
- `audit_logs` table: id, user_id, repo_id, action, tool_call, timestamp
- `approvals` table: id, request_id, approver_id, status, created_at

### Docker Setup

- Multi-container architecture:
  - `contextfabric-mcp`: MCP server
  - `contextfabric-api`: FastAPI backend
  - `contextfabric-dashboard`: Gradio UI
  - `postgres`: Database
  - `redis`: Cache
- Docker Compose for local development
- Environment variable configuration

## Development Workflow

1. **Phase 1 MVP**: Start with basic MCP server, database, and simple dashboard
2. **Incremental Build**: Add Phase 2 features after Phase 1 is stable
3. **Security Hardening**: Implement Phase 3 enforcement after Phase 2 validation
4. **Testing**: Unit tests for core logic, integration tests for MCP protocol
5. **Documentation**: API docs, deployment guides, policy authoring guide

### To-dos

- [ ] Initialize Python project structure with pyproject.toml, requirements.txt, and directory layout
- [x] Create SQLAlchemy models for users, repositories, policies, and audit_logs with Alembic migrations
- [x] Implement basic MCP server with resource/tool handlers and WebSocket support
- [x] Build GitHub/GitLab service to read repository files (AGENTS.md)
- [x] Implement audit logging service to record all tool calls and context requests
- [x] Create basic Gradio dashboard for viewing audit logs and repository list
- [x] Build context compiler with deep merge algorithm for multi-source policy resolution
- [x] Implement policy storage and versioning system with conflict detection
- [x] Add Redis caching layer for compiled contexts with invalidation logic
- [ ] Build Gradio policy management UI with editor, drift detection, and conflict resolution
- [x] Implement tool firewall with pattern matching, allowlist/blocklist, and interception
- [x] Build policy evaluation engine with severity levels and action types
- [x] Implement RBAC with role-based context masking and group-based policies
- [ ] Replace API key auth with OIDC/SAML integration for enterprise SSO
- [ ] Create FastAPI REST API for dashboard backend with policy CRUD and approval workflows
- [ ] Build advanced Gradio dashboard pages: firewall monitoring, approval queue, security incidents
- [ ] Create Dockerfiles and docker-compose.yml for multi-container deployment