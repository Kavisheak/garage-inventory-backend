from django.contrib import admin
from .models import GarageSettings, UserPreferences

admin.site.register(GarageSettings)
admin.site.register(UserPreferences)
