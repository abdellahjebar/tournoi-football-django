"""Links that change one query parameter and keep the others (filters, search)."""

from django.http import HttpRequest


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
