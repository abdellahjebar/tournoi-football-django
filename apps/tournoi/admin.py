from django.contrib import admin

from .models import But, Equipe, Joueur, Match


class JoueurInline(admin.TabularInline):
    model = Joueur
    fields = ("nom", "poste")
    extra = 0


@admin.register(Equipe)
class EquipeAdmin(admin.ModelAdmin):
    list_display = ("nom", "ville")
    list_filter = ("ville",)
    search_fields = ("nom", "ville")
    autocomplete_fields = ("capitaine",)
    inlines = (JoueurInline,)


@admin.register(Joueur)
class JoueurAdmin(admin.ModelAdmin):
    list_display = ("nom", "poste", "equipe")
    list_filter = ("poste", "equipe")
    list_select_related = ("equipe",)
    search_fields = ("nom",)
    autocomplete_fields = ("equipe",)


class ButInline(admin.TabularInline):
    model = But
    fields = ("minute", "joueur")
    autocomplete_fields = ("joueur",)
    extra = 0


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ("equipe_domicile", "buts_domicile", "buts_exterieur", "equipe_exterieur", "date")
    list_select_related = ("equipe_domicile", "equipe_exterieur")
    list_filter = ("date",)
    search_fields = ("equipe_domicile__nom", "equipe_exterieur__nom")
    autocomplete_fields = ("equipe_domicile", "equipe_exterieur")
    inlines = (ButInline,)
