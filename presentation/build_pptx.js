/* Diaporama explicatif — Projet 9 : trading par retour à la moyenne.
 * Destinataire : l'enseignant (présentation orale, environ 25 minutes pour 17 diapositives, suivies de 8 diapositives d'annexes pour la révision et les questions).
 *
 * Sources des chiffres : résultats RÉELS exécutés le 2026-12-05 (données jusqu'au 2026-12-04) (paramètres par défaut, long seulement),
 * voir RAPPORT.md. Les figures « prix » et « z-score » viennent de DONNÉES FICTIVES de démonstration
 * (dossier/figures.py), signalées comme telles sur la diapositive.
 *
 * Usage : node presentation/build_pptx.js   (après `npm install` dans presentation/ et capture_app.js)
 */
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { execSync } = require("child_process");
// Identité : lue dans identite.json (racine du projet) ; un champ vide reste « [à renseigner] », jamais inventé.
const IDENT = (() => {
  let brut = {};
  try { brut = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "identite.json"), "utf-8")); } catch (e) { brut = {}; }
  const lire = (k) => (typeof brut[k] === "string" && brut[k].trim() ? brut[k].trim() : "[à renseigner]");
  return { auteur: lire("auteur"), etablissement: lire("etablissement"), filiere: lire("filiere"), encadrant: lire("encadrant"), annee: lire("annee") };
})();

// Le thème (couleurs du jeu de diapositives) est appliqué par `apply_theme.js`, script du skill PPTX de Claude Code.
// Indiquez son dossier dans la variable d'environnement PPTX_SKILL_DIR ; sans lui, les couleurs de thème restent celles d'Office.
const SKILL = process.env.PPTX_SKILL_DIR || "";
let applyTheme = async () => console.warn("AVERTISSEMENT : PPTX_SKILL_DIR non défini, thème non appliqué (couleurs par défaut d'Office).");
if (SKILL) ({ applyTheme } = require(SKILL.replace(/\\/g, "/") + "/scripts/apply_theme.js"));

const RACINE = path.resolve(__dirname, "..");
const ASSETS = path.join(__dirname, "assets");
const BUILD = path.join(RACINE, "dossier", "build");
const SORTIE = path.join(RACINE, "Projet9_Presentation.pptx");

// ----------------------------------------------------------------------------- thème
const THEME = {
  name: "Retour a la moyenne",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2A30", lt1: "FFFFFF", dk2: "0B3C49", lt2: "EAF3F2",
    accent1: "0B7A75", accent2: "E3A02E", accent3: "C0392B", accent4: "2E8B57", accent5: "6C7A89", accent6: "5B8DB8",
    hlink: "0B7A75", folHlink: "6C7A89",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33" x 7.5"
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Projet 9 - Trading par retour à la moyenne";
pres.subject = "Présentation explicative (projet éducatif)";
pres.author = "Projet 9";
const C = pres.SchemeColor;

// ----------------------------------------------------------------------------- layouts
const FOOT = "Projet 9 · Retour à la moyenne · projet éducatif, non un conseil en investissement";
pres.defineSlideMaster({
  title: "TITRE", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.9, w: 7.6, h: 2.2, fontSize: 46, bold: true, color: C.background1, align: "left", valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.3, w: 7.4, h: 1.2, fontSize: 20, color: C.background2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU", background: { color: C.background1 },
  slideNumber: { x: 12.35, y: 7.02, w: 0.5, h: 0.3, fontSize: 11, color: C.accent5, align: "right" },
  objects: [{ text: { text: FOOT, options: { x: 0.6, y: 7.02, w: 10, h: 0.3, fontSize: 11, color: C.accent5, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontSize: 36, bold: true, color: C.text2, align: "left", valign: "middle", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "FIN", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.6, w: 11.7, h: 0.95, fontSize: 38, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: "" } },
  ],
});

// ----------------------------------------------------------------------------- aides
let compteur = 0;
const nom = (p) => `${p}-${++compteur}`;
const texte = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, valign: "top", objectName: nom("texte"), ...o });
function carte(s, x, y, w, h, fill) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.12, fill: { color: fill || C.background2 }, line: { color: fill || C.background2, width: 0.5 }, objectName: nom("carte") });
}
function pastille(s, t, x, y, w, fill) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h: 0.34, rectRadius: 0.17, fill: { color: fill }, line: { color: fill, width: 0.5 }, objectName: nom("pastille") });
  texte(s, t, { x, y, w, h: 0.34, fontSize: 12, bold: true, color: C.background1, align: "center", valign: "middle" });
}
async function icone(Comp, hex) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { size: "256" })).replace(/currentColor/g, "#" + hex);
  const buf = await sharp(Buffer.from(svg)).resize(256, 256, { fit: "contain", background: { r: 0, g: 0, b: 0, alpha: 0 } }).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
async function rond(s, Comp, x, y, d, fond, hexIcone, alt) {
  s.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: fond }, line: { color: fond, width: 0.5 }, objectName: nom("rond") });
  const k = d * 0.5;
  s.addImage({ data: await icone(Comp, hexIcone), x: x + (d - k) / 2, y: y + (d - k) / 2, w: k, h: k, altText: alt, objectName: nom("icone") });
}
function puces(items, o = {}) {
  return items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 6, ...o } }));
}
const img = (s, fichier, x, y, w, alt) => {
  const dim = require("sharp");
  return { fichier, x, y, w, alt };
};
async function image(s, fichier, x, y, w, alt, h) {
  const meta = await sharp(fichier).metadata();
  const hh = h || (w * meta.height) / meta.width;
  s.addImage({ path: fichier, x, y, w, h: hh, altText: alt, objectName: nom("image") });
  return hh;
}

async function preparerFlux() {
  // diagramme Mermaid SANS sa légende intégrée : plus grand sur la diapositive ; la légende est refaite en pastilles natives
  const src = fs.readFileSync(path.join(RACINE, "dossier", "diagrammes", "flux.mmd"), "utf-8").split("\r\n").join("\n");
  const sans = src.replace(/\n    subgraph L\["Légende"\][\s\S]*?\n    end\n/, "\n").replace(/\n    style L .*\n?/, "\n");
  if (sans.includes("Légende")) throw new Error("légende non retirée du diagramme");
  const mmd = path.join(ASSETS, "flux_diapo.mmd");
  fs.writeFileSync(mmd, sans, "utf-8");
  const bin = path.join(RACINE, "dossier", "tools", "node_modules", ".bin", "mmdc.cmd");
  const cfg = path.join(RACINE, "dossier", "tools", "puppeteer-config.json");
  const brut = path.join(ASSETS, "flux_diapo_brut.png");
  execSync(`"${bin}" -p "${cfg}" -i "${mmd}" -o "${brut}" -w 1800 -s 2 -b white`, { stdio: "pipe" });
  await sharp(brut).trim({ background: "#ffffff", threshold: 10 }).extend({ top: 12, bottom: 12, left: 12, right: 12, background: "#ffffff" }).toFile(path.join(ASSETS, "flux_diapo.png"));
}

