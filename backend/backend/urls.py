from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, HttpResponse
from django.urls import path, re_path
from django.views.static import serve as media_serve

from backend.api import api


_SAFE_MEDIA_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}


def _guarded_media_serve(request, path, document_root=None):
    """Liefert nur Bilddateien aus MEDIA_ROOT aus (Vereinslogos), sonst 404."""
    from pathlib import Path

    from django.http import Http404

    if Path(path).suffix.lower() not in _SAFE_MEDIA_EXTENSIONS:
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
