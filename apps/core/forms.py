from django import forms


class CatalogueForm(forms.Form):
    """Demonstrates the form_field component on the catalogue page (development only)."""

    nom = forms.CharField(label="Nom de l'équipe", max_length=50, help_text="50 caractères au maximum.")
    ville = forms.CharField(label="Ville", max_length=100, required=False)
    poste = forms.ChoiceField(
        label="Poste",
        choices=[("", "Choisir un poste"), ("G", "Gardien"), ("D", "Défenseur"), ("M", "Milieu"), ("A", "Attaquant")],
    )
