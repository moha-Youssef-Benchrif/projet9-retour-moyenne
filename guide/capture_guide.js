// Captures RÉELLES de l'application pour le guide d'utilisation (guide/guide.md).
// Prérequis : l'application tourne (APP_URL, par défaut http://localhost:8501) avec le cache de données local ; Edge installé.
// Les captures de pages sont recadrées à partir de la barre de navigation ; elles s'ouvrent par liens directs.
const path = require("path");
const puppeteer = require(path.join(__dirname, "..", "dossier", "tools", "node_modules", "puppeteer"));

const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const BASE = process.env.APP_URL || "http://localhost:8501";
const OUT = path.join(__dirname, "captures");
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const HAUTEUR_MAX = 1000;

// [fichier, groupe, page, onglet à ouvrir (ou null), bouton à cliquer (ou null), hauteur maximale facultative]
const PAGES = [
  ["p_prix", "Signal", "Prix", null, null],
  ["p_zscore", "Signal", "Z-score", null, null],
  ["p_positions", "Signal", "Positions", null, null],
  ["p_capital", "Résultat", "Capital", null, null],
  ["p_mensuel", "Résultat", "Capital", "Rendements mensuels", null],
  ["p_drawdown", "Résultat", "Drawdown", null, null, 1650],   // hauteur plus grande : montre aussi « Les pires jours du marché »
  ["p_transactions", "Résultat", "Transactions", "Données détaillées et zoom", null],
  ["p_regimes", "Analyse", "Régimes", null, null],
  ["p_reglage", "Analyse", "Réglage vs Test", null, null],
  ["p_scenarios", "Analyse", "Scénarios", null, null],
  ["p_hasard", "Analyse", "Significativité", null, null],
  ["p_sensibilite", "Analyse", "Robustesse", null, null],
  ["p_cout", "Analyse", "Robustesse", "Coûts", null],
  ["p_diagnostic", "Analyse", "Diagnostic", null, null],
  ["p_comparaison", "Analyse", "Comparaison actifs", null, null],
  ["p_tracabilite", "Données", "Traçabilité", null, null],
  ["p_hypotheses", "Données", "Hypothèses", null, null],
  ["p_controles", "Contrôle et aide", "Contrôles", null, "Exécuter les contrôles de cohérence"],
  ["p_aide", "Contrôle et aide", "Aide et sources", null, null],
];

(async () => {
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: true, args: ["--no-sandbox", "--disable-gpu"] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1500, height: 2600, deviceScaleFactor: 1 });
  await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: "light" }]);

  const ouvrir = async (groupe, pg) => {
    const q = new URLSearchParams({ nav_groupe: groupe, nav_page: pg });
    await page.goto(`${BASE}/?${q.toString()}`, { waitUntil: "networkidle2", timeout: 90000 });
    await page.waitForFunction((n) => document.body.innerText.includes("Hypothèses modifiables") && document.body.innerText.includes(n), { timeout: 90000 }, pg);
    await pause(5000);
    const passe = await page.evaluate(() => {   // l'introduction guidée masquerait la page : on la passe
      const b = [...document.querySelectorAll("button")].find((x) => x.innerText.includes("Passer l'introduction"));
      if (b) { b.click(); return true; }
      return false;
    });
    if (passe) await pause(3500);
  };
  const cliquer = async (selecteur, texte) => {
    await page.evaluate((s, t) => {
      const el = [...document.querySelectorAll(s)].find((x) => x.innerText.trim().includes(t));
      if (el) el.click();
    }, selecteur, texte);
    await pause(5000);
  };

  if (!process.env.SANS_BARRE) {
    // accueil : fenêtre complète (en-tête, bandeaux, barre latérale)
    await page.setViewport({ width: 1500, height: 1250, deviceScaleFactor: 1 });
    await ouvrir("Signal", "Prix");
    await page.screenshot({ path: path.join(OUT, "accueil.png") });
    console.log("accueil.png");

    // barre latérale entière, rubriques dépliées
    await page.setViewport({ width: 1500, height: 2420, deviceScaleFactor: 1 });
    await ouvrir("Signal", "Prix");
    await cliquer("summary", "Coûts, capital et exécution");
    await cliquer("summary", "Validation et mesure");
    const barre = await page.$('[data-testid="stSidebar"]');
    await barre.screenshot({ path: path.join(OUT, "barre_laterale.png") });
    console.log("barre_laterale.png");
    if (process.env.SEULEMENT_BARRE) { await browser.close(); return; }   // régénérer la seule barre latérale
  }

  await page.setViewport({ width: 1500, height: 2600, deviceScaleFactor: 1 });
  for (const [fichier, groupe, pg, onglet, bouton, hmax] of PAGES) {
    await ouvrir(groupe, pg);
    if (onglet) await cliquer('[role="tab"]', onglet);
    if (bouton) await cliquer("button", bouton);
    await page.evaluate(() => {   // remet les conteneurs de défilement en haut : la zone est mesurée sans aucun défilement
      window.scrollTo(0, 0);
      for (const s of ['[data-testid="stMain"]', '[data-testid="stAppViewContainer"]']) {
        const el = document.querySelector(s); if (el) el.scrollTop = 0;
      }
    });
    await pause(1500);
    // boundingBox() renvoie des coordonnées de page, déjà corrigées du défilement
    const cont = await page.$('[data-testid="stMainBlockContainer"]');
    const nav = await cont.$('[data-testid="stButtonGroup"]');   // premier groupe de boutons du corps : la barre « Section »
    const rn = await nav.boundingBox(), rc = await cont.boundingBox();
    const hauteur = Math.min(rc.y + rc.height - rn.y, hmax || HAUTEUR_MAX);
    await page.screenshot({ path: path.join(OUT, fichier + ".png"), captureBeyondViewport: false,
      clip: { x: Math.max(rc.x - 4, 0), y: Math.max(rn.y - 4, 0), width: rc.width + 8, height: hauteur + 8 } });
    console.log(fichier + ".png", Math.round(hauteur));
  }
  await browser.close();
})().catch((e) => { console.error("ÉCHEC :", e.message); process.exit(1); });

