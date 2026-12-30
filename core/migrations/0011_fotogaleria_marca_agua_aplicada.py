# Kept in the migration history for databases that may already have applied it.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0010_alter_docentepersonal_foto_alter_fotogaleria_imagen_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='fotogaleria',
            name='marca_agua_aplicada',
            field=models.BooleanField(default=False, editable=False),
        ),
    ]
