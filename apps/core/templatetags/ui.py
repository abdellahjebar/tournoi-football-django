"""Template helpers for the derived components (templates/components/)."""

from typing import Any

from django import forms, template
from django.core.paginator import Page
from django.forms.boundfield import BoundField
from django.http import QueryDict
from django.utils.html import format_html_join
from django.utils.safestring import SafeString

register = template.Library()


@register.simple_tag
def field_widget(field: BoundField) -> SafeString:
    """Render a form field with Bootstrap classes and its accessibility attributes.

    The field is linked to its help text and error message (aria-describedby) and
    flagged as invalid (aria-invalid) when it has errors. A single-choice list is
    marked data-select-menu: frontend/js/select-menu.js shows it as a list in the
    style of the dropdown menu, the native <select> staying underneath.
    """
    is_select = isinstance(field.field.widget, forms.Select) and not field.field.widget.allow_multiple_selected
    css_class = "form-select" if is_select else "form-control"
    attrs: dict[str, Any] = {"class": f"{css_class} is-invalid" if field.errors else css_class}
    if is_select:
        attrs["data-select-menu"] = True
    described_by = []
    if field.help_text:
        described_by.append(f"{field.auto_id}-aide")
    if field.errors:
        described_by.append(f"{field.auto_id}-erreur")
        attrs["aria-invalid"] = "true"
    if described_by:
        attrs["aria-describedby"] = " ".join(described_by)
    return field.as_widget(attrs=attrs)


@register.simple_tag(takes_context=True)
def query_replace(context: template.Context, **params: Any) -> str:
    """The current query string with some parameters replaced, e.g. the page number."""
    query: QueryDict = context["request"].GET.copy()
    for key, value in params.items():
        query[key] = value
    return f"?{query.urlencode()}"


@register.simple_tag(takes_context=True)
def query_remove(context: template.Context, *keys: str) -> str:
    """The current address without some parameters, e.g. to clear a search."""
    request = context["request"]
    query: QueryDict = request.GET.copy()
    for key in keys:
        query.pop(key, None)
    return f"?{query.urlencode()}" if query else request.path


@register.simple_tag(takes_context=True)
def hidden_query_inputs(context: template.Context, *excluded: str) -> SafeString:
    """Hidden inputs repeating the current parameters, so a GET form keeps the active filters."""
    params = context["request"].GET.lists()
    return format_html_join(
        "",
        '<input type="hidden" name="{}" value="{}">',
        ((key, value) for key, values in params if key not in excluded for value in values),
    )


@register.simple_tag
def page_range(page: Page) -> list[int | str]:
    """Page numbers around the current page, with an ellipsis for the gaps."""
    return list(page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1))


@register.filter
def initials(name: str) -> str:
    """Two-letter initials: the first letter of the first two words, or the first two letters."""
    words = name.split()
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    return name[:2].upper()


@register.filter
def signe(value: int) -> str:
    """A number with its sign, such as a goal difference: +3, 0, \u22122 (minus sign, read « moins »)."""
    if value > 0:
        return f"+{value}"
    if value < 0:
        return f"\u2212{-value}"
    return "0"
