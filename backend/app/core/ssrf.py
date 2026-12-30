"""SSRF protection: strict outbound URL and resolved IP validation."""

from __future__ import annotations

import ipaddress
import socket
from typing import Optional
from urllib.parse import urlparse


class SSRFBlockedError(ValueError):
    """Raised when a URL resolves to a forbidden network destination."""


_BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "instance-data",
    "169.254.169.254",
    "fd00:ec2::254",
}

_ALLOWED_SCHEMES = {"http", "https"}


def _is_ip_forbidden(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_external_url(
    url: str,
    *,
    allow_resolve_failure: bool = False,
    custom_resolver=None,
) -> str:
    """Validate that URL uses http/https and does not target private/internal/metadata hosts.

    Returns the cleaned URL string if safe, otherwise raises SSRFBlockedError.
    """
    if not url or not isinstance(url, str):
        raise SSRFBlockedError("URL must be a non-empty string.")

    cleaned = url.strip()
    if any(ch in cleaned for ch in ("\r", "\n", "\x00")):
        raise SSRFBlockedError("URL contains invalid control characters.")

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in _ALLOWED_SCHEMES:
        raise SSRFBlockedError(
            f"Blocked URL scheme '{parsed.scheme}'. Only http and https are allowed."
        )

    if parsed.username or parsed.password:
        raise SSRFBlockedError("URLs containing embedded credentials are not allowed.")

    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        raise SSRFBlockedError("URL must include a valid hostname.")

    if hostname in _BLOCKED_HOSTNAMES or hostname.endswith(".internal") or hostname.endswith(".local"):
        raise SSRFBlockedError(f"Host '{hostname}' is blocked by SSRF policy.")

    # Direct IP literal check
    try:
        literal_ip = ipaddress.ip_address(hostname)
    except ValueError:
        literal_ip = None

    if literal_ip is not None:
        if _is_ip_forbidden(literal_ip):
            raise SSRFBlockedError(
                f"IP address '{literal_ip}' is blocked (private, loopback, link-local, or reserved)."
            )
        return cleaned

    # Reject obfuscated integer/hex IP forms (e.g., 2130706433 or 0x7f000001)
    if hostname.isdigit() or hostname.startswith("0x"):
        raise SSRFBlockedError("Numeric/hex IP host representations are blocked.")

    # DNS resolution check
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    resolver = custom_resolver or socket.getaddrinfo
    try:
        infos = resolver(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        if allow_resolve_failure:
            return cleaned
        raise SSRFBlockedError(f"Could not resolve hostname '{hostname}': {exc}") from exc

    if not infos:
        if allow_resolve_failure:
            return cleaned
        raise SSRFBlockedError(f"Hostname '{hostname}' did not resolve to any address.")

    for info in infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        raw_ip = sockaddr[0]
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError:
            continue
        if _is_ip_forbidden(ip):
            raise SSRFBlockedError(
                f"Hostname '{hostname}' resolves to forbidden IP '{ip}'."
            )

    return cleaned


def is_safe_public_url(url: Optional[str]) -> bool:
    """Lightweight syntactic check safe for rendering/storing external links."""
    if not url:
        return False
    try:
        validate_external_url(url, allow_resolve_failure=True)
        return True
    except SSRFBlockedError:
        return False
