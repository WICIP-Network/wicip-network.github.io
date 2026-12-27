// Meeting times are stored once, in UTC (<time class="localtime" datetime="...Z">).
// This adds the visitor's own local time next to each one, so the site never
// hardcodes local times that daylight saving would make wrong.
document.addEventListener("DOMContentLoaded", function () {
  var zone;
  try { zone = Intl.DateTimeFormat().resolvedOptions().timeZone; } catch (e) { return; }
  document.querySelectorAll("time.localtime").forEach(function (t) {
    var d = new Date(t.getAttribute("datetime"));
    if (isNaN(d)) return;
    var local = d.toLocaleString(undefined, { weekday: "short", hour: "numeric", minute: "2-digit", timeZoneName: "short" });
    var span = document.createElement("span");
    span.className = "localtime-note";
    span.textContent = " (" + local + " your time)";
    t.after(span);
  });
});
