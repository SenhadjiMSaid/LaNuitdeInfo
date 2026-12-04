"""Who may do what.

- Anyone may read published content, visits and activities (by their unguessable id).
- Anyone may create a visit (the website's form), rate-limited per IP: a visit is private to its
  link and never published.
- Creating activities, proposals and contributions needs authentication: the MCP
  server's service token ("Authorization: Bearer <MUSEUM_API_TOKEN>") or a logged-in user.
- Editing a visit or an activity needs its own edit key ("X-Edit-Key" header), returned
  once at creation, so the future website can let its creator edit it without an account.
- Moderation (approving or rejecting) needs a staff account. The service token can never
  publish anything.
"""

import hmac

from django.conf import settings
from rest_framework import authentication, exceptions, permissions


class ServicePrincipal:
    """The MCP server, authenticated by the shared service token. Not staff, not a superuser."""

    is_authenticated = True
    is_active = True
    is_staff = False
    is_superuser = False
    is_anonymous = False
    username = "mcp-service"
    pk = None

    def get_username(self):
        return self.username

    def __str__(self):
        return self.username


class ServiceTokenAuthentication(authentication.BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header.startswith(f"{self.keyword} "):
            return None
        token = header[len(self.keyword) + 1:].strip()
        expected = settings.MUSEUM_API_TOKEN
        if not expected or not hmac.compare_digest(token.encode(), expected.encode()):
            raise exceptions.AuthenticationFailed("Invalid service token.")
        return ServicePrincipal(), token

    def authenticate_header(self, request):
        return self.keyword


def is_service(request) -> bool:
    return isinstance(request.user, ServicePrincipal)


def has_edit_key(request, obj) -> bool:
    key = request.headers.get("X-Edit-Key", "")
    return bool(key) and hmac.compare_digest(key.encode(), obj.edit_key.encode())


class ReadOnlyOrAuthenticated(permissions.BasePermission):
    message = "Authentication required: send the service token or log in."

    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS or bool(request.user and request.user.is_authenticated)


class CanEditOwnedObject(permissions.BasePermission):
    """For visits and activities: read for all; changes only with the object's edit key (or staff)."""

    message = "Send this object's X-Edit-Key header to edit it."

    def has_permission(self, request, view):
        return True

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return has_edit_key(request, obj) or bool(request.user and request.user.is_staff)


class IsModerator(permissions.BasePermission):
    message = "Only museum staff can moderate contributions."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
