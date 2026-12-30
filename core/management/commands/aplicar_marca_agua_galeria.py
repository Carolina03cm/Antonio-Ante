from django.core.management.base import BaseCommand, CommandError

from core.image_optimization import add_institutional_watermark
from core.models import FotoGaleria


class Command(BaseCommand):
    help = 'Aplica permanentemente el logo institucional a las fotos anteriores de la galería.'

    def handle(self, *args, **options):
        fotos = FotoGaleria.objects.exclude(imagen='')
        total = fotos.count()
        procesadas = 0
        ya_marcadas = 0

        for foto in fotos.iterator():
            if foto.marca_agua_aplicada:
                ya_marcadas += 1
                continue
            nombre_anterior = foto.imagen.name
            try:
                contenido = add_institutional_watermark(foto.imagen.file)
                foto.imagen.save(contenido.name, contenido, save=False)
                foto.save(update_fields=['imagen'])
                if nombre_anterior != foto.imagen.name:
                    foto.imagen.storage.delete(nombre_anterior)
                procesadas += 1
            except Exception as error:
                raise CommandError(
                    f'No se pudo marcar la foto {foto.pk} ({foto.titulo}): {error}'
                ) from error

            self.stdout.write(f'Foto marcada: {foto.titulo}')

        self.stdout.write(self.style.SUCCESS(
            f'Proceso terminado. {procesadas} fotos marcadas; {ya_marcadas} ya tenían marca.'
        ))
