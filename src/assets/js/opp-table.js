// Opportunities page: switch between cards and a sortable table, and download
// whatever the current filter and search are showing. Filtering itself is done
// by library.js, which hides cards and table rows alike.
document.addEventListener("DOMContentLoaded", function () {
  var cards = document.querySelector(".opp-cards");
  var wrap = document.querySelector(".opp-table-wrap");
  if (!cards || !wrap) return;
  var tbody = wrap.querySelector("tbody");

  var toggles = document.querySelectorAll(".view-toggle button");
  function show(view) {
    cards.hidden = view !== "cards";
    wrap.hidden = view !== "table";
    toggles.forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.view === view ? "true" : "false"); });
    try { localStorage.setItem("wicip-opp-view2", view); } catch (e) {}
  }
  toggles.forEach(function (b) { b.addEventListener("click", function () { show(b.dataset.view); }); });
  if (location.hash === "#cards") show("cards");
  else if (location.hash !== "#table") try { if (localStorage.getItem("wicip-opp-view2") === "cards") show("cards"); } catch (e) {}

  // Click a column heading to sort; click again to reverse.
  var heads = wrap.querySelectorAll("th button");
  heads.forEach(function (h) {
    h.addEventListener("click", function () {
      var col = +h.dataset.col;
      var dir = h.getAttribute("aria-sort") === "ascending" ? -1 : 1;
      heads.forEach(function (x) { x.removeAttribute("aria-sort"); });
      h.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");
      var key = function (tr) {
        var td = tr.children[col];
        return (td.dataset.sort || td.textContent).trim().toLowerCase();
      };
      Array.from(tbody.rows)
        .sort(function (a, b) {
          var ka = key(a), kb = key(b);
          if (!ka && kb) return 1; if (ka && !kb) return -1; // blanks last
          return ka.localeCompare(kb, undefined, { numeric: true }) * dir;
        })
        .forEach(function (tr) { tbody.appendChild(tr); });
    });
  });

  // CSV of the rows the current filter and search leave visible.
  var btn = document.querySelector(".download-shown");
  if (btn) btn.addEventListener("click", function () {
    var q = function (s) { s = String(s || "").replace(/\s+/g, " ").trim(); return /[",]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    var lines = ["Type,Title,Organization,Region,Amount,Deadline,Link"];
    Array.from(tbody.rows).forEach(function (tr) {
      if (tr.hidden) return;
      var cells = Array.from(tr.children).map(function (td) { return q(td.innerText); });
      cells.push(q(tr.dataset.link));
      lines.push(cells.join(","));
    });
    var blob = new Blob(["\uFEFF" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "wicip-opportunities-selection.csv";
    document.body.appendChild(a); a.click(); a.remove();
  });
});
