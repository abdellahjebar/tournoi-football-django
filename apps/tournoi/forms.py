from typing import Any, ClassVar

from django import forms
from django.db import models
from django.db.models.functions import Lower

from .models import MINUTE_MAX_BUT, But, Equipe, Joueur, Match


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


class MatchModificationForm(MatchForm):
    """A match edited on its page: the teams, the date and the score.

    The model keeps them consistent with the scorers already entered (Match.clean).
    """

    class Meta(MatchForm.Meta):
        fields = ("equipe_domicile", "equipe_exterieur", "date", "buts_domicile", "buts_exterieur")
        widgets: ClassVar[dict[str, forms.Widget]] = {
            **MatchForm.Meta.widgets,
            "buts_domicile": forms.NumberInput(attrs={"min": 0, "max": 99, "inputmode": "numeric"}),
            "buts_exterieur": forms.NumberInput(attrs={"min": 0, "max": 99, "inputmode": "numeric"}),
        }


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


class ButeurSelect(forms.Select):
    """Each scorer option carries the player's name and team apart, for frontend/js/select-menu.js."""

    def create_option(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        option = super().create_option(*args, **kwargs)
        joueur = getattr(option["value"], "instance", None)
        if joueur is not None:
            option["attrs"]["data-libelle"] = joueur.nom
            option["attrs"]["data-meta"] = joueur.equipe.nom
        return option


class ButeurChoiceField(forms.ModelChoiceField):
    """Scorer dropdown, such as « Théo Marchetti (OGC Nice) »."""

    widget = ButeurSelect

    def label_from_instance(self, joueur: Joueur) -> str:
        return f"{joueur.nom} ({joueur.equipe.nom})"


class ButForm(forms.ModelForm):
    """A goal entered on the match page: a player of either team and the minute.

    The model checks the rest (a played match, a goal left without a scorer), again under a lock.
    """

    class Meta:
        model = But
        fields = ("joueur", "minute")
        field_classes: ClassVar[dict[str, type[forms.Field]]] = {"joueur": ButeurChoiceField}
        widgets: ClassVar[dict[str, forms.Widget]] = {
            "minute": forms.NumberInput(attrs={"min": 1, "max": MINUTE_MAX_BUT, "inputmode": "numeric"}),
        }

    def __init__(self, *args: Any, match: Match, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.instance.match = match
        champ = self.fields["joueur"]
        # Home team first, then the away team; by name within each team.
        champ.queryset = (
            Joueur.objects.filter(equipe__in=(match.equipe_domicile_id, match.equipe_exterieur_id))
            .select_related("equipe")
            .order_by(models.Case(models.When(equipe=match.equipe_domicile_id, then=0), default=1), Lower("nom"), "pk")
        )
        champ.empty_label = "Choisir le buteur"
