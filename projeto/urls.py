from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", include("login.urls")),
    path("", include("contato.urls")),
    path("", include("app.urls")),
    # Arquivos enviados (imagens dos serviços) — também em produção
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
