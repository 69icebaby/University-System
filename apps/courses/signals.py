from typing import Any
from django.db import transaction
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from apps.enrollments.models import Enrollment

from .models import Course, CourseMaterial, CourseCategory
from .cache import invalidate_courses_cache


@receiver(post_save, sender=Course)
@receiver(post_delete, sender=Course)
@receiver(post_save, sender=CourseCategory)
@receiver(post_delete, sender=CourseCategory)
@receiver(post_save, sender=CourseMaterial)
@receiver(post_delete, sender=CourseMaterial)
@receiver(post_save, sender=Enrollment)
@receiver(post_delete, sender=Enrollment)
def clear_courses_cache(sender: type, **kwargs: Any) -> None:
    transaction.on_commit(invalidate_courses_cache)
