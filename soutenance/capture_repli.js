// Captures RÉELLES de l'application, pour la solution de repli de la démonstration (réseau ou application indisponibles).
// Prérequis : l'application tourne (APP_URL, par défaut http://localhost:8501) avec le cache de données local ; Edge installé.
// Chaque capture correspond à une étape de DEMO.md ; les scénarios s'ouvrent par LIEN DIRECT (paramètres d'URL de l'application).
const path = require("path");
const puppeteer = require(path.join(__dirname, "..", "dossier", "tools", "node_modules", "puppeteer"));

const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const BASE = process.env.APP_URL || "http://localhost:8501";
const OUT = path.join(__dirname, "repli");
const pause = (ms) => new Promise((r) => setTimeout(r, ms));

// [fichier, groupe, page, paramètres supplémentaires, texte à attendre]
const ETAPES = [
  ["01_hypotheses", "Données", "Hypothèses", {}, "Hypothèses"],
  ["02_tracabilite", "Données", "Traçabilité", {}, "Traçabilité"],
  ["03_zscore", "Signal", "Z-score", {}, "Z-score"],
  ["04_positions", "Signal", "Positions", {}, "Positions"],
  ["05_capital_base", "Résultat", "Capital", {}, "Capital"],
  ["06_capital_fenetre40", "Résultat", "Capital", { hyp_fenetre: "40" }, "Capital"],
  ["07_reglage_test_spy", "Analyse", "Réglage vs Test", {}, "Réglage vs Test"],
  ["08_reglage_test_tlt", "Analyse", "Réglage vs Test", { ticker: "TLT" }, "Réglage vs Test"],
];

(async () => {
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: true, args: ["--no-sandbox", "--disable-gpu"] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1500, height: 1150, deviceScaleFactor: 1 });
  await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: "light" }]);
  for (const [fichier, groupe, pg, extra, attendu] of ETAPES) {
    const q = new URLSearchParams({ nav_groupe: groupe, nav_page: pg, ...extra });
    await page.goto(`${BASE}/?${q.toString()}`, { waitUntil: "networkidle2", timeout: 90000 });
    await page.waitForFunction((n) => document.body.innerText.includes("Hypothèses modifiables") && document.body.innerText.includes(n), { timeout: 90000 }, attendu);
    await pause(5000);
    await page.evaluate(() => {   // l'introduction guidée masquerait la page : on la passe
      const b = [...document.querySelectorAll("button")].find((x) => x.innerText.includes("Passer l'introduction"));
      if (b) b.click();
    });
    await pause(3500);
    await page.screenshot({ path: path.join(OUT, fichier + ".png") });
    console.log(fichier + ".png");
  }
  await browser.close();
})().catch((e) => { console.error("ÉCHEC :", e.message); process.exit(1); });
