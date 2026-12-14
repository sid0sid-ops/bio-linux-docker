(() => {
  "use strict";

  const AUTO_PAUSE_DELAY_MS = 15000;
  const STORAGE_KEY = "bio_autopause_hidden";
  const MODIFIER_CODES = new Set([
    "ControlLeft", "ControlRight", "AltLeft", "AltRight",
    "ShiftLeft", "ShiftRight", "MetaLeft", "MetaRight",
  ]);
  const KEY_TO_MOD = {
    ControlLeft: "Control", ControlRight: "Control",
    AltLeft: "Alt", AltRight: "Alt",
    ShiftLeft: "Shift", ShiftRight: "Shift",
    MetaLeft: "Meta", MetaRight: "Meta",
  };

  // --- 1. Toast + Progress UI (popover="manual" with fallback) ---
  function ensureToastUI() {
    if (document.getElementById("bio-toast-region")) return;
    const style = document.createElement("style");
    style.textContent = `
      #bio-drop-overlay {
        position: fixed; inset: 12px; z-index: 2147483640;
        display: none; place-items: center; pointer-events: none;
        border: 2px dashed #4da3ff; border-radius: 12px;
        background: rgb(18 32 54 / 0.72); color: #fff;
        font: 600 16px/1.4 system-ui, -apple-system, sans-serif;
      }
      #bio-drop-overlay[data-active="true"] { display: grid; }
      #bio-toast-region {
        position: fixed; right: 16px; bottom: 16px; z-index: 2147483645;
        pointer-events: none;
      }
      #bio-toast {
        pointer-events: auto; position: fixed; inset: auto 16px 16px auto; margin: 0;
        min-width: 260px; max-width: min(380px, calc(100vw - 32px));
        background: #1b1f29; color: #f1f3f5; border: 1px solid #353d4f;
        border-radius: 10px; padding: 10px 12px; box-shadow: 0 10px 28px rgb(0 0 0 / 0.45);
        font: 13px/1.4 system-ui, -apple-system, sans-serif;
        transition: opacity 0.18s ease;
        transition-behavior: allow-discrete;
      }
      @media (prefers-reduced-motion: reduce) { #bio-toast { transition: none; } }
      @supports not selector(:popover-open) {
        #bio-toast:not(.is-open) { display: none; }
      }
      .bio-toast-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
      .bio-toast-close {
        background: transparent; color: #b5bcc8; border: 1px solid #3c4456;
        border-radius: 6px; padding: 2px 7px; font-size: 12px; cursor: pointer;
      }
      #bio-toast-progress {
        width: 100%; height: 7px; margin-top: 8px; accent-color: #2d7ff9; display: none;
      }
      .bio-sr-only {
        position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%);
      }
    `;
    document.head.appendChild(style);

    const dropOverlay = document.createElement("div");
    dropOverlay.id = "bio-drop-overlay";
    dropOverlay.textContent = "Drop files to upload straight into /workspace/files";
    document.body.appendChild(dropOverlay);

    const region = document.createElement("div");
    region.id = "bio-toast-region";
    region.setAttribute("role", "region");
    region.setAttribute("aria-label", "Notifications");

    const toast = document.createElement("div");
    toast.id = "bio-toast";
    if (Object.hasOwn(HTMLElement.prototype, "popover")) {
      toast.setAttribute("popover", "manual");
    }
    toast.innerHTML = `
      <div class="bio-toast-row">
        <span id="bio-toast-text"></span>
        <button id="bio-toast-close" class="bio-toast-close" type="button" popovertarget="bio-toast" popovertargetaction="hide">Close</button>
      </div>
      <progress id="bio-toast-progress" max="100" value="0"></progress>
      <div id="bio-toast-live" class="bio-sr-only" role="status" aria-live="polite"></div>
    `;
    region.appendChild(toast);
    document.body.appendChild(region);

    document.getElementById("bio-toast-close").addEventListener("click", hideToast);
  }

  let hideTimer = null;

  function showToast(text, percent, autoHideMs) {
    ensureToastUI();
    const toast = document.getElementById("bio-toast");
    const label = document.getElementById("bio-toast-text");
    const bar = document.getElementById("bio-toast-progress");
    const live = document.getElementById("bio-toast-live");

    label.textContent = text;
    if (typeof percent === "number") {
      bar.style.display = "block";
      bar.value = Math.max(0, Math.min(100, percent));
    } else {
      bar.style.display = "none";
    }

    if (typeof toast.showPopover === "function") {
      try { toast.showPopover(); } catch (_) {}
    } else {
      toast.classList.add("is-open");
    }

    if (typeof document.ariaNotify === "function") {
      document.ariaNotify(text);
    } else {
      live.textContent = text;
    }

    clearTimeout(hideTimer);
    if (autoHideMs && autoHideMs > 0) {
      hideTimer = setTimeout(() => {
        const closeBtn = document.getElementById("bio-toast-close");
        if (document.activeElement !== closeBtn) hideToast();
      }, autoHideMs);
    }
  }

  function hideToast() {
    clearTimeout(hideTimer);
    const toast = document.getElementById("bio-toast");
    if (!toast) return;
    if (typeof toast.hidePopover === "function") {
      try { toast.hidePopover(); } catch (_) {}
    } else {
      toast.classList.remove("is-open");
    }
  }

  // --- 2. Drop-Anywhere File Upload (capture phase) ---
  function uploadSingleFile(file, onProgress) {
    return new Promise((resolve, reject) => {
      const form = new FormData();
      form.append("files", file, file.name);
      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/files/upload");
      xhr.setRequestHeader("X-Requested-With", "fetch");
      xhr.upload.onprogress = (ev) => {
        if (ev.lengthComputable && onProgress) onProgress(ev.loaded);
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) resolve();
        else reject(new Error(`HTTP ${xhr.status}`));
      };
      xhr.onerror = () => reject(new Error("Network error"));
      xhr.send(form);
    });
  }

  function installDropUpload() {
    let dragDepth = 0;
    const hasFiles = (e) => Array.from(e.dataTransfer?.types || []).includes("Files");
    const setActive = (on) => {
      ensureToastUI();
      const overlay = document.getElementById("bio-drop-overlay");
      if (overlay) overlay.dataset.active = on ? "true" : "false";
    };

    window.addEventListener("dragenter", (e) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      dragDepth += 1;
      setActive(true);
    }, { capture: true });

    window.addEventListener("dragover", (e) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
    }, { capture: true });

    window.addEventListener("dragleave", (e) => {
      if (!hasFiles(e)) return;
      dragDepth = Math.max(0, dragDepth - 1);
      if (dragDepth === 0) setActive(false);
    }, { capture: true });

    window.addEventListener("drop", async (e) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      e.stopPropagation();
      dragDepth = 0;
      setActive(false);

      const files = Array.from(e.dataTransfer?.files || []);
      if (!files.length) return;
      const total = files.reduce((sum, f) => sum + f.size, 0) || 1;
      const label = files.length === 1 ? files[0].name : `${files.length} files`;
      let uploadedBase = 0;
      let okCount = 0;

      for (const file of files) {
        showToast(`Copying ${label} to /workspace/files...`, Math.floor((uploadedBase / total) * 100));
        try {
          await uploadSingleFile(file, (sent) => {
            const pct = Math.floor(((uploadedBase + sent) / total) * 100);
            showToast(`Copying ${label}... ${pct}%`, pct);
          });
          okCount += 1;
        } catch (err) {
          showToast(`Upload failed for ${file.name}: ${err.message}`, null, 6000);
          return;
        }
        uploadedBase += file.size;
      }

      showToast(`Saved ${okCount === 1 ? files[0].name : `${okCount} files`} to /workspace/files`, 100, 4500);
    }, { capture: true });
  }

  // --- 3. macOS Stuck-Modifier & Blur Key Release Fix ---
  function installStuckKeyGuard() {
    const held = new Map();

    function keyTarget() {
      return document.getElementById("noVNC_keyboardinput") || document.activeElement || window;
    }

    function sendKeyUp(code, info) {
      const target = keyTarget();
      const ev = new KeyboardEvent("keyup", {
        key: info.key,
        code,
        keyCode: info.keyCode || 0,
        which: info.keyCode || 0,
        bubbles: true,
        cancelable: true,
      });
      target.dispatchEvent(ev);
    }

    function releaseAll(onlyMetaChords) {
      for (const [code, info] of Array.from(held.entries())) {
        if (onlyMetaChords && (!info.metaChord || MODIFIER_CODES.has(code))) continue;
        held.delete(code);
        try { sendKeyUp(code, info); } catch (_) {}
      }
      if (!onlyMetaChords) {
        for (const modCode of MODIFIER_CODES) {
          try {
            sendKeyUp(modCode, { key: KEY_TO_MOD[modCode] || modCode, keyCode: 0 });
          } catch (_) {}
        }
      }
    }

    window.addEventListener("keydown", (e) => {
      if (!e.isTrusted || !e.code) return;
      held.set(e.code, {
        key: e.key || "",
        keyCode: e.keyCode || 0,
        metaChord: Boolean(e.metaKey) && !MODIFIER_CODES.has(e.code),
      });
    }, { capture: true });

    window.addEventListener("keyup", (e) => {
      if (!e.isTrusted || !e.code) return;
      held.delete(e.code);
      if (e.code === "MetaLeft" || e.code === "MetaRight" || e.key === "Meta") {
        releaseAll(true);
      }
    }, { capture: true });

    window.addEventListener("blur", () => releaseAll(false));
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) releaseAll(false);
    });
  }

  // --- 4. Pause Display & Background-Tab Auto-Pause ---
  function installPowerControls() {
    const pauseBtn = document.getElementById("bio-pause-btn");
    const autoChk = document.getElementById("bio-autopause-chk");
    if (!pauseBtn || !autoChk) return;

    const stored = localStorage.getItem(STORAGE_KEY);
    autoChk.checked = stored === null ? true : stored === "1";
    autoChk.addEventListener("change", () => {
      localStorage.setItem(STORAGE_KEY, autoChk.checked ? "1" : "0");
    });

    let manualPaused = false;
    let autoPaused = false;
    let autoTimer = null;

    function isConnected() {
      return document.documentElement.classList.contains("noVNC_connected") ||
        (document.getElementById("noVNC_disconnect_button")?.offsetParent !== null);
    }

    function syncButton() {
      const connected = isConnected();
      pauseBtn.textContent = connected ? "Pause Display" : "Resume Display";
      pauseBtn.setAttribute("aria-pressed", connected ? "false" : "true");
    }

    function pauseDisplay(isAuto) {
      const btn = document.getElementById("noVNC_disconnect_button");
      if (btn && isConnected()) {
        btn.click();
        if (isAuto) autoPaused = true;
        else manualPaused = true;
        setTimeout(syncButton, 150);
      }
    }

    function resumeDisplay() {
      const btn = document.getElementById("noVNC_connect_button_2") || document.getElementById("noVNC_connect_button");
      if (btn && !isConnected()) {
        btn.click();
      }
      manualPaused = false;
      autoPaused = false;
      setTimeout(syncButton, 300);
    }

    pauseBtn.addEventListener("click", () => {
      if (isConnected()) pauseDisplay(false);
      else resumeDisplay();
    });

    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        if (!autoChk.checked || manualPaused || !isConnected()) return;
        clearTimeout(autoTimer);
        autoTimer = setTimeout(() => pauseDisplay(true), AUTO_PAUSE_DELAY_MS);
      } else {
        clearTimeout(autoTimer);
        if (autoPaused && !manualPaused) {
          resumeDisplay();
          showToast("Display resumed", null, 2500);
        }
      }
    });

    const obs = new MutationObserver(syncButton);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    setTimeout(syncButton, 800);
  }

  function boot() {
    ensureToastUI();
    installDropUpload();
    installStuckKeyGuard();
    installPowerControls();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
