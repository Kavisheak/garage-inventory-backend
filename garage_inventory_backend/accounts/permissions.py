from rest_framework.permissions import BasePermission, SAFE_METHODS


def get_role(request) -> str:
    u = getattr(request, "user", None)
    p = getattr(u, "profile", None)
    return str(getattr(p, "role", "staff") or "staff").lower()


class ReadOnlyForStaffWriteForManagerAdmin(BasePermission):
    """
    GET/HEAD/OPTIONS: staff/manager/admin
    POST/PATCH/PUT/DELETE: manager/admin
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False

        role = get_role(request)

        if request.method in SAFE_METHODS:
            return role in ("admin", "manager", "staff")

        # Write operations (including DELETE)
        return role in ("admin", "manager")


class IsManagerOrAdmin(BasePermission):
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return get_role(request) in ("admin", "manager")