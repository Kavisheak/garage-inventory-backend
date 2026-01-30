from django.shortcuts import render
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import InventoryItem
from .serializers import InventoryItemSerializer

from accounts.tenancy import scope_queryset, get_garage_name  # <-- add
from accounts.permissions import ReadOnlyForStaffWriteForManagerAdmin  # <-- add

class InventoryItemViewSet(viewsets.ModelViewSet):
    serializer_class = InventoryItemSerializer
    permission_classes = [ReadOnlyForStaffWriteForManagerAdmin]  # <-- add
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["part_number", "name", "category", "location", "supplier__name", "supplier_name"]
    filterset_fields = ["category"]

    def get_queryset(self):
        return scope_queryset(
            InventoryItem.objects.all().select_related("supplier"),
            self.request,
        )

    def perform_create(self, serializer):
        serializer.save(garage_name=get_garage_name(self.request))


