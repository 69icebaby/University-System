from django.core.cache import cache
from django.utils import translation


class PreferredLanguageMiddleware:
    """Activate the signed-in user's cached EN/RU/KK preference per request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        language = None
        if user is not None and user.is_authenticated:
            key = f"user:{user.pk}:preferred_language"
            language = cache.get(key)
            if language not in {"en", "ru", "kk"}:
                language = user.preferred_language
                cache.set(key, language, timeout=3600)
        language = language or translation.get_language_from_request(request) or "en"
        if language.split("-")[0] not in {"en", "ru", "kk"}:
            language = "en"
        translation.activate(language)
        request.LANGUAGE_CODE = language
        response = self.get_response(request)
        translation.deactivate()
        return response
