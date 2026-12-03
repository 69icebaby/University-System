import hashlib
import uuid

from django.core.cache import cache
from django.utils.translation import get_language


VERSION_KEY = "courses:cache_version"


def get_cache_version():
    version = cache.get(VERSION_KEY)

    if version is None:
        cache.add(
            VERSION_KEY,
            uuid.uuid4().hex,
            timeout=None,
        )

        version = cache.get(VERSION_KEY)

    return version


def invalidate_courses_cache():
    cache.set(
        VERSION_KEY,
        uuid.uuid4().hex,
        timeout=None,
    )


def get_list_cache_key(request, prefix):
    user = request.user
    language = get_language() or "en"

    raw_key = (
        f"{prefix}:"
        f"{get_cache_version()}:"
        f"{user.id}:"
        f"{getattr(user, 'role', '')}:"
        f"{user.is_superuser}:"
        f"{language}:"
        f"{request.build_absolute_uri()}"
    )

    return "courses:" + hashlib.sha256(
        raw_key.encode()
    ).hexdigest()