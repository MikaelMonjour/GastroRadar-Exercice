/* Local offline browser fingerprinting module (FingerprintJS-style). */
(function () {
  "use strict";

  async function sha256Hex(message) {
    if (window.crypto && window.crypto.subtle) {
      const data = new TextEncoder().encode(message);
      const hashBuffer = await window.crypto.subtle.digest("SHA-256", data);
      return Array.from(new Uint8Array(hashBuffer))
        .map((b) => b.toString(16).padStart(2, "0"))
        .join("");
    }
    // Lightweight deterministic fallback if subtle crypto is unavailable.
    let h1 = 0xdeadbeef ^ message.length;
    let h2 = 0x41c6ce57 ^ message.length;
    for (let i = 0; i < message.length; i++) {
      const ch = message.charCodeAt(i);
      h1 = Math.imul(h1 ^ ch, 2654435761);
      h2 = Math.imul(h2 ^ ch, 1597334677);
    }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    return (
      (h2 >>> 0).toString(16).padStart(8, "0") +
      (h1 >>> 0).toString(16).padStart(8, "0") +
      "00000000"
    );
  }

  function canvasSignature() {
    try {
      const canvas = document.createElement("canvas");
      canvas.width = 180;
      canvas.height = 36;
      const ctx = canvas.getContext("2d");
      if (!ctx) return "no-ctx";
      ctx.textBaseline = "top";
      ctx.font = "14px Arial";
      ctx.fillStyle = "#00aa6c";
      ctx.fillRect(2, 2, 80, 20);
      ctx.fillStyle = "#1a1f24";
      ctx.fillText("GastroRadarFP", 6, 8);
      return canvas.toDataURL().slice(-64);
    } catch (_) {
      return "canvas-err";
    }
  }

  async function computeFingerprint() {
    const signals = [
      navigator.userAgent || "",
      navigator.language || "",
      (navigator.languages || []).join(","),
      String(navigator.hardwareConcurrency || 0),
      String(screen.width) + "x" + String(screen.height) + "x" + String(screen.colorDepth),
      Intl.DateTimeFormat().resolvedOptions().timeZone || "",
      String(navigator.webdriver || false),
      canvasSignature(),
    ].join("|");

    const digest = await sha256Hex(signals);
    const token = digest.slice(0, 24);
    window.__GR_FP__ = token;
    document.cookie = "gr_fp=" + token + "; path=/; SameSite=Lax";
    return token;
  }

  window.__GR_SHA256__ = sha256Hex;
  window.__GR_FP_READY__ = computeFingerprint();
})();
