import hashlib

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache


class BearerTokenMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if header.startswith("Bearer "):
            digest = hashlib.sha256(header[7:].strip().encode()).hexdigest()
            user_id = cache.get("auth:token:" + digest)
            if user_id:
                request.user = get_user_model().objects.filter(pk=user_id, is_active=True).first() or AnonymousUser()
        return self.get_response(request)
