"""Helpers for keeping uploaded photos small and web friendly."""

import os
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
from django import forms
from django.core.files.uploadedfile import InMemoryUploadedFile, UploadedFile


MAX_IMAGE_SIZE = (1600, 1600)
WEBP_QUALITY = 78
WATERMARK_PATH = Path(__file__).resolve().parent / 'static' / 'img' / 'logo_antonio_ante.jpg'


def optimize_uploaded_image(uploaded_file):
    """Return a resized WebP upload, falling back to the validated original."""
    if not isinstance(uploaded_file, UploadedFile):
        return uploaded_file

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as source:
            has_alpha = source.mode in ('RGBA', 'LA') or (
                source.mode == 'P' and 'transparency' in source.info
            )
            image = ImageOps.exif_transpose(source)
            image.thumbnail(MAX_IMAGE_SIZE, Image.Resampling.LANCZOS)
            image = image.convert('RGBA' if has_alpha else 'RGB')

            output = BytesIO()
            image.save(output, format='WEBP', quality=WEBP_QUALITY, method=6)
            optimized_size = output.getbuffer().nbytes
            if optimized_size >= uploaded_file.size:
                uploaded_file.seek(0)
                return uploaded_file
            output.seek(0)

        original_name = os.path.basename(uploaded_file.name)
        optimized_name = f"{os.path.splitext(original_name)[0]}.webp"
        return InMemoryUploadedFile(
            output,
            field_name=None,
            name=optimized_name,
            content_type='image/webp',
            size=optimized_size,
            charset=None,
        )
    except (OSError, ValueError):
        uploaded_file.seek(0)
        return uploaded_file


def add_institutional_watermark(uploaded_file):
    """Burn the school seal into a compressed, downloadable gallery image."""
    if not WATERMARK_PATH.is_file():
        raise forms.ValidationError('No se encontró el logo institucional para marcar la foto.')

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as source:
            image = ImageOps.exif_transpose(source).convert('RGBA')
            image.thumbnail(MAX_IMAGE_SIZE, Image.Resampling.LANCZOS)

        width, height = image.size
        short_side = min(width, height)
        mark_size = max(36, min(132, round(short_side * 0.13)))
        margin = max(12, round(short_side * 0.035))

        with Image.open(WATERMARK_PATH) as logo_source:
            logo = ImageOps.fit(
                logo_source.convert('RGBA'),
                (mark_size, mark_size),
                method=Image.Resampling.LANCZOS,
            )

        circle_mask = Image.new('L', (mark_size, mark_size), 0)
        ImageDraw.Draw(circle_mask).ellipse((1, 1, mark_size - 2, mark_size - 2), fill=238)
        logo.putalpha(circle_mask)

        x = width - mark_size - margin
        y = height - mark_size - margin
        badge = Image.new('RGBA', image.size, (0, 0, 0, 0))
        badge_draw = ImageDraw.Draw(badge)
        badge_draw.ellipse(
            (x - 3, y - 3, x + mark_size + 3, y + mark_size + 3),
            fill=(255, 255, 255, 225),
            outline=(255, 255, 255, 245),
            width=max(1, round(mark_size * 0.025)),
        )
        badge.alpha_composite(logo, (x, y))
        marked = Image.alpha_composite(image, badge)

        output = BytesIO()
        marked.save(output, format='WEBP', quality=82, method=6)
        output.seek(0)
        stem = os.path.splitext(os.path.basename(uploaded_file.name))[0]
        result = InMemoryUploadedFile(
            output,
            field_name=None,
            name=f'{stem}-marca-institucional.webp',
            content_type='image/webp',
            size=output.getbuffer().nbytes,
            charset=None,
        )
        result.watermark_applied = True
        return result
    except forms.ValidationError:
        raise
    except (OSError, ValueError) as error:
        uploaded_file.seek(0)
        raise forms.ValidationError(
            'No se pudo aplicar la marca de agua. Intenta seleccionar otra vez la foto.'
        ) from error
