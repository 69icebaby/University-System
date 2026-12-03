from functools import wraps

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone


def rate_limit(*, scope="user_or_ip", limit=60, period="minute"):
    if scope not in {"user", "ip", "user_or_ip"}:
        raise ValueError("scope must be user, ip or user_or_ip")
    if period not in {"second", "minute"} or limit < 1:
        raise ValueError("Use a positive limit and second/minute period")
    seconds = 1 if period == "second" else 60

    def decorate(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            user = getattr(request, "user", None)
            identity = f"u:{user.pk}" if user and user.is_authenticated else ""
            ip = request.META.get("REMOTE_ADDR", "unknown")
            if scope == "user" and not identity:
                return JsonResponse({"detail": "Authentication required."}, status=401)
            subject = identity if scope == "user" else (ip if scope == "ip" else identity or ip)
            window = int(timezone.now().timestamp()) // seconds
            key = f"ratelimit:accounts:{view.__name__}:{scope}:{subject}:{period}:{window}"
            try:
                count = cache.incr(key)
            except ValueError:
                cache.add(key, 1, timeout=seconds + 1)
                count = cache.get(key, 1)
            if count > limit:
                return JsonResponse({"detail": "Rate limit exceeded."}, status=429)
            return view(request, *args, **kwargs)
        return wrapped
    return decorate
