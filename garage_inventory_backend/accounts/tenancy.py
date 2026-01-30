from rest_framework.exceptions import PermissionDenied


def get_garage_name(request) -> str:
    """
    Single-garage mode:
    - still requires authentication
    - does NOT require profile.garage_name
    - returns "" (legacy field becomes unused)
    """
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False):
        raise PermissionDenied("Authentication required.")
    return ""


def scope_queryset(qs, request):
    """
    Single-garage mode: no per-garage filtering.
    """
    # still ensures user is authenticated
    _ = get_garage_name(request)
    return qs