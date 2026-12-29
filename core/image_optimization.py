"""Helpers for keeping uploaded photos small and web friendly."""

import os
from io import BytesIO

from PIL import Image, ImageOps
from django.core.files.uploadedfile import InMemoryUploadedFile, UploadedFile


MAX_IMAGE_SIZE = (1600, 1600)
WEBP_QUALITY = 78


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
