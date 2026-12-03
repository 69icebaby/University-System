from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("courses", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="coursecategory",
            name="name_ru",
            field=models.CharField(
                max_length=100, blank=True
            ),
        ),
        migrations.AddField(
            model_name="coursecategory",
            name="name_kk",
            field=models.CharField(
                max_length=100, blank=True
            ),
        ),
        migrations.AddField(
            model_name="coursecategory",
            name="description_ru",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="coursecategory",
            name="description_kk",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="course",
            name="title_ru",
            field=models.CharField(
                max_length=200, blank=True
            ),
        ),
        migrations.AddField(
            model_name="course",
            name="title_kk",
            field=models.CharField(
                max_length=200, blank=True
            ),
        ),
        migrations.AddField(
            model_name="course",
            name="description_ru",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="course",
            name="description_kk",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="coursematerial",
            name="title_ru",
            field=models.CharField(
                max_length=200, blank=True
            ),
        ),
        migrations.AddField(
            model_name="coursematerial",
            name="title_kk",
            field=models.CharField(
                max_length=200, blank=True
            ),
        ),
        migrations.AddField(
            model_name="coursematerial",
            name="description_ru",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="coursematerial",
            name="description_kk",
            field=models.TextField(blank=True),
        ),
    ]