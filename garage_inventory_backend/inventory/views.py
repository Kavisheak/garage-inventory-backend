from django.shortcuts import render
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import InventoryItem
from .serializers import InventoryItemSerializer
from accounts.permissions import ReadOnlyForStaffWriteForManagerAdmin

class InventoryItemViewSet(viewsets.ModelViewSet):
    serializer_class = InventoryItemSerializer
    permission_classes = [ReadOnlyForStaffWriteForManagerAdmin]
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["part_number", "name", "category", "location", "supplier__name", "supplier_name"]
    filterset_fields = ["category"]

    def get_queryset(self):
        return InventoryItem.objects.all().select_related("supplier")

    def perform_create(self, serializer):
        serializer.save()


