from django.conf import settings
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def cache_user_language(sender, instance, **kwargs):
    cache.set(f"user:{instance.pk}:preferred_language", instance.preferred_language, timeout=3600)


@receiver(post_delete, sender=settings.AUTH_USER_MODEL)
def clear_user_language(sender, instance, **kwargs):
    cache.delete(f"user:{instance.pk}:preferred_language")
