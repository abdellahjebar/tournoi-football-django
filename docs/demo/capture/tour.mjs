// Captures the real application for the guided tour: Biot Sophia FC joins the tournament and goes through every part of it.
// Usage, from docs/demo, on fresh demo data (python manage.py demo --reset):
//   node capture/tour.mjs [base-url] [base-url-without-elasticsearch]
// The second server is the same application with ELASTICSEARCH_URL pointing nowhere, to film the search fallback.
// Writes assets/tour/*.png, rects.json and the API responses shown in the film.
import { writeFileSync } from "node:fs";
import { session } from "./lib.mjs";

const OUT = "assets/tour";
const BASE = process.argv[2] ?? "http://localhost:8000";
const NO_ES = process.argv[3] ?? "http://localhost:8001";
const s = await session({ base: BASE, out: OUT });
// Every result of a paginated API list.
async function every(path) {
  const items = [];
  for (let page = 1; ; page++) {
    const r = await s.api("GET", `${path}${path.includes("?") ? "&" : "?"}page=${page}`);
    items.push(...r.body.results);
    if (!r.body.next) return items;
  }
}
const responses = {};
const TOAST = ".toaster > *";
const EQUIPE = "Biot Sophia FC";

// 1. Home, before the new team.
await s.go("/");
await s.shot("t01-accueil", { main: "main" });

// 2. Teams: create Biot Sophia FC, search the list, open its page.
await s.go("/equipes/");
await s.shot("t02-equipes-0", { nom: "#id_nom", ville: "#id_ville", bouton: "main form button[type=submit]" });
await s.click("#id_nom");
await s.type(EQUIPE);
await s.click("#id_ville");
await s.type("Biot");
await s.settle(250);
await s.shot("t02-equipes-1", { nom: "#id_nom", ville: "#id_ville", bouton: "main form button[type=submit]" });
await s.submit("main form button[type=submit]");
await s.shot("t02-equipes-2", { toast: TOAST }, { lignes: "#liste tbody tr" });
await s.click("#liste input[type=search]");
let swap = s.htmxSwap();
await s.type("bio");
await swap;
await s.shot("t02-equipes-3", { champ: "#liste input[type=search]" }, { lignes: "#liste tbody tr" });
const biot = (await s.api("GET", "/api/equipes/?search=Biot")).body.results.find((e) => e.nom === EQUIPE);
await s.submit(await s.mark("#liste tbody a", EQUIPE, "lien-biot"));
await s.shot("t02-equipe-page", { titre: "main h1" });

// 3. Players: create one for Biot, filter by position, move a free player to Biot, edit a player.
await s.go("/joueurs/");
await s.shot("t03-joueurs-0", { nom: "#id_nom", poste: "#id_poste-bouton", equipe: "#id_equipe-bouton", bouton: "main form button[type=submit]" });
await s.click("#id_nom");
await s.type("Lucas Ferrero");
await s.pickOption("#id_poste-bouton", "Attaquant");
await s.pickOption("#id_equipe-bouton", EQUIPE);
await s.shot("t03-joueurs-1", { formulaire: "main form", bouton: "main form button[type=submit]" });
await s.submit("main form button[type=submit]");
await s.shot("t03-joueurs-2", { toast: TOAST }, { lignes: "#liste tbody tr" });
swap = s.htmxSwap();
await s.click(await s.mark("#liste .segmented-control__item", "Gardien", "filtre-gardien"));
await swap;
await s.shot("t03-joueurs-3", { filtre: "#liste .segmented-control__item.active" }, { lignes: "#liste tbody tr" });
// A player without a team, moved to Biot from the row's menu.
const libres = (await every("/api/joueurs/")).filter((j) => !j.equipe);
const libre = libres[0];
await s.go(`/joueurs/?q=${encodeURIComponent(libre.nom)}`);
const menu = `#joueur-${libre.id} [data-bs-toggle=dropdown]`;
await s.shot("t03-joueurs-4", { ligne: `#joueur-${libre.id}`, menu }, { lignes: "#liste tbody tr" });
await s.click(menu);
await s.settle();
const choix = await s.mark(`#joueur-${libre.id} .dropdown-menu.show button`, EQUIPE, "choix-biot");
await s.shot("t03-joueurs-5", { liste: `#joueur-${libre.id} .dropdown-menu.show`, option: choix });
swap = s.htmxSwap();
await s.click(choix);
await swap;
await s.shot("t03-joueurs-6", { ligne: `#joueur-${libre.id}`, toast: TOAST });
// Edit Lucas Ferrero from the row's actions menu.
await s.go("/joueurs/?q=Lucas+Ferrero");
const lucas = (await s.api("GET", "/api/joueurs/?search=Ferrero")).body.results[0];
const actions = `#joueur-${lucas.id} [data-bs-toggle=dropdown]:last-of-type`;
await s.evaluate(`[...document.querySelectorAll('#joueur-${lucas.id} [data-bs-toggle=dropdown]')].pop().id = 'actions-lucas'`);
await s.click("#actions-lucas");
await s.settle();
const modifier = await s.mark("#actions-lucas + .dropdown-menu a", "Modifier", "lien-modifier");
await s.shot("t03-joueurs-7", { menu: "#actions-lucas", liste: "#actions-lucas + .dropdown-menu", option: modifier });
await s.submit(modifier);
await s.shot("t03-joueur-modifier-0", { titre: "main h1", formulaire: "main form", poste: "#id_poste-bouton" });
await s.pickOption("#id_poste-bouton", "Milieu");
await s.shot("t03-joueur-modifier-1", { formulaire: "main form", bouton: "main form button[type=submit]" });
await s.submit("main form button[type=submit]");
await s.shot("t03-joueurs-8", { toast: TOAST, ligne: `#joueur-${lucas.id}` });

