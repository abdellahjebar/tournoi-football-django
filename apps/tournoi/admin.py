from django.contrib import admin

from .models import Equipe, Joueur


class JoueurInline(admin.TabularInline):
    model = Joueur
    fields = ("nom", "poste")
    extra = 0


@admin.register(Equipe)
class EquipeAdmin(admin.ModelAdmin):
    list_display = ("nom", "ville")
    list_filter = ("ville",)
    search_fields = ("nom", "ville")
    inlines = (JoueurInline,)


@admin.register(Joueur)
class JoueurAdmin(admin.ModelAdmin):
    list_display = ("nom", "poste", "equipe")
    list_filter = ("poste", "equipe")
    list_select_related = ("equipe",)
    search_fields = ("nom",)
    autocomplete_fields = ("equipe",)
