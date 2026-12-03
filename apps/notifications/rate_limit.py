from functools import wraps
from typing import Callable, Literal

from django.core.cache import cache
from django.utils.translation import gettext_lazy as _
from rest_framework.response import Response
from rest_framework import status


RateLimitScope = Literal["user", "ip", "user_or_ip"]


def rate_limit(
    max_requests: int,
    period_seconds: int,
    scope: RateLimitScope,
) -> Callable:
    if max_requests < 1:
        raise ValueError("max_requests must be greater than zero")
    if period_seconds < 1:
        raise ValueError("period_seconds must be greater than zero")
    if scope not in {"user", "ip", "user_or_ip"}:
        raise ValueError("scope must be 'user', 'ip', or 'user_or_ip'")

    def decorator(view_method: Callable) -> Callable:
        @wraps(view_method)
        def wrapped(view, request, *args, **kwargs):
            user = request.user
            remote_ip = request.META.get("REMOTE_ADDR", "unknown")
            if scope == "ip":
                identity = f"ip:{remote_ip}"
            elif scope == "user":
                identity = (
                    f"user:{user.pk}"
                    if user and user.is_authenticated
                    else f"ip:{remote_ip}"
                )
            elif user and user.is_authenticated:
                identity = f"user:{user.pk}"
            else:
                identity = f"ip:{remote_ip}"

            key = (
                f"api-rate-limit:{view.__class__.__module__}:"
                f"{view.__class__.__name__}:{view_method.__name__}:{scope}:{identity}"
            )
            if cache.add(key, 1, timeout=period_seconds):
                request_count = 1
            else:
                try:
                    request_count = cache.incr(key)
                except ValueError:
                    cache.add(key, 1, timeout=period_seconds)
                    request_count = 1

            if request_count > max_requests:
                return Response(
                    {"detail": _("Request limit exceeded. Try again later.")},
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                    headers={"Retry-After": str(period_seconds)},
                )
            return view_method(view, request, *args, **kwargs)

        return wrapped

    return decorator
