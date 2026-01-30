from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "garage_name")
    list_filter = ("role",)
    search_fields = ("user__username", "user__email", "garage_name")
