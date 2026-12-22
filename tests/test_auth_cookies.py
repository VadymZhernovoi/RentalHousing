import pytest


USER_API = "/api/v1/user/"
TOKENS = ("access_token", "refresh_token")


def assert_cookie(response, name, secure, *, cleared=False):
    cookie = response.cookies[name]
    assert bool(cookie["secure"]) is secure
    assert cookie["httponly"]
    assert cookie["samesite"] == "Lax"
    assert cookie["path"] == "/"
    if cleared:
        assert cookie.value == ""
        assert int(cookie["max-age"]) == 0
    else:
        assert cookie.value
        assert int(cookie["max-age"]) > 0


@pytest.mark.django_db
@pytest.mark.parametrize("secure", [False, True], ids=["dev-http", "prod-https"])
def test_cookie_lifecycle(client, settings, secure):
    settings.SECURE_SSL_REDIRECT = secure
    settings.SECURE_SET_COOKIE = secure
    credentials = {"email": "renter@example.test", "password": "Guest-2026-Test!"}
    signup = dict(credentials, username="renter", role="renter", password2=credentials["password"])
    registered = client.post(USER_API + "register/", signup, secure=secure)
    assert registered.status_code == 201
    for name in TOKENS:
        assert_cookie(registered, name, secure)

    client.cookies.clear()
    logged_in = client.post(USER_API + "login/", credentials, secure=secure)
    assert logged_in.status_code == 200
    for name in TOKENS:
        assert_cookie(logged_in, name, secure)

    del client.cookies["access_token"]
    renewed = client.get(USER_API + "me/", secure=secure)
    assert renewed.status_code == 200
    assert renewed.json()["email"] == credentials["email"]
    assert_cookie(renewed, "access_token", secure)
    assert "refresh_token" not in renewed.cookies

    # Logout must win even if middleware has just renewed the access token.
    del client.cookies["access_token"]
    logged_out = client.post(USER_API + "logout/", secure=secure)
    assert logged_out.status_code == 204
    for name in TOKENS:
        assert_cookie(logged_out, name, secure, cleared=True)
    assert client.get(USER_API + "me/", secure=secure).status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize("invalid_cookie", TOKENS)
def test_invalid_cookie_is_expired_on_client(client, settings, invalid_cookie):
    settings.SECURE_SET_COOKIE = True
    client.cookies[invalid_cookie] = "invalid"
    response = client.get(USER_API + "me/", secure=True)
    assert response.status_code == 401
    for name in TOKENS:
        assert_cookie(response, name, secure=True, cleared=True)
