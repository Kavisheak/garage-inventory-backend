from rest_framework import serializers
from inventory.models import InventoryItem
from .models import Category

class CategorySerializer(serializers.ModelSerializer):
    desc = serializers.CharField(source="description", allow_blank=True, required=False)
    items = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "desc", "color", "items", "created_at", "updated_at"]
        read_only_fields = ["items", "created_at", "updated_at"]

    def get_items(self, obj: Category) -> int:
        return InventoryItem.objects.filter(
            garage_name=obj.garage_name,
            category=obj.name,
        ).count()