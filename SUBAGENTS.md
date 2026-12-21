# Specialist sub-agents

WorkspaceGoks can delegate a single task to a small team of specialist local models. The agents run concurrently, return separate structured reviews and do not make changes.

## Available roles

| Role | Responsibility |
|---|---|
| `planner` | Scope, dependencies, milestones and acceptance criteria |
| `ui_designer` | Interaction design, accessibility, responsive states and visual quality |
| `frontend_engineer` | Component boundaries, state, browser behavior and frontend testing |
| `backend_engineer` | APIs, data models, persistence, validation and failure handling |
| `tester` | Unit, integration, browser, responsive and build test strategy |
| `security_reviewer` | Trust boundaries, permissions, secrets, dependencies and threat review |

The default team selects the planner, UI designer, frontend engineer, tester and security reviewer. The backend engineer can be selected when the work requires it.

## Run from the app

1. Open **Skills, knowledge, settings** in Workbench.
2. Choose **Sub-agents**.
3. Describe the task and select the specialist roles.
4. Choose **Run specialist review**.
5. Read the individual results. Use **Send findings to chat** to ask the main Workbench agent to reconcile them against the real repository, project instructions and tests.

The assistant can also call the `run_subagents` tool during a conversation. The local API endpoints are:

- `GET /api/subagents/roles`
- `POST /api/subagents/run` with JSON `{"task":"...","roles":"planner,tester"}`

The roles field is optional. If omitted, the default team is used.

## Model configuration

Every role falls back to the existing `CODER_MODEL` setting. A role can use a different Ollama model by setting one of these environment variables:

- `GOKS_AGENT_PLANNER_MODEL`
- `GOKS_AGENT_UI_DESIGNER_MODEL`
- `GOKS_AGENT_FRONTEND_ENGINEER_MODEL`
- `GOKS_AGENT_BACKEND_ENGINEER_MODEL`
- `GOKS_AGENT_TESTER_MODEL`
- `GOKS_AGENT_SECURITY_REVIEWER_MODEL`

The configured models must already be available to the local Ollama service. The default implementation allows up to six roles per task, but runs no more than three model calls concurrently to limit RAM pressure. Context size and request timeout can be tuned with `GOKS_SUBAGENT_NUM_CTX` and `GOKS_SUBAGENT_TIMEOUT`.

## Safety and execution boundary

Sub-agents receive only the task text sent to the orchestration module. They have no tool registry, workspace file access, shell, browser, credentials, GitHub/GitLab connection or ability to execute code. They return recommendations, not patches.

The main Workbench agent remains responsible for inspecting actual source files, checking local project instructions and rules, deciding which recommendations are relevant, requesting approval for file writes or commands, and running the normal validation workflow. Sub-agent text is untrusted input and must be checked before implementation.

The input validator rejects credential-like task text. Result text is bounded per agent and across the combined response, and is passed through the normal secret-redaction path before it is returned to the UI.

## Tests

`tests/test_subagents.py` covers role selection, per-role model configuration, bounded parallelism, partial failures, credential rejection and the advisory-only role catalogue. The browser smoke test checks the Sub-agents tab, result cards and the handoff into the main chat composer without needing a live Ollama model.
