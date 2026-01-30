from django.db import transaction
from django.db.models import Q, F
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsManagerOrAdmin
from inventory.models import InventoryItem
from .models import StockMovement


def _compute_status(qty: int, min_stock: int) -> str:
    # You can tweak these rules any time
    if qty <= min_stock:
        return "Critical"
    if qty <= (min_stock * 2 if min_stock else 0):
        return "Low"
    return "Healthy"


def _target_for_item(item: InventoryItem) -> int:
    st = getattr(item, "stock_target", None)
    target = getattr(st, "target_stock", None)
    if target is None or target <= 0:
        return 100
    return int(target)


def _last_restocked_date(item: InventoryItem):
    last = (
        item.stock_movements.filter(movement_type=StockMovement.RESTOCK, delta__gt=0)
        .order_by("-created_at")
        .first()
    )
    return last.created_at if last else item.updated_at


def _item_row(item: InventoryItem) -> dict:
    target = _target_for_item(item)
    qty = int(item.qty or 0)
    min_stock = int(item.min_stock or 0)

    percent = int(round((qty / target) * 100)) if target > 0 else 0
    percent = max(0, min(100, percent))

    status_label = _compute_status(qty, min_stock)
    last_dt = _last_restocked_date(item)

    return {
        "id": item.id,
        "part": item.part_number,
        "name": item.name,
        "category": item.category or "",
        "stock": f"{qty} / {target}",
        "min": min_stock,
        "percent": percent,
        "status": status_label,
        "date": last_dt.strftime("%m/%d/%Y") if last_dt else None,
        "qty": qty,
        "target_stock": target,
        "min_stock": min_stock,
        "last_restocked_at": last_dt.isoformat() if last_dt else None,
        "supplier": item.supplier.name if getattr(item, "supplier_id", None) else (getattr(item, "supplier_name", "") or ""),
    }


def _critical_row(item: InventoryItem) -> dict:
    """
    Shape matches frontend CriticalStock.jsx:
      { name, code, category, current, required }
    'required' uses target_stock (or default 100) so it aligns with your UI examples.
    """
    target = _target_for_item(item)
    qty = int(item.qty or 0)
    return {
        "id": item.id,
        "name": item.name,
        "code": item.part_number,
        "category": item.category or "",
        "current": qty,
        "required": target,
        "shortage": max(0, target - qty),
    }


class StockTrackingOverview(APIView):
    """
    GET /api/stock-tracking/overview/
    Returns counts used by the 3 stat cards.
    """
    def get(self, request):
        qs = InventoryItem.objects.all().select_related("stock_target")

        critical = low = healthy = 0
        for it in qs:
            s = _compute_status(int(it.qty or 0), int(it.min_stock or 0))
            if s == "Critical":
                critical += 1
            elif s == "Low":
                low += 1
            else:
                healthy += 1

        return Response({"critical": critical, "low": low, "healthy": healthy}, status=status.HTTP_200_OK)


class StockTrackingItems(APIView):
    """
    GET /api/stock-tracking/items/?search=&category=&status=
    Returns table rows for the stock tracking page.
    """
    def get(self, request):
        qs = InventoryItem.objects.all().select_related("stock_target", "supplier")

        search = (request.GET.get("search") or "").strip()
        category = (request.GET.get("category") or "").strip()
        status_filter = (request.GET.get("status") or "").strip()  # Critical/Low/Healthy

        if category:
            qs = qs.filter(category=category)

        if search:
            qs = qs.filter(
                Q(part_number__icontains=search)
                | Q(name__icontains=search)
                | Q(category__icontains=search)
                | Q(location__icontains=search)
                | Q(supplier__name__icontains=search)
                | Q(supplier_name__icontains=search)
            )

        rows = [_item_row(it) for it in qs]

        if status_filter:
            rows = [r for r in rows if r.get("status") == status_filter]

        return Response(rows, status=status.HTTP_200_OK)


class CriticalStockItems(APIView):
    """
    GET /api/stock-tracking/critical/?limit=10
    Returns items where qty <= min_stock, sorted by worst shortage first.
    """
    def get(self, request):
        try:
            limit = int(request.GET.get("limit", 10))
        except (TypeError, ValueError):
            limit = 10
        limit = max(1, min(100, limit))

        qs = (
            InventoryItem.objects.all()
            .select_related("stock_target")
            .filter(qty__lte=F("min_stock"))
        )

        # Sort by (min_stock - qty) desc, then qty asc (most urgent first)
        items = list(qs)
        items.sort(key=lambda it: (int(it.min_stock or 0) - int(it.qty or 0), -(int(it.qty or 0))), reverse=True)

        return Response([_critical_row(it) for it in items[:limit]], status=status.HTTP_200_OK)


class RestockItem(APIView):
    """
    POST /api/stock-tracking/items/<id>/restock/
    Body: { "qty": 10, "note": "PO-123" }
    - Increases InventoryItem.qty
    - Creates StockMovement row
    """
    @transaction.atomic
    def post(self, request, pk: int):
        if not IsManagerOrAdmin().has_permission(request, self):
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)

        item = get_object_or_404(InventoryItem.objects.select_for_update(), pk=pk)

        try:
            qty = int(request.data.get("qty", 0))
        except (TypeError, ValueError):
            return Response({"detail": "qty must be an integer"}, status=status.HTTP_400_BAD_REQUEST)

        if qty <= 0:
            return Response({"detail": "qty must be > 0"}, status=status.HTTP_400_BAD_REQUEST)

        note = (request.data.get("note") or "").strip()

        item.qty = int(item.qty or 0) + qty
        item.save(update_fields=["qty", "updated_at"])

        StockMovement.objects.create(
            item=item,
            movement_type=StockMovement.RESTOCK,
            delta=qty,
            note=note,
        )

        return Response({"detail": "Restocked."}, status=status.HTTP_200_OK)
