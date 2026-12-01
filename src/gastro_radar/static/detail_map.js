/* Leaflet + OpenStreetMap map initializer for establishment detail pages. */
(function () {
  "use strict";

  function initMap() {
    const el = document.getElementById("gr-map");
    if (!el || typeof window.L === "undefined") return;

    const raw = (el.getAttribute("data-coords") || "").trim();
    const parts = raw.split(",").map((s) => parseFloat(s.trim()));
    if (parts.length !== 2 || Number.isNaN(parts[0]) || Number.isNaN(parts[1])) {
      return;
    }

    const [lat, lon] = parts;
    const name = el.getAttribute("data-name") || "Établissement";
    const address = el.getAttribute("data-address") || "";

    const map = window.L.map(el).setView([lat, lon], 16);

    window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);

    const popup = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = name;
    popup.appendChild(strong);
    if (address) {
      popup.appendChild(document.createElement("br"));
      popup.appendChild(document.createTextNode(address));
    }

    window.L.marker([lat, lon]).addTo(map).bindPopup(popup).openPopup();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initMap);
  } else {
    initMap();
  }
})();
