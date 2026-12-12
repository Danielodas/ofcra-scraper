"use strict";

//? ===========================================================================
//? VARIABLES
//? ===========================================================================

// The page is opened through a local server started from the project root,
// so this path is relative to frontend/index.html.
const DATA_URL = "../output/missions.json";

// Number formats: 1,234 and 1,234.50
const fmt = new Intl.NumberFormat("en-US");
const fmt2 = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

// How each option of the "Sort" dropdown orders the players
const SORTS = {
  kills: (a, b) => b.kills - a.kills,
  kd: (a, b) => b.kd - a.kd,
  missions: (a, b) => b.missions - a.missions,
  deaths: (a, b) => b.deaths - a.deaths,
  name: (a, b) => a.name.localeCompare(b.name, "en", { sensitivity: "base" }),
};

let players = []; // one aggregated object per player

//? ===========================================================================
//? SELECTORS
//? ===========================================================================

const $ = (id) => document.getElementById(id);

const els = {
  missionsCount: $("missions-count"),
  playersCount: $("players-count"),
  cards: $("cards"),
  status: $("status"),
  search: $("search"),
  sort: $("sort"),
  file: $("file"),
  logo: $("logo"),
};

//? ===========================================================================
//? FUNCTIONS
//? ===========================================================================

// ---- Data -----------------------------------------------------------------

// Turns the list of missions (each one with its players) into one entry per
// player, adding up their stats across every mission they appear in.
function aggregate(missions) {
  const byName = new Map();

  missions.forEach((mission, index) => {
    const missionId = mission.url || `mission-${index}`;

    for (const p of mission.players ?? []) {
      const key = String(p.name ?? "").trim().toLowerCase();
      if (!key) continue;

      let stats = byName.get(key);
      if (!stats) {
        stats = {
          name: String(p.name).trim(),
          missionIds: new Set(),
          kills: 0,
          deaths: 0,
          teamKills: 0,
          shots: 0,
          roles: new Map(),
        };
        byName.set(key, stats);
      }

      stats.missionIds.add(missionId);
      stats.kills += Number(p.kills) || 0;
      stats.deaths += Number(p.deaths) || 0;
      stats.teamKills += Number(p.team_kills) || 0;
      stats.shots += Number(p.shots) || 0;
      count(stats.roles, p.role);
    }
  });

  return [...byName.values()].map((s) => ({
    name: s.name,
    missions: s.missionIds.size,
    kills: s.kills,
    deaths: s.deaths,
    teamKills: s.teamKills,
    shots: s.shots,
    // With zero deaths the K/D is just the number of kills.
    kd: s.deaths > 0 ? s.kills / s.deaths : s.kills,
    killsPerMission: s.missionIds.size ? s.kills / s.missionIds.size : 0,
    role: mostCommon(s.roles),
  }));
}

function count(map, value) {
  const key = String(value ?? "").trim();
  if (key) map.set(key, (map.get(key) ?? 0) + 1);
}

function mostCommon(map) {
  let best = "";
  let max = 0;
  for (const [key, n] of map) {
    if (n > max) {
      best = key;
      max = n;
    }
  }
  return best;
}

// ---- Rendering ------------------------------------------------------------

// Names come from a website, so everything is added with textContent
// (never innerHTML): a name like "<img onerror=...>" is shown as plain text.
function h(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function statBox(label, value) {
  const box = h("div");
  box.append(h("dt", "", label), h("dd", "", value));
  return box;
}

function buildCard(p, position) {
  const card = h("article", "card");

  const head = h("header", "card-head");
  const title = h("div");
  title.append(h("h2", "name", p.name));
  if (p.role) title.append(h("p", "meta", p.role));
  head.append(h("span", "rank", `#${position}`), title);

  const kd = h("div", "kd");
  kd.append(
    h("span", `kd-value ${p.kd >= 1 ? "good" : "bad"}`, fmt2.format(p.kd)),
    h("span", "kd-label", "K/D")
  );

  const stats = h("dl", "stats");
  stats.append(
    statBox("Missions", fmt.format(p.missions)),
    statBox("Kills", fmt.format(p.kills)),
    statBox("Deaths", fmt.format(p.deaths)),
    statBox("Kills/mission", fmt2.format(p.killsPerMission)),
    statBox("TK", fmt.format(p.teamKills)),
    statBox("Shots", fmt.format(p.shots))
  );

  card.append(head, kd, stats);
  return card;
}

function render() {
  const query = els.search.value.trim().toLowerCase();
  const list = players
    .filter((p) => p.name.toLowerCase().includes(query))
    .sort((a, b) => SORTS[els.sort.value](a, b) || SORTS.name(a, b));

  els.cards.replaceChildren(...list.map((p, i) => buildCard(p, i + 1)));

  if (players.length && !list.length) {
    setStatus("No players match your search.");
  } else if (players.length) {
    setStatus("");
  }
}

function setStatus(message, isError = false) {
  els.status.hidden = !message;
  els.status.textContent = message;
  els.status.classList.toggle("error", isError);
}

function showLoadHelp(error) {
  els.status.replaceChildren(
    document.createTextNode(`Could not load ${DATA_URL} (${error.message}). `),
    document.createTextNode("Open the page through a local server started from the project root: "),
    Object.assign(document.createElement("code"), {
      textContent: "python -m http.server 8000",
    }),
    document.createTextNode(", then go to http://localhost:8000/frontend/. "),
    document.createTextNode("You can also drag a JSON file onto this page or use \"Load another JSON\".")
  );
  els.status.hidden = false;
  els.status.classList.add("error");
}

// If the logo can't be loaded (offline, URL changed), just hide it.
function hideBrokenLogo() {
  els.logo.hidden = true;
}

// ---- Loading --------------------------------------------------------------

function setData(data) {
  if (!Array.isArray(data)) {
    throw new Error("The JSON must be a list of missions.");
  }

  players = aggregate(data);
  els.missionsCount.textContent = fmt.format(data.length);
  els.playersCount.textContent = fmt.format(players.length);

  if (!players.length) {
    els.cards.replaceChildren();
    setStatus("The file contains no players.");
    return;
  }
  render();
}

async function loadFromServer() {
  try {
    const response = await fetch(DATA_URL, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    setData(await response.json());
  } catch (error) {
    showLoadHelp(error);
  }
}

async function loadFromFile(file) {
  try {
    setData(JSON.parse(await file.text()));
  } catch (error) {
    setStatus(`Could not read "${file.name}": ${error.message}`, true);
  }
}

//? ===========================================================================
//? EVENTS
//? ===========================================================================

els.search.addEventListener("input", render);
els.sort.addEventListener("change", render);

els.file.addEventListener("change", () => {
  if (els.file.files[0]) loadFromFile(els.file.files[0]);
  els.file.value = ""; // lets you pick the same file again
});

// Drag and drop a JSON file anywhere on the page
window.addEventListener("dragover", (e) => {
  e.preventDefault();
  document.body.classList.add("dragging");
});

window.addEventListener("dragleave", (e) => {
  if (!e.relatedTarget) document.body.classList.remove("dragging");
});

window.addEventListener("drop", (e) => {
  e.preventDefault();
  document.body.classList.remove("dragging");
  if (e.dataTransfer.files[0]) loadFromFile(e.dataTransfer.files[0]);
});

els.logo.addEventListener("error", hideBrokenLogo);

// ---- Startup --------------------------------------------------------------

// The logo may have failed before the listener above was attached
if (els.logo.complete && els.logo.naturalWidth === 0) hideBrokenLogo();

loadFromServer();