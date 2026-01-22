from datetime import timedelta

from django.db import transaction
from django.db.models import Sum, Avg
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from inventory.models import InventoryItem
from stock_tracking.models import StockMovement
from .models import SalesUsageTransaction
from .serializers import SalesUsageTransactionSerializer


def _next_txn_id() -> str:
    last = SalesUsageTransaction.objects.order_by("-id").first()
    if not last or not last.txn_id.startswith("TR-"):
        return "TR-001"
    try:
        n = int(last.txn_id.split("-")[-1])
    except ValueError:
        n = last.id
    return f"TR-{str(n + 1).zfill(3)}"


class SalesUsageSummary(APIView):
    """
    GET /api/sales-usage/summary/
    Returns data for cards:
      total_revenue, todays_sales, items_sold, avg_transaction
    """
    def get(self, request):
        today = timezone.localdate()

        sale_qs = SalesUsageTransaction.objects.filter(txn_type=SalesUsageTransaction.SALE)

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
    """
    GET /api/sales-usage/weekly/
    Returns last 7 days (Mon..Sun style labels) shaped like your weeklyData:
      [{ day: "Mon", sales: 280, usage: 40 }, ...]
    """
    def get(self, request):
        today = timezone.localdate()
        start = today - timedelta(days=6)

        qs = SalesUsageTransaction.objects.filter(created_at__date__gte=start, created_at__date__lte=today)

        # aggregate per date + type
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
                    "day": d.strftime("%a"),  # Mon/Tue/...
                    "sales": by_date_type.get((d, SalesUsageTransaction.SALE), 0.0),
                    "usage": by_date_type.get((d, SalesUsageTransaction.USAGE), 0.0),
                }
            )

        return Response(out, status=status.HTTP_200_OK)


class SalesUsageTransactions(APIView):
    """
    GET  /api/sales-usage/transactions/?type=Sale|Usage&search=
    POST /api/sales-usage/transactions/
      body: { txn_type, item_name, part_number?, qty, unit_price, customer? }
    If part_number matches an InventoryItem, it will:
      - decrease InventoryItem.qty by qty
      - create StockMovement(type=sale, delta=-qty)
    """
    def get(self, request):
        t = (request.GET.get("type") or "").strip()
        search = (request.GET.get("search") or "").strip()

        qs = SalesUsageTransaction.objects.all()

        if t in (SalesUsageTransaction.SALE, SalesUsageTransaction.USAGE):
            qs = qs.filter(txn_type=t)

        if search:
            qs = qs.filter(
                item_name__icontains=search
            ) | qs.filter(
                part_number__icontains=search
            ) | qs.filter(
                customer__icontains=search
            )

        data = SalesUsageTransactionSerializer(qs, many=True).data
        return Response(data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request):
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

        # try link to inventory
        item = None
        if part_number:
            item = InventoryItem.objects.select_for_update().filter(part_number=part_number).first()

        total = round(qty * unit_price, 2)
        txn = SalesUsageTransaction.objects.create(
            txn_id=_next_txn_id(),
            txn_type=txn_type,
            item=item,
            item_name=item.name if item else item_name,
            part_number=item.part_number if item else part_number,
            qty=qty,
            unit_price=unit_price,
            total=total,
            customer=customer or ("Internal Workshop" if txn_type == SalesUsageTransaction.USAGE else ""),
        )

        # update inventory + movement if linked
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
