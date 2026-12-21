# Security Policy

## Security & Privacy Architecture in HETGPT

1. **API Keys & Secrets**:
   - Provider API keys and `WEBUI_SECRET_KEY` remain strictly server-side and are never exposed to frontend bundles or unauthenticated endpoints.
   - Set a strong 32+ byte `WEBUI_SECRET_KEY` and restrict `CORS_ALLOW_ORIGIN` to trusted origins in production.
2. **Authentication & Access Control**:
   - All `/api/v1/hetgpt/*` endpoints (except non-sensitive `/health` metadata) require authenticated users (`get_verified_user`).
   - Study sessions, documents, chats, comparison preferences, and prompt favorites enforce per-user ownership and access-control checks (`has_access_to_file`, `check_model_access`, `AccessGrants`).
3. **Input Validation & File Safety**:
   - Document Intelligence and Study Mode enforce file-type restrictions (`pdf`, `docx`, `txt`, `md`), path-agnostic file ID lookup via authenticated storage, and bounded context limits.
4. **Sanitization & XSS Protection**:
   - Rendered markdown and model descriptions are sanitized through `DOMPurify` + `marked`.
5. **Memory Privacy & Usage Accuracy**:
   - Enabling **Pause Memory** or **Private Conversation Mode** disables memory recall, built-in memory tools, and post-turn memory learning.
   - AI Usage cost metrics strictly reflect provider-reported billing fields and display **`Unavailable`** when cost metadata is absent.

## Reporting a Vulnerability

Please report security issues privately with reproduction steps, affected files or endpoints, and potential impact rather than opening public issues.
