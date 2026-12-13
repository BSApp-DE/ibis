import posixpath
from pathlib import PurePosixPath

from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404, HttpResponse
from django.urls import path, re_path
from django.views.static import serve as media_serve

from backend.api import api


_PUBLIC_MEDIA_PREFIX = 'verein_logos/'
_SAFE_MEDIA_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}


def _guarded_media_serve(request, path, document_root=None):
    """Liefert nur Vereinslogos aus, sonst 404. Schießzettel und Ausschreibungen gibt es nur über die API."""
    path = posixpath.normpath(path)  # „verein_logos/../documents/x.jpg“ → „documents/x.jpg“
    if not path.startswith(_PUBLIC_MEDIA_PREFIX) or PurePosixPath(path).suffix.lower() not in _SAFE_MEDIA_EXTENSIONS:
        raise Http404
    return media_serve(request, path, document_root=document_root)


def spa_index(request):
    index_file = settings.FRONTEND_BUILD_DIR / 'index.html'
    if index_file.exists():
        return FileResponse(open(index_file, 'rb'), content_type='text/html')
    return HttpResponse('Frontend not built. Run: cd frontend && npm run build', status=503)


urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('api/', api.urls),
    re_path(r'^media/(?P<path>.+)$', _guarded_media_serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^.*$', spa_index),
]
