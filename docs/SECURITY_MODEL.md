# DubLoop — Security Model & Known Limitations

## Implemented Controls
- **Passwords**: Argon2id hashing (`argon2-cffi`).
- **Tokens**: Short-lived HS256 JWT access tokens + rotated SHA-256 hashed refresh tokens stored in PostgreSQL with revocation.
- **Browser CSRF**: Cookie-authenticated mutations require `X-CSRF-Token` verified via constant-time HMAC against `dubloop_csrf_token`.
- **RBAC**: Self-registration always assigns `player`. All `/studio/*` reads and mutations require `operator` server-side.
- **Gameplay Integrity**: Correct answers are stripped by `strip_answers_for_player()` before delivery; scoring executes exclusively server-side.
- **SSRF Defense**: `validate_external_url()` & `safe_http_get()` restrict schemes to `http`/`https`, reject embedded credentials, resolve DNS to block private/loopback/link-local/reserved/multicast IPv4/IPv6 ranges, re-validate every redirect hop, enforce timeouts and byte caps.
- **AI Safety**: Untrusted evidence framing, strict Pydantic discriminated schemas, zero `eval`/JS execution, PII/XSS/prompt-injection checks.
- **Headers & Limits**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, request body cap (2 MiB), sliding-window rate limits.

## Known Limitations
- DNS-rebinding TOCTOU between `getaddrinfo` and `httpx` connection could still occur in high-adversarial deployments; pin resolved IPs or route outbound fetches through an egress proxy in production.
- Deterministic heuristic factuality checking detects negation/year/entity conflicts against provided excerpts; nuanced multi-hop claims require an NLI model or verified LLM judge + human review.
