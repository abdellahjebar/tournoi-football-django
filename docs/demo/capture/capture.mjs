// Captures the real application for the tour's opening and the README loop: Nice wins 2-1 at Antibes and takes the lead.
// Usage, from docs/demo, on fresh demo data (python manage.py demo --reset): node capture/capture.mjs [base-url]
// Writes assets/captures/*.png, rects.json and api-classement.json, and a copy for the loop's project in boucle/.
import { cpSync, writeFileSync } from "node:fs";
import { session } from "./lib.mjs";

const OUT = "assets/captures";
const s = await session({ base: process.argv[2] ?? "http://localhost:8000", out: OUT });

// 1. Home: the tournament at a glance.
await s.go("/");
await s.shot("01-accueil", { main: "main" });

// 2. Standings before the match: Antibes leads.
await s.go("/classement/");
await s.shot("02-classement-avant", { table: "table" }, { lignes: "table:first-of-type tbody tr" });

// 3. Search while typing: each letter is a real htmx response.
await s.go("/recherche/");
await s.shot("03-recherche-0", { champ: "#recherche-q" });
await s.click("#recherche-q");
for (const [i, c] of [..."nic"].entries()) {
  const swapped = s.htmxSwap();
  await s.type(c);
  await swapped;
  await s.shot(`03-recherche-${i + 1}`, { champ: "#recherche-q" }, { liens: "main a" });
}

// 4. The score of Antibes Remparts - Nice Riviera FC, typed on its row.
await s.go("/matchs/");
const matchs = await s.api("GET", "/api/matchs/?page_size=100");
const PK = matchs.body.results.find((m) => m.equipe_domicile_nom === "Antibes Remparts" && m.equipe_exterieur_nom === "Nice Riviera FC").id;
const ROW = `form.score-form[action$='/${PK}/score/']`;
if (!(await s.evaluate(`!!document.querySelector(${JSON.stringify(ROW)})`))) await s.go("/matchs/?page=2");
await s.scrollTo(ROW);
await s.evaluate(`document.querySelector(${JSON.stringify(ROW)}).closest('tr').id = 'ligne-demo'`);
await s.shot("04-matchs-0", { tr: "#ligne-demo", ligne: ROW, domicile: `${ROW} [name=buts_domicile]`, exterieur: `${ROW} [name=buts_exterieur]`, bouton: `${ROW} button` });
await s.click(`${ROW} [name=buts_domicile]`);
await s.type("1");
await s.settle();
await s.shot("04-matchs-1", { domicile: `${ROW} [name=buts_domicile]` });
await s.click(`${ROW} [name=buts_exterieur]`);
await s.type("2");
await s.settle();
await s.shot("04-matchs-2", { exterieur: `${ROW} [name=buts_exterieur]`, bouton: `${ROW} button` });
const saved = s.htmxSwap();
await s.click(`${ROW} button`);
await saved;
await s.shot("04-matchs-3", { toast: ".toaster > *" }, { lignes: "#liste tbody tr" });

// 5. The match page: who scored.
await s.go(`/matchs/${PK}/`);
await s.shot("05-match-0", { titre: "main h1", formulaire: "form[action$='/buts/']" });
const buts = [["Nice", "12"], ["Antibes", "47"], ["Nice", "83"]];
for (const [n, [equipe, minute]] of buts.entries()) {
  if (n === 0) {
    await s.click("form[action$='/buts/'] .select-menu__bouton");
    await s.settle();
    await s.shot("05-match-liste", { liste: ".select-menu__liste.show" });
    await s.click("form[action$='/buts/'] .select-menu__bouton");
    await s.settle(250);
  }
  await s.pickOption("form[action$='/buts/'] .select-menu__bouton", equipe);
  await s.click("form[action$='/buts/'] [name=minute]");
  await s.type(minute);
  await s.submit("form[action$='/buts/'] button[type=submit]");
  await s.shot(`05-match-${n + 1}`, { titre: "main h1", toast: ".toaster > *" }, { buts: "main table tbody tr" });
}

// 6. Standings after: Nice takes the lead.
await s.go("/classement/");
await s.shot("06-classement-apres", { table: "table" }, { lignes: "table:first-of-type tbody tr" });

// 7. The same standings through the API.
const api = await s.api("GET", "/api/equipes/classement/");
writeFileSync(`${OUT}/api-classement.json`, JSON.stringify(api.body, null, 2));

s.save();
cpSync(OUT, "boucle/assets/captures", { recursive: true });
s.close();
process.exit(0);
