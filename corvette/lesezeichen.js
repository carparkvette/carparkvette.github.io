// Lesezeichen „📥 Zu Carpark“: liest NUR die gerade angezeigte mobile.de-Seite (Ergebnisliste oder Anzeige)
// und legt damit auf GitHub einen Eintrag „mobile.de-Import“ an (angemeldet als du selbst).
// Der nächste Cloud-Lauf übernimmt die Autos. Wird von bericht.py zu einem javascript:-Link verkleinert.
(function () {
  if (!/mobile\.de$/.test(location.hostname)) { alert("Bitte auf mobile.de antippen (Suchergebnis oder Anzeige)."); return; }
  var REPO = "__REPO__";
  var idAus = function (h) {
    var m = (h || "").match(/[?&]id=(\d{6,})/) || (h || "").match(/[\/-](\d{8,10})\.html/);
    return m ? m[1] : "";
  };
  var gesehen = {}, bloecke = [];
  var links = document.querySelectorAll("a[href]");
  for (var i = 0; i < links.length; i++) {
    var id = idAus(links[i].href);
    if (!id || gesehen[id]) continue;
    // nach oben gehen, solange der Kasten nur dieses eine Auto enthält
    var el = links[i];
    for (var s = 0; s < 10 && el.parentElement; s++) {
      var p = el.parentElement, andere = false, ls = p.querySelectorAll("a[href]");
      for (var j = 0; j < ls.length; j++) { var x = idAus(ls[j].href); if (x && x !== id) { andere = true; break; } }
      if (andere) break;
      el = p;
    }
    var text = (el.innerText || "").replace(/\s+/g, " ").trim();
    if (!/€/.test(text) || text.length < 25) continue;
    gesehen[id] = 1;
    var img = el.querySelector("img");
    bloecke.push({id: id, bild: img ? (img.currentSrc || img.src || "") : "", text: text});
  }
  // Einzelne Anzeige: die ganze Seite ist ein Auto
  var eigene = idAus(location.href);
  if (eigene && !gesehen[eigene]) {
    var haupt = document.querySelector("main") || document.body;
    var bild = document.querySelector("img[src*='img.classistatic'], img[src*='mobile.de']");
    var h1 = document.querySelector("h1");
    bloecke.unshift({id: eigene, bild: bild ? bild.src : "", text: ((h1 ? h1.innerText + " · " : "") + (haupt.innerText || "")).replace(/\s+/g, " ").trim()});
  }
  if (!bloecke.length) { alert("Keine Autos auf dieser Seite gefunden. Bitte auf einer Ergebnisliste oder Anzeige antippen."); return; }
  // GitHub-Adressen dürfen nicht zu lang werden: Texte kürzen, bis es passt
  var laenge = 420, body = "";
  for (var v = 0; v < 6; v++) {
    body = "Automatisch vom Lesezeichen erstellt – bitte einfach unten auf „Submit new issue“ tippen.\n\n" +
      bloecke.map(function (b) { return "### " + b.id + "\n" + (b.bild || "-") + "\n" + b.text.slice(0, laenge); }).join("\n\n");
    if (encodeURIComponent(body).length < 7000) break;
    laenge = Math.round(laenge * 0.7);
    if (laenge < 120) { bloecke = bloecke.slice(0, Math.max(5, Math.floor(bloecke.length * 0.7))); laenge = 200; }
  }
  var titel = "mobile.de-Import: " + bloecke.length + " Autos (" + new Date().toLocaleString("de-DE") + ")";
  location.href = "https://github.com/" + REPO + "/issues/new?title=" + encodeURIComponent(titel) + "&body=" + encodeURIComponent(body);
})();
