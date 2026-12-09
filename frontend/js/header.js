// En-tête fixé en haut (templates/base.html, frontend/scss/components/_navbar.scss).
// Marque l'en-tête data-scrolled="true" dès que la page a défilé, pour lui donner son fond flouté et son ombre.
// Un repère placé tout en haut du document est observé : pas d'écouteur de défilement.
// Sur un écran étroit, la pastille des liens défile : le lien de la page courante y est amené au centre.
// Raccourci « / » : place le focus dans le champ de recherche s'il y en a un, sinon ouvre la page Recherche.
(() => {
  const SAISIE = "input, textarea, select, [contenteditable]:not([contenteditable='false']), [role='combobox'], [role='listbox']";
  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return;
    if (event.target instanceof Element && event.target.closest(SAISIE)) return;
    const champ = document.querySelector("[data-recherche-champ]");
    const lien = document.querySelector("[data-recherche-lien]");
    if (!champ && !lien) return;
    event.preventDefault();
    if (champ) {
      champ.focus();
      champ.select();
    } else {
      window.location.assign(lien.href);
    }
  });

  const actif = document.querySelector(".app-nav__link.active");
  const piste = actif?.closest(".app-nav");
  if (piste && piste.scrollWidth > piste.clientWidth) {
    piste.scrollLeft = actif.offsetLeft - (piste.clientWidth - actif.offsetWidth) / 2;
  }

  const header = document.querySelector("[data-app-header]");
  const sentinel = document.querySelector("[data-header-sentinel]");
  if (!header || !sentinel || !("IntersectionObserver" in window)) return;

  new IntersectionObserver(([entry]) => {
    header.dataset.scrolled = String(!entry.isIntersecting);
  }).observe(sentinel);
})();
