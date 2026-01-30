from datetime import timedelta

from django.db import transaction
from django.db.models import Sum, Avg, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated  # <-- add

from accounts.tenancy import get_garage_name
from accounts.permissions import IsManagerOrAdmin  # <-- add
from inventory.models import InventoryItem
from stock_tracking.models import StockMovement
from .models import SalesUsageTransaction
from .serializers import SalesUsageTransactionSerializer


def _next_txn_id(garage_name: str) -> str:
    last = SalesUsageTransaction.objects.filter(garage_name=garage_name).order_by("-id").first()
    if not last or not last.txn_id.startswith("TR-"):
        return "TR-001"
    try:
        n = int(last.txn_id.split("-")[-1])
    except ValueError:
        n = last.id
    return f"TR-{str(n + 1).zfill(3)}"


class SalesUsageSummary(APIView):
    def get(self, request):
        garage_name = get_garage_name(request)
        today = timezone.localdate()

        sale_qs = SalesUsageTransaction.objects.filter(
            garage_name=garage_name,
            txn_type=SalesUsageTransaction.SALE,
        )

        total_revenue = sale_qs.aggregate(v=Sum("total"))["v"] or 0
        todays_sales = sale_qs.filter(created_at__date=today).count()
        items_sold = sale_qs.aggregate(v=Sum("qty"))["v"] or 0
        avg_transaction = sale_qs.aggregate(v=Avg("total"))["v"] or 0

        return Response(
            {
                "total_revenue": float(total_revenue),
                "todays_sales": int(todays_sales),
                "items_sold": int(items_sold),
                "avg_transaction": float(avg_transaction),
            },
            status=status.HTTP_200_OK,
        )


class SalesUsageWeekly(APIView):
    def get(self, request):
        garage_name = get_garage_name(request)
        today = timezone.localdate()
        start = today - timedelta(days=6)

        qs = SalesUsageTransaction.objects.filter(
            garage_name=garage_name,
            created_at__date__gte=start,
            created_at__date__lte=today,
        )

        by_date_type = {}
        for row in qs.values("created_at__date", "txn_type").annotate(v=Sum("total")):
            d = row["created_at__date"]
            t = row["txn_type"]
            by_date_type[(d, t)] = float(row["v"] or 0)

        out = []
        for i in range(7):
            d = start + timedelta(days=i)
            out.append(
                {
                    "day": d.strftime("%a"),
                    "sales": by_date_type.get((d, SalesUsageTransaction.SALE), 0.0),
                    "usage": by_date_type.get((d, SalesUsageTransaction.USAGE), 0.0),
                }
            )

        return Response(out, status=status.HTTP_200_OK)


class SalesUsageTransactions(APIView):
    permission_classes = [IsAuthenticated]  # <-- add

    def get(self, request):
        garage_name = get_garage_name(request)
        t = (request.GET.get("type") or "").strip()
        search = (request.GET.get("search") or "").strip()

        qs = SalesUsageTransaction.objects.filter(garage_name=garage_name)

        if t in (SalesUsageTransaction.SALE, SalesUsageTransaction.USAGE):
            qs = qs.filter(txn_type=t)

        if search:
            qs = qs.filter(
                Q(item_name__icontains=search)
                | Q(part_number__icontains=search)
                | Q(customer__icontains=search)
            )

        data = SalesUsageTransactionSerializer(qs, many=True).data
        return Response(data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request):
        # Staff should not be allowed to change stock/financials
        if not IsManagerOrAdmin().has_permission(request, self):  # <-- add
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)  # <-- add

        garage_name = get_garage_name(request)

        txn_type = (request.data.get("txn_type") or "").strip()
        item_name = (request.data.get("item_name") or request.data.get("item") or "").strip()
        part_number = (request.data.get("part_number") or request.data.get("partNumber") or "").strip()
        customer = (request.data.get("customer") or "").strip()

        try:
            qty = int(request.data.get("qty", 0))
        except (TypeError, ValueError):
            return Response({"detail": "qty must be an integer"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            unit_price = float(request.data.get("unit_price", request.data.get("price", 0)) or 0)
        except (TypeError, ValueError):
            return Response({"detail": "unit_price must be a number"}, status=status.HTTP_400_BAD_REQUEST)

        if txn_type not in (SalesUsageTransaction.SALE, SalesUsageTransaction.USAGE):
            return Response({"detail": "txn_type must be 'Sale' or 'Usage'"}, status=status.HTTP_400_BAD_REQUEST)

        if not item_name:
            return Response({"detail": "item_name is required"}, status=status.HTTP_400_BAD_REQUEST)

        if qty <= 0:
            return Response({"detail": "qty must be > 0"}, status=status.HTTP_400_BAD_REQUEST)

        item = None
        if part_number:
            item = (
                InventoryItem.objects.select_for_update()
                .filter(garage_name=garage_name, part_number=part_number)
                .first()
            )

        total = round(qty * unit_price, 2)
        txn = SalesUsageTransaction.objects.create(
            garage_name=garage_name,
            txn_id=_next_txn_id(garage_name),
            txn_type=txn_type,
            item=item,
            item_name=item.name if item else item_name,
            part_number=item.part_number if item else part_number,
            qty=qty,
            unit_price=unit_price,
            total=total,
            customer=customer or ("Internal Workshop" if txn_type == SalesUsageTransaction.USAGE else ""),
        )

        if item:
            if int(item.qty or 0) < qty:
                return Response(
                    {"detail": f"Not enough stock for {item.part_number}. Current={item.qty}, requested={qty}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            item.qty = int(item.qty or 0) - qty
            item.save(update_fields=["qty", "updated_at"])

            StockMovement.objects.create(
                item=item,
                movement_type=StockMovement.SALE,
                delta=-qty,
                note=f"{txn.txn_type}: {txn.customer}".strip(),
            )

        return Response(SalesUsageTransactionSerializer(txn).data, status=status.HTTP_201_CREATED)
