"""Upload des Schießzettels (01, 3.3.2): Foto (JPEG/PNG/WebP) oder PDF-Scan, höchstens 10 MB.

Content-Type und Dateiname sind vom Client frei wählbar, daher:
- PDF: Signatur `%PDF-` prüfen.
- Bild: mit Pillow dekodieren (Schutz vor Dekompressionsbomben), nach EXIF drehen und **neu als JPEG speichern**.
  Dabei fallen alle Metadaten weg (z. B. GPS-Position aus Handyfotos). Lange Seite höchstens 2400 px.
iPhones wandeln HEIC beim Hochladen im Browser in der Regel selbst in JPEG um.
"""
import io
import warnings

from django.core.files.uploadedfile import InMemoryUploadedFile
from ninja.errors import HttpError

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 2400


def normalize_document(upload) -> tuple[InMemoryUploadedFile, str]:
    """Gibt (Datei zum Speichern, Content-Type) zurück oder wirft HttpError(400)."""
    if upload.size > MAX_BYTES:
        raise HttpError(400, 'Die Datei darf höchstens 10 MB groß sein.')
    head = upload.read(5)
    upload.seek(0)
    base = (upload.name or 'schiesszettel').rsplit('.', 1)[0][:100]
    if head == b'%PDF-':
        data = upload.read()
        return InMemoryUploadedFile(io.BytesIO(data), 'document', f'{base}.pdf', 'application/pdf', len(data), None), 'application/pdf'

    from PIL import Image, ImageOps
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            img = Image.open(upload.file)
            if img.format not in ('JPEG', 'PNG', 'WEBP'):
                raise ValueError(img.format)
            if img.size[0] * img.size[1] > MAX_PIXELS:
                raise HttpError(400, 'Das Bild hat zu viele Pixel.')
            img = ImageOps.exif_transpose(img)
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            if img.mode not in ('RGB', 'L'):
                img = img.convert('RGB')
    except HttpError:
        raise
    except Exception:
        raise HttpError(400, 'Bitte ein Foto (JPEG, PNG, WebP) oder eine PDF-Datei hochladen.')
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=85, optimize=True)  # ohne EXIF
    size = buf.tell()
    buf.seek(0)
    return InMemoryUploadedFile(buf, 'document', f'{base}.jpg', 'image/jpeg', size, None), 'image/jpeg'


def content_type_of(name: str) -> str:
    return 'application/pdf' if name.lower().endswith('.pdf') else 'image/jpeg'
