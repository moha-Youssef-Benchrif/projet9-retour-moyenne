// Captures RÉELLES de l'application Streamlit (http://localhost:8501) pour le diaporama.
// Prérequis : l'application tourne ; puppeteer est fourni par dossier/tools (mermaid-cli) ; Edge installé.
// Les pages s'ouvrent par LIENS DIRECTS (?nav_groupe=…&nav_page=…), sans cliquer d'onglet.
const path = require("path");
const puppeteer = require(path.join(__dirname, "..", "dossier", "tools", "node_modules", "puppeteer"));

const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const BASE = process.env.APP_URL || "http://localhost:8501";
const OUT = path.join(__dirname, "assets");
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const lien = (groupe, pageNom) => `${BASE}/?nav_groupe=${encodeURIComponent(groupe)}&nav_page=${encodeURIComponent(pageNom)}`;

(async () => {
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: true, args: ["--no-sandbox", "--disable-gpu"] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1500, height: 1250, deviceScaleFactor: 1.5 });
  await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: "light" }]);

  const ouvrir = async (groupe, pageNom) => {
    await page.goto(lien(groupe, pageNom), { waitUntil: "networkidle2", timeout: 90000 });
    await page.waitForFunction((n) => document.body.innerText.includes("Hypothèses modifiables") && document.body.innerText.includes(n), { timeout: 90000 }, pageNom);
    await pause(5000);
    await passerIntroduction();
  };
  const passerIntroduction = async () => {   // la capture montre l'application en usage, sans le bandeau d'introduction
    const ok = await page.evaluate(() => {
      const b = [...document.querySelectorAll("button")].find((x) => x.innerText.includes("Passer l'introduction"));
      if (b) { b.click(); return true; }
      return false;
    });
    if (ok) await pause(3500);
  };

  await ouvrir("Signal", "Prix");
  await page.screenshot({ path: path.join(OUT, "app_prix.png") });
  console.log("app_prix.png");

  // fenêtre plus haute pour les pages Régimes et Contrôles (graphique et tableau entiers)
  await page.setViewport({ width: 1500, height: 1750, deviceScaleFactor: 1.5 });
  await ouvrir("Analyse", "Régimes");
  await page.screenshot({ path: path.join(OUT, "app_regimes.png") });
  console.log("app_regimes.png");

  await page.setViewport({ width: 1500, height: 1500, deviceScaleFactor: 1.5 });
  await ouvrir("Contrôle et aide", "Contrôles");
  await page.evaluate(() => {
    const b = [...document.querySelectorAll("button")].find((x) => x.innerText.includes("Exécuter les contrôles"));
    if (b) b.click();
  });
  await pause(9000);
  await page.screenshot({ path: path.join(OUT, "app_controles.png") });
  console.log("app_controles.png");
  await browser.close();
})().catch((e) => { console.error("ÉCHEC :", e.message); process.exit(1); });
