from typing import Any

from django.core.paginator import Paginator
from django.db.models import QuerySet


class SearchPaginateMixin:
    """List pages: a search on one field (?q=) and pagination, next to a form.

    Subclasses give the list through get_list_queryset() and may narrow it in
    filter_list() (a filter by position, for instance).

    The list lives in its own template (list_template_name), included by the page.
    When htmx asks for the list alone (search, filter, page, see ADR 0006), only that
    template is rendered; a history restore still gets the whole page.
    """

    search_field: str | None = "nom"  # None: no search on this list
    page_size = 20
    list_template_name: str = ""
    list_target = "liste"

    def get_template_names(self) -> list[str]:
        htmx = getattr(self.request, "htmx", None)
        if htmx and htmx.target == self.list_target and not htmx.history_restore_request:
            return [self.list_template_name]
        return super().get_template_names()

    def get_list_queryset(self) -> QuerySet:
        raise NotImplementedError

    def filter_list(self, queryset: QuerySet) -> QuerySet:
        return queryset

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get("q", "").strip()
        items = self.filter_list(self.get_list_queryset())
        if query and self.search_field:
            items = items.filter(**{f"{self.search_field}__icontains": query})
        context["query"] = query
        context["page_obj"] = Paginator(items, self.page_size).get_page(self.request.GET.get("page"))
        return context
