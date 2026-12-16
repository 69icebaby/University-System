import hashlib
import time

from functools import wraps

from django.core.cache import cache
from rest_framework import status
from rest_framework.response import Response
from django.utils.translation import gettext as _


def rate_limit(scope="user_or_ip", limit=10, period=60):

    if scope not in ("user", "ip", "user_or_ip"):
        raise ValueError("Invalid rate limit scope")

    if limit <= 0 or period <= 0:
        raise ValueError("Limit and period must be positive")

    def decorator(func):

        @wraps(func)
        def wrapper(self, request, *args, **kwargs):

            user = request.user
            ip = request.META.get("REMOTE_ADDR", "unknown")

            if scope == "user":
                if not user.is_authenticated:
                    return Response(
                        {"detail": _("Authentication required.")},
                        status=status.HTTP_401_UNAUTHORIZED,
                    )

                identifier = f"user:{user.id}"

            elif scope == "ip":
                identifier = f"ip:{ip}"

            else:
                if user.is_authenticated:
                    identifier = f"user:{user.id}"
                else:
                    identifier = f"ip:{ip}"

            window = int(time.time()) // period

            raw_key = (
                f"{self.__class__.__name__}:"
                f"{func.__name__}:"
                f"{scope}:"
                f"{identifier}:"
                f"{window}"
            )

            key = "rate_limit:" + hashlib.sha256(
                raw_key.encode()
            ).hexdigest()

            if cache.add(key, 1, timeout=period + 1):
                count = 1
            else:
                count = cache.incr(key)

            if count > limit:
                retry_after = period - int(time.time()) % period

                return Response(
                    {
                        "detail": _("Too many requests."),
                        "retry_after": retry_after,
                    },
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                    headers={"Retry-After": str(retry_after)},
                )

            return func(self, request, *args, **kwargs)

        return wrapper

    return decorator