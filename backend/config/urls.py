import mimetypes

from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve

from django.conf import settings

# Windows sometimes maps .js to text/plain, which breaks the browser's module loader.
mimetypes.add_type("application/javascript", ".js", True)
mimetypes.add_type("text/css", ".css", True)

def api_status(request):
    return JsonResponse({"app": "AI Document Analyzer API", "status": "running",
                         "tip": "Run `npm run build` in /frontend and restart to serve the website from this address.",
                         "endpoints": ["/api/auth/", "/api/documents/", "/api/chat/", "/admin/"]})

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/documents/", include("analyzer.urls")),   # analysis routes first
    path("api/documents/", include("documents.urls")),
    path("api/chat/", include("chatbot.urls")),
]

# Single-server mode: if the React app has been built (frontend/dist), Django serves it too,
# so only one server has to be started and the site opens at http://localhost:8000
DIST = settings.BASE_DIR.parent / "frontend" / "dist"
if (DIST / "index.html").exists():
    def spa_index(request, *args, **kwargs):
        return HttpResponse((DIST / "index.html").read_text(encoding="utf-8"), content_type="text/html")
    urlpatterns += [
        re_path(r"^assets/(?P<path>.*)$", serve, {"document_root": DIST / "assets"}),
        re_path(r"^(?!api/|admin/).*$", spa_index),   # every other URL -> React router
    ]
else:
    urlpatterns += [path("", api_status)]
