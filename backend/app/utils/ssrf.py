"""SSRF-hardened URL validation and bounded HTTP fetching."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings
from app.core.exceptions import ExternalFetchError, UnsafeURLError

_BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "metadata.google.internal",
        "169.254.169.254",
    }
)


def _is_ip_disallowed(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_external_url(url: str, *, allow_private: bool = False) -> str:
    """Validate that a URL uses http(s) and resolves only to public global IPs."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in {"http", "https"}:
        raise UnsafeURLError(f"URL scheme '{parsed.scheme}' is not permitted; use http or https.")
    if not parsed.hostname:
        raise UnsafeURLError("URL must contain a valid hostname.")
    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs with embedded credentials are not permitted.")

    hostname = parsed.hostname.lower().rstrip(".")
    if not allow_private and hostname in _BLOCKED_HOSTNAMES:
        raise UnsafeURLError(f"Host '{hostname}' is blocked for security reasons.")

    if allow_private:
        return parsed.geturl()

    # Reject literal IP addresses that are private/internal.
    try:
        literal_ip = ipaddress.ip_address(hostname)
        if _is_ip_disallowed(literal_ip):
            raise UnsafeURLError(f"Destination IP '{literal_ip}' is not publicly routable.")
        return parsed.geturl()
    except ValueError:
        pass

    # Resolve hostname and verify all returned addresses are public.
    try:
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise ExternalFetchError(f"Could not resolve hostname '{hostname}': {exc}", retryable=True) from exc

    if not infos:
        raise UnsafeURLError(f"Hostname '{hostname}' did not resolve to any address.")

    for info in infos:
        sockaddr = info[4]
        ip_str = sockaddr[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError as exc:
            raise UnsafeURLError(f"Unparseable resolved IP for '{hostname}'.") from exc
        if _is_ip_disallowed(ip_obj):
            raise UnsafeURLError(f"Hostname '{hostname}' resolves to blocked internal IP {ip_obj}.")

    return parsed.geturl()


async def safe_http_get(
    url: str,
    *,
    timeout_seconds: float | None = None,
    max_bytes: int | None = None,
    max_redirects: int = 3,
    headers: dict[str, str] | None = None,
) -> tuple[str, str, str]:
    """Fetch a public HTTP(S) URL with SSRF checks on every redirect hop and byte caps.

    Returns (final_url, content_type, body_text).
    """
    settings = get_settings()
    timeout = timeout_seconds or settings.http_fetch_timeout_seconds
    byte_cap = max_bytes or settings.max_evidence_bytes
    current_url = validate_external_url(url, allow_private=settings.allow_private_fetch_in_tests)
    req_headers = {
        "User-Agent": f"DubLoopBot/{settings.app_version} (+https://github.com/dubloop/dubloop)",
        "Accept": "text/html,application/json,application/xml,text/plain;q=0.9,*/*;q=0.1",
    }
    if headers:
        req_headers.update(headers)

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(timeout),
        follow_redirects=False,
        headers=req_headers,
    ) as client:
        for _ in range(max_redirects + 1):
            try:
                async with client.stream("GET", current_url) as resp:
                    if resp.status_code in {301, 302, 303, 307, 308}:
                        location = resp.headers.get("location")
                        if not location:
                            raise ExternalFetchError("Redirect response missing Location header.", retryable=False)
                        next_url = urljoin(current_url, location)
                        current_url = validate_external_url(
                            next_url, allow_private=settings.allow_private_fetch_in_tests
                        )
                        continue
                    resp.raise_for_status()
                    content_type = resp.headers.get("content-type", "")
                    chunks: list[bytes] = []
                    total = 0
                    async for chunk in resp.aiter_bytes():
                        total += len(chunk)
                        if total > byte_cap:
                            remaining = byte_cap - (total - len(chunk))
                            if remaining > 0:
                                chunks.append(chunk[:remaining])
                            break
                        chunks.append(chunk)
                    raw = b"".join(chunks)
                    encoding = resp.encoding or "utf-8"
                    return current_url, content_type, raw.decode(encoding, errors="replace")
            except (UnsafeURLError, ExternalFetchError):
                raise
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                raise ExternalFetchError(
                    f"HTTP {status} fetching {current_url}", retryable=status >= 500 or status == 429
                ) from exc
            except httpx.HTTPError as exc:
                raise ExternalFetchError(f"Network error fetching {current_url}: {exc}", retryable=True) from exc

    raise ExternalFetchError(f"Exceeded maximum redirects ({max_redirects}) for {url}", retryable=False)
