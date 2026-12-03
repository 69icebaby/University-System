from django.db import models


class Course(models.Model):
    title = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)

    def __str__(self) -> str:
        return f"{self.code} - {self.title}"