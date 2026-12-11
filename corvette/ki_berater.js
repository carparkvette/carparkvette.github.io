// ---- KI-Berater: Fragen zum geöffneten Auto oder Suche nach passenden Autos (Claude) ----
// Der API-Schlüssel wird nur im eigenen Browser gespeichert (localStorage) und nie mit der Seite verteilt.
(() => {
  document.head.insertAdjacentHTML("beforeend", `<style>
.ki-knopf { position: fixed; right: 16px; bottom: calc(70px + env(safe-area-inset-bottom)); z-index: 45; display: flex; align-items: center; gap: 6px;
  border: 0; border-radius: 999px; padding: 11px 16px; font: inherit; font-weight: 700; font-size: .95rem; cursor: pointer;
  background: linear-gradient(135deg, #7c3aed, #2563eb); color: #fff; box-shadow: 0 6px 20px rgba(37,99,235,.35); }
.ki-knopf span { white-space: nowrap; }
.ki-knopf.offen { opacity: .0; pointer-events: none; }
.ki-fenster { position: fixed; right: 16px; bottom: 16px; z-index: 46; width: min(430px, calc(100vw - 32px)); height: min(640px, calc(100vh - 40px));
  background: var(--karte, #fff); color: inherit; border-radius: 18px; box-shadow: 0 16px 50px rgba(0,0,0,.35); display: flex; flex-direction: column; overflow: hidden; }
.ki-fenster[hidden] { display: none !important; }
.ki-kopf { display: flex; align-items: center; gap: 6px; padding: 12px 12px 10px 16px; background: linear-gradient(135deg, #7c3aed, #2563eb); color: #fff; }
.ki-kopf > div { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.ki-kopf small { opacity: .85; font-size: .78rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ki-kopf button { border: 0; background: rgba(255,255,255,.18); color: #fff; width: 34px; height: 34px; border-radius: 50%; font-size: 1rem; cursor: pointer; flex: none; }
.ki-einst { padding: 12px 16px; border-bottom: 1px solid var(--linie, #e5e7eb); display: grid; gap: 10px; font-size: .88rem; }
.ki-einst[hidden] { display: none !important; }
.ki-einst label { display: grid; gap: 4px; font-weight: 600; }
.ki-einst input[type=password], .ki-einst select { font: inherit; padding: 8px 10px; border-radius: 9px; border: 1px solid var(--linie, #d1d5db); background: inherit; color: inherit; max-width: 100%; }
.ki-einst .ki-haken { display: flex; gap: 8px; align-items: flex-start; font-weight: 400; }
.ki-einst-knoepfe { display: flex; gap: 8px; }
.ki-einst-knoepfe button { font: inherit; font-weight: 600; padding: 8px 14px; border-radius: 9px; border: 0; cursor: pointer; background: #2563eb; color: #fff; }
.ki-einst-knoepfe button + button { background: transparent; color: #dc2626; border: 1px solid #fca5a5; }
.ki-klein { margin: 0; font-size: .78rem; opacity: .75; }
.ki-verlauf { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 10px; overscroll-behavior: contain; }
.ki-nachricht { max-width: 92%; padding: 10px 13px; border-radius: 14px; font-size: .92rem; line-height: 1.45; overflow-wrap: anywhere; }
.ki-nachricht.du { align-self: flex-end; background: #2563eb; color: #fff; border-bottom-right-radius: 4px; }
.ki-nachricht.ki { align-self: flex-start; background: #f1f5f9; border-bottom-left-radius: 4px; }
.ki-nachricht.hinweis { align-self: stretch; max-width: none; background: #eef2ff; color: #3730a3; font-size: .86rem; }
.ki-nachricht a { color: #2563eb; }
.ki-kosten { margin-top: 6px; font-size: .72rem; opacity: .55; }
.ki-fehler { color: #b91c1c; }
.ki-denkt i { animation: ki-punkt 1.2s infinite; font-style: normal; } .ki-denkt i:nth-child(2) { animation-delay: .2s; } .ki-denkt i:nth-child(3) { animation-delay: .4s; }
@keyframes ki-punkt { 0%, 100% { opacity: .2; } 50% { opacity: 1; } }
.ki-treffer { display: grid; gap: 6px; margin-top: 10px; }
.ki-auto { display: grid; grid-template-columns: 64px 1fr; gap: 9px; align-items: center; text-align: left; font: inherit; color: inherit; cursor: pointer;
  border: 1px solid var(--linie, #e2e8f0); background: var(--karte, #fff); border-radius: 10px; padding: 5px; }
.ki-auto img, .ki-auto > span:first-child { width: 64px; height: 46px; object-fit: cover; border-radius: 7px; background: #e2e8f0; }
.ki-auto b { display: block; font-size: .84rem; line-height: 1.25; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.ki-auto small { font-size: .76rem; opacity: .7; }
.ki-vorschlaege { display: flex; gap: 6px; padding: 0 12px 8px; overflow-x: auto; flex: none; }
.ki-vorschlaege:empty { display: none; }
.ki-vorschlaege button { flex: none; font: inherit; font-size: .8rem; padding: 6px 11px; border-radius: 999px; border: 1px solid #c7d2fe; background: #eef2ff; color: #3730a3; cursor: pointer; white-space: nowrap; }
.ki-eingabe { display: flex; gap: 8px; padding: 10px 12px calc(10px + env(safe-area-inset-bottom)); border-top: 1px solid var(--linie, #e5e7eb); flex: none; }
.ki-eingabe textarea { flex: 1; resize: none; font: inherit; font-size: 16px; padding: 9px 12px; border-radius: 12px; border: 1px solid var(--linie, #d1d5db); background: inherit; color: inherit; max-height: 120px; }
.ki-eingabe button { width: 44px; border: 0; border-radius: 12px; background: #2563eb; color: #fff; font-size: 1.1rem; cursor: pointer; }
.ki-eingabe button:disabled { opacity: .5; }
html.dunkel .ki-fenster { background: #171b24; }
html.dunkel .ki-nachricht.ki { background: #222838; }
html.dunkel .ki-nachricht.hinweis, html.dunkel .ki-vorschlaege button { background: #1e1b4b; color: #c7d2fe; border-color: #3730a3; }
html.dunkel .ki-auto { background: #1b2030; }
@media (max-width: 700px) {
  .ki-knopf { right: 12px; padding: 11px 14px; }
  .ki-fenster { right: 0; left: 0; bottom: 0; width: 100%; height: 88vh; height: 88dvh; border-radius: 18px 18px 0 0; }
}
</style>`);
  const KI_MODELLE = {
    "claude-opus-5-5":   {name: "Claude Opus 5.5 – am besten", ein: 4, aus: 20, cache: 0.20, fb: true},
    "claude-sonnet-5-5": {name: "Claude Sonnet 5.5 – gut & günstiger", ein: 2, aus: 10, cache: 0.10, fb: true},
    "claude-haiku-5-5":  {name: "Claude Haiku 5.5 – sehr günstig, einfacher", ein: 0.10, aus: 0.50, cache: 0.01, fb: false},
  };
  const lies = (k, d) => { try { return localStorage.getItem(k) || d; } catch (e) { return d; } };
  const schreib = (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch (e) {} };
  let schluessel = lies("ki-schluessel", ""), modell = lies("ki-modell", "claude-opus-5-5");
  if (!KI_MODELLE[modell]) modell = "claude-opus-5-5";
  let webSuche = lies("ki-websuche", "1") === "1";
  const GESPRAECHE = {};   // je Auto bzw. je Reiter-Suche
  let laeuft = false, summeCent = +lies("ki-summe", "0") || 0;

  document.body.insertAdjacentHTML("beforeend", `
<button type="button" class="ki-knopf" id="ki-knopf" title="KI fragen">🤖<span>KI fragen</span></button>
<section class="ki-fenster" id="ki-fenster" hidden>
  <header class="ki-kopf">
    <div><b>🤖 KI-Berater</b><small id="ki-bezug"></small></div>
    <button type="button" id="ki-einst-knopf" title="Einstellungen">⚙</button>
    <button type="button" id="ki-neu" title="Neues Gespräch">↺</button>
    <button type="button" id="ki-zu" title="Schließen">✕</button>
  </header>
  <div class="ki-einst" id="ki-einst" hidden>
    <label>API-Schlüssel (bleibt nur auf diesem Gerät)
      <input type="password" id="ki-schluessel" autocomplete="off" spellcheck="false" placeholder="sk-ant-…"></label>
    <label>Modell <select id="ki-modell">${Object.entries(KI_MODELLE).map(([id, m]) => `<option value="${id}">${m.name}</option>`).join("")}</select></label>
    <label class="ki-haken"><input type="checkbox" id="ki-web"> im Internet nachschlagen (Preise, bekannte Probleme) – ca. 1 Cent je Suche</label>
    <div class="ki-einst-knoepfe"><button type="button" id="ki-speichern">Speichern</button>
      <button type="button" id="ki-loeschen">Schlüssel löschen</button></div>
    <p class="ki-klein">Bisher verbraucht auf diesem Gerät: <b id="ki-summe"></b>.
      Schlüssel bekommst du auf platform.claude.com → API Keys. Dort am besten eine Ausgabengrenze setzen.</p>
  </div>
  <div class="ki-verlauf" id="ki-verlauf"></div>
  <div class="ki-vorschlaege" id="ki-vorschlaege"></div>
  <form class="ki-eingabe" id="ki-form">
    <textarea id="ki-text" rows="1" placeholder="Frag mich etwas …"></textarea>
    <button type="submit" id="ki-senden" title="Senden">➤</button>
  </form>
</section>`);
  const $k = id => document.getElementById(id);
  const fenster = $k("ki-fenster"), verlauf = $k("ki-verlauf");

  const imDetail = () => $k("detail") && $k("detail").classList.contains("offen") && typeof dAuto !== "undefined" && dAuto;
  const bezugSchluessel = () => imDetail() ? "auto:" + dAuto.k : "suche:" + PROF;
  const profilName = () => (PROFILE && PROFILE[PROF]) || PROF;
  const geld = c => c < 100 ? (Math.round(c * 10) / 10).toLocaleString("de-DE") + " Cent" : (c / 100).toLocaleString("de-DE", {maximumFractionDigits: 2}) + " $";

  function autoBeschreiben(a) {
    const zeilen = {
      Titel: a.t, Quelle: a.q, Link: a.l, Baujahr: a.j, Erstzulassung: a.ez, Kilometer: a.km,
      Preis: a.p ? `${a.p} ${a.w}` + (a.w !== "EUR" && a.e ? ` (≈ ${a.e} €)` : "") : "auf Anfrage",
      "fertig in Deutschland (geschätzt, inkl. Import)": a.dp && a.dp !== a.e ? a.dp + " €" : "",
      "Marktwert laut unserer Auswertung": a.mw ? a.mw + " €" : "",
      Preisverlauf: (a.pv || []).map(x => `${x.datum}: ${x.preis}`).join(", "),
      Angebotsart: a.ak || a.art, Land: a.la, Ort: a.o, Zustand: a.z, Schäden: a.zd, Variante: a.va,
      Getriebe: a.ge || a.g, PS: a.ps, Farbe: a.fa || a.f, VIN: a.vin, Umbauten: a.um,
      Ausstattung: (a.au || []).join(", "), Merkmale: a.mk ? JSON.stringify(a.mk) : "",
      "Einstufung Modell": `${a.c5 || ""} – ${a.c5g || ""}`, "online seit": a.gef,
      Beschreibung: [a.b, a.bu].filter(Boolean).join("\n---\n"),
    };
    return Object.entries(zeilen).filter(([, v]) => v !== undefined && v !== null && v !== "" && v !== " – ")
      .map(([k, v]) => `${k}: ${v}`).join("\n");
  }
  function grundRegeln() {
    return `Du bist ein erfahrener, ehrlicher Autoexperte und Kaufberater auf einer privaten Gebrauchtwagen-Suchseite.
Der Nutzer ist kein Mechaniker: antworte auf Deutsch, in einfachen Worten, kurz und übersichtlich (kurze Absätze oder Stichpunkte), das Wichtigste zuerst.
Sei ehrlich und konkret: nenne bekannte Schwachstellen des genauen Modells, Motors, Getriebes und Baujahrs, was das bei diesem Kilometerstand bedeutet,
und realistische Reparaturkosten in Deutschland als Spanne (freie Werkstatt / Vertragswerkstatt, Teile grob), keine Fantasiezahlen.
Bei Autos aus dem Ausland denk an Transport, Zoll (USA/Kanada/Japan: 10 % Zoll, dann 19 % Einfuhrumsatzsteuer), Umrüstung und TÜV/Vollabnahme.
Unterscheide klar zwischen dem, was im Inserat steht, und deiner Einschätzung. Wenn Angaben fehlen oder sich widersprechen, sag das.
Erfinde keine Fakten über das konkrete Auto. Wenn du im Internet nachschlägst, nenne kurz woher die Zahl stammt.
Heute ist ${new Date().toLocaleDateString("de-DE")}.`;
  }
  function suchListe() {
    const basis = (typeof GEFILTERT !== "undefined" && GEFILTERT.length ? GEFILTERT : AUTOS).filter(a => a.on);
    const liste = basis.slice(0, 800);
    const zeilen = liste.map((a, i) => [
      "#" + i, a.j || "?", a.km != null ? a.km + " km" : "km ?", a.e ? Math.round(a.e) + " €" : "Preis ?",
      a.dp && a.dp !== a.e ? "fertig DE " + Math.round(a.dp) + " €" : "", a.la, a.va, a.ge || a.g, a.fa || a.f, a.ps ? a.ps + " PS" : "",
      a.um ? "Umbau: " + a.um : "", a.ak || "", (a.au || []).slice(0, 4).join("/"), a.t,
    ].filter(Boolean).join(" | "));
    return {liste, text: zeilen.join("\n"), alle: basis.length};
  }
  function neuesGespraech() {
    if (imDetail()) {
      const a = dAuto;
      const fotos = (typeof dFotos !== "undefined" ? dFotos : a.fo || []).filter(u => /^https?:\/\//.test(u)).slice(0, 3);
      return {art: "auto", a, fotos, nachrichten: [], system: [
        {type: "text", text: grundRegeln()},
        {type: "text", text: `Der Nutzer schaut sich gerade dieses Inserat an (Reiter „${profilName()}“):\n\n${autoBeschreiben(a)}`, cache_control: {type: "ephemeral"}},
      ]};
    }
    const s = suchListe();
    return {art: "suche", liste: s.liste, nachrichten: [], system: [
      {type: "text", text: grundRegeln() + `
Der Nutzer sucht im Reiter „${profilName()}“ ein Auto. Unten stehen die ${s.liste.length} aktuell angezeigten Inserate${s.alle > s.liste.length ? ` (von ${s.alle}; nur die ersten ${s.liste.length} in der aktuellen Sortierung)` : ""}, je Zeile eins, mit Nummer.
Such die Autos heraus, die am besten zum Wunsch passen, und erkläre kurz warum (und was gegen sie spricht).
Schreib als allerletzte Zeile genau: TREFFER: <Nummern der passenden Autos, durch Komma getrennt, das beste zuerst, höchstens 30>
Wenn nichts passt, schreib TREFFER: keine – und sag, was am nächsten dran ist.`},
      {type: "text", text: "INSERATE:\n" + s.text, cache_control: {type: "ephemeral"}},
    ]};
  }
  function gespraech() {
    const k = bezugSchluessel();
    if (!GESPRAECHE[k]) GESPRAECHE[k] = neuesGespraech();
    return GESPRAECHE[k];
  }

  // ---- Anzeige ----
  function md(t) {
    let h = esc(t);
    h = h.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/(^|\n)#{1,4} *([^\n]+)/g, "$1<b>$2</b>");
    h = h.replace(/(^|\n)[-*•] +/g, "$1• ");
    h = h.replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    return h.replace(/\n/g, "<br>");
  }
  function trefferKarten(g, nummern) {
    const autos = nummern.map(n => g.liste[n]).filter(Boolean);
    if (!autos.length) return "";
    return `<div class="ki-treffer">${autos.map(a => `<button type="button" class="ki-auto" data-ki-auto="${esc(a.k)}">
      ${a.img ? `<img src="${esc(a.img)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : "<span></span>"}
      <span><b>${esc(a.t)}</b><small>${[a.j, a.km != null ? zahl(a.km) + " km" : "", a.e ? zahl(a.e) + " €" : "", a.la].filter(Boolean).join(" · ")}</small></span></button>`).join("")}</div>`;
  }
  function blase(rolle, html) {
    const d = document.createElement("div");
    d.className = "ki-nachricht " + rolle;
    d.innerHTML = html;
    verlauf.appendChild(d);
    verlauf.scrollTop = verlauf.scrollHeight;
    return d;
  }
  function antwortText(inhalt) {
    return inhalt.filter(b => b.type === "text").map(b => b.text).join("");
  }
  function zeichneAntwort(d, g, text, fertig) {
    let treffer = "";
    const m = text.match(/\n?TREFFER:\s*([^\n]*)\s*$/i);
    if (m && g.art === "suche") {
      text = text.slice(0, m.index);
      if (fertig) treffer = trefferKarten(g, (m[1].match(/\d+/g) || []).map(Number));
    }
    d.innerHTML = md(text.trim() || "…") + treffer;
  }
  function alleZeichnen() {
    const g = gespraech();
    $k("ki-bezug").textContent = g.art === "auto" ? "zu: " + g.a.t : `Suche in „${profilName()}“ (${g.liste.length} Autos)`;
    verlauf.innerHTML = "";
    if (!schluessel) {
      blase("hinweis", `Damit ich antworten kann, brauche ich einen <b>API-Schlüssel</b> von Anthropic.<br>
        1. Auf <b>platform.claude.com</b> anmelden, Guthaben kaufen (ab 5 $) und eine Ausgabengrenze setzen.<br>
        2. Unter „API Keys“ einen Schlüssel erstellen.<br>3. Oben auf ⚙ tippen und ihn einfügen – er bleibt nur auf diesem Gerät.`);
    } else if (!g.nachrichten.length) {
      blase("hinweis", g.art === "auto"
        ? "Frag mich alles zu diesem Auto: ob es ein guter Kauf ist, typische Probleme, was Reparaturen kosten, worauf du achten musst …"
        : "Schreib mir einfach, was du suchst – ich gehe alle angezeigten Autos durch und suche die passenden raus. Tipp: Mit den Filtern vorher eingrenzen spart Geld.");
    }
    let zwischen = "";
    for (const n of g.nachrichten) {
      if (n.role === "user") {
        const t = typeof n.content === "string" ? n.content : n.content.filter(b => b.type === "text").map(b => b.text).join("");
        if (!n.versteckt) blase("du", esc(t).replace(/\n/g, "<br>"));
      } else if (n.role === "assistant") {
        zwischen += antwortText(n.content);
        if (!n.zwischen) { zeichneAntwort(blase("ki", ""), g, zwischen, true); zwischen = ""; }
      }
    }
    const vor = g.art === "auto"
      ? ["Ist das ein guter Kauf?", "Welche Probleme haben diese Autos?", "Was kosten typische Reparaturen?", "Worauf muss ich bei der Besichtigung achten?",
         ...(g.a.la && g.a.la !== "Deutschland" ? ["Was kostet mich das fertig in Deutschland?"] : []), "Passt die Beschreibung zum Auto?"]
      : ["Bestes Preis-Leistungs-Verhältnis", "Günstigster Handschalter mit wenig km", "Die 5 besten Autos in Deutschland", "Welche sind verdächtig billig?"];
    $k("ki-vorschlaege").innerHTML = g.nachrichten.length > 2 ? "" : vor.map(v => `<button type="button" data-ki-vor="${esc(v)}">${esc(v)}</button>`).join("");
  }

  // ---- Anfrage an Claude (Streaming) ----
  async function anfrage(g, einfach) {
    const m = KI_MODELLE[modell];
    const body = {model: modell, max_tokens: 16000, stream: true, system: g.system,
      messages: g.nachrichten.map(n => ({role: n.role, content: n.content})),
      output_config: {effort: "medium"}};
    if (!einfach) {
      if (webSuche && g.art === "auto") body.tools = [{type: "web_search_20260318", name: "web_search", max_uses: 3}];
      if (m.fb) body.fallbacks = "default";
    }
    const kopf = {"content-type": "application/json", "x-api-key": schluessel, "anthropic-version": "2023-06-01",
      "anthropic-dangerous-direct-browser-access": "true"};
    if (body.fallbacks) kopf["anthropic-beta"] = "server-side-fallback-2026-07-01";
    return fetch("https://api.anthropic.com/v1/messages", {method: "POST", headers: kopf, body: JSON.stringify(body)});
  }
  async function streamLesen(antwort, beiText) {
    const leser = antwort.body.getReader(), dek = new TextDecoder();
    const bloecke = [], json = {};
    let puffer = "", stop = null, nutzung = {};
    for (;;) {
      const {value, done} = await leser.read();
      if (done) break;
      puffer += dek.decode(value, {stream: true});
      let i;
      while ((i = puffer.indexOf("\n\n")) >= 0) {
        const roh = puffer.slice(0, i); puffer = puffer.slice(i + 2);
        const zeile = roh.split("\n").find(z => z.startsWith("data:"));
        if (!zeile) continue;
        let ev; try { ev = JSON.parse(zeile.slice(5)); } catch (e) { continue; }
        if (ev.type === "message_start") Object.assign(nutzung, ev.message.usage || {});
        else if (ev.type === "content_block_start") { bloecke[ev.index] = ev.content_block; json[ev.index] = ""; }
        else if (ev.type === "content_block_delta") {
          const b = bloecke[ev.index], d = ev.delta;
          if (d.type === "text_delta") { b.text = (b.text || "") + d.text; beiText(bloecke); }
          else if (d.type === "thinking_delta") b.thinking = (b.thinking || "") + d.thinking;
          else if (d.type === "signature_delta") b.signature = d.signature;
          else if (d.type === "input_json_delta") json[ev.index] += d.partial_json;
          else if (d.type === "citations_delta") (b.citations = b.citations || []).push(d.citation);
        } else if (ev.type === "content_block_stop") {
          const b = bloecke[ev.index];
          if (b && json[ev.index]) { try { b.input = JSON.parse(json[ev.index]); } catch (e) {} }
        } else if (ev.type === "message_delta") {
          stop = (ev.delta && ev.delta.stop_reason) || stop;
          Object.assign(nutzung, ev.usage || {});
        } else if (ev.type === "error") throw new Error((ev.error && ev.error.message) || "Fehler beim Antworten");
      }
    }
    return {bloecke: bloecke.filter(Boolean), stop, nutzung};
  }
  function kostenCent(n) {
    const m = KI_MODELLE[modell];
    const usd = ((n.input_tokens || 0) * m.ein + (n.cache_creation_input_tokens || 0) * m.ein * 1.25 +
      (n.cache_read_input_tokens || 0) * m.cache + (n.output_tokens || 0) * m.aus) / 1e6 +
      ((n.server_tool_use && n.server_tool_use.web_search_requests) || 0) * 0.01;
    return usd * 100;
  }
  async function fragen(text) {
    if (laeuft || !text.trim()) return;
    if (!schluessel) { $k("ki-einst").hidden = false; $k("ki-schluessel").focus(); return; }
    const g = gespraech();
    let inhalt = text.trim();
    if (g.art === "auto" && !g.nachrichten.length && g.fotos.length) {
      inhalt = [...g.fotos.flatMap((u, i) => [{type: "text", text: `Foto ${i + 1}:`}, {type: "image", source: {type: "url", url: u}}]),
        {type: "text", text: text.trim()}];
    }
    g.nachrichten.push({role: "user", content: inhalt});
    $k("ki-vorschlaege").innerHTML = "";
    blase("du", esc(text.trim()).replace(/\n/g, "<br>"));
    const d = blase("ki", '<span class="ki-denkt">denkt nach<i>.</i><i>.</i><i>.</i></span>');
    laeuft = true; $k("ki-senden").disabled = true;
    let cent = 0, vorText = "";
    try {
      for (let runde = 0; runde < 4; runde++) {
        let antwort = await anfrage(g, false);
        if (antwort.status === 400) {
          // z. B. ein Foto lädt nicht oder eine Zusatzfunktion ist im Konto aus: einfacher noch einmal
          const fehler = await antwort.text();
          const erste = g.nachrichten[0];
          if (Array.isArray(erste.content) && /image|url|fetch|download/i.test(fehler))
            erste.content = erste.content.filter(b => b.type === "text" && !/^Foto \d+:$/.test(b.text));
          antwort = await anfrage(g, true);
        }
        if (!antwort.ok) {
          const f = await antwort.text();
          let msg = f; try { msg = JSON.parse(f).error.message; } catch (e) {}
          throw new Error(antwort.status === 401 ? "Der API-Schlüssel stimmt nicht (oder ist gesperrt). Bitte unter ⚙ prüfen."
            : /credit balance/i.test(msg) ? "Das Guthaben ist aufgebraucht – auf platform.claude.com unter Billing aufladen."
            : antwort.status === 429 ? "Gerade zu viele Anfragen – bitte kurz warten und noch einmal versuchen."
            : antwort.status >= 500 || antwort.status === 529 ? "Die KI ist gerade überlastet – bitte gleich noch einmal versuchen."
            : "Fehler: " + msg);
        }
        const r = await streamLesen(antwort, bl => {
          zeichneAntwort(d, g, vorText + antwortText(bl.filter(Boolean)), false);
          verlauf.scrollTop = verlauf.scrollHeight;
        });
        cent += kostenCent(r.nutzung);
        g.nachrichten.push({role: "assistant", content: r.bloecke, zwischen: r.stop === "pause_turn"});
        vorText += antwortText(r.bloecke);
        zeichneAntwort(d, g, vorText, r.stop !== "pause_turn");
        if (r.stop === "refusal") d.insertAdjacentHTML("beforeend", "<br><small>Dazu kann ich leider nichts sagen.</small>");
        if (r.stop === "max_tokens") d.insertAdjacentHTML("beforeend", "<br><small>(Antwort war zu lang und wurde abgeschnitten.)</small>");
        if (r.stop !== "pause_turn") break;
      }
    } catch (f) {
      d.innerHTML = `<span class="ki-fehler">${esc(f.message || String(f))}</span>`;
      // gescheiterte Frage wieder herausnehmen, damit das Gespräch gültig bleibt
      while (g.nachrichten.length && g.nachrichten[g.nachrichten.length - 1].role !== "user") g.nachrichten.pop();
      g.nachrichten.pop();
    } finally {
      laeuft = false; $k("ki-senden").disabled = false;
      if (cent) {
        summeCent += cent; schreib("ki-summe", String(summeCent));
        d.insertAdjacentHTML("beforeend", `<div class="ki-kosten">kostete ca. ${geld(cent)}</div>`);
      }
      verlauf.scrollTop = verlauf.scrollHeight;
    }
  }

  // ---- Bedienung ----
  function oeffnen() {
    fenster.hidden = false; $k("ki-knopf").classList.add("offen");
    $k("ki-schluessel").value = schluessel; $k("ki-modell").value = modell; $k("ki-web").checked = webSuche;
    $k("ki-summe").textContent = geld(summeCent);
    alleZeichnen();
    if (schluessel && innerWidth > 700) $k("ki-text").focus();
  }
  $k("ki-knopf").onclick = () => fenster.hidden ? oeffnen() : (fenster.hidden = true, $k("ki-knopf").classList.remove("offen"));
  $k("ki-zu").onclick = () => { fenster.hidden = true; $k("ki-knopf").classList.remove("offen"); };
  $k("ki-neu").onclick = () => { if (!laeuft) { delete GESPRAECHE[bezugSchluessel()]; alleZeichnen(); } };
  $k("ki-einst-knopf").onclick = () => { $k("ki-einst").hidden = !$k("ki-einst").hidden; };
  $k("ki-speichern").onclick = () => {
    schluessel = $k("ki-schluessel").value.trim(); modell = $k("ki-modell").value; webSuche = $k("ki-web").checked;
    schreib("ki-schluessel", schluessel); schreib("ki-modell", modell); schreib("ki-websuche", webSuche ? "1" : "0");
    $k("ki-einst").hidden = true; alleZeichnen();
    if (typeof meldung === "function") meldung(schluessel ? "🤖 Gespeichert – du kannst jetzt fragen" : "Gespeichert");
  };
  $k("ki-loeschen").onclick = () => { schluessel = ""; $k("ki-schluessel").value = ""; schreib("ki-schluessel", ""); alleZeichnen(); };
  $k("ki-form").onsubmit = e => { e.preventDefault(); const t = $k("ki-text").value; $k("ki-text").value = ""; fragen(t); };
  $k("ki-text").addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $k("ki-form").requestSubmit(); } });
  $k("ki-text").addEventListener("input", e => { e.target.style.height = "auto"; e.target.style.height = Math.min(120, e.target.scrollHeight) + "px"; });
  fenster.addEventListener("click", e => {
    const v = e.target.closest("[data-ki-vor]"); if (v) return fragen(v.dataset.kiVor);
    const a = e.target.closest("[data-ki-auto]");
    if (a) { const auto = AUTOS.find(x => x.k === a.dataset.kiAuto); if (auto) { detailOeffnen(auto); if (innerWidth <= 700) $k("ki-zu").click(); } }
  });
  // Wechsel zwischen Auto und Liste: Fenster zeigt das passende Gespräch
  new MutationObserver(() => { if (!fenster.hidden && !laeuft) alleZeichnen(); })
    .observe($k("detail"), {attributes: true, attributeFilter: ["class"]});
})();
