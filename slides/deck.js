// Navigation for the Speedrun intro deck. Adapted from the "8 levels" deck.
// The page order lives here only. To add or move a page, edit PAGES.
// Keys: Right / Down / Space / Enter / PageDown = next, Left / Up / Backspace / PageUp = previous, Home = first slide, N = toggle speaker notes. keytest.html shows what a clicker sends.

// "min" is the planned minutes on each slide. The planned time of a slide is START plus the
// minutes of all slides before it. The minutes add up to 120 (10:05 to 12:05), the same as the run sheet.
const START = "10:05";
const PAGES = [
  { file: "index.html", short: "0", title: "A 2-Hour Speedrun of Yegge's 8 Levels", min: 0 },
  { file: "levels.html", short: "1", title: "The 8 levels. Where are you?", min: 1 },
  { file: "capstone.html", short: "2", title: "What you build", min: 2 },
  { file: "run-sheet.html", short: "3", title: "How the 2 hours work", min: 1 },
  { file: "start.html", short: "4", title: "Start your app", min: 6 },
  // One guidance slide for each segment of the run sheet. "level" lights a step in the mini stairs.
  { file: "l1.html", short: "L1", title: "Level 1: Completions and chat", group: "ide", level: 1, min: 4 },
  { file: "l2.html", short: "L2", title: "Level 2: Agent in the IDE, approvals on", group: "ide", level: 2, min: 8 },
  { file: "l3.html", short: "L3", title: "Level 3: Agent in the IDE, rules approve", group: "ide", level: 3, min: 6 },
  { file: "l4.html", short: "L4", title: "Level 4: The wide agent", group: "ide", level: 4, min: 7 },
  { file: "l5.html", short: "L5", title: "Level 5: One CLI agent", group: "cli", level: 5, min: 17 },
  { file: "break.html", short: "Break", title: "Stand up. 3 things", min: 4 },
  { file: "loops.html", short: "Loops", title: "In the loop, out of the loop", min: 1 },
  { file: "l6.html", short: "L6", title: "Level 6: Up to 5 agents", group: "cli", level: 6, min: 10 },
  { file: "l7.html", short: "L7", title: "Level 7: 10+ agents by hand", group: "orch", level: 7, min: 6 },
  { file: "l7-orch.html", short: "Orch", title: "Level 7: Talk to one agent", group: "orch", level: 7, min: 7 },
  { file: "l7-track.html", short: "Track", title: "Level 7: How does the orchestrator keep track?", group: "orch", level: 7, min: 5 },
  { file: "l8.html", short: "L8", title: "Level 8: Your own orchestrator", group: "orch", level: 8, min: 3 },
  { file: "l8-build.html", short: "Build", title: "Level 8: Build your harness", group: "orch", level: 8, min: 25 },
  { file: "next.html", short: "Next", title: "One level up, on Monday", min: 5 },
  { file: "thanks.html", short: "End", title: "Start small. Prove it. Find the waits.", min: 2 },
  { file: "contact.html", short: "Contact", title: "Keep in touch", min: 0 },
];

const here = location.pathname.split("/").pop() || "index.html";
const idx = Math.max(0, PAGES.findIndex((p) => p.file === here));
const prev = PAGES[idx - 1];
const next = PAGES[idx + 1];

function bar() {
  const el = document.createElement("nav");
  el.className = "deck-bar";
  const steps = PAGES.map((p, i) =>
    `<a class="${p.group || "ide"}${i === idx ? " current" : ""}" href="${p.file}" title="${p.title}">${p.short}</a>`).join("");
  const arrow = (p, sym, label) =>
    `<a class="arrow${p ? "" : " off"}" href="${p ? p.file : "#"}" title="${p ? `${label}: ${p.title}` : ""}">${sym}</a>`;
  el.innerHTML =
    `<a class="home" href="${PAGES[0].file}">SPEEDRUN</a>` +
    arrow(prev, "&lsaquo;", "Previous") +
    `<div class="steps">${steps}</div>` +
    arrow(next, "&rsaquo;", "Next") +
    `<span class="clock" title="&larr; &rarr; move &middot; N notes">` +
      `<span>Planned time - <b>${plannedTime()}</b></span>` +
      `<span class="actual">Actual time - <b>--:--</b></span>` +
    `</span>`;
  document.body.prepend(el);
}

// Planned time of this slide: START plus the minutes of all slides before it.
function plannedMinutes() {
  const [h, m] = START.split(":").map(Number);
  return h * 60 + m + PAGES.slice(0, idx).reduce((sum, p) => sum + (p.min || 0), 0);
}
const hhmm = (total) => `${String(Math.floor(total / 60) % 24).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
function plannedTime() { return hhmm(plannedMinutes()); }

// Actual time: the clock of this computer. The colour shows if the session is behind the plan:
// amber at 2 minutes or more, red at 5 minutes or more. Green when on time or ahead.
function clock() {
  const el = document.querySelector(".deck-bar .actual");
  if (!el) return;
  const tick = () => {
    const now = new Date();
    const actual = now.getHours() * 60 + now.getMinutes();
    const late = actual - plannedMinutes();
    el.querySelector("b").textContent = hhmm(actual);
    el.classList.toggle("ok", late < 2);
    el.classList.toggle("late", late >= 2 && late < 5);
    el.classList.toggle("very-late", late >= 5);
  };
  tick();
  setInterval(tick, 10000);
}

function keys() {
  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const go = (p) => p && (location.href = p.file);
    // The same keys as PowerPoint, so that a USB clicker works. Some clickers send no e.key, so the keyCode is a fallback.
    const isNext = ["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(e.key) || [32, 13, 34, 39, 40].includes(e.keyCode);
    const isPrev = ["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(e.key) || [8, 33, 37, 38].includes(e.keyCode);
    if (isNext) { e.preventDefault(); go(next); }
    else if (isPrev) { e.preventDefault(); go(prev); }
    else if (e.key === "Home") go(PAGES[0]);
    else if (e.key.toLowerCase() === "n") {
      document.body.classList.toggle("show-notes");
      sessionStorage.setItem("notes", document.body.classList.contains("show-notes") ? "1" : "");
    }
  });
  if (sessionStorage.getItem("notes")) document.body.classList.add("show-notes");
}

// The stairs rise, hold, then rise again. Same as the "8 levels" intro.
function loopStairs(holdMs = 4500) {
  const steps = [...document.querySelectorAll(".stairs li")];
  const last = steps[steps.length - 1];
  if (!last || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  last.addEventListener("animationend", () => {
    setTimeout(() => {
      steps.forEach((li) => li.getAnimations().forEach((a) => { a.cancel(); a.play(); }));
    }, holdMs);
  });
}

// Mini stairs in the header of each level slide: all 8 levels, this one lit. Same as the "8 levels" deck.
function miniStairs() {
  const level = PAGES[idx].level;
  const header = document.querySelector("main.slide > header");
  if (!header || !level) return;
  const group = (n) => (n <= 4 ? "ide" : n <= 6 ? "cli" : "orch");
  const steps = Array.from({ length: 8 }, (_, i) =>
    `<span class="${group(i + 1)}${i + 1 === level ? " current" : ""}" style="--n:${i + 1}"></span>`).join("");
  header.insertAdjacentHTML("afterbegin", `<div class="mini-stairs" aria-hidden="true">${steps}<i class="mini-boundary"></i></div>`);
}

bar();
keys();
loopStairs();
miniStairs();
clock();
