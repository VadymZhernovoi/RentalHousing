from datetime import datetime, timezone

from django.conf import settings


def _jwt_cookie_options():
    return {
        "httponly": True,
        "secure": settings.SECURE_SET_COOKIE,
        "samesite": "Lax",
        "path": "/",
    }


def set_jwt_cookie(response, name, token):
    response.set_cookie(
        name,
        str(token),
        expires=datetime.fromtimestamp(token["exp"], tz=timezone.utc),
        **_jwt_cookie_options(),
    )


def clear_jwt_cookies(response):
    for name in ("access_token", "refresh_token"):
        response.set_cookie(name, "", max_age=0, **_jwt_cookie_options())
