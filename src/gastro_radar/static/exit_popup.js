/* Exit-intent popup warning against unauthorized scraping. */
(function () {
  "use strict";

  const STORAGE_KEY = "gr_exit_popup_seen";

  function initExitPopup() {
    const overlay = document.getElementById("gr-exit-overlay");
    const closeBtn = document.getElementById("gr-exit-close");
    if (!overlay || !closeBtn) return;

    function openPopup() {
      if (sessionStorage.getItem(STORAGE_KEY) === "1") return;
      sessionStorage.setItem(STORAGE_KEY, "1");
      overlay.hidden = false;
      closeBtn.focus();
    }

    function closePopup() {
      overlay.hidden = true;
    }

    document.addEventListener("mouseout", function (event) {
      if (event.relatedTarget === null && event.clientY <= 10) {
        openPopup();
      }
    });

    closeBtn.addEventListener("click", closePopup);

    overlay.addEventListener("click", function (event) {
      if (event.target === overlay) {
        closePopup();
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !overlay.hidden) {
        closePopup();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initExitPopup);
  } else {
    initExitPopup();
  }
})();
