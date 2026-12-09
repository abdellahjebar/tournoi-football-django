"""Links that change one query parameter and keep the others (filters, search)."""

from collections.abc import Iterable

from django.http import HttpRequest, QueryDict
from django.urls import reverse
from django.utils.http import urlencode


def segmented_options(
    request: HttpRequest, param: str, choices: list[tuple[str, str]], all_label: str
) -> list[dict[str, object]]:
    """Options for the segmented_control component: « all » then one option per choice.

    Each link keeps the other query parameters (a search, for instance) and goes back
    to the first page, since the filtered list changes.
    """
    current = request.GET.get(param, "")
    options = []
    for value, label in [("", all_label), *choices]:
        query = request.GET.copy()
        query.pop("page", None)
        if value:
            query[param] = value
        else:
            query.pop(param, None)
        options.append(
            {"label": label, "url": f"?{query.urlencode()}" if query else request.path, "active": value == current}
        )
    return options


def list_return_url(route: str, query: str, keep: Iterable[str]) -> str:
    """The list page at `route`, with only the known parameters of `query`.

    Row forms send the query string of the list they come from (a field named
    « retour »). The address itself is always built from this site's route, so
    a redirect to it can never leave the site.
    """
    filtres = QueryDict(query)
    gardes = {cle: filtres[cle] for cle in keep if filtres.get(cle)}
    url = reverse(route)
    return f"{url}?{urlencode(gardes)}" if gardes else url
