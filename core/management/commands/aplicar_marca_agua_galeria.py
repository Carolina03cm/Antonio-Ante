from django.core.management.base import BaseCommand, CommandError

from core.image_optimization import add_institutional_watermark
from core.models import FotoGaleria


class Command(BaseCommand):
    help = 'Aplica permanentemente el logo institucional a las fotos anteriores de la galería.'

    def handle(self, *args, **options):
        pendientes = FotoGaleria.objects.filter(marca_agua_aplicada=False).exclude(imagen='')
        total = pendientes.count()
        procesadas = 0

        for foto in pendientes.iterator():
            nombre_anterior = foto.imagen.name
            try:
                contenido = add_institutional_watermark(foto.imagen.file)
                foto.imagen.save(contenido.name, contenido, save=False)
                foto.marca_agua_aplicada = True
                foto.save(update_fields=['imagen', 'marca_agua_aplicada'])
                if nombre_anterior != foto.imagen.name:
                    foto.imagen.storage.delete(nombre_anterior)
                procesadas += 1
            except Exception as error:
                raise CommandError(
                    f'No se pudo marcar la foto {foto.pk} ({foto.titulo}): {error}'
                ) from error

            self.stdout.write(f'Foto marcada: {foto.titulo}')

        self.stdout.write(self.style.SUCCESS(
            f'Proceso terminado. {procesadas} de {total} fotos marcadas.'
        ))
