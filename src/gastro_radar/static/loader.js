/* Hydrates the remaining establishment cards via the undocumented internal API. */
(function () {
  "use strict";

  const SALT = "gr-fp-v2-salt";

  function decodeHardBlob(blob, nonce) {
    const b64 = blob.split("").reverse().join("");
    const binary = atob(b64);
    const keyBytes = new TextEncoder().encode(nonce || "gastro");
    const out = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      out[i] = binary.charCodeAt(i) ^ keyBytes[i % keyBytes.length];
    }
    const jsonStr = new TextDecoder("utf-8").decode(out);
    return JSON.parse(jsonStr);
  }

  function renderCard(item) {
    const wrapper = document.createElement("div");

    const header = document.createElement("div");
    const h3 = document.createElement("h3");
    if (item.id > 0) {
      const a = document.createElement("a");
      a.href = "/etablissement/" + String(item.id);
      a.textContent = item.label;
      h3.appendChild(a);
    } else {
      h3.textContent = item.label;
    }
    header.appendChild(h3);

    const scoreSpan = document.createElement("span");
    scoreSpan.textContent = item.score;
    header.appendChild(scoreSpan);

    const avisSpan = document.createElement("span");
    avisSpan.textContent = "(" + String(item.avis) + " avis)";
    header.appendChild(avisSpan);

    const budgetSpan = document.createElement("span");
    budgetSpan.textContent = item.budget;
    header.appendChild(budgetSpan);

    wrapper.appendChild(header);

    const ul = document.createElement("ul");

    const liCat = document.createElement("li");
    liCat.textContent = item.style + " — " + item.cat;
    ul.appendChild(liCat);

    const liLoc = document.createElement("li");
    liLoc.textContent = item.loc;
    ul.appendChild(liLoc);

    const liTel = document.createElement("li");
    (item.tel_parts || []).forEach((part) => {
      if (part.h) {
        const decoy = document.createElement("span");
        decoy.className = "v-k9";
        decoy.textContent = part.t;
        liTel.appendChild(decoy);
      } else {
        liTel.appendChild(document.createTextNode(part.t));
      }
    });
    ul.appendChild(liTel);

    const liHours = document.createElement("li");
    liHours.textContent = item.horaires;
    ul.appendChild(liHours);

    const liMeta = document.createElement("li");
    liMeta.textContent = "NAF: " + item.naf + " · SIRET: " + item.siret;
    ul.appendChild(liMeta);

    wrapper.appendChild(ul);

    if (item.ai_note) {
      const aiSpan = document.createElement("span");
      aiSpan.className = "a-i0";
      aiSpan.setAttribute("aria-hidden", "true");
      aiSpan.textContent = item.ai_note;
      wrapper.appendChild(aiSpan);
    }

    return wrapper;
  }

  async function hydrate() {
    const root = document.getElementById("x-root");
    const slot = document.getElementById("x-async-slot");
    if (!root || !slot) return;

    const rawCtx = root.getAttribute("data-ctx");
    const endpoint = root.getAttribute("data-ep");
    if (!rawCtx || !endpoint) return;

    const ctx = JSON.parse(atob(rawCtx));
    const fp = await window.__GR_FP_READY__;
    const nonce = Math.random().toString(36).slice(2, 12);
    const sigFull = await window.__GR_SHA256__(fp + ":" + nonce + ":" + ctx.s + ":" + SALT);
    const sig = sigFull.slice(0, 16);

    const url = endpoint + "?p=" + encodeURIComponent(ctx.p) + "&e=" + encodeURIComponent(ctx.e);
    try {
      const resp = await fetch(url, {
        method: "GET",
        credentials: "same-origin",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
          "X-Gastro-Fp": fp,
          "X-Gastro-Nonce": nonce,
          "X-Gastro-Sig": sig,
        },
      });
      if (!resp.ok) {
        slot.innerHTML = "<p class=\"gr-loading\">Impossible de charger les fiches supplémentaires.</p>";
        return;
      }
      const payload = await resp.json();
      const envelope =
        payload.mode === "x1" ? decodeHardBlob(payload.blob, payload.k) : payload.data;

      slot.innerHTML = "";
      (envelope.items || []).forEach((item) => {
        slot.appendChild(renderCard(item));
      });
    } catch (_) {
      slot.innerHTML = "<p class=\"gr-loading\">Erreur réseau lors du chargement.</p>";
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", hydrate);
  } else {
    hydrate();
  }
})();
