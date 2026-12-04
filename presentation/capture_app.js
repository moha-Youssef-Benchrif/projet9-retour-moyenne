// Captures RÉELLES de l'application Streamlit (http://localhost:8501) pour le diaporama.
// Prérequis : l'application tourne ; puppeteer est fourni par dossier/tools (mermaid-cli) ; Edge installé.
const path = require("path");
const puppeteer = require(path.join(__dirname, "..", "dossier", "tools", "node_modules", "puppeteer"));

const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const OUT = path.join(__dirname, "assets");
const pause = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: true, args: ["--no-sandbox", "--disable-gpu"] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1500, height: 940, deviceScaleFactor: 1.5 });
  await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: "light" }]);
  await page.goto("http://localhost:8501", { waitUntil: "networkidle2", timeout: 90000 });
  await page.waitForFunction(() => document.body.innerText.includes("Z-score") && document.body.innerText.includes("Hypothèses"), { timeout: 90000 });
  await pause(6000);
  await page.screenshot({ path: path.join(OUT, "app_prix.png") });
  console.log("app_prix.png");

  const cliquerOnglet = async (nom) => {
    const ok = await page.evaluate((n) => {
      const t = [...document.querySelectorAll('[role="tab"]')].find((b) => b.innerText.trim() === n);
      if (t) { t.click(); return true; }
      return false;
    }, nom);
    if (!ok) throw new Error("onglet introuvable : " + nom);
    await pause(3500);
  };

  // fenêtre plus haute pour les onglets Régimes et Contrôles (graphique et tableau entiers)
  await page.setViewport({ width: 1500, height: 1500, deviceScaleFactor: 1.5 });
  await pause(2500);
  await cliquerOnglet("Régimes");
  await page.screenshot({ path: path.join(OUT, "app_regimes.png") });
  console.log("app_regimes.png");

  await cliquerOnglet("Contrôles");
  await page.evaluate(() => {
    const b = [...document.querySelectorAll("button")].find((x) => x.innerText.includes("Exécuter les contrôles"));
    if (b) b.click();
  });
  await pause(9000);
  await page.screenshot({ path: path.join(OUT, "app_controles.png") });
  console.log("app_controles.png");
  await browser.close();
})().catch((e) => { console.error("ÉCHEC :", e.message); process.exit(1); });
