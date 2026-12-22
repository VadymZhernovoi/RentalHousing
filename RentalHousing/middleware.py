from django.utils.deprecation import MiddlewareMixin
from django.http import HttpRequest, HttpResponse
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.exceptions import TokenError

from apps.users.cookies import clear_jwt_cookies, set_jwt_cookie


class CsrfBypassForApi(MiddlewareMixin):
    """
    Middleware, disabling CSRF validation for API routes.
    """
    def process_request(self, request: HttpRequest) -> None:
        """
        If the requested path starts with `/api/`, skip CSRF validation.
        """
        if request.path.startswith(("/api/", )):
            setattr(request, "_dont_enforce_csrf_checks", True)


class JWTAuthenticationMiddleware(MiddlewareMixin):
    """Pass JWT cookies to DRF and renew the access cookie when needed."""

    def process_request(self, request: HttpRequest) -> None:
        access_token = request.COOKIES.get("access_token")
        refresh_token = request.COOKIES.get("refresh_token")
        if not (access_token or refresh_token):
            return

        if access_token:
            try:
                AccessToken(access_token)  # checks the signature and expiry
            except TokenError:
                pass
            else:
                request.META["HTTP_AUTHORIZATION"] = f"Bearer {access_token}"
                return

        if refresh_token:
            try:
                new_access_token = RefreshToken(refresh_token).access_token
            except TokenError:
                pass
            else:
                request.META["HTTP_AUTHORIZATION"] = f"Bearer {new_access_token}"
                request._new_access_token = new_access_token
                return

        request._clear_jwt_cookies = True

    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        # A login, registration or logout takes precedence over the incoming cookies.
        if "access_token" in response.cookies or "refresh_token" in response.cookies:
            return response

        if getattr(request, "_clear_jwt_cookies", False):
            clear_jwt_cookies(response)
        elif hasattr(request, "_new_access_token"):
            set_jwt_cookie(response, "access_token", request._new_access_token)
        return response
