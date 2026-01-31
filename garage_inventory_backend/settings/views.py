import csv

from django.db import transaction
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsManagerOrAdmin
from inventory.models import InventoryItem

from .models import GarageSettings, UserPreferences
from .serializers import GarageSettingsSerializer, UserPreferencesSerializer


class GarageSettingsAPI(APIView):
    """
    GET: staff/manager/admin
    PATCH: manager/admin only
    """
    permission_classes = [IsAuthenticated]

    def _obj(self) -> GarageSettings:
        obj, _ = GarageSettings.objects.get_or_create(id=1)
        return obj

    def get(self, request):
        return Response(GarageSettingsSerializer(self._obj()).data, status=status.HTTP_200_OK)

    def patch(self, request):
        if not IsManagerOrAdmin().has_permission(request, self):
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)

        obj = self._obj()
        ser = GarageSettingsSerializer(obj, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data, status=status.HTTP_200_OK)


class MyPreferencesAPI(APIView):
    """
    GET/PATCH: staff/manager/admin (updates only the current user)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        return Response(UserPreferencesSerializer(prefs).data, status=status.HTTP_200_OK)

    def patch(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        ser = UserPreferencesSerializer(prefs, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data, status=status.HTTP_200_OK)


class ExportInventoryCSV(APIView):
    """
    GET: manager/admin only
    """
    permission_classes = [IsAuthenticated, IsManagerOrAdmin]

    def get(self, request):
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="inventory.csv"'

        w = csv.writer(resp)
        w.writerow(["part_number", "name", "category", "qty", "min_stock", "price", "location"])

        for it in InventoryItem.objects.all().order_by("name"):
            w.writerow(
                [
                    it.part_number,
                    it.name,
                    it.category or "",
                    int(it.qty or 0),
                    int(it.min_stock or 0),
                    it.price or 0,
                    it.location or "",
                ]
            )

        return resp


class DangerDeleteAllInventory(APIView):
    """
    POST: manager/admin only
    Body: { "confirm": "DELETE" }
    """
    permission_classes = [IsAuthenticated, IsManagerOrAdmin]

    @transaction.atomic
    def post(self, request):
        if str(request.data.get("confirm") or "").strip().upper() != "DELETE":
            return Response(
                {"detail": "Confirmation required: { confirm: 'DELETE' }"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        InventoryItem.objects.all().delete()
        return Response({"detail": "All inventory items deleted."}, status=status.HTTP_200_OK)
