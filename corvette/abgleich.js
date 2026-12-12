// ================= Geräte-Abgleich über GitHub Gist =================
// Merkliste, Verlauf, ausgeblendete Autos, Wunschauto, Filter … liegen sonst nur im Browser.
// Mit einem eigenen GitHub-Schlüssel (nur Recht "Gists") landen sie in einer PRIVATEN Notiz des
// eigenen GitHub-Kontos und werden auf allen Geräten gleich gehalten. Kein eigener Server nötig.
// Nie abgeglichen: der KI-Schlüssel (ki-*), der GitHub-Schlüssel selbst (sync-*), Foto-Fehler-Merker.
(() => {
  const S_TOKEN = "sync-token", S_GIST = "sync-gist", S_ZEITEN = "sync-zeiten", S_STAND = "sync-stand";
  const DATEI = "carpark-abgleich.json", BESCHREIBUNG = "Carpark Autosuche – Geräte-Abgleich (privat)";
  const NICHT = /^(ki-|sync-|foto-kaputt|foto-host-kaputt)/;
  const ls = window.localStorage;
  const orig = {set: Storage.prototype.setItem, rem: Storage.prototype.removeItem};
  const lies = k => { try { return ls.getItem(k); } catch (e) { return null; } };
  const roh = (k, v) => { try { v == null ? orig.rem.call(ls, k) : orig.set.call(ls, k, v); } catch (e) {} };
  const zeiten = () => { try { return JSON.parse(lies(S_ZEITEN) || "{}"); } catch (e) { return {}; } };
  const token = () => lies(S_TOKEN) || "";
  let warte = null, laeuft = false;

  // Jede Änderung merken (Zeitpunkt je Schlüssel) und kurz danach hochladen
  function geaendert(k) {
    if (NICHT.test(k) || !token()) return;
    const z = zeiten(); z[k] = Date.now(); roh(S_ZEITEN, JSON.stringify(z));
    clearTimeout(warte); warte = setTimeout(() => abgleichen(false), 4000);
  }
  Storage.prototype.setItem = function (k, v) { const alt = this === ls ? lies(k) : null; orig.set.call(this, k, v); if (this === ls && alt !== String(v)) geaendert(k); };
  Storage.prototype.removeItem = function (k) { const da = this === ls && lies(k) != null; orig.rem.call(this, k); if (da) geaendert(k); };

  async function api(pfad, opt = {}) {
    const r = await fetch("https://api.github.com" + pfad, {...opt, headers: {"Authorization": "Bearer " + token(),
      "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", ...(opt.body ? {"Content-Type": "application/json"} : {})}});
    if (r.status === 401 || r.status === 403) throw new Error("Schlüssel ungültig oder ohne Recht „Gists“");
    if (!r.ok) throw new Error("GitHub antwortet mit Fehler " + r.status);
    return r.json();
  }
  async function gistFinden() {
    const id = lies(S_GIST);
    if (id) { try { return await api("/gists/" + id); } catch (e) { if (!/404/.test(e.message)) throw e; } }
    for (let seite = 1; seite <= 5; seite++) {
      const liste = await api("/gists?per_page=100&page=" + seite);
      const g = liste.find(x => x.files && x.files[DATEI]);
      if (g) { roh(S_GIST, g.id); return api("/gists/" + g.id); }
      if (liste.length < 100) break;
    }
    return null;
  }
  async function inhalt(g) {
    const f = g && g.files && g.files[DATEI];
    if (!f) return {werte: {}, zeiten: {}};
    const text = f.truncated ? await (await fetch(f.raw_url)).text() : f.content;
    try { return JSON.parse(text); } catch (e) { return {werte: {}, zeiten: {}}; }
  }
  function vereinen(a, b) {
    try {
      const x = JSON.parse(a), y = JSON.parse(b);
      if (Array.isArray(x) && Array.isArray(y)) return JSON.stringify([...new Set([...x, ...y].map(e => JSON.stringify(e)))].map(e => JSON.parse(e)));
      if (x && y && typeof x === "object" && typeof y === "object" && !Array.isArray(x) && !Array.isArray(y)) return JSON.stringify({...x, ...y});
    } catch (e) {}
    return null;
  }
  function lokal() {
    const werte = {}, z = zeiten();
    for (let i = 0; i < ls.length; i++) { const k = ls.key(i); if (k && !NICHT.test(k)) werte[k] = lies(k); }
    Object.keys(z).forEach(k => { if (!(k in werte) && !NICHT.test(k)) werte[k] = null; });   // gelöscht
    return {werte, zeiten: z};
  }

  // Zusammenführen: je Schlüssel gilt die neuere Änderung
  async function abgleichen(mitNeuladen) {
    if (!token() || laeuft) return;
    laeuft = true; status("⏳ gleiche ab …");
    try {
      const g = await gistFinden(), fern = await inhalt(g), hier = lokal();
      const neu = {werte: {}, zeiten: {}}; let lokalGeaendert = false, fernGeaendert = !g;
      const alle = new Set([...Object.keys(fern.werte || {}), ...Object.keys(hier.werte)]);
      alle.forEach(k => {
        if (NICHT.test(k)) return;
        const zf = (fern.zeiten || {})[k] || 0, zh = hier.zeiten[k] || 0;
        const vf = (fern.werte || {})[k], vh = hier.werte[k];
        const nimmFern = k in (fern.werte || {}) && (zf > zh || (!zh && !(k in hier.werte)));
        let v = nimmFern ? vf : vh, z = nimmFern ? zf : zh;
        // Erstes Verbinden dieses Geräts: Listen/Objekte beider Seiten vereinigen (z. B. zwei Merklisten)
        if (!zh && vf != null && vh != null && vf !== vh) {
          const mix = vereinen(vf, vh);
          if (mix != null) { v = mix; z = Date.now(); if (mix !== vh) { roh(k, mix); lokalGeaendert = true; } if (mix !== vf) fernGeaendert = true; }
        }
        neu.werte[k] = v === undefined ? null : v; neu.zeiten[k] = z;
        if (v === vf && (vh ?? null) !== (vf ?? null)) { roh(k, vf); lokalGeaendert = true; }
        if (v === vh && (vf ?? null) !== (vh ?? null)) fernGeaendert = true;
      });
      roh(S_ZEITEN, JSON.stringify(neu.zeiten));
      if (fernGeaendert) {
        const body = JSON.stringify({description: BESCHREIBUNG, files: {[DATEI]: {content: JSON.stringify(neu)}}});
        const erg = g ? await api("/gists/" + g.id, {method: "PATCH", body}) : await api("/gists", {method: "POST", body: body.replace("{", '{"public":false,')});
        roh(S_GIST, erg.id);
      }
      roh(S_STAND, new Date().toISOString());
      status("✓ abgeglichen " + new Date().toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit"}));
      if (lokalGeaendert && mitNeuladen) { try { sessionStorage.setItem("sync-neu", "1"); } catch (e) {} location.reload(); }
    } catch (e) { status("⚠️ " + e.message); }
    laeuft = false;
  }

  // ---- Oberfläche: Eintrag im "Mehr"-Menü + kleines Fenster ----
  const css = document.createElement("style");
  css.textContent = `.sync-fenster { position: fixed; inset: 0; z-index: 90; background: rgba(0,0,0,.45); display: flex; align-items: center; justify-content: center; padding: 14px; }
  .sync-fenster[hidden] { display: none; }
  .sync-box { background: #fff; color: #111827; border-radius: 16px; max-width: 460px; width: 100%; padding: 18px; box-shadow: 0 10px 40px rgba(0,0,0,.3); font-size: .92rem; line-height: 1.5; }
  .sync-box h3 { margin: 0 0 8px; } .sync-box input { width: 100%; box-sizing: border-box; padding: 10px; border-radius: 10px; border: 1px solid #cbd5e1; font: inherit; margin: 6px 0; }
  .sync-box .sync-knoepfe { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
  .sync-box button { border: 0; border-radius: 10px; padding: 10px 14px; font: inherit; font-weight: 700; cursor: pointer; background: #e5e7eb; }
  .sync-box button.haupt { background: #f97316; color: #fff; } .sync-box .klein { font-size: .8rem; opacity: .75; }
  html.dunkel .sync-box { background: #121b2c; color: #e6edf7; } html.dunkel .sync-box input { background: #0f1828; color: #e6edf7; border-color: #2a3a55; }
  html.dunkel .sync-box button:not(.haupt) { background: #1f2a40; color: #e6edf7; }`;
  document.head.appendChild(css);
  const fenster = document.createElement("div");
  fenster.className = "sync-fenster"; fenster.hidden = true;
  fenster.innerHTML = `<div class="sync-box" role="dialog" aria-label="Geräte-Abgleich">
    <h3>☁️ Geräte-Abgleich</h3>
    <p>Merkliste, Verlauf, ausgeblendete Autos, Wunschauto und Filter sind auf allen Geräten gleich, auf denen du denselben
      GitHub-Schlüssel einträgst. Gespeichert wird in einer <b>privaten</b> Notiz in deinem GitHub-Konto.</p>
    <div id="sync-eingabe"><input type="password" id="sync-token-feld" placeholder="github_pat_…" autocomplete="off" spellcheck="false">
      <div class="klein">Schlüssel mit dem Recht „Gists: Read and write“ (GitHub → Settings → Developer settings → Fine-grained tokens).
        Er bleibt nur in diesem Browser gespeichert.</div></div>
    <div id="sync-status" class="klein" style="margin-top:8px"></div>
    <div class="sync-knoepfe"><button type="button" class="haupt" id="sync-los">Verbinden</button>
      <button type="button" id="sync-jetzt">Jetzt abgleichen</button><button type="button" id="sync-aus">Abmelden</button>
      <button type="button" id="sync-zu">Schließen</button></div></div>`;
  document.body.appendChild(fenster);
  const $s = id => document.getElementById(id);
  function status(t) { const el = $s("sync-status"); if (el) el.textContent = t; const m = $s("sync-menue-text"); if (m) m.textContent = token() ? " ✓" : ""; }
  function zeigen() {
    const an = !!token();
    $s("sync-eingabe").hidden = an; $s("sync-los").hidden = an; $s("sync-jetzt").hidden = !an; $s("sync-aus").hidden = !an;
    const st = lies(S_STAND);
    status(an ? (st ? "✓ verbunden · zuletzt abgeglichen " + new Date(st).toLocaleString("de-DE") : "✓ verbunden") : "Nicht verbunden.");
    fenster.hidden = false;
  }
  const menue = document.querySelector(".mehr-menue");
  if (menue) {
    const b = document.createElement("button");
    b.type = "button"; b.id = "sync-oeffnen"; b.innerHTML = `☁️ Geräte-Abgleich<span id="sync-menue-text">${token() ? " ✓" : ""}</span>`;
    const nl = $s("neu-laden-knopf");
    nl ? menue.insertBefore(b, nl) : menue.appendChild(b);
    b.addEventListener("click", zeigen);
  }
  fenster.addEventListener("click", e => {
    if (e.target === fenster || e.target.id === "sync-zu") fenster.hidden = true;
    if (e.target.id === "sync-los") {
      const t = $s("sync-token-feld").value.trim();
      if (!/^(github_pat_|ghp_)\w{20,}/.test(t)) { status("⚠️ Das sieht nicht wie ein GitHub-Schlüssel aus (beginnt mit github_pat_)."); return; }
      roh(S_TOKEN, t); $s("sync-token-feld").value = "";
      // Beim ersten Verbinden zählt alles, was hier schon gespeichert ist, als "jetzt geändert" – außer es gibt schon Daten im Konto
      zeigen(); abgleichen(true);
    }
    if (e.target.id === "sync-jetzt") abgleichen(true);
    if (e.target.id === "sync-aus") { roh(S_TOKEN, null); roh(S_GIST, null); roh(S_STAND, null); zeigen(); status("Abgemeldet – deine Daten bleiben in deinem GitHub-Konto."); }
  });

  // Beim Öffnen der Seite und beim Zurückkehren in den Tab abgleichen; beim Verlassen sofort hochladen
  if (token()) {
    let neu = false; try { neu = sessionStorage.getItem("sync-neu") === "1"; sessionStorage.removeItem("sync-neu"); } catch (e) {}
    setTimeout(() => abgleichen(!neu), 1500);
  }
  document.addEventListener("visibilitychange", () => {
    if (!token()) return;
    if (document.visibilityState === "hidden" && warte) { clearTimeout(warte); warte = null; abgleichen(false); }
    if (document.visibilityState === "visible") abgleichen(true);
  });
})();
