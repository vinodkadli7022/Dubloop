# Security Policy

## Reporting a Vulnerability
Do not open public issues for suspected security vulnerabilities. Report issues privately to the repository maintainers with reproduction steps and affected endpoints/versions.

## Key Security Controls
- **Authentication**: Argon2id password hashing, expiring JWT access tokens, SHA-256 hashed refresh tokens stored in PostgreSQL with rotation and revocation, HTTP-only `SameSite=Lax` cookies with CSRF double-submit verification for cookie-authenticated mutations.
- **Authorization**: Server-side role enforcement (`player` vs `operator`) on all `/studio/*` endpoints.
- **AI Safety**: LLM output is validated against strict Pydantic discriminated union schemas. No AI-generated HTML/JavaScript is ever executed.
- **Prompt Injection Defense**: Retrieved external evidence is framed explicitly as untrusted data and truncated to strict byte/character budgets.
- **SSRF Protection**: Trend/evidence URL fetching restricts schemes to `http`/`https`, resolves DNS and blocks private/loopback/link-local/reserved/multicast IPv4 and IPv6 addresses, re-validates every redirect hop, enforces timeouts and byte limits.
- **Secrets**: Credentials are read exclusively from environment variables and never exposed to frontend bundles or logged.

## Known Limitations
See [docs/security.md](docs/security.md) for the full threat model, production configuration guards, and operational assumptions.