(async () => {
  await preparerFlux();
  const I = {
    chart: await icone(fa.FaChartLine, HEX.lt1),
  };
  // recadrages des captures réelles de l'application
  // Zone utile de chaque capture (la page comporte désormais un en-tête et des cartes de synthèse au-dessus du contenu).
  const crop = async (src, dst, top) => {
    await sharp(path.join(ASSETS, src)).extract({ left: 545, top, width: 1620, height: 1000 }).toFile(path.join(ASSETS, dst));
  };
  await crop("app_regimes.png", "crop_regimes.png", 1385);
  await crop("app_controles.png", "crop_controles.png", 1235);

  // ============================================================ 1. Titre
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITRE", sectionTitle: "Introduction" });
  s.addText("Trading par retour à la moyenne", { placeholder: "title" });
  s.addText([
    { text: "Projet 9 : conception, méthode et résultats", options: { breakLine: true, fontSize: 22, bold: true } },
    { text: "Projet éducatif d'analyse historique, non un conseil en investissement", options: { breakLine: true, fontSize: 16 } },
    { text: `5 décembre 2026 · Auteur : ${IDENT.auteur}`, options: { fontSize: 16 } },
  ], { placeholder: "body" });
  s.addShape(pres.ShapeType.ellipse, { x: 9.2, y: 1.6, w: 3.6, h: 3.6, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0.5 }, objectName: nom("rond") });
  s.addImage({ data: I.chart, x: 10.0, y: 2.4, w: 2.0, h: 2.0, altText: "Icône de courbe de prix", objectName: nom("icone") });
  s.addNotes("Présenter le projet en une phrase : tester, sur des données réelles et de façon honnête, une stratégie de retour à la moyenne. Rappeler d'emblée que c'est un projet éducatif et que rien ici n'est un conseil en investissement.");

  // ============================================================ 2. Résumé
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Introduction" });
  s.addText("Ce que nous avons construit", { placeholder: "title" });
  texte(s, "Un prix qui s'écarte fortement de sa moyenne revient-il vers elle, après coûts et hors échantillon ?", { x: 0.6, y: 1.5, w: 12.1, h: 0.9, fontSize: 24, italic: true, color: C.text2, fontFace: "Cambria" });
  const stats = [["5", "ETF liquides cotés en USD : SPY, QQQ, IWM, GLD, TLT"], ["5 516", "barres quotidiennes par actif, de 2005 à 2026"], ["17", "pages en 5 groupes dans l'application Streamlit"], ["322", "tests automatiques, tous passés"]];
  stats.forEach(([n, l], i) => {
    const x = 0.6 + i * 3.1;
    carte(s, x, 2.7, 2.9, 2.5);
    texte(s, n, { x: x + 0.25, y: 2.85, w: 2.4, h: 1.1, fontSize: 54, bold: true, color: C.accent1, fontFace: "Cambria" });
    texte(s, l, { x: x + 0.25, y: 4.0, w: 2.45, h: 1.1, fontSize: 16, color: C.text1 });
  });
  texte(s, "Légende des statuts utilisée dans toute la présentation", { x: 0.6, y: 5.6, w: 8, h: 0.3, fontSize: 14, bold: true, color: C.text2 });
  pastille(s, "Fait exécuté", 0.6, 6.05, 1.9, C.accent4);
  pastille(s, "Choix méthodologique", 2.65, 6.05, 2.6, C.accent6);
  pastille(s, "Hypothèse saisie", 5.4, 6.05, 2.1, C.accent2);
  pastille(s, "À vérifier", 7.65, 6.05, 1.5, C.accent5);
  s.addNotes("Quatre chiffres suffisent : cinq actifs, plus de cinq mille barres par actif, dix-sept pages en cinq groupes, trois cent deux tests. La légende des statuts est importante : on distingue toujours ce qui a été exécuté, ce qui est un choix de méthode et ce qui est une hypothèse saisie.");

  // ============================================================ 3. L'idée
  pres.addSection({ title: "Méthode" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Méthode" });
  s.addText("L'idée : un écart qui se résorbe", { placeholder: "title" });
  const etapes = [["Mesurer l'écart", "z-score : distance du prix à sa moyenne mobile, en écarts-types"], ["Entrer si l'écart est extrême", "le prix est inhabituellement bas : on achète"], ["Sortir au retour", "dès que le prix revient près de sa moyenne"]];
  etapes.forEach(([t, d], i) => {
    const y = 1.55 + i * 1.2;
    s.addShape(pres.ShapeType.ellipse, { x: 0.6, y, w: 0.6, h: 0.6, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0.5 }, objectName: nom("rond") });
    texte(s, String(i + 1), { x: 0.6, y, w: 0.6, h: 0.6, fontSize: 22, bold: true, color: C.background1, align: "center", valign: "middle" });
    texte(s, t, { x: 1.4, y: y - 0.02, w: 4.5, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
    texte(s, d, { x: 1.4, y: y + 0.38, w: 4.5, h: 0.65, fontSize: 14, color: C.text1 });
  });
  carte(s, 0.6, 5.3, 5.3, 1.3);
  texte(s, "z = (P − MM) / s", { x: 0.85, y: 5.4, w: 4.8, h: 0.6, fontSize: 28, italic: true, color: C.text2, fontFace: "Cambria" });
  texte(s, "P : prix · MM : moyenne des 20 derniers prix · s : écart-type", { x: 0.85, y: 6.05, w: 4.8, h: 0.45, fontSize: 12, color: C.accent5 });
  await image(s, path.join(BUILD, "fig_prix.png"), 6.3, 1.55, 6.45, "Prix fictif avec moyenne mobile, bandes de Bollinger, entrées et sorties");
  texte(s, "Illustration sur données fictives de démonstration. Triangle : entrée ; croix : sortie.", { x: 6.3, y: 4.7, w: 6.45, h: 0.3, fontSize: 12, color: C.accent5 });
  carte(s, 6.3, 5.3, 6.45, 1.3, C.background2);
  texte(s, [{ text: "Une hypothèse, pas une garantie. ", options: { bold: true, color: C.accent3 } }, { text: "En tendance, l'écart peut s'aggraver au lieu de se résorber." }], { x: 6.55, y: 5.5, w: 5.95, h: 0.95, fontSize: 18, color: C.text1 });
  s.addNotes("Le retour à la moyenne est une hypothèse sur le comportement des prix. On mesure l'écart avec un z-score, on entre quand il est extrême, on sort quand il se résorbe. Le graphique est fictif : il illustre la mécanique, pas un résultat. Insister sur le dernier encadré : en tendance, la stratégie peut perdre.");

  // ============================================================ 4. Règles
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Méthode" });
  s.addText("Des règles d'entrée et de sortie simples", { placeholder: "title" });
  await image(s, path.join(BUILD, "fig_z.png"), 0.6, 1.55, 6.9, "Z-score fictif avec seuils d'entrée, de sortie et de stop");
  texte(s, "Z-score sur données fictives de démonstration. Seuils : entrée −2, sortie ±0,5, stop −4.", { x: 0.6, y: 4.5, w: 6.9, h: 0.3, fontSize: 12, color: C.accent5 });
  const regles = [[fa.FaSignInAlt, "Entrée", "z franchit −2 vers le bas"], [fa.FaSignOutAlt, "Sortie", "|z| redevient ≤ 0,5"], [fa.FaHandPaper, "Stop", "|z| ≥ 4, ou perte ≥ 10 % depuis l'entrée"], [fa.FaHourglassHalf, "Durée maximale", "20 jours de détention"]];
  for (let i = 0; i < regles.length; i++) {
    const [Ic, t, d] = regles[i];
    const y = 1.55 + i * 1.25;
    carte(s, 7.9, y, 4.85, 1.1);
    await rond(s, Ic, 8.1, y + 0.2, 0.7, C.accent1, HEX.lt1, "Icône " + t);
    texte(s, t, { x: 9.0, y: y + 0.17, w: 3.6, h: 0.35, fontSize: 18, bold: true, color: C.text2 });
    texte(s, d, { x: 9.0, y: y + 0.55, w: 3.6, h: 0.45, fontSize: 14, color: C.text1 });
  }
  pastille(s, "Hypothèse saisie", 0.6, 5.15, 2.1, C.accent2);
  texte(s, "Long seulement par défaut (long/short en option). Seuils fixés à l'avance, non optimisés sur le Test. Pas de retournement direct : il faut d'abord sortir.", { x: 0.6, y: 5.65, w: 6.9, h: 1.0, fontSize: 16, color: C.text1 });
  s.addNotes("Quatre règles. On entre quand z franchit moins deux, on sort quand il revient près de zéro, on coupe si l'écart s'aggrave trop ou si la perte atteint dix pour cent, et on ne garde jamais une position plus de vingt jours. Ces valeurs sont des hypothèses saisies : elles n'ont pas été optimisées sur le Test.");

  // ============================================================ 5. Fuite temporelle
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Méthode" });
  s.addText("Éviter la fuite temporelle", { placeholder: "title" });
  const boites = [["Clôture de t", "le signal est calculé avec les données jusqu'à t seulement"], ["Barre t+1", "la position prend effet : décalage appliqué une seule fois"], ["Rendement de t+1", "gagné par la position, jamais celui de t"]];
  boites.forEach(([t, d], i) => {
    const x = 0.6 + i * 4.2;
    carte(s, x, 1.55, 3.7, 1.9, i === 1 ? C.accent1 : C.background2);
    texte(s, t, { x: x + 0.25, y: 1.7, w: 3.2, h: 0.45, fontSize: 20, bold: true, color: i === 1 ? C.background1 : C.text2 });
    texte(s, d, { x: x + 0.25, y: 2.25, w: 3.2, h: 1.1, fontSize: 15, color: i === 1 ? C.background1 : C.text1 });
    if (i < 2) s.addShape(pres.ShapeType.line, { x: x + 3.75, y: 2.5, w: 0.4, h: 0, line: { color: C.text2, width: 3, endArrowType: "triangle" }, objectName: nom("fleche") });
  });
  const garde = [[fa.FaHistory, "Indicateurs causaux", "Fenêtre de 20 jours, jour inclus, aucune donnée postérieure"], [fa.FaStepForward, "Un seul décalage", "exposition de t = état de t−1 × levier"], [fa.FaCheckDouble, "Testé", "Un signal en t ne produit aucun rendement en t (4 tests dédiés)"]];
  for (let i = 0; i < garde.length; i++) {
    const [Ic, t, d] = garde[i];
    const x = 0.6 + i * 4.2;
    carte(s, x, 3.8, 3.7, 2.0);
    await rond(s, Ic, x + 0.25, 3.98, 0.65, C.accent1, HEX.lt1, "Icône " + t);
    texte(s, t, { x: x + 1.05, y: 4.05, w: 2.5, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
    texte(s, d, { x: x + 0.25, y: 4.8, w: 3.2, h: 0.9, fontSize: 14, color: C.text1 });
  }
  pastille(s, "Hypothèse saisie", 0.6, 6.15, 2.1, C.accent2);
  texte(s, "Exécution supposée au prix de clôture du signal : optimiste. Avec 2 barres de décalage, SPY perd environ 10 points sur le Test (84,1 % → 73,6 %).", { x: 2.9, y: 6.1, w: 9.85, h: 0.75, fontSize: 14, color: C.text1 });
  s.addNotes("C'est le point méthodologique central. Un signal calculé à la clôture de t ne peut produire d'effet qu'à t+1. Le décalage est appliqué à un seul endroit du code et testé. Il reste une hypothèse optimiste : on suppose pouvoir exécuter au prix de clôture même du signal. L'option deux barres mesure la sensibilité.");

  // ============================================================ 6. Parcours des données
  pres.addSection({ title: "Données et calculs" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Données et calculs" });
  s.addText("Le parcours des données", { placeholder: "title" });
  const fm = await sharp(path.join(ASSETS, "flux_diapo.png")).metadata();
  const wf = Math.min(12.15, (4.75 * fm.width) / fm.height);
  const hf = await image(s, path.join(ASSETS, "flux_diapo.png"), 0.6 + (12.15 - wf) / 2, 1.4, wf, "Diagramme du parcours des données de Yahoo Finance à l'interface, en quatre phases");
  const yl = 1.4 + hf + 0.2;
  pastille(s, "Entrée ou donnée", 0.6, yl, 1.9, C.accent2);
  pastille(s, "Calcul", 2.65, yl, 1.2, C.accent6);
  pastille(s, "Contrôle", 4.0, yl, 1.4, C.accent3);
  pastille(s, "Sortie", 5.55, yl, 1.2, C.accent4);
  texte(s, "Traits pleins : flux de données · pointillés : influence des paramètres ou contrôle", { x: 7.0, y: yl, w: 5.75, h: 0.34, fontSize: 12, color: C.accent5, valign: "middle" });
  s.addNotes("Suivre le diagramme de gauche à droite et de haut en bas : Yahoo Finance, le cache et le contrôle d'erreurs, le nettoyage, puis les indicateurs causaux, le signal, le décalage, la position, le rendement brut, les coûts, le rendement net, le capital, les métriques et l'interface. Les paramètres de l'utilisateur n'agissent que sur le signal et les coûts.");

  // ============================================================ 7. Cache
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Données et calculs" });
  s.addText("Le cache n'est jamais présenté comme frais", { placeholder: "title" });
  const statuts = [[C.accent4, "a_jour", "Téléchargement réussi pendant cette session", "bandeau vert, horodatage UTC de récupération"], [C.accent2, "cache", "Échec, ou simple lecture du cache", "bandeau orange avec le motif de l'erreur"], [C.accent3, "aucune", "Ni téléchargement valide, ni cache", "message d'erreur, rien n'est affiché"]];
  statuts.forEach(([col, st, d, e], i) => {
    const x = 0.6 + i * 4.2;
    carte(s, x, 1.55, 3.7, 2.3);
    pastille(s, st, x + 0.25, 1.75, 1.5, col);
    texte(s, d, { x: x + 0.25, y: 2.3, w: 3.2, h: 0.8, fontSize: 17, bold: true, color: C.text2 });
    texte(s, e, { x: x + 0.25, y: 3.1, w: 3.2, h: 0.65, fontSize: 14, color: C.text1 });
  });
  carte(s, 0.6, 4.15, 5.95, 2.6);
  texte(s, "Garanties", { x: 0.85, y: 4.3, w: 5.4, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
  texte(s, puces(["Un échec ne supprime jamais le dernier cache valide", "Chaque tentative est journalisée (trace.csv)", "L'heure de cotation n'est affichée que si Yahoo la fournit"]), { x: 0.85, y: 4.8, w: 5.45, h: 1.8, fontSize: 15, color: C.text1 });
  carte(s, 6.8, 4.15, 5.95, 2.6);
  texte(s, "Limites des données Yahoo", { x: 7.05, y: 4.3, w: 5.4, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
  texte(s, puces(["Source non officielle, usage personnel (README de yfinance)", "Historique ajusté recalculé à chaque dividende *", "Barres quotidiennes : pas d'heure de cotation"]), { x: 7.05, y: 4.8, w: 5.45, h: 1.5, fontSize: 15, color: C.text1 });
  texte(s, "* connaissance générale, non sourcée", { x: 7.05, y: 6.35, w: 5.4, h: 0.3, fontSize: 12, color: C.accent5 });
  s.addNotes("Règle d'or : un échec de téléchargement ne détruit jamais les dernières données valides, et l'interface ne présente jamais le cache comme frais. Trois statuts explicites. Chaque tentative est consignée dans un journal. Côté limites : Yahoo n'est pas une source officielle ; l'historique ajusté peut changer, c'est de la connaissance générale que je n'ai pas sourcée.");

  // ============================================================ 8. Métriques
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Données et calculs" });
  s.addText("Ce que l'on mesure", { placeholder: "title" });
  const metr = [
    ["Rendement net", "r_net = position × r − turnover × (frais + slippage)", "Frais 5 bps + slippage 2 bps par unité échangée (hypothèses saisies)"],
    ["Perte maximale (drawdown)", "DD = C / max(C) − 1", "Calculée sur la courbe de capital nette, jamais sur le brut"],
    ["Ratio de Sharpe", "(moy(r) − rf) / s(r) × √252", "Rendement excédentaire par unité de volatilité, annualisé"],
    ["CAGR", "(C_fin / C_0) ^ (252 / n) − 1", "Rendement annualisé composé sur 252 barres par an"],
  ];
  metr.forEach(([t, f, d], i) => {
    const x = 0.6 + (i % 2) * 6.2, y = 1.55 + Math.floor(i / 2) * 2.7;
    carte(s, x, y, 5.9, 2.45);
    texte(s, t, { x: x + 0.3, y: y + 0.2, w: 5.3, h: 0.4, fontSize: 20, bold: true, color: C.accent1 });
    texte(s, f, { x: x + 0.3, y: y + 0.8, w: 5.3, h: 0.75, fontSize: 19, italic: true, color: C.text2, fontFace: "Cambria" });
    texte(s, d, { x: x + 0.3, y: y + 1.6, w: 5.3, h: 0.7, fontSize: 14, color: C.text1 });
  });
  s.addNotes("Quatre mesures. Le rendement net déduit les coûts proportionnellement au turnover. Le drawdown est calculé sur la courbe nette. Le Sharpe et le CAGR sont annualisés sur deux cent cinquante-deux jours. Quand une métrique est impossible à calculer, par exemple sans transaction, l'application affiche non disponible plutôt qu'un zéro trompeur.");

  // ============================================================ 9. Réglage / Test
  pres.addSection({ title: "Validation et résultats" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Validation et résultats" });
  s.addText("Validation : Réglage puis Test", { placeholder: "title" });
  s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 1.6, w: 8.47, h: 1.2, rectRadius: 0.1, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0.5 }, objectName: nom("bloc-reglage") });
  s.addShape(pres.ShapeType.roundRect, { x: 9.15, y: 1.6, w: 3.6, h: 1.2, rectRadius: 0.1, fill: { color: C.accent2 }, line: { color: C.accent2, width: 0.5 }, objectName: nom("bloc-test") });
  texte(s, [{ text: "Réglage · 70 %", options: { bold: true, breakLine: true, fontSize: 22 } }, { text: "examiner et choisir les paramètres", options: { fontSize: 15 } }], { x: 0.9, y: 1.75, w: 7.9, h: 0.95, color: C.background1 });
  texte(s, [{ text: "Test · 30 %", options: { bold: true, breakLine: true, fontSize: 22 } }, { text: "hors échantillon", options: { fontSize: 15 } }], { x: 9.4, y: 1.75, w: 3.2, h: 0.95, color: C.text2 });
  texte(s, "2005-01-03  →  2020-05-05", { x: 0.6, y: 2.9, w: 8.47, h: 0.35, fontSize: 15, color: C.text1 });
  texte(s, "2020-05-06  →  2026-12-04", { x: 9.15, y: 2.9, w: 3.6, h: 0.35, fontSize: 15, color: C.text1 });
  const val = [["Coupure chronologique", "jamais de mélange aléatoire des dates"], ["Test initialisé avec le passé", "les données antérieures remplissent les fenêtres, sans compter leurs rendements"], ["Optimisation sur le Réglage", "critère fixé à l'avance ; le Test lui est inaccessible (testé)"]];
  val.forEach(([t, d], i) => {
    const x = 0.6 + i * 4.2;
    carte(s, x, 3.6, 3.7, 1.95);
    texte(s, t, { x: x + 0.25, y: 3.75, w: 3.2, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
    texte(s, d, { x: x + 0.25, y: 4.35, w: 3.2, h: 1.1, fontSize: 14, color: C.text1 });
  });
  carte(s, 0.6, 5.85, 12.15, 0.95, C.background2);
  texte(s, [{ text: "Limite honnête : ", options: { bold: true, color: C.accent3 } }, { text: "« le Test ne sert jamais à choisir les paramètres » est une discipline. L'interface affiche les métriques de Test ; elle ne l'interdit pas." }], { x: 0.85, y: 6.0, w: 11.65, h: 0.7, fontSize: 16, color: C.text1 });
  s.addNotes("Soixante-dix pour cent de l'historique pour le Réglage, trente pour cent pour le Test, découpés chronologiquement. Le Test est la seule évaluation hors échantillon. Soyons honnêtes : la règle de ne jamais choisir les paramètres sur le Test est une discipline de l'utilisateur, l'interface ne l'impose pas. De plus, la sensibilité présentée plus loin a été calculée sur le Test, à titre descriptif seulement.");

  // ============================================================ 10. Résultats
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Validation et résultats" });
  s.addText("Résultats sur le Test, données réelles", { placeholder: "title" });
  const actifs = ["SPY", "QQQ", "IWM", "GLD", "TLT"];
  const optsBase = {
    barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: [HEX.accent1, HEX.accent5],
    showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
    showTitle: true, titleFontSize: 15, titleFontFace: "+mn-lt", titleColor: HEX.dk2,
    catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, catAxisLabelPos: "low",
    valAxisLabelFontSize: 11, valAxisLabelFontFace: "+mn-lt", valAxisLabelColor: HEX.accent5,
    valGridLine: { color: "D9E2E1", size: 0.5 }, catGridLine: { style: "none" },
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelColor: HEX.dk1, dataLabelFormatCode: "0.0",
  };
  s.addChart(pres.charts.BAR, [
    { name: "Stratégie (net)", labels: actifs, values: [84.1, 73.2, 40.2, 18.1, -7.3] },
    { name: "Achat-conservation", labels: actifs, values: [179.9, 209.9, 137.1, 118.1, -39.6] },
  ], { ...optsBase, x: 0.6, y: 1.45, w: 6.05, h: 4.35, title: "Rendement net sur le Test (%)", valAxisMinVal: -100, valAxisMaxVal: 250, valAxisMajorUnit: 50, valAxisLabelFormatCode: "0" });
  s.addChart(pres.charts.BAR, [
    { name: "Stratégie (net)", labels: actifs, values: [-10.5, -11.2, -13.2, -10.0, -24.7] },
    { name: "Achat-conservation", labels: actifs, values: [-24.5, -35.1, -31.9, -34.9, -48.4] },
  ], { ...optsBase, x: 6.8, y: 1.45, w: 5.95, h: 4.35, title: "Perte maximale sur le Test (%)", valAxisMinVal: -60, valAxisMaxVal: 0, valAxisMajorUnit: 10, valAxisLabelFormatCode: "0", catAxisLabelPos: "high" });
  carte(s, 0.6, 5.95, 12.15, 0.85);
  texte(s, [{ text: "Moins de rendement, mais des pertes plus faibles : ", options: { bold: true, color: C.text2 } }, { text: "exposée 12 à 23 % du temps. Seulement 31 à 40 transactions de Test : trop peu pour conclure." }], { x: 0.85, y: 6.1, w: 11.65, h: 0.6, fontSize: 16, color: C.text1 });
  texte(s, "Paramètres par défaut, long seulement, exécutés le 2026-12-05 sur données Yahoo (jusqu'au 2026-12-04). Achat-conservation avec un seul coût d'entrée.", { x: 0.6, y: 6.78, w: 12.1, h: 0.22, fontSize: 10, color: C.accent5 });
  s.addNotes("Premier résultat réel, sur le Test hors échantillon. À gauche, le rendement net : la stratégie rapporte moins que l'achat-conservation sur les actifs qui ont fortement monté. À droite, la perte maximale : elle est plus faible sur les cinq actifs, ce qui est normal puisque la stratégie n'est exposée que douze à vingt-trois pour cent du temps. Avec trente et un à quarante transactions, on ne peut pas conclure statistiquement. Un test face à un timing aléatoire a ensuite été ajouté (page Significativité, voir l'annexe).");

  // ============================================================ 11. Sensibilité
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Validation et résultats" });
  s.addText("Des résultats sensibles aux hypothèses", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "SPY, rendement net sur le Test", labels: ["Base", "Frais ×4", "Décalage 2 barres", "Fenêtre 40 j", "Seuil d'entrée 2,5", "Long/short"], values: [84.1, 58.3, 73.6, 35.6, 37.7, 52.2] }], {
    barDir: "col", barGapWidthPct: 45, chartColors: [HEX.accent1, HEX.accent5, HEX.accent5, HEX.accent5, HEX.accent5, HEX.accent5],
    showLegend: false, showTitle: true, title: "SPY, rendement net sur le Test (%)", titleFontSize: 15, titleFontFace: "+mn-lt", titleColor: HEX.dk2,
    catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1,
    valAxisLabelFontSize: 11, valAxisLabelFontFace: "+mn-lt", valAxisLabelColor: HEX.accent5, valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 20,
    valGridLine: { color: "D9E2E1", size: 0.5 }, catGridLine: { style: "none" },
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt", dataLabelColor: HEX.dk1, dataLabelFormatCode: "0.0",
    x: 0.6, y: 1.45, w: 7.5, h: 4.6,
  });
  carte(s, 8.4, 1.55, 4.35, 2.35);
  texte(s, "Un seul paramètre suffit", { x: 8.65, y: 1.7, w: 3.9, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
  texte(s, "Fenêtre de 40 jours ou seuil à 2,5 : le rendement net est divisé par plus de 2. Risque de surajustement si l'on choisissait ces valeurs a posteriori.", { x: 8.65, y: 2.2, w: 3.9, h: 1.6, fontSize: 15, color: C.text1 });
  carte(s, 8.4, 4.1, 4.35, 2.0);
  texte(s, "L'échec de TLT", { x: 8.65, y: 4.25, w: 3.9, h: 0.4, fontSize: 18, bold: true, color: C.accent3 });
  texte(s, "−7,3 % net et −24,7 % de perte maximale, alors que son prix baisse de 39,6 %. Les diagnostics ne montrent pas de mémoire différente de celle de SPY.", { x: 8.65, y: 4.75, w: 3.9, h: 1.3, fontSize: 15, color: C.text1 });
  texte(s, "Scénarios calculés sur le Test à titre descriptif ; aucun paramètre n'a été modifié ensuite. À ne pas utiliser pour choisir de nouveaux paramètres.", { x: 0.6, y: 6.3, w: 12.1, h: 0.5, fontSize: 13, color: C.accent5 });
  s.addNotes("La sensibilité : changer un seul paramètre fait varier fortement le résultat. Attention, ces scénarios ont été calculés sur le Test, simplement pour décrire la fragilité ; on ne s'en sert pas pour choisir des paramètres. Le cas de TLT : le prix baisse de 39,6 % et la stratégie perd 7,3 %. L'explication « en tendance, le retour à la moyenne ne se produit pas » est plausible mais les diagnostics de l'annexe A8 ne la confirment pas : Hurst, ADF et demi-vie de TLT sont comparables à ceux de SPY.");

  // ============================================================ 12. Application
  pres.addSection({ title: "L'outil" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "L'outil" });
  s.addText("L'application : dix-sept pages, cinq groupes", { placeholder: "title" });
  const groupes = [[fa.FaChartLine, "Signal", "Prix · Z-score · Positions"], [fa.FaWallet, "Résultat", "Capital · Drawdown · Transactions"], [fa.FaSearch, "Analyse", "Régimes · Réglage vs Test · Scénarios · Significativité · Robustesse · Diagnostic · Comparaison actifs"], [fa.FaDatabase, "Données", "Traçabilité · Hypothèses"], [fa.FaShieldAlt, "Contrôle et aide", "Contrôles · Aide et sources"]];
  for (let i = 0; i < groupes.length; i++) {
    const [Ic, t, d] = groupes[i];
    const y = 1.5 + i * 1.04;
    carte(s, 0.6, y, 5.5, 0.92);
    await rond(s, Ic, 0.75, y + 0.14, 0.64, C.accent1, HEX.lt1, "Icône " + t);
    texte(s, t, { x: 1.6, y: y + 0.1, w: 4.4, h: 0.32, fontSize: 16, bold: true, color: C.text2 });
    texte(s, d, { x: 1.6, y: y + 0.46, w: 4.4, h: 0.4, fontSize: d.length > 52 ? 10.5 : 13, color: C.text1 });
  }
  await sharp(path.join(ASSETS, "app_prix.png")).extract({ left: 520, top: 60, width: 1720, height: 1500 }).toFile(path.join(ASSETS, "crop_prix.png"));
  const h12 = await image(s, path.join(ASSETS, "crop_prix.png"), 6.45, 1.5, 4.9, "Capture de l'application : en-tête de méthode, cartes de synthèse et graphique des prix");
  texte(s, "Capture réelle de l'application (SPY, données en cache : bandeau orange).", { x: 6.45, y: 1.5 + h12 + 0.05, w: 6.3, h: 0.3, fontSize: 12, color: C.accent5 });
  texte(s, "Navigation à deux niveaux (groupes, puis pages), avec liens directs. En-tête de méthode, statut des données et cartes de synthèse du Test toujours visibles.", { x: 6.45, y: 1.5 + h12 + 0.4, w: 6.3, h: 0.7, fontSize: 13, color: C.text1 });
  s.addNotes("L'interface est une application Streamlit unique : barre latérale pour l'actif, la mise à jour et les quatorze hypothèses, puis une navigation à deux niveaux : cinq groupes et dix-sept pages. Chaque page a son lien direct dans l'URL et seule la page ouverte est calculée : une interaction passe d'environ 0,76 s à 0,28 s dans notre mesure. Le bandeau d'état est toujours visible : orange ici car les données viennent du cache et qu'aucune mise à jour n'a été demandée dans la session. La capture est réelle. À la première visite, une introduction guidée en quatre étapes (actif, données, premier résultat, essai d'un réglage) mène l'utilisateur à lire un résultat hors échantillon ; on peut la passer à tout moment.");

  // ============================================================ 12 bis. Explorer les résultats
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "L'outil" });
  s.addText("Explorer les résultats", { placeholder: "title" });
  await sharp(path.join(ASSETS, "app_zoom.png")).extract({ left: 350, top: 1405, width: 1085, height: 580 }).toFile(path.join(ASSETS, "crop_zoom.png"));
  await sharp(path.join(ASSETS, "app_mensuel.png")).extract({ left: 350, top: 995, width: 1085, height: 390 }).toFile(path.join(ASSETS, "crop_mensuel.png"));
  const hz = await image(s, path.join(ASSETS, "crop_zoom.png"), 0.6, 1.45, 6.1, "Capture de la page Transactions : zoom sur une transaction, avec prix, bandes, z-score, entrée et sortie");
  texte(s, "Clic sur une ligne du tableau : zoom sur la transaction (SPY, données en cache).", { x: 0.6, y: 1.45 + hz + 0.05, w: 6.1, h: 0.3, fontSize: 12, color: C.accent5 });
  const hm = await image(s, path.join(ASSETS, "crop_mensuel.png"), 6.95, 1.45, 5.8, "Capture de la page Capital : rendements mensuels du Test en carte thermique");
  texte(s, "Rendements mensuels du Test : vert = gain, rouge = perte, gris = hors position.", { x: 6.95, y: 1.45 + hm + 0.05, w: 5.8, h: 0.3, fontSize: 12, color: C.accent5 });
  const y12b = 1.45 + hm + 0.5;
  carte(s, 6.95, y12b, 5.8, 6.85 - y12b);
  texte(s, puces(["Cinq pires pertes : dates, profondeur, durée, reprise", "Sharpe glissant ; histogramme des résultats par transaction", "Scénarios A/B : écarts en points, Réglage et Test", "Lien partageable, CSV et fiche PDF d'une page", "Backtests en cache : changement de page environ 37 % plus rapide (mesure sur notre machine)", "Quiz de révision tiré de REVISION.md"], { paraSpaceAfter: 4 }), { x: 7.15, y: y12b + 0.15, w: 5.4, h: 6.85 - y12b - 0.25, fontSize: 14, color: C.text1, valign: "middle" });
  s.addNotes("Une fois le résultat affiché, on peut l'explorer sans changer la méthode. À gauche : un clic sur une ligne du tableau des transactions zoome sur cette transaction, avec les bandes, le z-score, l'entrée et la sortie. À droite : les rendements mensuels du Test ; un mois à zéro signifie que la stratégie n'était pas en position, pas qu'elle a tenu. La page Scénarios compare deux jeux d'hypothèses sur le Réglage et sur le Test, avec un rappel : choisir B parce qu'il fait mieux sur le Test contamine le Test. Les hypothèses sont dans l'URL, ce qui permet de partager un scénario ; les exports CSV et la fiche PDF reprennent les mêmes chiffres. Les changements de page sont plus rapides depuis la mise en cache des backtests : médiane de 0,38 s à environ 0,24 s dans notre mesure, sur une machine donnée. Limite : l'audit d'accessibilité est partiel, sans test avec un lecteur d'écran.");

  // ============================================================ 12 ter. Ingénierie et livraison
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "L'outil" });
  s.addText("Ingénierie : vérifié, et non vérifié", { placeholder: "title" });
  carte(s, 0.6, 1.5, 6.0, 5.3);
  texte(s, "Vérifié", { x: 0.85, y: 1.65, w: 5.5, h: 0.4, fontSize: 20, bold: true, color: C.accent4 });
  texte(s, puces(["322 tests, dont 6 par propriétés (hypothesis) : changer le futur ne change jamais le passé", "Deux fuites injectées volontairement : détectées", "ruff et mypy (9 modules de calcul) sans erreur", "Couverture de meanrev/ : 92 % (mesure locale)", "Versions exactes (requirements.lock) : suite passée dans un environnement propre", "CI GitHub (Ubuntu, Python 3.11) : verte (302 tests à cette date)", "Version 1.0.0 et journal des modifications"], { paraSpaceAfter: 5 }), { x: 0.85, y: 2.15, w: 5.5, h: 4.5, fontSize: 17, color: C.text1 });
  carte(s, 6.75, 1.5, 6.0, 5.3);
  texte(s, "Non vérifié ou indisponible", { x: 7.0, y: 1.65, w: 5.5, h: 0.4, fontSize: 20, bold: true, color: C.accent3 });
  texte(s, puces(["Source de secours Stooq : une vérification de navigateur est servie aux clients automatiques ; non contournée, donc indisponible en pratique", "Image Docker : écrite, jamais construite (Docker absent de la machine)", "Accessibilité : pas de test avec un lecteur d'écran", "mypy ne couvre pas les modules d'affichage"], { paraSpaceAfter: 5 }), { x: 7.0, y: 2.15, w: 5.5, h: 4.5, fontSize: 17, color: C.text1 });
  s.addNotes("Cette diapositive sépare ce qui a été constaté de ce qui a seulement été écrit. Constaté : 322 tests, dont six par propriétés qui cherchent des séries de prix où le futur changerait le passé, et qui détectent bien deux fuites injectées volontairement ; ruff et mypy sans erreur sur les neuf modules de calcul ; 92 % de couverture ; la suite passée dans un environnement propre aux versions exactes du fichier de verrou. Non constaté : la source de secours Stooq, car le site sert une vérification de navigateur aux programmes, que nous ne contournons pas, et ses prix ne seraient de toute façon pas ajustés des dividendes ; l'image Docker, écrite mais jamais construite faute de Docker sur la machine ; (l'intégration continue, elle, a été exécutée avec succès sur GitHub, sous Ubuntu, après correction d'une erreur de syntaxe du premier envoi). Si le jury demande si le projet tourne sous Docker : on ne l'a pas vérifié, et on le dit.");

  // ============================================================ 13. Régimes et contrôles
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "L'outil" });
  s.addText("Régimes et contrôles intégrés", { placeholder: "title" });
  const hc = await image(s, path.join(ASSETS, "crop_regimes.png"), 0.75, 1.45, 5.7, "Capture de la page Régimes : curseurs, rendement net cumulé par régime et tableau");
  await image(s, path.join(ASSETS, "crop_controles.png"), 6.9, 1.45, 5.7, "Capture de la page Contrôles : 16 contrôles OK et tableau de résultats");
  const y13 = 1.45 + hc + 0.05;
  texte(s, "Captures réelles de l'application (SPY).", { x: 0.75, y: y13, w: 11.85, h: 0.28, fontSize: 12, color: C.accent5 });
  carte(s, 0.6, y13 + 0.4, 6.0, 1.5);
  texte(s, "Régimes", { x: 0.85, y: y13 + 0.48, w: 5.5, h: 0.36, fontSize: 18, bold: true, color: C.accent1 });
  texte(s, puces(["Volatilité haute ou basse × tendance ou range", "Seuils réglables ; régime de la veille (sans fuite)", "Gris : moins de 30 jours exposés, trop fragile"], { paraSpaceAfter: 2 }), { x: 0.85, y: y13 + 0.88, w: 5.55, h: 1.0, fontSize: 14, color: C.text1 });
  carte(s, 6.75, y13 + 0.4, 6.0, 1.5);
  texte(s, "Contrôles", { x: 7.0, y: y13 + 0.48, w: 5.5, h: 0.36, fontSize: 18, bold: true, color: C.accent1 });
  texte(s, puces(["16 contrôles à la demande : rien n'est vérifié avant le clic", "Chacun détecte une erreur injectée (testé)", "Bouton pytest : 322 tests, environ deux minutes"], { paraSpaceAfter: 2 }), { x: 7.0, y: y13 + 0.88, w: 5.55, h: 1.0, fontSize: 14, color: C.text1 });
  s.addNotes("Deux pages d'auto-vérification. Les régimes montrent dans quel contexte la stratégie fonctionne, avec un garde-fou : un régime peu exposé est grisé. Les contrôles vérifient la cohérence de la configuration courante, par exemple le décalage ou les coûts, seulement quand on clique. Chaque contrôle a été éprouvé en lui injectant volontairement une erreur. Les seuils des régimes restent arbitraires.");

  // ============================================================ 14. Limites
  pres.addSection({ title: "Conclusion" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Conclusion" });
  s.addText("Limites et décisions à confirmer", { placeholder: "title" });
  carte(s, 0.6, 1.5, 7.2, 5.3);
  texte(s, "Limites", { x: 0.9, y: 1.68, w: 6.6, h: 0.4, fontSize: 20, bold: true, color: C.accent3 });
  texte(s, puces(["Données Yahoo non officielles, ajustées rétroactivement", "Exécution à la clôture du signal : optimiste (comparée à l'ouverture suivante)", "Coût d'emprunt seulement par scénarios ; ni financement du levier ni impôts", "ETF américains seulement (cinq, puis vingt)", "31 à 40 transactions de Test ; essais de paramètres non corrigés", "Test visible pendant le réglage : discipline non imposée", "Interface vérifiée par AppTest, pas dans un navigateur de test automatisé"], { paraSpaceAfter: 10 }), { x: 0.9, y: 2.2, w: 6.6, h: 4.4, fontSize: 18, color: C.text1 });
  carte(s, 8.05, 1.5, 4.7, 5.3, C.background2);
  texte(s, "À confirmer", { x: 8.35, y: 1.68, w: 4.1, h: 0.4, fontSize: 20, bold: true, color: C.accent1 });
  texte(s, puces(["Seuils des régimes (20 j, 100 j, 5 %) : à justifier ?", "Univers de cinq ETF et coupure 70/30 ?", "Masquer les métriques de Test tant que les paramètres ne sont pas figés ?", "Un fichier Power BI est-il attendu ? Aucun n'est fourni."], { paraSpaceAfter: 12 }), { x: 8.35, y: 2.2, w: 4.1, h: 4.4, fontSize: 17, color: C.text1 });
  s.addNotes("Je termine par les limites, sans les atténuer. Les données sont non officielles, l'exécution est optimiste, plusieurs coûts ne sont pas modélisés, l'univers est étroit, et le nombre de transactions de Test est faible. À droite, les quatre décisions sur lesquelles j'aimerais votre avis.");

  // ============================================================ 15. Sources
  s = pres.addSlide({ masterName: "FIN", sectionTitle: "Conclusion" });
  s.addText("Sources et vérification", { placeholder: "title" });
  texte(s, "Données", { x: 0.8, y: 1.9, w: 5.6, h: 0.4, fontSize: 20, bold: true, color: C.accent2 });
  texte(s, puces(["Yahoo Finance via yfinance 1.8.0", "Téléchargement du 2026-12-05 (vérifié localement)"]), { x: 0.8, y: 2.4, w: 5.6, h: 1.2, fontSize: 16, color: C.background2 });
  texte(s, "Références méthodologiques", { x: 0.8, y: 3.8, w: 5.8, h: 0.4, fontSize: 20, bold: true, color: C.accent2 });
  texte(s, puces(["Poterba & Summers (1988) · Sharpe (1994)", "Bailey et coll. (2014, 2017) · Magdon-Ismail & Atiya (2004)", "Bollinger (2001)"]), { x: 0.8, y: 4.3, w: 6.2, h: 1.6, fontSize: 16, color: C.background2 });
  carte(s, 7.5, 1.9, 5.0, 3.0, C.accent1);
  texte(s, "Statut de vérification", { x: 7.8, y: 2.1, w: 4.4, h: 0.4, fontSize: 18, bold: true, color: C.background1 });
  texte(s, "Références recoupées en ligne le 2026-12-01. Textes intégraux non lus. Clauses des conditions d'utilisation de Yahoo non vérifiées.", { x: 7.8, y: 2.65, w: 4.4, h: 2.1, fontSize: 17, color: C.background1 });
  texte(s, "Merci. Questions ?", { x: 0.8, y: 6.2, w: 7, h: 0.6, fontSize: 30, bold: true, color: C.background1, fontFace: "Cambria" });
  s.addNotes("Les données viennent de Yahoo Finance via yfinance. Les références méthodologiques ont été recoupées en ligne le premier décembre, mais je n'ai pas lu les articles payants en texte intégral, et les clauses des conditions d'utilisation de Yahoo ne sont pas vérifiées. Le détail est dans Sources.md.");

  // ============================================================ ANNEXES (révision : concepts, formules, exemple, questions)
  pres.addSection({ title: "Annexes" });
  const anx_T = (s, titre) => s.addText(titre, { placeholder: "title" });

  // ---- A1. Idées clés
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Les idées clés en six cartes");
  const anx_idees = [
    ["Retour à la moyenne", "Pari : quand le prix s'écarte fortement de sa moyenne récente, l'écart tend à se résorber. Peut échouer en tendance durable ; non établi pour TLT (page Diagnostic)."],
    ["Z-score", "Distance du prix à sa moyenne des 20 derniers jours, mesurée en écarts-types. z = −2 : prix nettement sous son niveau habituel."],
    ["Règles du signal", "Achat quand z franchit −2 vers le bas. Sortie quand z remonte à −0,5. Stops : |z| ≥ 4, perte de 10 % ou 20 jours de détention."],
    ["Causalité", "Signal calculé à la clôture de t, position effective en t+1. Sinon : biais d'anticipation et résultat trop beau pour être vrai."],
    ["Coûts", "7 points de base par unité échangée (5 de frais + 2 de glissement). Un aller-retour coûte 14 pb : le net est toujours inférieur au brut."],
    ["Réglage / Test", "70 % du passé pour examiner les paramètres, 30 % récent pour évaluer hors échantillon. Coupure chronologique, jamais aléatoire."],
  ];
  anx_idees.forEach(([t, d], i) => {
    const x = 0.6 + (i % 3) * 4.2, y = 1.5 + Math.floor(i / 3) * 2.8;
    carte(s, x, y, 3.95, 2.6);
    texte(s, t, { x: x + 0.25, y: y + 0.18, w: 3.45, h: 0.4, fontSize: 19, bold: true, color: C.accent1 });
    texte(s, d, { x: x + 0.25, y: y + 0.72, w: 3.45, h: 1.8, fontSize: 15, color: C.text1 });
  });
  s.addNotes("Six idées à maîtriser avant toute question. Le retour à la moyenne est un pari, pas une loi : il échoue quand une tendance s'installe. Le z-score mesure l'écart en unités de variabilité récente. Les règles d'entrée et de sortie sont des hypothèses saisies, pas des valeurs optimisées. La causalité est la règle d'or d'un backtest : on n'utilise jamais l'information de t pour gagner le rendement de t. Les coûts rappellent qu'un résultat brut n'a pas de sens seul. Le Réglage et le Test servent à ne pas se tromper soi-même.");

  // ---- A2. Formules
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Les formules à connaître");
  const anx_formules = [
    ["Moyenne mobile (N = 20)", "μ_t = (P_t + P_(t−1) + … + P_(t−N+1)) / N"],
    ["Écart-type de la fenêtre", "σ_t = √[ Σ (P_k − μ_t)² / (N − 1) ]"],
    ["Z-score", "z_t = (P_t − μ_t) / σ_t"],
    ["Position (décalage d = 1)", "e_t = état_(t−1)   (1 = acheté, 0 = hors marché)"],
    ["Rendement net du jour", "r_t = e_t × (P_t / P_(t−1) − 1) − |e_t − e_(t−1)| × 7 / 10 000"],
    ["Capital et perte maximale", "C_t = C_0 × Π(1 + r_s)   ;   DD_t = C_t / max(C_s, s ≤ t) − 1"],
    ["Rendement annualisé", "(C_T / C_0)^(252 / n) − 1   avec n jours de bourse"],
    ["Ratio de Sharpe annualisé", "[ moy(r) − r_f,jour ] / écart-type(r) × √252   (r_f = 2 % par an)"],
  ];
  anx_formules.forEach(([t, f], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 1.34;
    carte(s, x, y, 6.0, 1.2);
    texte(s, t, { x: x + 0.22, y: y + 0.1, w: 5.6, h: 0.34, fontSize: 15, bold: true, color: C.accent1 });
    texte(s, f, { x: x + 0.22, y: y + 0.5, w: 5.6, h: 0.62, fontSize: 15, color: C.text1, fontFace: "Cambria" });
  });
  s.addNotes("Huit formules, toutes présentes dans le code (meanrev/engine.py et meanrev/metrics.py). La moyenne et l'écart-type portent sur les vingt derniers prix, celui du jour compris ; l'écart-type est celui d'échantillon, avec N moins un au dénominateur. Le z-score est une simple standardisation. La position du jour est l'état calculé la veille. Le rendement net retire un coût proportionnel au changement de position. Le capital cumule les rendements nets ; la perte maximale est la pire baisse depuis un sommet. Le Sharpe compare le rendement moyen quotidien, diminué du taux sans risque, à sa variabilité, puis annualise avec la racine de 252.");

  // ---- A3. Un trade réel pas à pas
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Un trade réel pas à pas (SPY)");
  const anx_etapes = [
    ["28 oct. 2020", "Signal d'achat", "Clôture 301,28 $ · moyenne 20 j 315,66 $ · σ 5,68 $ → z = (301,28 − 315,66) / 5,68 = −2,53. La veille z valait −0,84 : le seuil −2 est franchi."],
    ["29 oct. 2020", "Position effective", "Achat au prix de clôture du 28 (hypothèse d'exécution optimiste) ; coût d'entrée de 7 pb débité ce jour-là."],
    ["29 oct. → 3 nov.", "Position tenue", "z passe par −1,79 ; −2,06 ; −1,41 ; −0,66 : toujours sous −0,5, donc pas de sortie, aucun stop atteint."],
    ["4 nov. 2020", "Signal de sortie", "Clôture 316,85 $ ; z = +0,30 ≥ −0,5 : raison de sortie « retour à la moyenne »."],
    ["5 nov. 2020", "Sortie effective", "Retour hors marché ; coût de sortie de 7 pb débité."],
    ["Résultat", "5 jours exposés", "Brut +5,17 % (316,85 / 301,28 − 1) · net +5,02 %, soit environ +502 $ sur 10 000 $. Écart : 14 pb de coûts, plus un effet de composition."],
  ];
  anx_etapes.forEach(([d, t, txt], i) => {
    const y = 1.42 + i * 0.9;
    carte(s, 0.6, y, 12.15, 0.8, i === 5 ? C.accent1 : C.background2);
    texte(s, d, { x: 0.8, y: y + 0.08, w: 2.1, h: 0.3, fontSize: 14, bold: true, color: i === 5 ? C.background1 : C.accent1 });
    texte(s, t, { x: 0.8, y: y + 0.42, w: 2.1, h: 0.3, fontSize: 13, color: i === 5 ? C.background1 : C.accent5 });
    texte(s, txt, { x: 3.1, y: y + 0.08, w: 9.45, h: 0.66, fontSize: 14, color: i === 5 ? C.background1 : C.text1, valign: "middle" });
  });
  s.addNotes("Premier trade de SPY sur la période Test, chiffres réels du cache du 5 décembre 2026. Il illustre toute la chaîne : le z-score franchit moins deux le 28 octobre à la clôture ; la position n'existe que le lendemain ; elle est tenue tant que z reste sous moins zéro virgule cinq ; le 4 novembre z repasse au-dessus, c'est le signal de sortie ; la sortie est effective le 5 novembre. Le rendement brut est de cinq virgule dix-sept pour cent, le net de cinq virgule zéro deux : la différence vient des deux coûts de sept points de base et de leur effet de composition. Ce trade est un cas favorable ; sur trente-six trades de Test, on ne peut pas généraliser.");

  // ---- A4/A5. Questions probables
  const anx_qa = (s, liste) => liste.forEach(([q, r], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 2.7;
    carte(s, x, y, 6.0, 2.55);
    texte(s, q, { x: x + 0.22, y: y + 0.12, w: 5.55, h: 0.7, fontSize: 16, bold: true, color: C.accent1 });
    texte(s, r, { x: x + 0.22, y: y + 0.88, w: 5.55, h: 1.6, fontSize: 14, color: C.text1 });
  });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Questions probables (1/2)");
  anx_qa(s, [
    ["Pourquoi un z-score sur 20 jours ?", "C'est une hypothèse saisie, pas une valeur optimisée : 20 jours ≈ un mois de bourse. Le choix compte : à 40 jours, le rendement net de SPY sur le Test est divisé par plus de 2."],
    ["Qu'est-ce qu'un biais d'anticipation ?", "Utiliser une information future pour décider. Ici le signal de la clôture t n'agit qu'en t+1, par un seul décalage dans le code, vérifié par un contrôle et par des tests."],
    ["Pourquoi séparer Réglage et Test ?", "Pour évaluer hors échantillon et limiter le surajustement. La coupure est chronologique (70/30) : mélanger les dates ferait fuiter l'avenir dans le passé."],
    ["Le Test a-t-il servi à choisir les paramètres ?", "Non : ils sont fixés d'avance, aucun n'a été modifié après avoir vu le Test. Mais l'interface affiche les résultats de Test : c'est une discipline, pas une interdiction technique."],
  ]);
  s.addNotes("Quatre questions de méthode. Pour chacune : la réponse courte est sur la diapositive, la justification complète est dans REVISION.md. Point d'honnêteté à ne pas oublier : la règle de ne pas choisir sur le Test relève de la discipline de l'utilisateur ; les scénarios de sensibilité ont eux-mêmes été calculés sur le Test, à titre descriptif seulement.");
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Questions probables (2/2)");
  anx_qa(s, [
    ["La stratégie est-elle performante ?", "Sur SPY (Test) : +84,1 % net contre +179,9 % pour l'achat-conservation, mais exposée 12 % du temps et avec une perte maximale de −10,5 % contre −24,5 %. Un Sharpe de 0,86 sur 36 trades n'est pas concluant."],
    ["Pourquoi TLT perd-il de l'argent ?", "Son prix baisse de 39,6 % sur le Test. L'explication courante (acheter chaque baisse en tendance accumule des pertes) est plausible mais non confirmée : les diagnostics (Hurst, ADF, demi-vie) sont comparables à ceux de SPY."],
    ["Que faudrait-il pour conclure ?", "Plus d'actifs et de périodes, une correction des essais multiples, des coûts et une exécution réalistes, et idéalement des données hors échantillon vraiment nouvelles."],
    ["Quelles sont les limites principales ?", "Peu de transactions (31 à 40), exécution à la clôture du signal (optimiste, mesurée à l'ouverture suivante), données Yahoo non officielles, coût d'emprunt seulement par scénarios, pas d'impôts, ETF américains seulement."],
  ]);
  s.addNotes("Quatre questions de résultats et de limites. Retenir les chiffres de SPY et la prudence sur TLT : la perte est observée, son mécanisme n'est pas isolé. Ne jamais dire que la stratégie est rentable ou qu'elle bat le marché : elle fait moins bien que l'achat-conservation en rendement, avec des pertes plus faibles, et le nombre de transactions est trop faible pour conclure. Un test face au hasard (page Significativité) donne p ≈ 0,0002 pour SPY mais 0,25 à 0,28 pour GLD et TLT : voir l'annexe.");

  // ---- A6. Significativité (résultats réels, dossier/resultats_reels.py)
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Le résultat est-il dû au hasard ?");
  const anx_sig = [
    ["SPY", "p ≈ 0,0002", "Net 84,1 % contre 8,3 % (médiane au hasard) · Sharpe de 0,46 à 1,28 (90 %) · exposition égale : 14,5 %"],
    ["QQQ", "p ≈ 0,015", "Net 73,2 % contre 13,8 % · Sharpe de 0,15 à 0,89 · exposition égale : 21,7 %"],
    ["IWM", "p ≈ 0,09", "Net 40,2 % contre 8,5 % · Sharpe de −0,09 à 0,77 · exposition égale : 16,4 %"],
    ["GLD", "p ≈ 0,28", "Net 18,1 % contre 7,1 % · Sharpe de −0,34 à 0,57 · exposition égale : 14,7 %"],
    ["TLT", "p ≈ 0,25", "Net −7,3 % contre −16,1 % · Sharpe de −0,90 à 0,20 · exposition égale : −10,1 %"],
  ];
  anx_sig.forEach(([t, pv, txt], i) => {
    const y = 1.42 + i * 0.82;
    carte(s, 0.6, y, 12.15, 0.72);
    texte(s, t, { x: 0.8, y: y + 0.06, w: 1.4, h: 0.3, fontSize: 16, bold: true, color: C.accent1 });
    texte(s, pv, { x: 0.8, y: y + 0.38, w: 1.6, h: 0.28, fontSize: 13, color: C.accent5 });
    texte(s, txt, { x: 2.6, y: y + 0.06, w: 9.95, h: 0.6, fontSize: 14, color: C.text1, valign: "middle" });
  });
  texte(s, "Test hors échantillon · 5 000 tirages, graine 0 · walk-forward de SPY : +92 % (réoptimisé), +149 % (réglages fixes), +709 % (achat-conservation) ; la stratégie ne bat l'achat-conservation que dans 3 fenêtres sur 16. Avec cinq actifs testés, seul SPY passe le seuil corrigé de 0,01.", { x: 0.6, y: 5.6, w: 12.15, h: 0.9, fontSize: 14, color: C.text1 });
  s.addNotes("Tirer au hasard les dates d'entrée, avec les mêmes durées d'exposition, le même nombre de transactions et les mêmes coûts, donne un rendement net médian de 8,3 % pour SPY ; la stratégie fait 84,1 % et aucun des 5 000 tirages ne fait mieux. Le résultat est donc distinguable d'un timing aléatoire sur SPY et, moins nettement, sur QQQ. Il ne l'est pas sur GLD ni TLT. Attention : avec cinq actifs testés, le seuil corrigé est 0,01 et seul SPY le passe. Le test neutralise la tendance de l'actif mais pas l'effet acheter après une baisse dans un marché haussier. Le walk-forward rappelle que la stratégie reste très en retrait de l'achat-conservation : on ne peut pas dire qu'elle est rentable.");

  // ---- A7. Robustesse (résultats réels, dossier/resultats_reels.py, clé « robustesse »)
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Le résultat tient-il ?");
  const anx_rob = [
    ["Sensibilité (Réglage, SPY)", "28 cases sur 30 fiables · Sharpe de −0,50 à 0,26 · 46 % de cases positives · la meilleure case se détache de ses voisines de 0,31 (un pic, pas un plateau) · réglage par défaut : 3ᵉ sur 28"],
    ["Coûts (Test)", "Le rendement net de SPY s'annule vers 91 bps par unité échangée (hypothèse : 7) · QQQ 95 · IWM 60 · GLD 32 · sur SPY, QQQ, IWM et GLD, la stratégie reste sous l'achat-conservation même à coût nul"],
    ["Exécution à l'ouverture suivante (Test)", "SPY 84,1 % → 76,1 % · QQQ 73,2 % → 50,3 % · IWM 40,2 % → 32,6 % · TLT −7,3 % → −9,2 % · GLD 18,1 % → 32,6 % : l'effet n'a pas le même signe partout"],
    ["Univers élargi : 20 ETF (Test, 5 000 tirages)", "7 valeurs p sous 5 % (environ 1 attendue au hasard) · 2 après correction de Bonferroni (seuil 0,0025) : SPY et XLI · 18 actifs positifs, 1 seul dépasse l'achat-conservation"],
  ];
  anx_rob.forEach(([t, txt], i) => {
    const x = 0.6 + (i % 2) * 6.2, y = 1.42 + Math.floor(i / 2) * 2.28;
    carte(s, x, y, 5.95, 2.12);
    texte(s, t, { x: x + 0.2, y: y + 0.1, w: 5.55, h: 0.36, fontSize: 15, bold: true, color: C.accent1 });
    texte(s, txt, { x: x + 0.2, y: y + 0.52, w: 5.55, h: 1.5, fontSize: 14, color: C.text1 });
  });
  texte(s, "SPY année par année : 20 années positives sur 22, 7 meilleures que l'achat-conservation. Long/short (scénario) : 52,2 % sans coût d'emprunt, 40,7 % à 5 % par an. Ces chiffres décrivent une fragilité ; les actifs sont corrélés et rien n'est une preuve pour l'avenir.", { x: 0.6, y: 6.0, w: 12.15, h: 0.8, fontSize: 13, color: C.text1 });
  s.addNotes("La page Robustesse ne choisit aucun paramètre : elle mesure la fragilité du résultat. Carte de sensibilité, calculée sur le Réglage seulement : aucune zone n'a un avantage net, la meilleure case de SPY est un pic. Coûts : le rendement s'annule vers 91 points de base, loin des 7 supposés, mais ce n'est pas le coût qui explique l'écart avec l'achat-conservation. Exécution à l'ouverture : l'effet va de moins 23 points pour QQQ à plus 15 points pour GLD, donc la clôture n'est pas uniformément optimiste. Univers élargi : sur vingt ETF, sept passent le seuil de 5 % alors que le hasard en donnerait environ un, et deux passent la correction de Bonferroni. Dix-huit actifs sur vingt sont positifs, mais ce sont des actifs corrélés dans un marché haussier : cela ne prouve rien pour l'avenir.");

  // ---- A8. Diagnostic (résultats réels, dossier/resultats_reels.py, clé « diagnostic »)
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  anx_T(s, "Annexe · Le prix revient-il vraiment ?");
  const anx_diag = [
    ["Mesures de mémoire (Test)", "Hurst de 0,42 (SPY) à 0,48 (GLD, TLT), tous dans l'intervalle d'une marche aléatoire · test ADF non rejeté pour les 10 séries (seuil ≈ −2,86) · demi-vie médiane de 599 jours, contre 20 jours de fenêtre"],
    ["Rendement après un signal (Test)", "SPY : +0,53 point à 5 jours (t = 1,3), +0,54 à 10 jours (1,1), +1,19 à 20 jours (1,5) : de bon signe, indistinguable de zéro · TLT : +0,59 à 5 jours (t = 2,6), seul |t| ≥ 2 parmi 14 comparaisons"],
    ["Taille de position (SPY, Test)", "Taille fixe : 84,1 %, Sharpe 0,86, perte max. −10,5 % · cible 15 % : 66,3 %, 0,88, −7,5 % · cible 10 % : 47,2 %, 0,80, −6,2 % · mêmes entrées : la taille déplace le risque, sans créer d'avantage"],
    ["Paires : QQQ / SPY", "Engle-Granger −1,56 pour un seuil de −3,34 : cointégration non établie · 0 paire sur 10 cointégrée · β de 1,39 (Réglage) à 1,16 (Test) · stratégie sur l'écart : −11,8 % sans coût d'emprunt"],
  ];
  anx_diag.forEach(([t, txt], i) => {
    const x = 0.6 + (i % 2) * 6.2, y = 1.42 + Math.floor(i / 2) * 2.28;
    carte(s, x, y, 5.95, 2.12);
    texte(s, t, { x: x + 0.2, y: y + 0.1, w: 5.55, h: 0.36, fontSize: 15, bold: true, color: C.accent1 });
    texte(s, txt, { x: x + 0.2, y: y + 0.52, w: 5.55, h: 1.5, fontSize: 14, color: C.text1 });
  });
  texte(s, "SPY et TLT reçoivent le même verdict des trois diagnostics : ce qui les sépare sur le Test est la tendance du prix (+180,1 % contre −39,6 %). Estimations bruitées sur environ 1 650 jours, descriptives, non prédictives.", { x: 0.6, y: 6.0, w: 12.15, h: 0.8, fontSize: 13, color: C.text1 });
  s.addNotes("La page Diagnostic décrit le passé ; elle ne choisit aucun paramètre. Trois mesures de mémoire de la série de prix : exposant de Hurst, test de racine unitaire de Dickey-Fuller augmenté, demi-vie. Aucune ne sort du bruit : pas de racine unitaire rejetée, pas de Hurst hors de l'intervalle d'une marche aléatoire, une demi-vie de centaines de jours face à une fenêtre de 20 jours. Un test non rejeté ne prouve pas la marche aléatoire, et ces outils mesurent mal des écarts de 20 jours. Le rendement après signal est de bon signe pour SPY mais indistinguable de zéro. La taille par cible de volatilité réduit le risque et le rendement sans changer les dates d'entrée. La paire QQQ / SPY n'est pas cointégrée sur le Réglage. Ne pas dire que le retour à la moyenne est démontré ni qu'il est absent : ces mesures ne tranchent pas.");

  await pres.writeFile({ fileName: SORTIE });
  await applyTheme(SORTIE, THEME);
  console.log("OK", SORTIE);
})().catch((e) => { console.error("ÉCHEC :", e); process.exit(1); });
