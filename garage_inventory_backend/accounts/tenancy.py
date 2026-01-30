from rest_framework.exceptions import PermissionDenied


def get_garage_name(request) -> str:
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False):
        raise PermissionDenied("Authentication required.")

    profile = getattr(user, "profile", None)
    garage_name = (getattr(profile, "garage_name", "") or "").strip()
    if not garage_name:
        raise PermissionDenied("No garage assigned to this user.")
    return garage_name


def scope_queryset(qs, request):
    return qs.filter(garage_name=get_garage_name(request))