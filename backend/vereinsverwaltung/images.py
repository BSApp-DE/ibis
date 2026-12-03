"""Prüfung und Normalisierung von Logo-Uploads (aus Bennu `wettkampf/api/_helpers.py`).

Der vom Client gesendete content_type und Dateiname sind frei wählbar. Erst ein erfolgreiches
Dekodieren mit Pillow bestätigt, dass es ein Bild ist; die Dateiendung wird immer aus dem
verifizierten Format abgeleitet (kein Endungs-Schmuggel wie `evil.html`).
SVG wird in Ibis nicht angenommen (Bennu rendert SVG per cairosvg; diese Abhängigkeit fehlt hier).
"""
import io
import warnings

from django.core.files.uploadedfile import InMemoryUploadedFile
from ninja.errors import HttpError

_MAX_PIXEL = 25_000_000
_RASTER_MAX_DIMENSION = 1000

_FORMAT_EXT = {'JPEG': '.jpg', 'WEBP': '.webp', 'GIF': '.gif', 'PNG': '.png'}
_FORMAT_CONTENT_TYPE = {
    'JPEG': 'image/jpeg', 'WEBP': 'image/webp', 'GIF': 'image/gif', 'PNG': 'image/png',
}


def _oeffne_bild(upload):
    """Öffnet das Bild lazy (nur Header) und lehnt Dekompressionsbomben ab."""
    from PIL import Image
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            img = Image.open(upload.file)
            width, height = img.size
    except Exception:
        raise HttpError(400, 'Datei ist kein gültiges Bild.')
    if width * height > _MAX_PIXEL:
        raise HttpError(400, 'Das Bild hat zu viele Pixel (maximal 25 Megapixel).')
    return img


def _target_format(original_format: str | None) -> str:
    """JPEG/WebP bleiben, alles andere wird WebP (klein, mit Alpha-Kanal)."""
    if original_format in ('JPEG', 'WEBP'):
        return original_format
    return 'WEBP'


def _base_name(upload) -> str:
    return upload.name.rsplit('.', 1)[0] if '.' in upload.name else upload.name


def _save_as(img, upload, target_format: str) -> InMemoryUploadedFile:
    buf = io.BytesIO()
    save_kwargs = {'quality': 90, 'method': 6} if target_format == 'WEBP' else {}
    if target_format == 'JPEG' and img.mode in ('RGBA', 'P'):
        img = img.convert('RGB')
    img.save(buf, format=target_format, **save_kwargs)
    size = buf.tell()
    buf.seek(0)
    name = f'{_base_name(upload)}{_FORMAT_EXT[target_format]}'
    return InMemoryUploadedFile(buf, 'logo', name, _FORMAT_CONTENT_TYPE[target_format], size, None)


def verify_raster_image(upload):
    """Verifiziert ein Raster-Bild, reduziert Animationen auf das erste Frame, skaliert auf
    max. 1000 px herunter und normalisiert Format/Endung. Rückgabewert verwenden."""
    from PIL import Image

    img = _oeffne_bild(upload)
    try:
        img.verify()
    except Exception:
        raise HttpError(400, 'Datei ist kein gültiges Bild.')
    upload.file.seek(0)
    img = _oeffne_bild(upload)

    if getattr(img, 'is_animated', False):
        frame = img.convert('RGBA') if img.mode not in ('RGB', 'RGBA') else img
        if max(frame.size) > _RASTER_MAX_DIMENSION:
            frame.thumbnail((_RASTER_MAX_DIMENSION, _RASTER_MAX_DIMENSION), Image.LANCZOS)
        return _save_as(frame, upload, 'WEBP')

    target = _target_format(img.format)
    if max(img.size) <= _RASTER_MAX_DIMENSION and img.format == target:
        upload.file.seek(0)
        upload.name = f'{_base_name(upload)}{_FORMAT_EXT[target]}'
        return upload
    if max(img.size) > _RASTER_MAX_DIMENSION:
        img.thumbnail((_RASTER_MAX_DIMENSION, _RASTER_MAX_DIMENSION), Image.LANCZOS)
    return _save_as(img, upload, target)
