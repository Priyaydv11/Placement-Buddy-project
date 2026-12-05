import json

from django.http import JsonResponse


def error(detail: str, status: int = 400) -> JsonResponse:
    # The frontend reads error.response.data.detail
    return JsonResponse({"detail": detail}, status=status)


def read_json(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None
