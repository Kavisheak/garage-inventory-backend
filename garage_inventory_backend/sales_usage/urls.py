from django.urls import path
from .views import SalesUsageSummary, SalesUsageWeekly, SalesUsageTransactions

urlpatterns = [
    path("summary/", SalesUsageSummary.as_view(), name="sales_usage_summary"),
    path("weekly/", SalesUsageWeekly.as_view(), name="sales_usage_weekly"),
    path("transactions/", SalesUsageTransactions.as_view(), name="sales_usage_transactions"),
]