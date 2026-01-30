from datetime import date

from django.db.models import Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from accounts.tenancy import get_garage_name  # <-- add
from inventory.models import InventoryItem
from sales_usage.models import SalesUsageTransaction
from purchase_orders.models import PurchaseOrder


CATEGORY_PALETTE = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#6b7280", "#ef4444"]


def _compute_status(qty: int, min_stock: int) -> str:
    if qty <= min_stock:
        return "Critical"
    if qty <= (min_stock * 2 if min_stock else 0):
        return "Low"
    return "Healthy"


def _month_key(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def _month_label(d: date) -> str:
    return d.strftime("%b")


def _last_n_months(n: int):
    # oldest -> newest
    today = timezone.localdate()
    out = []
    y, m = today.year, today.month
    for i in range(n - 1, -1, -1):
        mm = m - i
        yy = y
        while mm <= 0:
            yy -= 1
            mm += 12
        out.append(date(yy, mm, 1))
    return out


class DashboardOverview(APIView):
    """
    GET /api/dashboard/overview/
    Returns everything DashboardPage needs (no hardcoded values).
    """
    def get(self, request):
        garage_name = get_garage_name(request)

        items = list(InventoryItem.objects.filter(garage_name=garage_name))

        # ----- Stats: total + low/critical -----
        total_items = len(items)
        critical = low = 0
        for it in items:
            s = _compute_status(int(it.qty or 0), int(it.min_stock or 0))
            if s == "Critical":
                critical += 1
            elif s == "Low":
                low += 1
        low_stock_items_count = critical + low

        # ----- Pending Orders -----
        pending_orders = PurchaseOrder.objects.filter(
            garage_name=garage_name,
            status__in=[PurchaseOrder.PENDING, PurchaseOrder.APPROVED, PurchaseOrder.SHIPPED],
        ).count()

        # ----- Sales Trend (last 6 months) -----
        months = _last_n_months(6)
        keys = [_month_key(d) for d in months]
        labels = [_month_label(d) for d in months]

        sales_qs = SalesUsageTransaction.objects.filter(
            garage_name=garage_name,
            txn_type=SalesUsageTransaction.SALE,
        )
        # group using values list then map in python (works across db backends)
        by_month = {}
        for row in sales_qs.values("created_at__date").annotate(v=Sum("total")):
            d = row["created_at__date"]
            if not d:
                continue
            k = _month_key(date(d.year, d.month, 1))
            by_month[k] = float(row["v"] or 0) + float(by_month.get(k, 0))

        sales_data = []
        for k, label in zip(keys, labels):
            sales_data.append({"month": label, "sales": round(float(by_month.get(k, 0.0)), 2)})

        this_month_key = _month_key(months[-1])
        last_month_key = _month_key(months[-2]) if len(months) >= 2 else None

        monthly_sales = float(by_month.get(this_month_key, 0.0))
        last_month_sales = float(by_month.get(last_month_key, 0.0)) if last_month_key else 0.0
        monthly_sales_delta_pct = None
        if last_month_key and last_month_sales > 0:
            monthly_sales_delta_pct = ((monthly_sales - last_month_sales) / last_month_sales) * 100.0

        # ----- Category distribution (by item count) -----
        cat_counts = {}
        for it in items:
            c = (it.category or "").strip() or "Uncategorized"
            cat_counts[c] = cat_counts.get(c, 0) + 1

        total_for_pct = max(1, total_items)
        cats_sorted = sorted(cat_counts.items(), key=lambda kv: kv[1], reverse=True)

        top = cats_sorted[:4]
        rest = cats_sorted[4:]
        others_count = sum(v for _, v in rest)

        category_data = []
        for i, (name, count) in enumerate(top):
            category_data.append(
                {
                    "name": name,
                    "value": int(round((count / total_for_pct) * 100)),
                    "color": CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)],
                }
            )
        if others_count:
            category_data.append(
                {
                    "name": "Others",
                    "value": int(round((others_count / total_for_pct) * 100)),
                    "color": "#6b7280",
                }
            )

        # fix rounding drift to ~100
        if category_data:
            s = sum(int(x["value"]) for x in category_data)
            if s != 100:
                category_data[0]["value"] = max(0, int(category_data[0]["value"]) + (100 - s))

        # ----- Stock levels by category (counts of items by status) -----
        by_cat = {}
        for it in items:
            c = (it.category or "").strip() or "Uncategorized"
            qty = int(it.qty or 0)
            min_stock = int(it.min_stock or 0)
            s = _compute_status(qty, min_stock)

            cur = by_cat.get(c) or {"category": c, "inStock": 0, "lowStock": 0, "outOfStock": 0, "_total": 0}
            if qty == 0:
                cur["outOfStock"] += 1
            elif s in ("Critical", "Low"):
                cur["lowStock"] += 1
            else:
                cur["inStock"] += 1
            cur["_total"] += 1
            by_cat[c] = cur

        stock_level_data = sorted(by_cat.values(), key=lambda r: r["_total"], reverse=True)[:6]
        for r in stock_level_data:
            r.pop("_total", None)

        # ----- Low stock alerts list (top 5) -----
        alerts = []
        for it in items:
            qty = int(it.qty or 0)
            min_stock = int(it.min_stock or 0)
            s = _compute_status(qty, min_stock)
            if s not in ("Critical", "Low"):
                continue
            alerts.append(
                {
                    "id": it.id,
                    "name": it.name,
                    "stock": qty,
                    "minStock": min_stock,
                    "category": it.category or "",
                    "_severity": 0 if s == "Critical" else 1,
                    "_gap": (min_stock - qty),
                }
            )
        alerts.sort(key=lambda a: (a["_severity"], -a["_gap"]))
        low_stock_items = [{k: v for k, v in a.items() if not k.startswith("_")} for a in alerts[:5]]

        return Response(
            {
                "stats": {
                    "totalItems": total_items,
                    "lowStockItems": low_stock_items_count,
                    "monthlySales": round(monthly_sales, 2),
                    "monthlySalesDeltaPct": None if monthly_sales_delta_pct is None else round(monthly_sales_delta_pct, 2),
                    "pendingOrders": pending_orders,
                },
                "salesData": sales_data,
                "categoryData": category_data,
                "stockLevelData": stock_level_data,
                "lowStockItems": low_stock_items,
            },
            status=status.HTTP_200_OK,
        )
