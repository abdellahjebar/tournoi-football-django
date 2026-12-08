from typing import ClassVar

from django import forms

from .models import Equipe


class EquipeForm(forms.ModelForm):
    """Business rules come from the model (ADR 0003): ModelForm validation runs them."""

    class Meta:
        model = Equipe
        fields = ("nom", "ville")
        widgets: ClassVar[dict[str, forms.Widget]] = {
            "nom": forms.TextInput(attrs={"autocomplete": "organization"}),
            "ville": forms.TextInput(attrs={"autocomplete": "address-level2"}),
        }
