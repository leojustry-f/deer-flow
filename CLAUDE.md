# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**DeerFlow** is an open-source "super agent harness" that orchestrates sub-agents, memory, and sandboxes to execute complex multi-step tasks. Built on LangGraph and LangChain, it provides a full-stack application with sandboxed execution, persistent memory, extensible skills/tools, and IM channel integrations.

**Architecture**:
- **Backend**: Python 3.12, LangGraph agent runtime, FastAPI Gateway, sandbox system, MCP integration
- **Frontend**: Next.js 16 + React 19 + TypeScript + pnpm
- **Services**: LangGraph Server (2024), Gateway API (8001), Frontend (3000), Nginx (2026), Provisioner (8002, optional)

**Key Capabilities**:
- Sub-agent delegation for task decomposition
- Sandbox execution (local, Docker, or Kubernetes via provisioner)
- Persistent memory across sessions
- Extensible skills system (Markdown-based capability modules)
- MCP server integration for custom tools
- IM channels (Feishu, Slack, Telegram, WeChat, WeCom)

## Runtime and Toolchain

**Required**:
- Node.js `>=22`
- pnpm `>=10`
- Python `>=3.12`
- `uv` (Python package manager)
- `nginx` (for unified local endpoint)
- Docker (for sandbox mode and Docker dev)

## Commands

### Full Application (from root)

```bash
make check           # Verify system requirements
make setup           # Interactive setup wizard (recommended for new users)
make install         # Install all dependencies (frontend + backend)
make dev             # Start all services (LangGraph + Gateway + Frontend + Nginx)
make dev-pro         # Gateway mode: agent runtime embedded in Gateway (experimental)
make stop            # Stop all services
make docker-start    # Docker development mode
make up              # Docker production mode
make down            # Stop Docker production
```

### Backend (from `backend/`)

```bash
make install         # Install backend dependencies (uv sync)
make dev             # Run LangGraph server only (port 2024)
make gateway         # Run Gateway API only (port 8001)
make test            # Run all backend tests (pytest)
make lint            # Lint with ruff
make format          # Format code with ruff
```

### Frontend (from `frontend/`)

```bash
pnpm install         # Install dependencies
pnpm dev             # Dev server (port 3000)
pnpm build           # Production build (requires BETTER_AUTH_SECRET)
pnpm lint            # ESLint
pnpm typecheck       # TypeScript check
pnpm test            # Run tests (Vitest)
```

## Project Structure

```
deer-flow/
├── Makefile                    # Root commands (check, install, dev, stop)
├── config.yaml                 # Main application configuration (gitignored)
├── config.example.yaml         # Configuration template
├── extensions_config.json      # MCP servers and skills configuration
├── backend/                    # Backend application
│   ├── Makefile               # Backend commands
│   ├── pyproject.toml         # Python dependencies (uv workspace)
│   ├── packages/
│   │   └── harness/           # deerflow-harness package (publishable)
│   │       └── deerflow/      # Core agent framework
│   │           ├── agents/    # LangGraph agent system
│   │           ├── sandbox/   # Sandbox execution
│   │           ├── subagents/ # Subagent delegation
│   │           ├── tools/     # Tool system
│   │           ├── mcp/       # MCP integration
│   │           ├── skills/    # Skills loading
│   │           ├── models/    # Model factory
│   │           └── community/ # Community tools (tavily, firecrawl, etc.)
│   ├── app/                   # Application layer
│   │   ├── gateway/           # FastAPI Gateway API
│   │   └── channels/          # IM platform integrations
│   └── tests/                 # Test suite
├── frontend/                   # Next.js frontend
│   └── src/
│       ├── app/               # Next.js routes
│       ├── components/        # UI components
│       └── core/              # Business logic (threads, API, artifacts)
└── skills/                     # Agent skills
    ├── public/                # Built-in skills
    └── custom/                # Custom skills (gitignored)
```

## Architecture Highlights

### Harness / App Split

- **Harness** (`packages/harness/deerflow/`): Publishable agent framework (`deerflow-harness`). Import as `deerflow.*`.
- **App** (`app/`): Application code. Import as `app.*`.
- **Rule**: App imports deerflow, but deerflow never imports app (enforced by `tests/test_harness_boundary.py`).

### Runtime Modes

| Mode | Command | Processes | Description |
|------|---------|-----------|-------------|
| Standard Dev | `make dev` | 4 | LangGraph + Gateway + Frontend + Nginx |
| Gateway Dev | `make dev-pro` | 3 | Gateway embeds agent runtime (no LangGraph server) |
| Docker Dev | `make docker-start` | Docker | Mode-aware from config.yaml |
| Docker Prod | `make up` | Docker | Production build |

### Middleware Chain (18 components)

Executed in order: ThreadData → Uploads → Sandbox → DanglingToolCall → LLMErrorHandling → Guardrail → SandboxAudit → ToolErrorHandling → Summarization → TodoList → TokenUsage → Title → Memory → ViewImage → DeferredToolFilter → SubagentLimit → LoopDetection → Clarification.

### Configuration

- **config.yaml**: Models, tools, sandbox, memory, channels (project root)
- **extensions_config.json**: MCP servers and skills state (project root)
- Config values starting with `$` are resolved as environment variables
- Config caching with mtime-based auto-reload (no restart needed for model changes)

## Development Workflow

### Pre-Commit Validation

```bash
# Backend changes
cd backend && make lint && make test

# Frontend changes
cd frontend && pnpm lint && pnpm typecheck

# Full validation
make dev  # Verify all services start
```

### TDD Requirement

**Every new feature or bug fix MUST include unit tests.**

```bash
# Run all tests
cd backend && make test

# Run specific test file
PYTHONPATH=. uv run pytest tests/test_<feature>.py -v
```

## Project Memory

**Project memory** is stored in `.claude/projects/<project-id>/memory/` and persists across sessions.

**Before troubleshooting**:
1. Check `memory/MEMORY.md` for similar issues or solutions
2. Review relevant memory files to avoid repeating past work

**After solving a problem**:
1. Create a memory file in `.claude/projects/<project-id>/memory/` with frontmatter:
   ```markdown
   ---
   name: <descriptive name>
   description: <one-line summary>
   type: project
   ---

   ## 问题背景
   <description of the problem>

   ## 解决方案
   <solution details>

   ## Why
   <root cause analysis>

   ## How to apply
   <when to use this solution>
   ```
2. Add an entry to `memory/MEMORY.md`: `- [<title>](<file>.md) — <brief hook>`

**Memory types**:
- `project`: Bug fixes, troubleshooting, environment-specific issues
- `reference`: External resources, links, tools
- `feedback`: User preferences, workflow guidance

## Key Documentation

- [README.md](README.md) - User guide and quick start
- [backend/CLAUDE.md](backend/CLAUDE.md) - Backend architecture and development
- [frontend/CLAUDE.md](frontend/CLAUDE.md) - Frontend architecture and development
- [backend/docs/CONFIGURATION.md](backend/docs/CONFIGURATION.md) - Configuration options
- [CONTRIBUTING.md](CONTRIBUTING.md) - Contribution guidelines

## Ports

| Service | Port |
|---------|------|
| Nginx (unified) | 2026 |
| LangGraph Server | 2024 |
| Gateway API | 8001 |
| Frontend | 3000 |
| Provisioner | 8002 |
