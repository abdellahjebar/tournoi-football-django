from typing import Any, ClassVar

from django import forms

from .models import Equipe, Joueur, Match


class EquipeForm(forms.ModelForm):
    """Business rules come from the model (ADR 0003): ModelForm validation runs them."""

    class Meta:
        model = Equipe
        fields = ("nom", "ville")
        widgets: ClassVar[dict[str, forms.Widget]] = {
            "nom": forms.TextInput(attrs={"autocomplete": "organization"}),
            "ville": forms.TextInput(attrs={"autocomplete": "address-level2"}),
        }


class EquipeSelect(forms.Select):
    """Greys out full teams, except the player's current one. The server still checks the limit.

    Each team option also carries its name and squad size apart (data-libelle, data-meta),
    for the list of frontend/js/select-menu.js, which shows the size on the right.
    """

    current_pk: int | None = None

    def create_option(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        option = super().create_option(*args, **kwargs)
        equipe = getattr(option["value"], "instance", None)
        if equipe is None:
            return option
        complete = equipe.nb_joueurs >= Equipe.MAX_JOUEURS and equipe.pk != self.current_pk
        option["attrs"]["data-libelle"] = equipe.nom
        option["attrs"]["data-meta"] = "complète" if complete else f"{equipe.nb_joueurs}/{Equipe.MAX_JOUEURS}"
        if complete:
            option["attrs"]["disabled"] = True
        return option


class EquipeChoiceField(forms.ModelChoiceField):
    """Team dropdown showing each squad size, such as « OGC Nice (8/11) »."""

    widget = EquipeSelect

    def __init__(self, **kwargs: Any) -> None:
        queryset = kwargs.pop("queryset", None)
        kwargs["queryset"] = (Equipe.objects if queryset is None else queryset).avec_effectif()
        kwargs.setdefault("empty_label", "Sans équipe")
        super().__init__(**kwargs)

    def label_from_instance(self, equipe: Equipe) -> str:
        label = f"{equipe.nom} ({equipe.nb_joueurs}/{Equipe.MAX_JOUEURS})"
        return f"{label}, complète" if equipe.nb_joueurs >= Equipe.MAX_JOUEURS else label


class JoueurForm(forms.ModelForm):
    """Name, position and team, both chosen from dropdowns as the statement asks."""

    class Meta:
        model = Joueur
        fields = ("nom", "poste", "equipe")
        field_classes: ClassVar[dict[str, type[forms.Field]]] = {"equipe": EquipeChoiceField}
        widgets: ClassVar[dict[str, forms.Widget]] = {"nom": forms.TextInput(attrs={"autocomplete": "name"})}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["poste"].choices = [("", "Choisir un poste"), *self.fields["poste"].choices[1:]]
        self.fields["equipe"].widget.current_pk = self.instance.equipe_id


class JoueurEquipeForm(forms.ModelForm):
    """Assigns a player to a team, or removes them from their team, from the players list."""

    class Meta:
        model = Joueur
        fields = ("equipe",)
        field_classes: ClassVar[dict[str, type[forms.Field]]] = {"equipe": EquipeChoiceField}


class MatchForm(forms.ModelForm):
    """A match to play: the two teams from dropdowns and an optional date.

    The rules (two different teams, each pair once) come from the model's constraints (ADR 0003).
    """

    class Meta:
        model = Match
        fields = ("equipe_domicile", "equipe_exterieur", "date")
        labels: ClassVar[dict[str, str]] = {"equipe_domicile": "Domicile", "equipe_exterieur": "Extérieur"}
        widgets: ClassVar[dict[str, forms.Widget]] = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        for name in ("equipe_domicile", "equipe_exterieur"):
            self.fields[name].empty_label = "Choisir une équipe"


class MatchScoreForm(forms.ModelForm):
    """The score typed on a match's row. Both empty: the match goes back to « to play »."""

    class Meta:
        model = Match
        fields = ("buts_domicile", "buts_exterieur")


class CapitaineForm(forms.ModelForm):
    """The captain, chosen among the team's players (the model checks it again)."""

    class Meta:
        model = Equipe
        fields = ("capitaine",)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        champ = self.fields["capitaine"]
        champ.queryset = self.instance.joueurs.all()
        champ.empty_label = "Aucun capitaine"
