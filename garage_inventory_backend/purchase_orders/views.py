from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from accounts.permissions import IsManagerOrAdmin, ReadOnlyForStaffWriteForManagerAdmin  # <-- add
from accounts.tenancy import scope_queryset, get_garage_name  # <-- add
from inventory.models import InventoryItem
from stock_tracking.models import StockMovement
from suppliers.models import Supplier
from .models import PurchaseOrder, PurchaseOrderLine
from .serializers import PurchaseOrderSerializer


def _next_po_number(garage_name: str) -> str:
    year = timezone.localdate().year
    prefix = f"PO-{year}-"
    last = (
        PurchaseOrder.objects.filter(garage_name=garage_name, po_number__startswith=prefix)
        .order_by("-id")
        .first()
    )
    if not last:
        return f"{prefix}001"
    tail = str(last.po_number).replace(prefix, "")
    try:
        n = int(tail)
    except ValueError:
        n = last.id
    return f"{prefix}{str(n + 1).zfill(3)}"


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    serializer_class = PurchaseOrderSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["po_number", "supplier_name", "status", "items_summary", "notes"]
    filterset_fields = ["status", "supplier_name"]

    def get_queryset(self):
        return scope_queryset(
            PurchaseOrder.objects.all().prefetch_related("lines"),
            self.request,
        )

    def get_permissions(self):
        if getattr(self, "action", None) == "receive":
            return [IsManagerOrAdmin()]
        return [ReadOnlyForStaffWriteForManagerAdmin()]

    @transaction.atomic
    def perform_create(self, serializer):
        garage_name = get_garage_name(self.request)
        data = serializer.validated_data

        supplier_name = (data.get("supplier_name") or "").strip()
        supplier = Supplier.objects.filter(garage_name=garage_name, name=supplier_name).first() if supplier_name else None

        if not data.get("po_number"):
            serializer.save(
                garage_name=garage_name,
                po_number=_next_po_number(garage_name),
                supplier=supplier,
            )
            return

        serializer.save(garage_name=garage_name, supplier=supplier)

    @transaction.atomic
    def perform_update(self, serializer):
        garage_name = get_garage_name(self.request)
        data = serializer.validated_data
        supplier_name = (data.get("supplier_name") or "").strip()
        supplier = Supplier.objects.filter(garage_name=garage_name, name=supplier_name).first() if supplier_name else None
        serializer.save(supplier=supplier)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def receive(self, request, pk=None):
        po: PurchaseOrder = self.get_object()

        if po.status == PurchaseOrder.DELIVERED:
            return Response({"detail": "PO already delivered."}, status=status.HTTP_400_BAD_REQUEST)

        lines = list(po.lines.all())
        if not lines:
            return Response({"detail": "No line items to receive for this PO."}, status=status.HTTP_400_BAD_REQUEST)

        for ln in lines:
            item = ln.item
            if not item and ln.part_number:
                item = (
                    InventoryItem.objects.select_for_update()
                    .filter(garage_name=po.garage_name, part_number=ln.part_number)
                    .first()
                )
            if not item:
                continue

            add_qty = int(ln.qty or 0)
            if add_qty <= 0:
                continue

            item.qty = int(item.qty or 0) + add_qty
            item.save(update_fields=["qty", "updated_at"])

            StockMovement.objects.create(
                item=item,
                movement_type=StockMovement.RESTOCK,
                delta=add_qty,
                note=f"Received {po.po_number}",
            )

        po.status = PurchaseOrder.DELIVERED
        po.save(update_fields=["status", "updated_at"])

        return Response(self.get_serializer(po).data, status=status.HTTP_200_OK)
