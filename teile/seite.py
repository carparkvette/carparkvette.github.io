"""Baut die Seite teile.html (alles in einer Datei, Daten eingebettet)."""
import json
from pathlib import Path


def bauen(daten: dict, ziel: Path) -> Path:
    js = json.dumps(daten, ensure_ascii=False).replace("</", "<\\/")
    ziel.write_text(VORLAGE.replace("__DATEN__", js), encoding="utf-8")
    return ziel


VORLAGE = r"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Teile-Finder Audi S4 B8</title>
<style>
:root { --bg:#0f172a; --karte:#1e293b; --rand:#334155; --text:#f1f5f9; --leise:#94a3b8; --akz:#ef4444; --gruen:#22c55e; --blau:#60a5fa; --gelb:#facc15; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--text); font:17px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }
a { color:var(--blau); }
header { position:sticky; top:0; z-index:5; background:#0b1222ee; backdrop-filter:blur(6px); border-bottom:1px solid var(--rand); padding:12px 16px 10px; }
h1 { margin:0 0 4px; font-size:1.35em; }
.unter { color:var(--leise); font-size:.88em; }
.tabs { display:flex; gap:8px; margin:12px 0 8px; flex-wrap:wrap; }
.tab { flex:1 1 220px; padding:12px 14px; border-radius:12px; border:2px solid var(--rand); background:var(--karte); color:var(--text); font-size:1.02em; font-weight:700; cursor:pointer; text-align:left; }
.tab small { display:block; font-weight:400; color:var(--leise); font-size:.82em; }
.hinweis-ohne { margin:12px 0 4px; padding:12px 14px; border-radius:12px; background:#3a2a0d; border:1px solid #b7791f; color:#fde68a; font-weight:600; }
.tab.an { border-color:var(--akz); background:#3f1d1d; }
.leiste { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
input[type=search], select { background:var(--karte); color:var(--text); border:1px solid var(--rand); border-radius:10px; padding:10px 12px; font-size:1em; }
input[type=search] { flex:1 1 260px; }
.schalter { display:inline-flex; align-items:center; gap:6px; background:var(--karte); border:1px solid var(--rand); border-radius:10px; padding:8px 12px; cursor:pointer; user-select:none; }
.schalter input { width:18px; height:18px; }
.chips { display:flex; gap:6px; flex-wrap:wrap; margin-top:10px; }
.chip { border:1px solid var(--rand); background:var(--karte); color:var(--text); border-radius:999px; padding:7px 13px; font-size:.92em; cursor:pointer; }
.chip.an { background:var(--akz); border-color:var(--akz); }
.chip b { color:var(--leise); font-weight:600; margin-left:4px; }
.chip.an b { color:#fee2e2; }
main { padding:14px 16px 60px; }
.info { color:var(--leise); margin:2px 0 12px; }
.raster { display:grid; grid-template-columns:repeat(auto-fill,minmax(270px,1fr)); gap:14px; }
.teil { background:var(--karte); border:1px solid var(--rand); border-radius:14px; overflow:hidden; display:flex; flex-direction:column; }
.bild { aspect-ratio:4/3; background:#fff; display:flex; align-items:center; justify-content:center; overflow:hidden; position:relative; }
.bild img { width:100%; height:100%; object-fit:contain; }
.bild .ecke { position:absolute; top:8px; left:8px; display:flex; gap:5px; flex-wrap:wrap; }
.inhalt { padding:12px 13px 13px; display:flex; flex-direction:column; gap:7px; flex:1; }
.titel { font-weight:650; font-size:1em; line-height:1.3; }
.marke { color:var(--leise); font-size:.88em; }
.preis { font-size:1.45em; font-weight:800; }
.preis s { color:var(--leise); font-size:.6em; font-weight:500; margin-left:6px; }
.preis small { display:block; font-size:.55em; color:var(--leise); font-weight:500; }
.pills { display:flex; gap:5px; flex-wrap:wrap; }
.pill { font-size:.78em; padding:3px 8px; border-radius:999px; background:#0f172a; border:1px solid var(--rand); white-space:nowrap; }
.p-neu { background:#14532d; border-color:#166534; }
.p-geb { background:#713f12; border-color:#854d0e; }
.p-carbon { background:#111; border-color:#555; color:#fff; }
.p-sale { background:var(--akz); border-color:var(--akz); color:#fff; font-weight:700; }
.p-warn { background:#422006; border-color:#a16207; color:var(--gelb); }
.p-ok { background:#052e16; border-color:#15803d; color:#86efac; }
.p-motor { background:#172554; border-color:#1d4ed8; color:#bfdbfe; }
.p-aus { background:#3f3f46; color:#e4e4e7; }
.knopf { margin-top:auto; display:block; text-align:center; background:var(--akz); color:#fff; text-decoration:none; font-weight:700; padding:11px; border-radius:10px; }
details.mehr summary { cursor:pointer; color:var(--blau); font-size:.9em; }
details.mehr p { color:var(--leise); font-size:.86em; margin:6px 0 0; }
#mehrLaden { display:block; margin:20px auto; padding:13px 26px; font-size:1.05em; border-radius:12px; border:0; background:var(--blau); color:#06122b; font-weight:800; cursor:pointer; }
.shops { margin-top:30px; color:var(--leise); font-size:.88em; }
.shops li { margin:2px 0; }
details.aktionen { background:#3f1d1d; border:1px solid var(--akz); border-radius:12px; padding:10px 14px; margin-bottom:12px; }
details.aktionen summary { cursor:pointer; font-weight:700; }
details.aktionen li { margin:5px 0; }
code { background:#facc15; color:#111; padding:1px 6px; border-radius:5px; font-weight:800; }
.leer { text-align:center; color:var(--leise); padding:40px 0; }
/* Handy: Kopf nicht festkleben (wäre höher als der Bildschirm), Modelle als wischbare Leiste */
@media (max-width:700px) {
  header { position:static; backdrop-filter:none; padding:10px 12px 8px; }
  h1 { font-size:1.12em; }
  .tabs { flex-wrap:nowrap; overflow-x:auto; scrollbar-width:none; -webkit-overflow-scrolling:touch; margin:10px -12px 8px; padding:0 12px; }
  .tabs::-webkit-scrollbar { display:none; }
  .tab { flex:0 0 auto; padding:9px 12px; font-size:.92em; }
  .chips { flex-wrap:nowrap; overflow-x:auto; scrollbar-width:none; margin-left:-12px; margin-right:-12px; padding:0 12px 2px; }
  .chips::-webkit-scrollbar { display:none; }
  .chip { flex:0 0 auto; }
  .leiste { gap:6px; }
  .leiste select, .schalter { padding:7px 10px; font-size:.88em; }
  input[type=search] { flex-basis:100%; padding:9px 11px; }
  main { padding:12px 12px 60px; }
}
</style>
</head>
<body>
<header>
  <h1>🔧 Teile-Finder · Audi S4 B8 &amp; Corvette</h1>
  <div class="unter" id="stand"></div>
  <div class="hinweis-ohne" id="ohneTeile" hidden></div>
  <div class="tabs">
    <button class="tab an" data-m="vfl">🚗 S4 B8 Avant · Vorfacelift<small>2009–2012</small></button>
    <button class="tab" data-m="fl">✨ S4 B8.5 Limousine · Facelift<small>2013–2016</small></button>
    <button class="tab" data-m="c5">🏁 Corvette C5<small>1997–2004 · LS1/LS6</small></button>
    <button class="tab" data-m="c6">🏁 Corvette C6<small>2005–2013 · LS2/LS3/LS7</small></button>
    <button class="tab" data-m="c7z06">🏁 Corvette C7 Z06<small>2015–2019 · LT4</small></button>
  </div>
  <div class="leiste">
    <input type="search" id="suche" placeholder="Suchen: z. B. Downpipe, Pulley, Nockenwelle, Milltek …">
    <select id="sort">
      <option value="empf">Empfohlen</option>
      <option value="preis">Preis ↑</option>
      <option value="preisab">Preis ↓</option>
      <option value="rabatt">Größter Rabatt</option>
      <option value="neu">Neueste zuerst</option>
    </select>
    <select id="shop"><option value="">Alle Shops</option></select>
    <select id="marke"><option value="">Alle Marken</option></select>
  </div>
  <div class="leiste" style="margin-top:8px">
    <select id="zustand"><option value="">Neu & gebraucht</option><option value="neu">Nur neu</option><option value="geb">Nur gebraucht</option></select>
    <label class="schalter"><input type="checkbox" id="carbon"> Nur Carbon</label>
    <label class="schalter"><input type="checkbox" id="genau"> <span id="genauText">Nur „S4 B8“ ausdrücklich genannt</span></label>
    <label class="schalter"><input type="checkbox" id="lieferbar" checked> Nur lieferbar</label>
    <label class="schalter" id="karosseBox"><input type="checkbox" id="karosse" checked> <span id="karosseText">Nur-Limousine-Teile ausblenden</span></label>
    <label class="schalter"><input type="checkbox" id="nurAktion"> 🏷️ Nur Aktion/Rabatt</label>
  </div>
  <div class="chips" id="kats"></div>
</header>
<main>
  <details class="aktionen" id="aktionen"></details>
  <div class="info" id="info"></div>
  <div class="raster" id="raster"></div>
  <button id="mehrLaden" hidden>Mehr anzeigen</button>
  <div class="shops"><b>Durchsuchte Shops:</b><ul id="shopliste"></ul>
  Preise in € umgerechnet. Bei Shops außerhalb der EU kommen ca. 3–4 % Zoll + 19 % Einfuhr-Umsatzsteuer + Versand dazu („≈ inkl. Zoll“ = grobe Schätzung ohne Versand).
  <br><a href="index.html">← zur Autosuche</a></div>
</main>
<script>
const D = __DATEN__;
const T = D.teile;
const AKT = D.aktionen || {};
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const FLAGGE = {US:"🇺🇸", PL:"🇵🇱", DE:"🇩🇪", UK:"🇬🇧", GB:"🇬🇧", NL:"🇳🇱", CA:"🇨🇦"};
const euro = n => n == null ? "–" : n.toLocaleString("de-DE") + " €";
const VETTE = {c5: "C5", c6: "C6", c7z06: "C7 Z06"};
let modell = "vfl", kat = "", anzahl = 60;
let ohneTeile = "";
try {
  const h = decodeURIComponent(location.hash.slice(1));
  const gemerkt = localStorage.getItem("teileModell") || "";
  if (h.startsWith("nur:")) { ohneTeile = h.slice(4); modell = ""; }
  else if (h === "s4") modell = (gemerkt === "fl" ? "fl" : "vfl");
  else { const m = h || gemerkt; if (m in VETTE || m === "fl" || m === "vfl") modell = m; }
} catch (e) {}

$("stand").textContent = `Stand: ${D.zeit} · ${T.length.toLocaleString("de-DE")} passende Teile aus ${D.shops.filter(s => s.ok).length} Shops`;
for (const s of [...new Set(T.map(t => t.s))].sort()) $("shop").insertAdjacentHTML("beforeend", `<option>${esc(s)}</option>`);
for (const m of [...new Set(T.map(t => t.m).filter(Boolean))].sort((a, b) => a.localeCompare(b))) $("marke").insertAdjacentHTML("beforeend", `<option>${esc(m)}</option>`);
// Aktionen & Rabattcodes der Shops (von der Startseite gelesen)
const akShops = Object.keys(AKT).sort((a, b) => (AKT[b].some(x => x.code) - AKT[a].some(x => x.code)) || a.localeCompare(b));
$("aktionen").innerHTML = akShops.length ? `<summary>🏷️ Aktionen & Rabattcodes in ${akShops.length} Shops <span class="unter">(antippen)</span></summary><ul>` +
  akShops.map(s => `<li><b>${esc(s)}:</b> ${AKT[s].map(a => (a.code ? `<code>${esc(a.code)}</code> ` : "") + esc(a.text)).join(" · ")}</li>`).join("") +
  `</ul><p class="unter">Von der Startseite des Shops gelesen – Bedingungen im Shop prüfen. Tipp: Browser-Erweiterungen wie Coupert oder Honey finden an der Kasse oft noch mehr Codes.</p>` : "";
$("aktionen").hidden = !akShops.length;
$("shopliste").innerHTML = D.shops.map(s => `<li>${FLAGGE[s.la] || ""} ${esc(s.s)}: ${s.ok ? `${s.n} passende Teile` : "⚠️ diesmal nicht erreichbar"}</li>`).join("");

function basis() {
  const q = $("suche").value.toLowerCase().split(/\s+/).filter(Boolean);
  return T.filter(t => t[modell]
    && (!$("carbon").checked || t.ca)
    && (!$("zustand").value || ($("zustand").value === "geb") === !!t.geb)
    && (!$("genau").checked || (VETTE[modell] ? t.pa === "vette" : t.pa === "s4"))
    && (!$("lieferbar").checked || t.v)
    && (VETTE[modell] || !$("karosse").checked || t.ka !== (modell === "vfl" ? "limo" : "avant"))
    && (!$("nurAktion").checked || t.ak || t.alt)
    && (!$("shop").value || t.s === $("shop").value)
    && (!$("marke").value || t.m === $("marke").value)
    && q.every(w => (t.t + " " + t.m + " " + t.k + " " + t.typ + " " + t.s).toLowerCase().includes(w)));
}

function zeigen() {
  const b = basis();
  // Kategorien mit Anzahl (aus den übrigen Filtern)
  const z = {};
  for (const t of b) z[t.k] = (z[t.k] || 0) + 1;
  const kats = Object.keys(z).sort((a, c) => z[c] - z[a]);
  if (kat && !z[kat]) kat = "";
  $("kats").innerHTML = `<button class="chip ${kat ? "" : "an"}" data-k="">Alle<b>${b.length}</b></button>` +
    kats.map(k => `<button class="chip ${k === kat ? "an" : ""}" data-k="${esc(k)}">${esc(k)}<b>${z[k]}</b></button>`).join("");
  let liste = kat ? b.filter(t => t.k === kat) : b;
  const s = $("sort").value;
  liste = liste.slice().sort((x, y) =>
    s === "preisab" ? (y.e || 0) - (x.e || 0) :
    s === "rabatt" ? rabatt(y) - rabatt(x) :
    s === "neu" ? (y.neu || "").localeCompare(x.neu || "") :
    s === "empf" ? empf(y) - empf(x) :
    (x.e || 9e9) - (y.e || 9e9));
  $("info").textContent = `${liste.length.toLocaleString("de-DE")} Teile${kat ? " in „" + kat + "“" : ""}`;
  $("raster").innerHTML = liste.length ? liste.slice(0, anzahl).map(karte).join("") : `<div class="leer">${modell ? "Nichts gefunden – Filter lockern?" : "Bitte oben ein Fahrzeug wählen."}</div>`;
  $("mehrLaden").hidden = liste.length <= anzahl;
  $("mehrLaden").textContent = `Mehr anzeigen (${(liste.length - anzahl).toLocaleString("de-DE")} weitere)`;
}
// Empfohlen: ausdrücklich für S4 B8, lieferbar, mit Bild, Tuning-Kategorien vor Kleinkram, dann teurere (größere) Teile
const WICHTIG = {"Kompressor & Ansaugung": 3, "Auspuff": 3, "Software": 3, "Felgen & Räder": 2, "Fahrwerk": 2, "Bremsen": 2, "Carbon & Exterieur": 3, "Motor intern": 2, "Getriebe & Antrieb": 2};
const empf = t => (t.pa === "s4" || t.pa === "vette" ? 4 : 0) + (t.img ? 2 : 0) + (WICHTIG[t.k] || 0) + (t.ca ? 2 : 0) + (t.alt ? 1 : 0) + Math.min(3, Math.log10(Math.max(1, t.e || 1)));
const rabatt = t => t.alt ? (1 - t.p / t.alt) : 0;

function karte(t) {
  const pills = [];
  pills.push(t.geb ? `<span class="pill p-geb">♻️ Gebraucht/B-Ware</span>` : `<span class="pill p-neu">🆕 Neu</span>`);
  if (t.ca) pills.push(`<span class="pill p-carbon">◼ Carbon</span>`);
  pills.push(t.pa === "s4" ? `<span class="pill p-ok" title="${esc(t.pg)}">✔ S4 B8 genannt</span>` :
             t.pa === "rad" ? `<span class="pill p-motor" title="${esc(t.pg)}">🛞 5x112 – Größe/ET prüfen</span>` :
             t.pa === "vette" ? `<span class="pill p-ok" title="${esc(t.pg)}">✔ ${["c5", "c6", "c7z06"].filter(f => t[f]).map(f => VETTE[f]).join(" / ")} genannt</span>` :
             t.pa === "vmotor" ? `<span class="pill p-motor" title="${esc(t.pg)}">⚙️ Motor passt – im Shop prüfen</span>` :
             `<span class="pill p-motor" title="${esc(t.pg)}">⚙️ 3.0-TFSI-Motor</span>`);
  if (t.auktion) pills.push(`<span class="pill p-warn">🔨 Auktion</span>`);
  if (t.vb) pills.push(`<span class="pill">VB</span>`);
  if (t.o) pills.push(`<span class="pill">📍 ${esc(t.o)}</span>`);
  if (t.vfl && !t.fl) pills.push(`<span class="pill">nur Vorfacelift</span>`);
  if (t.fl && !t.vfl) pills.push(`<span class="pill">nur Facelift</span>`);
  const meins = modell === "vfl" ? "avant" : "limo";
  if (t.ka && !VETTE[modell]) pills.push(t.ka === meins ? `<span class="pill p-ok">${t.ka === "avant" ? "Avant" : "Limousine"}</span>` : `<span class="pill p-warn">⚠️ nur ${t.ka === "avant" ? "Avant" : "Limousine"}</span>`);
  if (t.ak && AKT[t.s]) { const c = AKT[t.s].find(a => a.code); pills.push(`<span class="pill p-sale" title="${esc(AKT[t.s].map(a => a.text).join(" · "))}">🏷️ ${c ? "Code " + esc(c.code) : "Aktion im Shop"}</span>`); }
  if (t.abe) pills.push(`<span class="pill p-ok" title="Im Text wird ABE/ECE/TÜV/Gutachten erwähnt – bitte im Shop prüfen">📄 ABE/ECE erwähnt</span>`);
  if (t.renn) pills.push(`<span class="pill p-warn" title="Hersteller: nur für Rennstrecke/Off-Road">🏁 laut Hersteller nur Rennstrecke</span>`);
  if (!t.v) pills.push(`<span class="pill p-aus">ausverkauft</span>`);
  if (t.n > 1) pills.push(`<span class="pill">${t.n} Varianten</span>`);
  const sale = t.alt ? `<span class="pill p-sale">−${Math.round(rabatt(t) * 100)} %</span>` : "";
  const zoll = !t.eu && t.e ? `<small>≈ ${euro(Math.round(t.e * 1.04 * 1.19))} inkl. Zoll & MwSt · zzgl. Versand</small>` : "";
  const orig = t.w !== "EUR" ? ` <span class="marke">(${t.p.toLocaleString("de-DE", {minimumFractionDigits: 2})} ${t.w})</span>` : "";
  return `<article class="teil">
    <div class="bild">${t.img ? `<img loading="lazy" src="${esc(t.img)}" alt="" referrerpolicy="no-referrer">` : "🔧"}<div class="ecke">${sale}</div></div>
    <div class="inhalt">
      <div class="titel">${esc(t.t)}</div>
      <div class="marke">${t.m && t.m !== t.s ? esc(t.m) + " · " : ""}${FLAGGE[t.la] || ""} ${esc(t.s)} · ${esc(t.k)}</div>
      <div class="preis">${t.vab ? "ab " : ""}${euro(t.e)}${t.alt && t.e ? `<s>${euro(Math.round(t.e * t.alt / t.p))}</s>` : ""}${orig}${zoll}</div>
      <div class="pills">${pills.join("")}</div>
      ${t.b ? `<details class="mehr"><summary>Beschreibung</summary><p>${esc(t.b)}…</p></details>` : ""}
      <a class="knopf" href="${esc(t.l)}" target="_blank" rel="noopener">Zum Shop ↗</a>
    </div></article>`;
}

function modellSetzen(m) {
  modell = m; anzahl = 60;
  $("ohneTeile").hidden = !(ohneTeile && !m);
  if (ohneTeile && !m) $("ohneTeile").textContent = `Für ${ohneTeile} sammelt der Teile-Finder noch keine Teile. Es gibt Teile für Audi S4 B8 und Corvette C5 / C6 / C7 Z06 – oben einen Reiter wählen.`;
  document.querySelectorAll(".tab").forEach(x => x.classList.toggle("an", x.dataset.m === m));
  $("karosseText").textContent = modell === "vfl" ? "Nur-Limousine-Teile ausblenden" : "Nur-Avant-Teile ausblenden";
  $("karosseBox").hidden = !!VETTE[modell];
  $("genauText").textContent = VETTE[modell] ? `Nur „${VETTE[modell]}“ ausdrücklich genannt` : "Nur „S4 B8“ ausdrücklich genannt";
  if (m) try { localStorage.setItem("teileModell", m); } catch (e) {}
}
document.querySelectorAll(".tab").forEach(b => b.onclick = () => { modellSetzen(b.dataset.m); zeigen(); });
modellSetzen(modell);
$("kats").onclick = e => { const c = e.target.closest(".chip"); if (c) { kat = c.dataset.k; anzahl = 60; zeigen(); } };
for (const id of ["zustand", "suche", "sort", "shop", "marke", "carbon", "genau", "lieferbar", "karosse", "nurAktion"]) $(id).addEventListener("input", () => { anzahl = 60; zeigen(); });
$("mehrLaden").onclick = () => { anzahl += 60; zeigen(); };
zeigen();
</script>
</body>
</html>
"""
