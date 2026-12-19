![OFCRA Scraper](assets/social-preview.png)

# OFCRA SCRAPER

[![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Playwright](https://img.shields.io/badge/scraping-Playwright-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/python/)
[![Interface](https://img.shields.io/badge/interface-CLI-lightgrey)](#usage)
[![Output](https://img.shields.io/badge/output-JSON-orange?logo=json&logoColor=white)](#output-format)
[![Frontend](https://img.shields.io/badge/frontend-HTML%20%7C%20CSS%20%7C%20JS-f7df1e?logo=javascript&logoColor=black)](#frontend)
[![Made for](https://img.shields.io/badge/made%20for-ARMA%203%20%7C%20OFCRA-4b5320)](https://aar.ofcra.org/stats/missions.php)
[![License](https://img.shields.io/badge/license-see%20LICENSE.txt-green)](LICENSE.txt)

CLI tool written in Python that scrapes missions from the [official OFCRA stats page](https://aar.ofcra.org/stats/missions.php) and exports structured data (missions + players) to JSON for further analysis.<br>

![demo](assets/demo.gif)

For those who might not know: OFCRA is an ARMA 3 community that makes TVT missions almost every week, they upload their statistics to their official website.<br>

<img src="https://game.ofcra.org/img/logo.png" width="200"><br>

## Table of contents
- [Features](#features)
- [How it works](#how-it-works)
- [Installation](#installation)
- [Usage](#usage)
- [Output format](#output-format)
- [Frontend](#frontend)
- [Project structure](#project-structure)
- [Notes](#notes)
- [Why I made this](#why-i-made-this)
- [License](#license)

## Features
- Extracts all mission details (name, type, date, map, author, duration, players per side...)
- Extracts every player of each mission along their stats (kills, shots, role, deaths, team kills...)
- **Multi-page scraping**: choose how many pages of the missions list to scrape, or scrape them all
- **Mission limit**: scrape only the latest N missions (e.g. `1` for the most recent one)
- **Player filter**: keep only the players you care about, typed in the menu or loaded from a `players.json` file
- **Resilient**: a mission that fails is reported at the end instead of stopping the whole run
- **Ctrl+C safe**: stop at any moment and keep everything scraped so far
- Exports the retrieved data to JSON
- **Local frontend**: browse the stats of every player (missions, kills, deaths, K/D...) in a web page made with plain HTML, CSS and JavaScript, launched with a single menu option

## How it works
1. Scrape the missions list, page by page (only as many pages as needed)
2. For each mission, scrape its players (applying the player filter, if any)
3. Keep the results in memory, along with a summary of any errors
4. Export the final dataset to `output/missions.json`
5. Optionally, open the local frontend to browse the stats of each player

## Installation
Requires **Python 3.10 or higher**.

Clone or download the repo, then run the following from the project directory.

Optional but recommended, create a virtual environment:
```cmd
python -m venv venv
venv\Scripts\activate
```
Install the external libraries:
```cmd
pip install -r requirements.txt
```
Install the browser used by the scraping library:
```cmd
playwright install chromium
```

## Usage
Run the script with:
```cmd
python main.py
```

| Option | What it does |
| ------ | ------------ |
| `1. Scrape a number of pages` | Scrapes N pages of the missions list (10 missions per page). Leave it blank to scrape all pages |
| `2. Scrape a number of missions` | Scrapes N missions, e.g. `1` for the latest one. Leave it blank to scrape all missions |
| `3. Set player filter` | Type names separated by commas, load them from `players.json`, or clear the filter |
| `4. Export to JSON` | Saves everything scraped so far to `output/missions.json` |
| `5. Open viewer` | Starts a local server and opens the [frontend](#frontend) in your browser. Press `Ctrl+C` in the terminal to stop it |
| `6. Help` | Shows the help of every option |
| `7. Exit` | Closes the program |

### Player filter
Create a `players.json` file next to `main.py` with an array of player names:
```json
["Alice", "Bob", "Carol"]
```
Then choose `3. Set player filter` → `2. Load names from players.json`.

- Names are compared ignoring upper/lower case, but they must match **exactly**.
- With a filter active, only those players are kept, and missions where none of them took part are skipped (they don't count towards the limit of option 2).
- The `{"players": ["Alice", "Bob"]}` format is accepted too.

## Output format
`output/missions.json` contains a list of missions, each one with its players (shortened example):
```json
[
  {
    "url": "https://aar.ofcra.org/stats/...",
    "name": "Example Mission",
    "type": "TVT",
    "date": "2026-12-05",
    "map": "Altis",
    "author": "ExampleAuthor",
    "duration": "01:30",
    "bluefor": 20,
    "redfor": 20,
    "greenfor": 0,
    "total": 40,
    "players": [
      {
        "name": "ExamplePlayer",
        "side": "BLUEFOR",
        "kills": 5,
        "shots": 120,
        "role": "Rifleman",
        "deaths": 1,
        "team_kills": 0
      }
    ]
  }
]
```

## Frontend
A small local web page that reads `output/missions.json` and shows one card per player, with their stats added up across all the scraped missions. It uses no framework and no build step.

![Frontend demo](assets/frontend-demo.png)

1. Scrape some missions and export them with option `4` of the menu.
2. Choose option `5` (**Open viewer**). It starts a local server and opens the page in your browser. Press `Ctrl+C` in the terminal to stop it and go back to the menu.

The viewer shows the **last exported file**, so export again after scraping new missions and refresh the page.

Without the menu, you can start a server by hand from the **project root** (not from `frontend/`) and open [http://localhost:8000/frontend/](http://localhost:8000/frontend/):
```cmd
python -m http.server 8000
```

What you get:
- A banner with the number of analyzed missions and players.
- One card per player: missions played, kills, deaths, K/D, kills per mission, team kills, shots and their most played role.
- A search box and sorting by kills, K/D, missions, deaths or name.
- A **Load another JSON** button (or drag and drop a file onto the page) to view any exported file.

Notes:
- A local server is needed because browsers block `fetch` on pages opened by double clicking the HTML file. If that happens, the page tells you and you can still load the JSON manually.
- The built-in server only listens on `127.0.0.1` (your computer, not your network) and only serves the `frontend/` and `output/` folders. If port 8000 is busy it uses the next free one.
- Players are grouped by name, ignoring upper/lower case. If someone changes their name, they will appear as two different players.
- K/D is `kills / deaths`; with zero deaths it is just the number of kills.
- If you used a player filter, the page only shows those players and the missions they took part in.

## Project structure
```
ofcra_scraper/
├── main.py              # Entry point
├── players.json         # Player filter (optional)
├── requirements.txt
├── assets/              # Demo gif/video
├── output/              # Exported data (ignored by git)
├── frontend/            # Local web page to browse the stats
│   ├── index.html
│   ├── style.css
│   └── app.js
└── scraper/
    ├── ui.py            # Console menu
    ├── scraper.py       # Scraping logic (no printing, reusable)
    ├── models.py        # Mission and Player dataclasses
    ├── exporter.py      # JSON export
    ├── filters.py       # Player filter loading
    ├── server.py        # Local server for the viewer
    └── utils.py         # Small helpers
```

## Notes
- This is an unofficial, fan-made tool and it is not affiliated with OFCRA. The scraper waits a short time between requests to avoid putting load on the website, please keep it that way.
- The scraper depends on the HTML of the stats page. If the website changes, the selectors at the top of `scraper/scraper.py` are the only place that needs updating.

## Why I made this
I've been learning web scraping with Python lately, I've done some programs using ScrapeGraphAI and Scrapy. I wanted to try something as simple and popular as Playwright too, but also wanted to create something useful out of it that everyone can use! Not only is this a learning project, but also a useful tool for you to use whenever you want!

## License
See [LICENSE.txt](LICENSE.txt).