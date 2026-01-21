from django.urls import path
from .views import StockTrackingOverview, StockTrackingItems, RestockItem, CriticalStockItems

urlpatterns = [
    path("overview/", StockTrackingOverview.as_view(), name="stock_overview"),
    path("items/", StockTrackingItems.as_view(), name="stock_items"),
    path("critical/", CriticalStockItems.as_view(), name="critical_stock_items"),
    path("items/<int:pk>/restock/", RestockItem.as_view(), name="restock_item"),
]