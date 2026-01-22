from rest_framework import serializers
from inventory.models import InventoryItem
from .models import Category

class CategorySerializer(serializers.ModelSerializer):
    # Frontend expects `desc`, not `description`
    desc = serializers.CharField(source="description", allow_blank=True, required=False)
    items = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "desc", "color", "items", "created_at", "updated_at"]
        read_only_fields = ["items", "created_at", "updated_at"]

    def get_items(self, obj: Category) -> int:
        # Count items whose InventoryItem.category matches this category name
        return InventoryItem.objects.filter(category=obj.name).count()