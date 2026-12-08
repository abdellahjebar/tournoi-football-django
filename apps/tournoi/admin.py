from django.contrib import admin

from .models import Equipe


@admin.register(Equipe)
class EquipeAdmin(admin.ModelAdmin):
    list_display = ("nom", "ville")
    list_filter = ("ville",)
    search_fields = ("nom", "ville")
