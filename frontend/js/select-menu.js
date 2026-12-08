// Liste de choix (Select de HeroUI) au style du menu déroulant, par-dessus un <select> natif marqué
// data-select-menu (field_widget, apps/core/templatetags/ui.py). Styles : frontend/scss/components/_select-menu.scss
//
// Amélioration progressive : le <select> reste dans le formulaire et porte la valeur envoyée. Le script le masque
// et affiche à sa place un champ « combobox » et sa liste « listbox », selon le modèle Select-Only Combobox du W3C
// (https://www.w3.org/WAI/ARIA/apg/patterns/combobox/examples/combobox-select-only/). Sans JavaScript, le <select>
// natif reste visible.
//
// Clavier, liste fermée : Bas, Alt+Bas, Entrée, Espace ouvrent ; Haut, Début, Fin ouvrent sur la première ou la
// dernière option ; une lettre ouvre sur la première option qui commence ainsi.
// Liste ouverte : Haut et Bas, Début et Fin, Page haut et Page bas (10 options) déplacent la sélection visuelle ;
// Entrée, Espace, Tab et Alt+Haut choisissent ; Échap ferme sans changer ; taper des lettres cherche une option.
// Les options désactivées (équipe complète) sont sautées.
//
// Le contenu inséré par htmx est pris en charge (htmx.onLoad). Un contenu restauré depuis l'historique contient
// une copie inerte de la liste : elle est remplacée par une nouvelle.
(() => {
  const PAGE = 10;
  const icones = document.body.dataset.icones;
  const instances = new WeakMap();
  let compteur = 0;

  const icone = (nom, classe) =>
    icones
      ? `<svg class="icon ${classe}" aria-hidden="true" focusable="false"><use href="${icones}#i-${nom}"></use></svg>`
      : "";

  function creer(select) {
    if (instances.has(select)) return;
    if (select.nextElementSibling?.classList.contains("select-menu")) select.nextElementSibling.remove();

    const id = select.id || `select-menu-${++compteur}`;
    const label = select.id ? document.querySelector(`label[for="${CSS.escape(select.id)}"]`) : null;
    if (label && !label.id) label.id = `${id}-libelle`;
    const options = [...select.options];

    const conteneur = document.createElement("div");
    conteneur.className = "select-menu";

    const bouton = document.createElement("div");
    bouton.className = "form-select select-menu__bouton";
    bouton.id = `${id}-bouton`;
    bouton.tabIndex = select.disabled ? -1 : 0;
    bouton.setAttribute("role", "combobox");
    bouton.setAttribute("aria-haspopup", "listbox");
    bouton.setAttribute("aria-expanded", "false");
    bouton.setAttribute("aria-controls", `${id}-liste`);
    if (label) bouton.setAttribute("aria-labelledby", label.id);
    if (select.required) bouton.setAttribute("aria-required", "true");
    if (select.disabled) bouton.setAttribute("aria-disabled", "true");
    for (const nom of ["aria-describedby", "aria-invalid"]) {
      if (select.hasAttribute(nom)) bouton.setAttribute(nom, select.getAttribute(nom));
    }
    if (select.classList.contains("is-invalid")) bouton.classList.add("is-invalid");

    const liste = document.createElement("div");
    liste.className = "dropdown-menu select-menu__liste scroll-shadow-y";
    liste.id = `${id}-liste`;
    liste.tabIndex = -1;
    liste.setAttribute("role", "listbox");
    if (label) liste.setAttribute("aria-labelledby", label.id);

    const elements = options.map((option, index) => {
      const element = document.createElement("div");
      element.className = "dropdown-item select-menu__option";
      element.id = `${id}-option-${index}`;
      element.setAttribute("role", "option");
      element.setAttribute("aria-selected", "false");
      if (option.disabled) element.setAttribute("aria-disabled", "true");
      const libelle = document.createElement("span");
      libelle.className = "select-menu__libelle";
      libelle.innerHTML = icone("check", "select-menu__coche");
      libelle.append(option.dataset.libelle ?? option.text);
      element.append(libelle);
      if (option.dataset.meta) {
        const meta = document.createElement("span");
        meta.className = "dropdown-item__meta";
        meta.textContent = option.dataset.meta;
        element.append(meta);
      }
      liste.append(element);
      return element;
    });

    conteneur.append(bouton, liste);
    select.after(conteneur);
    select.classList.add("select-menu__natif");
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");

    let ouverte = false;
    let actif = select.selectedIndex;
    let recherche = "";
    let minuterie = null;

    const choisissable = index => index >= 0 && index < options.length && !options[index].disabled;

    function afficherValeur() {
      const option = options[select.selectedIndex];
      bouton.textContent = option ? (option.dataset.libelle ?? option.text) : "";
      bouton.classList.toggle("select-menu__bouton--vide", select.required && select.value === "");
      elements.forEach((element, index) => element.classList.toggle("is-current", index === select.selectedIndex));
    }

    function montrer(index) {
      const element = elements[index];
      if (!element) return;
      if (element.offsetTop < liste.scrollTop) liste.scrollTop = element.offsetTop;
      else if (element.offsetTop + element.offsetHeight > liste.scrollTop + liste.clientHeight) {
        liste.scrollTop = element.offsetTop + element.offsetHeight - liste.clientHeight;
      }
    }

    function activer(index) {
      if (!choisissable(index)) return;
      elements[actif]?.classList.remove("active");
      elements[actif]?.setAttribute("aria-selected", "false");
      actif = index;
      elements[actif].classList.add("active");
      elements[actif].setAttribute("aria-selected", "true");
      bouton.setAttribute("aria-activedescendant", elements[actif].id);
      montrer(actif);
    }

    // L'option choisissable la plus proche dans un sens, sans revenir au début (comme un <select>).
    function voisine(depart, pas) {
      for (let index = depart + pas; index >= 0 && index < options.length; index += pas) {
        if (choisissable(index)) return index;
      }
      return actif;
    }

    const premiere = () => voisine(-1, 1);
    const derniere = () => voisine(options.length, -1);

    function sauter(depart, pas) {
      let cible = Math.max(0, Math.min(options.length - 1, depart + pas));
      if (!choisissable(cible)) cible = voisine(cible, pas > 0 ? -1 : 1);
      return choisissable(cible) ? cible : actif;
    }

    function ouvrir(index = select.selectedIndex) {
      if (select.disabled) return;
      if (!ouverte) {
        ouverte = true;
        bouton.setAttribute("aria-expanded", "true");
        liste.classList.remove("select-menu__liste--haut");
        liste.classList.add("show");
        const cadre = bouton.getBoundingClientRect();
        const place = window.innerHeight - cadre.bottom;
        if (place < liste.offsetHeight + 8 && cadre.top > place) liste.classList.add("select-menu__liste--haut");
      }
      activer(choisissable(index) ? index : premiere());
    }

    function fermer() {
      if (!ouverte) return;
      ouverte = false;
      bouton.setAttribute("aria-expanded", "false");
      bouton.removeAttribute("aria-activedescendant");
      elements[actif]?.classList.remove("active");
      elements[actif]?.setAttribute("aria-selected", "false");
      liste.classList.remove("show");
    }

    function choisir(index) {
      if (!choisissable(index)) return;
      if (select.selectedIndex !== index) {
        select.selectedIndex = index;
        select.dispatchEvent(new Event("change", { bubbles: true }));
      }
      effacerErreur();
      afficherValeur();
    }

    // Recherche par les premières lettres : une même lettre répétée passe d'une option à la suivante.
    function chercher(lettre) {
      clearTimeout(minuterie);
      minuterie = setTimeout(() => { recherche = ""; }, 500);
      recherche += lettre.toLowerCase();
      const repetee = [...recherche].every(c => c === recherche[0]);
      const texte = repetee ? recherche[0] : recherche;
      const depart = ouverte ? actif : select.selectedIndex;
      for (let pas = repetee ? 1 : 0; pas <= options.length; pas += 1) {
        const index = (depart + pas + options.length) % options.length;
        const nom = (options[index].dataset.libelle ?? options[index].text).toLowerCase();
        if (choisissable(index) && nom.startsWith(texte)) return index;
      }
      return null;
    }

    bouton.addEventListener("keydown", event => {
      const { key, altKey, ctrlKey, metaKey } = event;
      const lettre = key.length === 1 && !ctrlKey && !metaKey && !altKey && (key !== " " || recherche !== "");
      if (lettre) {
        event.preventDefault();
        const index = chercher(key);
        if (index !== null) ouvrir(index);
        else if (!ouverte) ouvrir();
        return;
      }
      if (!ouverte) {
        if (["ArrowDown", "Enter", " "].includes(key)) ouvrir();
        else if (key === "ArrowUp" || key === "Home") ouvrir(premiere());
        else if (key === "End") ouvrir(derniere());
        else return;
        event.preventDefault();
        return;
      }
      switch (key) {
        case "ArrowDown": activer(voisine(actif, 1)); break;
        case "ArrowUp":
          if (altKey) { choisir(actif); fermer(); } else activer(voisine(actif, -1));
          break;
        case "Home": activer(premiere()); break;
        case "End": activer(derniere()); break;
        case "PageDown": activer(sauter(actif, PAGE)); break;
        case "PageUp": activer(sauter(actif, -PAGE)); break;
        case "Enter":
        case " ": choisir(actif); fermer(); break;
        case "Escape": fermer(); break;
        case "Tab": choisir(actif); fermer(); return; // le focus passe au champ suivant
        default: return;
      }
      event.preventDefault();
    });

    bouton.addEventListener("click", () => (ouverte ? fermer() : ouvrir()));
    bouton.addEventListener("blur", () => {
      if (ouverte) { choisir(actif); fermer(); }
    });
    liste.addEventListener("mousedown", event => event.preventDefault()); // le focus reste sur le champ
    liste.addEventListener("click", event => {
      const index = elements.indexOf(event.target.closest(".select-menu__option"));
      if (!choisissable(index)) return;
      choisir(index);
      fermer();
      bouton.focus();
    });
    label?.addEventListener("click", event => {
      event.preventDefault();
      bouton.focus();
    });

    // Champ obligatoire laissé vide : le navigateur ne peut pas montrer son message sur un <select> masqué.
    // Le message s'affiche sous le champ, relié par aria-describedby, et le premier champ concerné reçoit le focus.
    let erreur = null;
    const decrit = select.getAttribute("aria-describedby") ?? "";
    function effacerErreur() {
      if (!erreur) return;
      erreur.remove();
      erreur = null;
      bouton.classList.toggle("is-invalid", select.classList.contains("is-invalid"));
      if (!select.hasAttribute("aria-invalid")) bouton.removeAttribute("aria-invalid");
      if (decrit) bouton.setAttribute("aria-describedby", decrit);
      else bouton.removeAttribute("aria-describedby");
    }
    select.addEventListener("invalid", event => {
      event.preventDefault();
      if (!erreur) {
        erreur = document.createElement("div");
        erreur.id = `${id}-erreur-saisie`;
        erreur.className = "invalid-feedback d-block";
        conteneur.after(erreur);
      }
      erreur.textContent = select.validationMessage;
      bouton.classList.add("is-invalid");
      bouton.setAttribute("aria-invalid", "true");
      bouton.setAttribute("aria-describedby", `${decrit} ${erreur.id}`.trim());
      if (select.form?.querySelector(":invalid") === select) bouton.focus();
    });

    afficherValeur();
    instances.set(select, conteneur);
  }

  function initialiser(racine) {
    if (racine.matches?.("select[data-select-menu]")) creer(racine);
    racine.querySelectorAll?.("select[data-select-menu]").forEach(creer);
  }

  initialiser(document);
  window.htmx?.onLoad(initialiser);
})();
