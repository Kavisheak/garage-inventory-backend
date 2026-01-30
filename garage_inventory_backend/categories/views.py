from django.db import transaction
from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend

from accounts.permissions import ReadOnlyForStaffWriteForManagerAdmin
from inventory.models import InventoryItem
from .models import Category
from .serializers import CategorySerializer


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [ReadOnlyForStaffWriteForManagerAdmin]

    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ["name", "description", "color"]
    filterset_fields = ["name"]

    def get_queryset(self):
        return Category.objects.all()

    def perform_create(self, serializer):
        serializer.save()

    @transaction.atomic
    def perform_update(self, serializer):
        instance: Category = self.get_object()
        old_name = instance.name
        updated: Category = serializer.save()

        if old_name != updated.name:
            InventoryItem.objects.filter(category=old_name).update(category=updated.name)

    @transaction.atomic
    def perform_destroy(self, instance: Category):
        InventoryItem.objects.filter(category=instance.name).update(category="")
        instance.delete()
