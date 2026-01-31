from django.db import models, transaction
from django.db.models import F
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone  # <-- add this import

from accounts.permissions import ReadOnlyForStaffWriteForManagerAdmin, IsManagerOrAdmin
from inventory.models import InventoryItem
from .models import PurchaseOrder
from .serializers import PurchaseOrderSerializer

def _normalize_part_number(part_number):
    # Remove all whitespace and uppercase for matching
    return "".join(str(part_number or "").split()).upper()

class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.all().prefetch_related("lines")
    serializer_class = PurchaseOrderSerializer
    permission_classes = [ReadOnlyForStaffWriteForManagerAdmin]

    def get_permissions(self):
        if getattr(self, "action", None) == "receive":
            return [IsManagerOrAdmin()]
        return super().get_permissions()

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def receive(self, request, pk=None):
        po: PurchaseOrder = self.get_object()

        if po.status in (PurchaseOrder.DELIVERED, PurchaseOrder.CANCELED):
            return Response(
                {"detail": f"Cannot receive a PO in status '{po.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        lines = list(po.lines.all())
        if not lines:
            return Response(
                {"detail": "No line items to receive for this PO."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        missing = []
        for line in lines:
            qty = int(line.qty or 0)
            if qty <= 0:
                continue

            item = None

            # Prefer explicit FK link
            if line.item_id:
                item = InventoryItem.objects.select_for_update().filter(id=line.item_id).first()

            # Fall back to normalized part_number match
            if not item and line.part_number:
                norm_part = _normalize_part_number(line.part_number)
                item = (
                    InventoryItem.objects.select_for_update()
                    .annotate(norm_part=models.Func(
                        models.F('part_number'),
                        function='REPLACE', template="REPLACE(REPLACE(REPLACE(REPLACE(%(expressions)s, ' ', ''), '\t', ''), '\n', ''), '\r', '')"
                    ))
                    .filter(norm_part=norm_part.upper())
                    .first()
                )

            # If still not found, create a new InventoryItem
            if not item and line.part_number:
                # Set defaults for required fields as needed
                item = InventoryItem.objects.create(
                    part_number=_normalize_part_number(line.part_number),
                    name=line.item_name or line.part_number,
                    qty=0,  # will add below
                )

            if not item:
                missing.append(
                    {
                        "line_id": line.id,
                        "part_number": line.part_number,
                        "item_name": line.item_name,
                        "qty": qty,
                        "reason": "No part number provided; cannot create inventory item.",
                    }
                )
                continue

            # Add qty to inventory
            InventoryItem.objects.filter(id=item.id).update(qty=F("qty") + qty)

        if missing:
            return Response(
                {"detail": "Some lines could not be matched or created.", "missing": missing},
                status=status.HTTP_400_BAD_REQUEST,
            )

        po.status = PurchaseOrder.DELIVERED
        po.save(update_fields=["status", "updated_at"])

        return Response(self.get_serializer(po).data, status=status.HTTP_200_OK)
