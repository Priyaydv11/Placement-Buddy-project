import logging
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import RequestDataTooBig
from django.http import HttpResponse, JsonResponse

logger = logging.getLogger(__name__)


def _is_allowed_origin(origin: str) -> bool:
    if not origin:
        return False
    if origin in settings.CORS_ALLOWED_ORIGINS:
        return True
    if settings.DEBUG:
        host = urlparse(origin).hostname or ""
        if host in {"localhost", "127.0.0.1", "::1"} or host.startswith(("192.168.", "10.")):
            return True
    return False


class SimpleCorsMiddleware:
    """Minimal CORS handling so the Next.js frontend can call the API."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get("Origin", "")
        allowed = _is_allowed_origin(origin)
        if request.method == "OPTIONS" and request.headers.get("Access-Control-Request-Method"):
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)
        if allowed:
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Credentials"] = "true"
            response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response["Access-Control-Allow-Headers"] = request.headers.get(
                "Access-Control-Request-Headers", "authorization, content-type"
            )
            response["Vary"] = "Origin"
        return response


class JsonErrorMiddleware:
    """Turn unexpected errors into JSON `{"detail": ...}` so the frontend can show them.

    Sits inside SimpleCorsMiddleware, so error responses still carry CORS headers
    (otherwise the browser reports a confusing CORS error instead of the real one).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        from pymongo.errors import PyMongoError

        if isinstance(exception, RequestDataTooBig):
            return JsonResponse({"detail": "Maximum file size is 8 MB"}, status=413)
        if isinstance(exception, PyMongoError):
            logger.error("MongoDB error on %s %s: %s", request.method, request.path, exception)
            return JsonResponse(
                {"detail": "Cannot reach MongoDB. Start MongoDB and check MONGODB_URI in backend/.env"},
                status=503,
            )
        logger.exception("Unhandled error on %s %s", request.method, request.path)
        return JsonResponse({"detail": "Internal server error"}, status=500)
