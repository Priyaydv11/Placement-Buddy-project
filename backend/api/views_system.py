from django.http import JsonResponse


def root(request):
    return JsonResponse({"message": "Placement Buddy API (Django + MongoDB) is running"})


def health(request):
    from .mongo import get_db

    try:
        get_db().command("ping")
        return JsonResponse({"status": "ok", "database": "connected"})
    except Exception as exc:  # noqa: BLE001
        return JsonResponse({"status": "error", "database": str(exc)}, status=503)
