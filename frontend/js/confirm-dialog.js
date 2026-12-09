// Confirmation d'une action destructive (templates/components/confirm_dialog.html), sur le modal de Bootstrap.
// Bootstrap donne role="dialog" à l'ouverture : on remet role="alertdialog", et le focus va sur « Annuler »,
// l'action la moins destructive (motif Alert Dialog du W3C).
document.addEventListener("shown.bs.modal", (event) => {
  const dialog = event.target;
  if (!dialog.matches("[data-confirm-dialog]")) return;
  dialog.setAttribute("role", "alertdialog");
  dialog.querySelector("[data-bs-dismiss]")?.focus();
});
