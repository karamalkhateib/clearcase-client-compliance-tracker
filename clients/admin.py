from django.contrib import admin
from .models import Client

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'country', 'status', 'created_at']
    readonly_fields = ['id', 'status', 'created_at', 'updated_at']