// Nine more players for Biot, set up off screen through the API: the squad reaches the limit of 11.
const NOMS = ["Théo Gallo", "Enzo Rinaldi", "Maxime Albert", "Nathan Ricci", "Hugo Bellone", "Louis Carrel", "Jules Fabre", "Raphaël Orsini", "Noah Peyre"];
const POSTES = ["gardien", "defenseur", "defenseur", "defenseur", "milieu", "milieu", "milieu", "attaquant", "attaquant"];
for (const [i, nom] of NOMS.entries()) {
  const r = await s.api("POST", "/api/joueurs/", { nom, poste: POSTES[i], equipe: biot.id });
  if (r.status !== 201) throw new Error(`${nom}: ${r.status} ${JSON.stringify(r.body)}`);
}
// The twelfth: the form greys the full team out, and the API refuses it.
await s.go("/joueurs/");
await s.click("#id_equipe-bouton");
await s.settle();
await s.mark(".select-menu__liste.show .select-menu__option", EQUIPE, "option-biot");
await s.shot("t03-joueurs-limite", { liste: ".select-menu__liste.show", option: "#option-biot" });
responses.limite = await s.api("POST", "/api/joueurs/", { nom: "Adam Vidal", poste: "milieu", equipe: biot.id });

// 4. Captain, chosen among the squad on the team's page.
await s.go(`/equipes/${biot.id}/`);
await s.scrollTo("form[action$='/capitaine/']");
await s.shot("t04-capitaine-0", { formulaire: "form[action$='/capitaine/']", choix: "form[action$='/capitaine/'] .select-menu__bouton", bouton: "form[action$='/capitaine/'] button[type=submit]" }, { effectif: "main ul li" });
await s.pickOption("form[action$='/capitaine/'] .select-menu__bouton", "Lucas Ferrero");
await s.shot("t04-capitaine-1", { formulaire: "form[action$='/capitaine/']" });
await s.submit("form[action$='/capitaine/'] button[type=submit]");
await s.scrollTo("form[action$='/capitaine/']");
await s.shot("t04-capitaine-2", { formulaire: "form[action$='/capitaine/']", toast: TOAST, lucas: await s.mark("main ul li", "Lucas Ferrero", "ligne-lucas") }, { effectif: "main ul li" });

// 5. Matches: add Biot - Nice, generate the rest of the calendar, filter, delete one with its confirmation.
await s.go("/matchs/");
await s.shot("t05-matchs-0", { creation: ".card:has(#id_date) form", domicile: "#id_equipe_domicile-bouton", calendrier: "form[action$='/calendrier/']" });
await s.pickOption("#id_equipe_domicile-bouton", EQUIPE);
await s.pickOption("#id_equipe_exterieur-bouton", "Nice Riviera FC");
await s.evaluate("document.querySelector('#id_date').value = '2027-04-10'");
await s.settle(250);
await s.shot("t05-matchs-1", { formulaire: ".card:has(#id_date) form", bouton: ".card:has(#id_date) form button[type=submit]" });
await s.submit(".card:has(#id_date) form button[type=submit]");
await s.shot("t05-matchs-2", { toast: TOAST, calendrier: "form[action$='/calendrier/'] button" });
await s.submit("form[action$='/calendrier/'] button");
await s.shot("t05-matchs-3", { toast: TOAST, filtre: "#filtre-equipe-choix-bouton" }, { lignes: "#liste tbody tr" });
await s.pickOption("#filtre-equipe-choix-bouton", EQUIPE);
await s.htmxSwap();
await s.shot("t05-matchs-4", { filtre: "#filtre-equipe" }, { lignes: "#liste tbody tr" });
const aSupprimer = await s.mark("#liste tbody tr", "Vence Baous", "ligne-supprimer");
await s.evaluate("[...document.querySelectorAll('#ligne-supprimer [data-bs-toggle=dropdown]')].pop().id = 'actions-match'");
await s.shot("t05-matchs-4b", { menu: "#actions-match" });
await s.click("#actions-match");
await s.settle();
const supprimer = await s.mark("#actions-match + .dropdown-menu a", "Supprimer", "lien-supprimer");
await s.shot("t05-matchs-5", { ligne: aSupprimer, liste: "#actions-match + .dropdown-menu", option: supprimer });
await s.click(supprimer);
await s.settle(700);
await s.shot("t05-matchs-6", { dialogue: "#confirmation .modal-content", bouton: "#confirmation [data-confirm-form] button[type=submit]" });
await s.submit("#confirmation [data-confirm-form] button[type=submit]");
await s.shot("t05-matchs-7", { toast: TOAST }, { lignes: "#liste tbody tr" });

