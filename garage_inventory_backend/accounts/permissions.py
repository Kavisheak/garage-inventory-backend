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

        return role in ("admin", "manager")


class StaffCanWriteNoDelete(BasePermission):
    """
    For Inventory:
    - staff/manager/admin can GET/POST/PUT/PATCH
    - DELETE only manager/admin
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False

        role = get_role(request)

        if request.method in SAFE_METHODS:
            return role in ("admin", "manager", "staff")

        if request.method == "DELETE":
            return role in ("admin", "manager")

        return role in ("admin", "manager", "staff")


class StaffCanCreateSalesUsageTransactions(BasePermission):
    """
    For recording customer sales / usage:
    - staff/manager/admin can GET/POST
    (If you later add DELETE here, keep it manager/admin only.)
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False

        role = get_role(request)

        if request.method in SAFE_METHODS:
            return role in ("admin", "manager", "staff")

        # allow staff to record sales/usage (POST/PUT/PATCH if used)
        return role in ("admin", "manager", "staff")


class IsManagerOrAdmin(BasePermission):
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return get_role(request) in ("admin", "manager")