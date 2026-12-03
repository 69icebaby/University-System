from django.db import migrations, models
from django.utils.translation import gettext_lazy as _


class Migration(migrations.Migration):

    dependencies = [
        ("notifications", "0002_delivery_and_distribution"),
    ]

    operations = [
        migrations.AlterField(
            model_name="notification",
            name="delivery_status",
            field=models.CharField(
                choices=[
                    ("pending", _("Pending")),
                    ("sending", _("Sending")),
                    ("sent", _("Sent")),
                    ("failed", _("Failed")),
                ],
                default="pending",
                max_length=10,
            ),
        ),
    ]
