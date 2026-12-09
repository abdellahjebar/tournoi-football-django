// Confirmation d'une action destructive (templates/components/confirm_dialog.html), sur le modal de Bootstrap.
// Un dialogue partagé par les lignes d'une liste reçoit, à l'ouverture, le titre, le texte et l'action du lien
// qui l'ouvre (data-confirm-*), dont les filtres de la liste affichée, pour y revenir après l'action.
// Bootstrap donne role="dialog" à l'ouverture : on remet role="alertdialog", et le focus va sur « Annuler »
// ou « Fermer », l'action la moins destructive (motif Alert Dialog du W3C).
document.addEventListener("show.bs.modal", (event) => {
  const dialog = event.target;
  const lien = event.relatedTarget;
  if (!dialog.matches("[data-confirm-dialog]") || !lien?.dataset.confirmTitre) return;
  const form = dialog.querySelector("[data-confirm-form]");
  const fermer = dialog.querySelector("[data-confirm-fermer]");
  dialog.querySelector("[data-confirm-titre]").textContent = lien.dataset.confirmTitre;
  dialog.querySelector("[data-confirm-texte]").textContent = lien.dataset.confirmTexte;
  const action = lien.dataset.confirmAction || "";
  form.hidden = !action;
  fermer.hidden = Boolean(action);
  if (action) {
    form.action = action;
    form.querySelector("[data-confirm-bouton]").textContent = lien.dataset.confirmBouton || "Supprimer";
    const retour = form.querySelector("[data-confirm-retour]");
    if (retour) retour.value = lien.dataset.confirmRetour || "";
  }
});

document.addEventListener("shown.bs.modal", (event) => {
  const dialog = event.target;
  if (!dialog.matches("[data-confirm-dialog]")) return;
  dialog.setAttribute("role", "alertdialog");
  dialog.querySelector(".modal-footer:not([hidden]) [data-bs-dismiss]")?.focus();
});