// 6. Results: Biot beats Nice 2-1 on the row, then its scorers.
const tous = await every("/api/matchs/");
const match = tous.find((m) => m.equipe_domicile_nom === EQUIPE && m.equipe_exterieur_nom === "Nice Riviera FC");
const ROW = `form.score-form[action$='/${match.id}/score/']`;
await s.go(`/matchs/?equipe=${biot.id}`);
await s.scrollTo(ROW);
await s.shot("t06-score-0", { ligne: ROW, domicile: `${ROW} [name=buts_domicile]`, exterieur: `${ROW} [name=buts_exterieur]`, bouton: `${ROW} button` });
await s.click(`${ROW} [name=buts_domicile]`);
await s.type("2");
await s.settle(250);
await s.shot("t06-score-a", { ligne: ROW });
await s.click(`${ROW} [name=buts_exterieur]`);
await s.type("1");
await s.settle(250);
await s.shot("t06-score-b", { ligne: ROW });
swap = s.htmxSwap();
await s.click(`${ROW} button`);
await swap;
await s.shot("t06-score-1", { toast: TOAST }, { lignes: "#liste tbody tr" });
await s.go(`/matchs/${match.id}/`);
await s.shot("t06-buts-0", { titre: "main h1", ajout: "form[action$='/buts/'] button[type=submit]" });
// The form goes away once every goal of the score has its scorer.
for (const [n, [nom, minute]] of [["Lucas Ferrero", "21"], ["Quentin Arnaud", "55"], ["Enzo Rinaldi", "88"]].entries()) {
  await s.pickOption("form[action$='/buts/'] .select-menu__bouton", nom);
  await s.click("form[action$='/buts/'] [name=minute]");
  await s.type(minute);
  await s.submit("form[action$='/buts/'] button[type=submit]");
  await s.shot(`t06-buts-${n + 1}`, { titre: "main h1", toast: TOAST, ...(n < 2 && { ajout: "form[action$='/buts/'] button[type=submit]" }) }, { buts: "main table tbody tr" });
}

// 7. Standings with Biot, then the top scorers.
await s.go("/classement/");
await s.shot("t07-classement-0", { table: "table" }, { lignes: "table:first-of-type tbody tr" });
await s.scrollTo("table:last-of-type");
await s.shot("t07-classement-1", { buteurs: "table:last-of-type" }, { lignes: "table:last-of-type tbody tr" });

// 8. Search: Biot by name, the players filter, a typo tolerated by Elasticsearch, then the same typo without it.
await s.go("/recherche/");
await s.click("#recherche-q");
for (const [i, c] of [..."biot"].entries()) {
  swap = s.htmxSwap();
  await s.type(c);
  await swap;
  if (i === 3) await s.shot("t08-recherche-0", { champ: "#recherche-q" }, { liens: "main a" });
}
swap = s.htmxSwap();
await s.click(await s.mark("main .segmented-control__item", "Joueur", "filtre-joueurs"));
await swap;
await s.shot("t08-recherche-1", { filtre: "main .segmented-control__item.active" }, { liens: "main a" });
await s.go("/recherche/?q=nicce");
await s.shot("t08-recherche-2", { champ: "#recherche-q" }, { liens: "main a" });
await s.go("/recherche/?q=nicce", NO_ES);
await s.shot("t08-recherche-3", { champ: "#recherche-q", bandeau: "main .alert" }, { liens: "main a" });

// 9. A team that has played cannot be deleted: the dialog explains why.
await s.go(`/equipes/${biot.id}/`);
await s.click("main a[data-bs-target='#supprimer-equipe']");
await s.settle(700);
await s.shot("t09-suppression", { dialogue: "#supprimer-equipe .modal-content" });

// 10. API: the Swagger documentation, then real responses.
await s.go("/api/docs/");
await s.settle(2500);
await s.shot("t10-swagger", { main: "body" });
responses.equipe = await s.api("GET", `/api/equipes/${biot.id}/`);
responses.suppression = await s.api("DELETE", `/api/equipes/${biot.id}/`);
responses.health = await s.api("GET", "/health/");

// 11. Home again, with the new team in the numbers.
await s.go("/");
await s.shot("t11-accueil", { main: "main" });

responses.ids = { equipe: biot.id, joueur: lucas.id, match: match.id };
writeFileSync(`${OUT}/responses.json`, JSON.stringify(responses, null, 2));
s.save();
// Boxes, addresses and responses as a script, for the film's chapters to place the camera, the cursor and the API cards.
writeFileSync(`${OUT}/data.js`, `window.TOUR_RECTS = ${JSON.stringify(s.rects)};
window.TOUR_RESPONSES = ${JSON.stringify(responses)};
`);
s.close();
process.exit(0);
