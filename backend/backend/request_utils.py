"""Hilfsfunktionen rund um Requests (aus Bennu `backend/request_utils.py`)."""
from django.conf import settings
from django.core.cache import cache


def get_client_ip(request) -> str:
    """Tatsächliche Client-IP für IP-basiertes Rate-Limiting.

    X-Forwarded-For wird von Reverse-Proxys nur angehängt; vertrauenswürdig ist allein der von
    rechts gezählte Abschnitt der eigenen Proxys. Der linkeste Wert ist frei vom Client wählbar.
    TRUSTED_PROXY_HOPS = Anzahl eigener Reverse-Proxys vor Django (Default 1).
    """
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    hops = settings.TRUSTED_PROXY_HOPS
    if forwarded and hops > 0:
        ips = [ip.strip() for ip in forwarded.split(',') if ip.strip()]
        if len(ips) >= hops:
            return ips[-hops]
    return request.META.get('REMOTE_ADDR', '0.0.0.0')


def rate_limit_exceeded(key: str, limit: int) -> bool:
    return cache.get(key, 0) >= limit


def rate_limit_record(key: str, window_seconds: int) -> None:
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window_seconds)
