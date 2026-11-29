/* ---------------------------------------------------------------
   Cypherico — Hojicha44
   Interactions: navigation, split, keymap, dial, finishes.
   --------------------------------------------------------------- */

(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const clamp = (n, min, max) => Math.min(max, Math.max(min, n));
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* -------------------------------------------------------------
     Navigation, progress, mobile menu
     ------------------------------------------------------------- */

  const nav = $("[data-nav]");
  const progressBar = $(".progress span");
  const menuToggle = $("[data-menu-toggle]");
  const mobileMenu = $("[data-mobile-menu]");
  const menuLabel = $(".menu-toggle__label");

  let scrollTicking = false;
  const onScroll = () => {
    if (scrollTicking) return;
    scrollTicking = true;
    requestAnimationFrame(() => {
      const y = window.scrollY;
      if (nav) nav.classList.toggle("is-scrolled", y > 24);
      if (progressBar) {
        const doc = document.documentElement;
        const max = doc.scrollHeight - window.innerHeight;
        progressBar.style.width = `${max > 0 ? (y / max) * 100 : 0}%`;
      }
      scrollTicking = false;
    });
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  const closeMenu = () => {
    if (!mobileMenu || !menuToggle) return;
    mobileMenu.hidden = true;
    menuToggle.setAttribute("aria-expanded", "false");
    document.body.classList.remove("menu-open");
    if (menuLabel) menuLabel.textContent = "Menu";
  };

  if (menuToggle && mobileMenu) {
    menuToggle.addEventListener("click", () => {
      const open = menuToggle.getAttribute("aria-expanded") === "true";
      if (open) {
        closeMenu();
      } else {
        mobileMenu.hidden = false;
        menuToggle.setAttribute("aria-expanded", "true");
        document.body.classList.add("menu-open");
        if (menuLabel) menuLabel.textContent = "Close";
      }
    });
    $$("a", mobileMenu).forEach((a) => a.addEventListener("click", closeMenu));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeMenu();
    });
  }

  /* -------------------------------------------------------------
     Reveal on scroll
     ------------------------------------------------------------- */

  const revealItems = $$(".reveal");
  const staggerGroups = [".split__notes", ".keymap__foot", ".notes__grid", ".hero__specs"];
  staggerGroups.forEach((groupSel) => {
    $$(groupSel).forEach((group) => {
      $$(".reveal", group).forEach((el, i) => {
        el.style.transitionDelay = `${Math.min(i * 70, 280)}ms`;
      });
    });
  });

  if ("IntersectionObserver" in window && !reducedMotion) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -6% 0px" }
    );
    revealItems.forEach((el) => io.observe(el));
  } else {
    revealItems.forEach((el) => el.classList.add("is-visible"));
  }

  /* -------------------------------------------------------------
     Hero parallax
     ------------------------------------------------------------- */

  const parallax = $("[data-parallax]");
  if (parallax && !reducedMotion) {
    const img = $("img", parallax);
    let raf = 0;
    const update = () => {
      const rect = parallax.getBoundingClientRect();
      const vh = window.innerHeight;
      const progress = clamp((vh - rect.top) / (vh + rect.height), 0, 1);
      const shift = (progress - 0.5) * 34;
      if (img) img.style.transform = `translate3d(0, ${shift.toFixed(2)}px, 0) scale(1.01)`;
      raf = 0;
    };
    const request = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };
    window.addEventListener("scroll", request, { passive: true });
    window.addEventListener("resize", request);
    update();
  }

  /* -------------------------------------------------------------
     Split — drag the halves apart
     ------------------------------------------------------------- */

  const split = $("[data-split]");
  if (split) {
    const stage = $("[data-split-stage]", split);
    const range = $("#split-range", split);
    const valueEl = $("[data-split-value]", split);
    let part = 0;
    let dragging = false;
    let startX = 0;
    let startPart = 0;

    const setPart = (next) => {
      part = clamp(next, 0, 1);
      stage.style.setProperty("--part", part.toFixed(4));
      const pct = Math.round(part * 100);
      if (range) {
        range.value = String(pct);
        range.style.setProperty("--fill", `${pct}%`);
      }
      if (valueEl) valueEl.textContent = (18.5 + part * 81.5).toFixed(1);
      if (range) {
        range.setAttribute(
          "aria-valuetext",
          `${(18.5 + part * 81.5).toFixed(1)} millimetres between the halves`
        );
      }
    };

    if (range) {
      range.addEventListener("input", () => setPart(Number(range.value) / 100));
    }

    stage.addEventListener("pointerdown", (e) => {
      dragging = true;
      startX = e.clientX;
      startPart = part;
      stage.setPointerCapture?.(e.pointerId);
      e.preventDefault();
    });
    stage.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      const delta = (startX - e.clientX) / (stage.clientWidth * 0.42);
      setPart(startPart + delta);
    });
    const stopDrag = () => {
      dragging = false;
    };
    stage.addEventListener("pointerup", stopDrag);
    stage.addEventListener("pointercancel", stopDrag);
    stage.addEventListener("lostpointercapture", stopDrag);

    stage.addEventListener("keydown", (e) => {
      const keys = ["ArrowLeft", "ArrowRight", "Home", "End"];
      if (!keys.includes(e.key)) return;
      e.preventDefault();
      if (e.key === "ArrowLeft") setPart(part - 0.05);
      if (e.key === "ArrowRight") setPart(part + 0.05);
      if (e.key === "Home") setPart(0);
      if (e.key === "End") setPart(1);
    });

    setPart(0);
  }

  /* -------------------------------------------------------------
     Anatomy — assembled / exploded
     ------------------------------------------------------------- */

  const anatomy = $(".anatomy");
  if (anatomy) {
    const buttons = $$("[data-anatomy]", anatomy);
    const images = $$("[data-view]", anatomy);
    const caption = $("[data-anatomy-caption]", anatomy);
    const layers = $$("[data-layer]", anatomy);
    const layersWrap = $("[data-layers]", anatomy);

    const setView = (view) => {
      buttons.forEach((b) => {
        const active = b.dataset.anatomy === view;
        b.classList.toggle("is-active", active);
        b.setAttribute("aria-pressed", String(active));
      });
      images.forEach((img) => {
        img.classList.toggle("is-active", img.dataset.view === view);
      });
      if (caption) {
        caption.textContent =
          view === "exploded"
            ? "03 — The pair, exploded"
            : "03 — The pair, assembled";
      }
    };

    buttons.forEach((b) => b.addEventListener("click", () => setView(b.dataset.anatomy)));

    const setLayer = (activeLayer) => {
      layers.forEach((l) => {
        const active = l === activeLayer;
        l.classList.toggle("is-active", active);
        l.setAttribute("aria-pressed", String(active));
      });
    };

    layers.forEach((layer) => {
      layer.addEventListener("pointerenter", () => setLayer(layer));
      layer.addEventListener("focus", () => setLayer(layer));
      layer.addEventListener("click", () => {
        setLayer(layer);
        setView("exploded");
      });
    });
    if (layersWrap) {
      layersWrap.addEventListener("pointerleave", () => setLayer(layers[0]));
    }
  }

  /* -------------------------------------------------------------
     Keymap
     ------------------------------------------------------------- */

  const keyboardHost = $("[data-keyboard]");
  if (keyboardHost) {
    const layerTabs = $$("[data-keymap-layer]");
    const modToggle = $("[data-mod-toggle]");
    const readoutLabel = $("[data-keymap-label]");
    const readoutKey = $("[data-keymap-key]");
    const readoutAction = $("[data-keymap-action]");

    const state = {
      layer: "base",
      showMods: false,
      selected: null,
    };

    const LAYERS = {
      base: {
        name: "Base",
        tag: "L0",
        description:
          "Familiar QWERTY. A/S/D/F and J/K/L/; tap for letters and hold for modifiers. The thumbs carry Space, Enter, and the two layer holds.",
        defaultKey: "L0",
      },
      l1: {
        name: "Numbers",
        tag: "L1",
        description:
          "Digits, shifted symbols, and F1–F12. The thumb row keeps working underneath. The dials scroll.",
        defaultKey: "L1",
      },
      l2: {
        name: "Navigate",
        tag: "L2",
        description:
          "Arrows, editing, media, and Bluetooth profiles. Left half: media and profiles. Right half: arrows and paging. The dials skip tracks.",
        defaultKey: "L2",
      },
      adjust: {
        name: "Adjust",
        tag: "L1+L2",
        description:
          "Hold both thumb layers for bootloader, reset, and Bluetooth clear. The dials stay on volume.",
        defaultKey: "L3",
      },
    };

    const MOD = {
      ctrl: { symbol: "⌃", name: "Control" },
      alt: { symbol: "⌥", name: "Option" },
      cmd: { symbol: "⌘", name: "Command" },
      shift: { symbol: "⇧", name: "Shift" },
    };

    const KEY = 52;
    const PITCH = 57;
    const TOP = 88;

    const COLUMNS = [
      { side: "left", x: 58, stagger: 18 },
      { side: "left", x: 115, stagger: 6 },
      { side: "left", x: 172, stagger: 1 },
      { side: "left", x: 229, stagger: 0 },
      { side: "left", x: 286, stagger: 4 },
      { side: "left", x: 343, stagger: 10 },
      { side: "right", x: 605, stagger: 10 },
      { side: "right", x: 662, stagger: 4 },
      { side: "right", x: 719, stagger: 0 },
      { side: "right", x: 776, stagger: 1 },
      { side: "right", x: 833, stagger: 6 },
      { side: "right", x: 890, stagger: 18 },
    ];

    const BASE = [
      [
        { main: "Q" },
        { main: "A", mod: "ctrl" },
        { main: "Z" },
      ],
      [
        { main: "W" },
        { main: "S", mod: "alt" },
        { main: "X" },
      ],
      [
        { main: "E" },
        { main: "D", mod: "cmd" },
        { main: "C" },
      ],
      [
        { main: "R" },
        { main: "F", mod: "shift" },
        { main: "V" },
      ],
      [{ main: "T" }, { main: "G" }, { main: "B" }],
      [
        { main: "`", sub: "~" },
        { main: "[", sub: "{" },
        { main: "-", sub: "_" },
      ],
      [
        { main: "\\", sub: "|" },
        { main: "]", sub: "}" },
        { main: "'", sub: '"' },
      ],
      [{ main: "Y" }, { main: "H" }, { main: "N" }],
      [
        { main: "U" },
        { main: "J", mod: "shift" },
        { main: "M" },
      ],
      [
        { main: "I" },
        { main: "K", mod: "cmd" },
        { main: ",", sub: "<" },
      ],
      [
        { main: "O" },
        { main: "L", mod: "alt" },
        { main: ".", sub: ">" },
      ],
      [
        { main: "P" },
        { main: ";", sub: ":", mod: "ctrl" },
        { main: "/", sub: "?" },
      ],
    ];

    const L1_ROWS = [
      ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "="],
      ["!", "@", "#", "$", "%", "^", "&", "*", "(", ")", "_", "+"],
      ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12"],
    ];

    const L2_ROWS = [
      ["·", "P0", "P1", "P2", "P3", "P4", "·", "End", "Home", "Caps", "Ins", "PrtSc"],
      ["MUTE", "PREV", "PLAY", "NEXT", "V+", "V-", "·", "·", "·", "↑", "·", "PgUp"],
      ["UNDO", "CUT", "COPY", "PAST", "·", "·", "Bksp", "Del", "←", "↓", "→", "PgDn"],
    ];

    const SMALL_WORDS = new Set([
      "Esc", "Tab", "Space", "Enter", "Bksp", "Del", "MUTE", "PREV", "PLAY",
      "NEXT", "PgUp", "PgDn", "PrtSc", "Caps", "Home", "End", "Ins", "UNDO",
      "COPY", "PAST", "Boot", "Reset", "Clear", "F10", "F11", "F12", "P0", "P1",
      "P2", "P3", "P4",
    ]);

    const thumbs = [
      { id: "t-l-0", side: "left", x: 236, y: 286, rot: 8, main: "Esc", hold: null },
      { id: "t-l-1", side: "left", x: 291, y: 308, rot: 18, main: "L1", hold: "l1" },
      { id: "t-l-2", side: "left", x: 346, y: 330, rot: 28, main: "Tab", hold: null },
      { id: "t-l-3", side: "left", x: 401, y: 348, rot: 38, main: "Space", hold: null },
      { id: "t-r-0", side: "right", x: 599, y: 348, rot: -38, main: "Enter", hold: null },
      { id: "t-r-1", side: "right", x: 654, y: 330, rot: -28, main: "Bksp", hold: null },
      { id: "t-r-2", side: "right", x: 709, y: 308, rot: -18, main: "L2", hold: "l2" },
      { id: "t-r-3", side: "right", x: 764, y: 286, rot: -8, main: "Del", hold: null },
    ];

    const keys = [];

    COLUMNS.forEach((col, colIndex) => {
      for (let row = 0; row < 3; row += 1) {
        const base = BASE[colIndex][row];
        const l1Text = L1_ROWS[row][colIndex];
        const l2Text = L2_ROWS[row][colIndex];
        const isAdjustSpecial =
          (colIndex === 1 && row === 0) ||
          (colIndex === 2 && row === 0) ||
          (colIndex === 3 && row === 0);
        const adjustText =
          colIndex === 1 && row === 0
            ? "Boot"
            : colIndex === 2 && row === 0
            ? "Reset"
            : colIndex === 3 && row === 0
            ? "Clear"
            : "·";

        keys.push({
          id: `k-${colIndex}-${row}`,
          kind: "matrix",
          side: col.side,
          col: colIndex,
          row,
          x: col.x,
          y: TOP + col.stagger + row * PITCH,
          rot: 0,
          base,
          l1: {
            main: l1Text,
            small: SMALL_WORDS.has(l1Text),
          },
          l2: {
            main: l2Text,
            small: SMALL_WORDS.has(l2Text),
            dim: l2Text === "·",
          },
          adjust: {
            main: adjustText,
            sub: adjustText === "Clear" ? "BT" : undefined,
            small: SMALL_WORDS.has(adjustText),
            accent: isAdjustSpecial,
            dim: !isAdjustSpecial,
          },
          adjustAction:
            adjustText === "Boot"
              ? "Bootloader"
              : adjustText === "Reset"
              ? "System reset"
              : adjustText === "Clear"
              ? "Clear Bluetooth"
              : "",
        });
      }
    });

    thumbs.forEach((t) => {
      keys.push({
        id: t.id,
        kind: "thumb",
        side: t.side,
        x: t.x,
        y: t.y,
        rot: t.rot,
        base: { main: t.main, small: SMALL_WORDS.has(t.main) },
        hold: t.hold,
      });
    });

    const keyById = new Map(keys.map((k) => [k.id, k]));

    const escapeXml = (s) =>
      String(s)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");

    const legendFor = (key, layer) => {
      if (layer === "base") {
        return { ...key.base, dim: false, accent: false };
      }
      if (layer === "adjust") {
        if (key.kind === "thumb") {
          return { ...key.base, dim: true, accent: false };
        }
        return { ...key.adjust, dim: !!key.adjust.dim, accent: !!key.adjust.accent };
      }
      if (key.kind === "thumb") {
        return { ...key.base, dim: true, accent: false };
      }
      return { ...key[layer], dim: !!key[layer].dim, accent: false };
    };

    const actionFor = (key, layer) => {
      const leg = legendFor(key, layer);
      if (layer === "base") {
        if (key.base.mod) {
          const mod = MOD[key.base.mod];
          return `Tap ${key.base.main} · hold ${mod.name} on the macOS variant`;
        }
        if (key.hold === "l1") return "Hold for the numbers layer";
        if (key.hold === "l2") return "Hold for the navigation layer";
        if (key.base.main === "Space") return "Tap Space · the left thumb primary";
        if (key.base.main === "Enter") return "Tap Enter · the right thumb primary";
        if (key.base.main === "Esc") return "Tap Escape · outermost thumb key";
        return `Tap ${leg.main}`;
      }
      if (layer === "adjust") {
        if (leg.accent) return `Hold L1 + L2 · ${key.adjustAction}`;
        return "Unused on the adjust layer";
      }
      if (key.kind === "thumb") {
        return `The thumb row stays transparent · ${key.base.main} still works`;
      }
      return `${leg.main} on the ${LAYERS[layer].name.toLowerCase()} layer`;
    };

    const renderKey = (key) => {
      const leg = legendFor(key, state.layer);
      const isSelected = state.selected === key.id;
      const classes = [
        "kbd-key",
        leg.dim ? "is-dim" : "",
        leg.accent ? "is-accent" : "",
        isSelected ? "is-selected" : "",
      ]
        .filter(Boolean)
        .join(" ");

      const main = leg.main ?? "";
      const sub = leg.sub ?? "";
      const small = leg.small || main.length > 2;
      const tiny = main.length > 4;
      const hasSub = Boolean(sub);
      const mainY = hasSub ? (small ? 21 : 23) : 28;
      const subY = small ? 35 : 36;
      const mainClass = tiny
        ? "kbd-main kbd-tiny"
        : small
        ? "kbd-main kbd-small"
        : "kbd-main";

      const mod =
        state.layer === "base" && state.showMods && key.base.mod
          ? MOD[key.base.mod].symbol
          : "";
      const dot = state.layer === "base" && key.base.mod;

      const ariaParts = [main || "unused", LAYERS[state.layer].name];
      if (key.base.mod && state.layer === "base") {
        ariaParts.push(`hold ${MOD[key.base.mod].name}`);
      }
      if (key.hold) ariaParts.push("layer hold");

      return `
        <g class="${classes}" transform="translate(${key.x} ${key.y}) rotate(${key.rot} 26 26)" tabindex="0" role="button" aria-label="${escapeXml(ariaParts.join(", "))}" data-key-id="${key.id}">
          <rect width="${KEY}" height="${KEY}" rx="11"></rect>
          ${mod ? `<text class="kbd-mod" x="6" y="11" text-anchor="start">${escapeXml(mod)}</text>` : ""}
          <text class="${mainClass}" x="26" y="${mainY}" text-anchor="middle" dominant-baseline="central">${escapeXml(main)}</text>
          ${hasSub ? `<text class="kbd-sub" x="26" y="${subY}" text-anchor="middle" dominant-baseline="central">${escapeXml(sub)}</text>` : ""}
          ${dot ? `<circle class="kbd-dot" cx="43" cy="43" r="1.7"></circle>` : ""}
        </g>`;
    };

    const knobMarkup = (x, side, layer) => {
      const action =
        layer === "l1" ? "SCROLL" : layer === "l2" ? "TRACK" : "VOLUME";
      const ridges = Array.from({ length: 24 }, (_, i) => {
        const a = (i * Math.PI * 2) / 24;
        const x1 = Math.sin(a) * 17.6;
        const y1 = -Math.cos(a) * 17.6;
        const x2 = Math.sin(a) * 22.8;
        const y2 = -Math.cos(a) * 22.8;
        return `<line class="kbd-knob__ridge" x1="${x1.toFixed(2)}" y1="${y1.toFixed(2)}" x2="${x2.toFixed(2)}" y2="${y2.toFixed(2)}"></line>`;
      }).join("");

      return `
        <g class="kbd-knob" transform="translate(${x} 185)" tabindex="0" role="button" aria-label="${side === "left" ? "Left" : "Right"} dial, ${action.toLowerCase()}, press to mute" data-encoder="${side}">
          <circle r="24"></circle>
          <circle class="kbd-knob__inner" r="17"></circle>
          ${ridges}
          <line class="kbd-knob__mark" x1="0" y1="-12.5" x2="0" y2="-6"></line>
        </g>
        <text class="kbd-label" x="${x}" y="146" text-anchor="middle">${side === "left" ? "L" : "R"} / DIAL</text>
        <text class="kbd-label kbd-encoder-action" x="${x}" y="225" text-anchor="middle">${action}</text>
        <text class="kbd-label" x="${x}" y="237" text-anchor="middle" opacity=".55">PUSH MUTE</text>`;
    };

    const renderKeyboard = () => {
      const matrix = keys.filter((k) => k.kind === "matrix").map(renderKey).join("");
      const thumbKeys = keys.filter((k) => k.kind === "thumb").map(renderKey).join("");
      const layer = state.layer;

      keyboardHost.innerHTML = `
        <svg viewBox="0 0 1000 470" role="group" aria-label="Hojicha44 keymap, ${LAYERS[layer].name} layer">
          <text class="kbd-label" x="32" y="30">LEFT / 22 KEYS</text>
          <text class="kbd-label" x="968" y="30" text-anchor="end">RIGHT / 22 KEYS</text>
          <text class="kbd-label" x="500" y="30" text-anchor="middle" opacity=".6">18.5 MM GAP</text>
          <rect class="kbd-plate" x="32" y="48" width="440" height="376" rx="26"></rect>
          <rect class="kbd-plate" x="528" y="48" width="440" height="376" rx="26"></rect>
          <line class="kbd-split-line" x1="500" y1="42" x2="500" y2="432"></line>
          <path class="kbd-arc" d="M 262 312 Q 345 340 427 374"></path>
          <path class="kbd-arc" d="M 790 312 Q 707 340 625 374"></path>
          ${matrix}
          ${thumbKeys}
          ${knobMarkup(430, "left", layer)}
          ${knobMarkup(570, "right", layer)}
          <text class="kbd-label" x="500" y="458" text-anchor="middle" opacity=".55">44 KEYS / 22 PER HALF</text>
        </svg>`;
    };

    const setReadout = (label, key, action) => {
      if (readoutLabel) readoutLabel.textContent = label;
      if (readoutKey) readoutKey.textContent = key;
      if (readoutAction) readoutAction.textContent = action;
    };

    const defaultReadout = () => {
      const layer = LAYERS[state.layer];
      setReadout(`Layer ${layer.tag} · ${layer.name}`, layer.defaultKey, layer.description);
    };

    const showKey = (key, pinned = false) => {
      const leg = legendFor(key, state.layer);
      if (pinned) {
        state.selected = key.id;
        $$(".kbd-key", keyboardHost).forEach((g) => {
          g.classList.toggle("is-selected", g.dataset.keyId === key.id);
        });
      }
      setReadout("Selected key", leg.main || "·", actionFor(key, state.layer));
    };

    const showEncoder = (side) => {
      const action =
        state.layer === "l1" ? "Scroll" : state.layer === "l2" ? "Track" : "Volume";
      setReadout(
        `${side === "left" ? "Left" : "Right"} dial`,
        state.layer === "l1" ? "SCR" : state.layer === "l2" ? "TRK" : "VOL",
        `Rotate for ${action.toLowerCase()} · press to mute`
      );
    };

    keyboardHost.addEventListener("pointerover", (e) => {
      const keyEl = e.target.closest(".kbd-key");
      if (keyEl) {
        const key = keyById.get(keyEl.dataset.keyId);
        if (key) showKey(key);
      }
      const knob = e.target.closest(".kbd-knob");
      if (knob) showEncoder(knob.dataset.encoder);
    });

    keyboardHost.addEventListener("pointerleave", () => {
      if (state.selected) {
        const key = keyById.get(state.selected);
        if (key) showKey(key, false);
      } else {
        defaultReadout();
      }
    });

    keyboardHost.addEventListener("focusin", (e) => {
      const keyEl = e.target.closest(".kbd-key");
      if (keyEl) {
        const key = keyById.get(keyEl.dataset.keyId);
        if (key) showKey(key);
      }
      const knob = e.target.closest(".kbd-knob");
      if (knob) showEncoder(knob.dataset.encoder);
    });

    keyboardHost.addEventListener("click", (e) => {
      const keyEl = e.target.closest(".kbd-key");
      if (keyEl) {
        const key = keyById.get(keyEl.dataset.keyId);
        if (key) showKey(key, true);
      }
      const knob = e.target.closest(".kbd-knob");
      if (knob) showEncoder(knob.dataset.encoder);
    });

    keyboardHost.addEventListener("keydown", (e) => {
      const keyEl = e.target.closest(".kbd-key");
      if (keyEl && (e.key === "Enter" || e.key === " ")) {
        e.preventDefault();
        const key = keyById.get(keyEl.dataset.keyId);
        if (key) showKey(key, true);
      }
      const knob = e.target.closest(".kbd-knob");
      if (knob && (e.key === "Enter" || e.key === " ")) {
        e.preventDefault();
        showEncoder(knob.dataset.encoder);
      }
    });

    const setLayer = (layer) => {
      state.layer = layer;
      state.selected = null;
      layerTabs.forEach((tab) => {
        const active = tab.dataset.keymapLayer === layer;
        tab.classList.toggle("is-active", active);
        tab.setAttribute("aria-selected", String(active));
      });
      renderKeyboard();
      defaultReadout();
    };

    layerTabs.forEach((tab) => {
      tab.addEventListener("click", () => setLayer(tab.dataset.keymapLayer));
    });

    if (modToggle) {
      modToggle.addEventListener("click", () => {
        state.showMods = !state.showMods;
        modToggle.setAttribute("aria-pressed", String(state.showMods));
        renderKeyboard();
        if (state.selected) {
          const key = keyById.get(state.selected);
          if (key) showKey(key, true);
        } else {
          defaultReadout();
        }
      });
    }

    // Roving arrow-key navigation for tablists.
    $$(".layer-tabs, .dial-modes, .finish-tabs").forEach((tablist) => {
      const tabs = $$('[role="tab"]', tablist);
      tablist.addEventListener("keydown", (e) => {
        if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
        const current = tabs.indexOf(document.activeElement);
        if (current === -1) return;
        e.preventDefault();
        let next = current;
        if (e.key === "ArrowLeft") next = (current - 1 + tabs.length) % tabs.length;
        if (e.key === "ArrowRight") next = (current + 1) % tabs.length;
        if (e.key === "Home") next = 0;
        if (e.key === "End") next = tabs.length - 1;
        tabs[next].focus();
        tabs[next].click();
      });
    });

    renderKeyboard();
    defaultReadout();
  }

  /* -------------------------------------------------------------
     Dials — drag to turn, click to push
     ------------------------------------------------------------- */

  const dial = $("[data-dial]");
  if (dial) {
    const modeButtons = $$("[data-dial-mode]");
    const labelEl = $("[data-dial-label]");
    const valueEl = $("[data-dial-value]");
    const subEl = $("[data-dial-sub]");
    const meterEl = $("[data-dial-meter]");
    const muteEl = $("[data-dial-mute]");

    const dialState = { mode: "volume", value: 64, muted: false };
    let dragging = false;
    let lastAngle = 0;
    let moved = 0;
    let activePointer = null;

    const displayFor = () => {
      if (dialState.mode === "volume") {
        return { label: "Volume", value: `${Math.round(dialState.value)}`, unit: "%" };
      }
      if (dialState.mode === "scroll") {
        return {
          label: "Scroll",
          value: `${Math.round(dialState.value * 12)}`,
          unit: "px",
        };
      }
      const track = clamp(Math.floor((dialState.value / 100) * 8) + 1, 1, 8);
      return {
        label: "Track",
        value: `${String(track).padStart(2, "0")}`,
        unit: "/ 08",
      };
    };

    const renderDial = () => {
      const d = displayFor();
      if (labelEl) labelEl.textContent = d.label;
      if (valueEl) valueEl.innerHTML = `${d.value}<span>${d.unit}</span>`;
      if (meterEl) meterEl.style.width = `${dialState.value}%`;
      if (subEl) {
        subEl.textContent = dialState.muted
          ? "Muted · click to unmute"
          : dialState.mode === "track"
          ? "Drag to skip · click to push"
          : "Drag to turn · click to push";
      }
      if (muteEl) muteEl.hidden = !dialState.muted;
      dial.style.setProperty("--rot", `${dialState.value * 3.6}deg`);
      dial.setAttribute("aria-valuenow", String(Math.round(dialState.value)));
      dial.setAttribute(
        "aria-valuetext",
        dialState.muted
          ? `${d.label} muted`
          : `${d.label} ${d.value} ${d.unit}`
      );
      modeButtons.forEach((b) => {
        const active = b.dataset.dialMode === dialState.mode;
        b.classList.toggle("is-active", active);
        b.setAttribute("aria-selected", String(active));
      });
    };

    const setValue = (next) => {
      dialState.value = clamp(next, 0, 100);
      renderDial();
    };

    modeButtons.forEach((b) => {
      b.addEventListener("click", () => {
        dialState.mode = b.dataset.dialMode;
        dialState.muted = false;
        renderDial();
      });
    });

    const angleAt = (e) => {
      const rect = dial.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      return (Math.atan2(e.clientY - cy, e.clientX - cx) * 180) / Math.PI;
    };

    dial.addEventListener("pointerdown", (e) => {
      if (e.button !== undefined && e.button !== 0) return;
      dragging = true;
      moved = 0;
      lastAngle = angleAt(e);
      activePointer = e.pointerId;
      dial.setPointerCapture?.(e.pointerId);
      dial.classList.add("is-dragging");
      dial.focus({ preventScroll: true });
      e.preventDefault();
    });

    dial.addEventListener("pointermove", (e) => {
      if (!dragging || e.pointerId !== activePointer) return;
      const angle = angleAt(e);
      let delta = angle - lastAngle;
      if (delta > 180) delta -= 360;
      if (delta < -180) delta += 360;
      lastAngle = angle;
      moved += Math.abs(delta);
      setValue(dialState.value + delta / 2.6);
    });

    const endDrag = (e) => {
      if (!dragging || (e && e.pointerId !== activePointer)) return;
      dragging = false;
      activePointer = null;
      dial.classList.remove("is-dragging");
      if (moved < 3) {
        dialState.muted = !dialState.muted;
        renderDial();
      }
    };
    dial.addEventListener("pointerup", endDrag);
    dial.addEventListener("pointercancel", endDrag);
    dial.addEventListener("lostpointercapture", endDrag);

    dial.addEventListener("keydown", (e) => {
      const keys = ["ArrowUp", "ArrowRight", "ArrowDown", "ArrowLeft", "Home", "End", "Enter", " "];
      if (!keys.includes(e.key)) return;
      e.preventDefault();
      if (e.key === "ArrowUp" || e.key === "ArrowRight") setValue(dialState.value + 2);
      if (e.key === "ArrowDown" || e.key === "ArrowLeft") setValue(dialState.value - 2);
      if (e.key === "Home") setValue(0);
      if (e.key === "End") setValue(100);
      if (e.key === "Enter" || e.key === " ") {
        dialState.muted = !dialState.muted;
        renderDial();
      }
    });

    renderDial();
  }

  /* -------------------------------------------------------------
     Finishes
     ------------------------------------------------------------- */

  const finishStage = $("[data-finish-stage]");
  if (finishStage) {
    const tabs = $$("[data-finish]");
    const images = $$("[data-finish-img]", finishStage);
    const stageLabel = $("[data-finish-stage-label]", finishStage);
    const indexEl = $("[data-finish-index]");
    const titleEl = $("[data-finish-title]");
    const descEl = $("[data-finish-desc]");
    const caseEl = $("[data-finish-case]");
    const capsEl = $("[data-finish-caps]");
    const dialsEl = $("[data-finish-dials]");

    const FINISHES = {
      cream: {
        index: "01",
        title: "Warm cream",
        stage: "Cream / 01",
        desc: "Warm neutral case, bone keycaps, silver dials. The studio standard — quiet enough to disappear into a room, warm enough to want on the desk.",
        caseName: "Warm grey",
        caps: "Bone PBT",
        dials: "Silver",
      },
      graphite: {
        index: "02",
        title: "Quiet graphite",
        stage: "Graphite / 02",
        desc: "Near-black case, smoke keycaps, brass dials. A darker study for low light — the kind of object that recedes until you reach for it.",
        caseName: "Near-black",
        caps: "Smoke PBT",
        dials: "Brass",
      },
      play: {
        index: "03",
        title: "Play",
        stage: "Play / 03",
        desc: "A curated six-colour set, scattered but balanced. Mid-grey case, silver plate, and enough colour to make the desk feel less serious.",
        caseName: "Mid-grey",
        caps: "Six-colour PBT",
        dials: "Silver",
      },
    };

    const setFinish = (name) => {
      const data = FINISHES[name];
      if (!data) return;
      tabs.forEach((tab) => {
        const active = tab.dataset.finish === name;
        tab.classList.toggle("is-active", active);
        tab.setAttribute("aria-selected", String(active));
      });
      images.forEach((img) => {
        img.classList.toggle("is-active", img.dataset.finishImg === name);
      });
      finishStage.dataset.finish = name;
      if (stageLabel) stageLabel.textContent = data.stage;
      if (indexEl) indexEl.textContent = data.index;
      if (titleEl) titleEl.textContent = data.title;
      if (descEl) descEl.textContent = data.desc;
      if (caseEl) caseEl.textContent = data.caseName;
      if (capsEl) capsEl.textContent = data.caps;
      if (dialsEl) dialsEl.textContent = data.dials;
    };

    tabs.forEach((tab) => {
      tab.addEventListener("click", () => setFinish(tab.dataset.finish));
    });
  }
})();
