// Réglages de htmx propres à l'application (ADR 0006), chargés après htmx.min.js.
//   - Notifications : les messages Django d'un fragment arrivent dans l'événement « toaster » (en-tête HX-Trigger,
//     apps/core/middleware.py) et s'affichent en bas à droite (toaster.js).
//   - Focus : si l'élément qui avait le focus a été remplacé, il revient au même endroit dans le nouveau contenu
//     (même id), sinon sur la zone mise à jour ; la zone revient à l'écran si elle était passée au-dessus.
//   - Annonce : le texte marqué data-annonce dans la zone (par exemple « 3 joueurs trouvés ») est lu par les
//     lecteurs d'écran, via une région live qui ne change pas d'une mise à jour à l'autre.
//   - Erreurs : une réponse en erreur ou une connexion coupée donnent une notification, la zone reste en place.
(() => {
  if (!window.htmx) return;

  const FOCUSABLE =
    "a[href], button:not([disabled]), input:not([disabled]):not([type=hidden]), [tabindex]:not([tabindex='-1'])";
  let ancre = null; // id de l'élément le plus proche, autour de celui qui a lancé la requête

  const notifier = (texte, niveau) => window.Toaster?.afficher(texte, niveau);

  document.addEventListener("toaster", event => {
    for (const { texte, niveau } of event.detail.messages ?? []) notifier(texte, niveau);
  });

  document.addEventListener("htmx:beforeRequest", event => {
    ancre = event.detail.elt.closest("[id]")?.id ?? null;
  });

  document.addEventListener("htmx:afterSettle", event => {
    // Avec hx-swap="outerHTML", la cible de l'événement est l'ancienne zone, retirée : on reprend la nouvelle par son id.
    const ancienne = event.detail.target;
    const zone = document.contains(ancienne) ? ancienne : document.getElementById(ancienne?.id);
    if (!zone?.hasAttribute("data-zone-maj")) return;

    const annonce = zone.querySelector("[data-annonce]");
    const region = document.querySelector("[data-annonce-region]");
    if (annonce && region) region.textContent = annonce.textContent.trim();

    const actif = document.activeElement;
    if (actif && actif !== document.body && document.contains(actif)) return; // htmx a déjà rendu le focus
    const repere = ancre ? document.getElementById(ancre) : null;
    const cible = (repere && repere !== zone && zone.contains(repere) && repere.querySelector(FOCUSABLE)) || zone;
    cible.focus({ preventScroll: true });
    if (zone.getBoundingClientRect().top < 0) zone.scrollIntoView({ block: "start" });
  });

  document.addEventListener("htmx:responseError", () => {
    notifier("Une erreur est survenue. Réessayez dans un instant.", "danger");
  });

  document.addEventListener("htmx:sendError", () => {
    notifier("Le serveur ne répond pas. Vérifiez votre connexion, puis réessayez.", "danger");
  });
})();
