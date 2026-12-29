# Security Model & Known Limitations

## Implemented Controls

- **Passwords:** Argon2id hashing (`argon2-cffi`). Development quick-fill logins on `/auth/login` are automatically hidden when `ENVIRONMENT=production` (or if environment detection fails).
- **Sessions & Tokens:** Short-lived HS256 JWT access tokens plus rotated SHA-256 hashed refresh tokens stored in PostgreSQL with revocation. Re-presenting a revoked refresh token triggers reuse detection and revokes all active refresh tokens for that user (`HTTP 401`).
- **Browser CSRF:** Cookie-authenticated mutations require header `X-CSRF-Token` verified via constant-time HMAC against `dubloop_csrf_token`.
- **Production Configuration Guard:** Refuses startup in `ENVIRONMENT=production` if `JWT_SECRET_KEY`/`CSRF_SECRET_KEY` are weak, placeholder, or identical, if `COOKIE_SECURE=false`, if `DEBUG=true`, or if `ALLOW_PRIVATE_FETCH_IN_TESTS=true`. Refuses silent fallback to `fixture` when `LLM_PROVIDER` is `groq` or `gemini` without a key.
- **RBAC:** Self-registration always assigns `player`. All `/studio/*` reads and mutations require `operator` server-side.
- **Gameplay Integrity:** Correct answers are stripped by `strip_answers_for_player()` before delivery; scoring executes exclusively server-side.
- **SSRF Defense:** `validate_external_url()` and `safe_http_get()` restrict schemes to `http`/`https`, reject embedded credentials, resolve DNS to block private/loopback/link-local/reserved/multicast IPv4 and IPv6 addresses, re-validate every redirect hop, and enforce timeouts and byte caps.
- **AI Safety & Prompt Injection:** Retrieved evidence is truncated and framed as untrusted data. Model output is validated against strict Pydantic discriminated union schemas. No AI-generated HTML/JavaScript is ever executed.
- **Budgets, Headers & Rate Limits:** `DAILY_GENERATION_BUDGET`, `PER_JOB_MAX_TOKENS`, 2 MiB request body cap, sliding-window rate limits, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and HSTS (`frontend/vercel.json`).

## Known Limitations

- DNS-rebinding TOCTOU between `getaddrinfo` and outbound connection could occur in highly adversarial environments; pin resolved IPs or route fetches through an egress proxy if untrusted URL submission is opened beyond operators.
- Deterministic heuristic factuality checking detects explicit negation, year, and entity mismatches against cited excerpts; nuanced multi-hop paraphrases require an NLI model or secondary LLM judge with human review.

## Vulnerability Reporting

Do not open public issues for suspected security vulnerabilities. Report issues privately to the repository maintainers with reproduction steps and affected endpoints.
