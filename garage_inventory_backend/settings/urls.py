from django.urls import path
from .views import GarageSettingsAPI, MyPreferencesAPI, ExportInventoryCSV, DangerDeleteAllInventory

urlpatterns = [
    path("garage/", GarageSettingsAPI.as_view(), name="garage_settings"),
    path("me/preferences/", MyPreferencesAPI.as_view(), name="my_preferences"),
    path("export/inventory/", ExportInventoryCSV.as_view(), name="export_inventory_csv"),
    path("danger/delete-all-inventory/", DangerDeleteAllInventory.as_view(), name="danger_delete_all_inventory"),
]