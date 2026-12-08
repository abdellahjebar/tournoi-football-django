import json
from collections.abc import Callable

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.utils.cache import patch_vary_headers


class HtmxMessagesMiddleware:
    """Sends Django messages to htmx requests as notifications (ADR 0006).

    A full page shows its messages in the toaster of base.html. A fragment has no
    toaster: its pending messages go in the HX-Trigger header instead, as a
    "toaster" event that frontend/js/htmx-app.js turns into notifications.
    Redirects keep their messages for the page they lead to.

    Every response varies on HX-Request, so a cache never serves a fragment
    in place of the full page at the same address.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        patch_vary_headers(response, ("HX-Request",))
        if not getattr(request, "htmx", False) or response.status_code in range(300, 400):
            return response
        notifications = [
            {"texte": str(message), "niveau": message.level_tag} for message in messages.get_messages(request)
        ]
        if notifications:
            response["HX-Trigger"] = json.dumps({"toaster": {"messages": notifications}})
        return response
