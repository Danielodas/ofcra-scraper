"""Scraping logic. Nothing in this module prints, asks for input or clears the
screen, so it can be reused from a script, a test or a cron job.
Progress is reported through an optional callback."""

import time
from dataclasses import dataclass, field
from typing import Callable, Iterator
from urllib.parse import urljoin

from playwright.sync_api import Browser, Locator, Page, sync_playwright

from .models import Mission, Player
from .utils import normalize_name, to_int


MISSIONS_URL = "https://aar.ofcra.org/stats/missions.php"

# --- Selectors: the only place that depends on the site's HTML -------------
MISSION_ROWS = "#missions tbody tr"
# DataTables 1.x uses #missions_next, DataTables 2.x uses .dt-paging-button.next
NEXT_BUTTON = (
    "#missions_next, "
    "#missions_wrapper .paginate_button.next, "
    "#missions_wrapper .dt-paging-button.next"
)
PLAYERS_HEADING = "h3:has-text('Players')"
PLAYER_ROWS = "h3:has-text('Players') + table tbody tr"
# ----------------------------------------------------------------------------

MISSION_COLUMNS = 10
PLAYER_COLUMNS = 7

ProgressFn = Callable[[str], None]


@dataclass
class ScrapeResult:
    missions: list[Mission] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    pages_visited: int = 0


class Scraper:
    def __init__(
        self,
        missions_url: str = MISSIONS_URL,
        timeout_ms: int = 15_000,
        delay: float = 0.3,
        progress: ProgressFn | None = None,
    ):
        self.missions_url = missions_url
        self.timeout_ms = timeout_ms
        self.delay = delay
        self._progress = progress or (lambda _msg: None)

    # ------------------------------------------------------------------ API
    def scrape(
        self,
        max_pages: int | None = None,
        limit: int | None = None,
        players: list[str] | None = None,
    ) -> ScrapeResult:
        """Scrape missions and their players.

        max_pages: how many pages of the missions list to visit (None = all).
        limit:     how many missions to keep (None = no limit).
        players:   only keep these players (case-insensitive, exact name).
                   Missions where none of them played are skipped and do
                   not count towards `limit`.
        A failure in one mission is recorded in `errors` and does not stop
        the run. If something breaks midway, the partial result is returned.
        """
        wanted = {normalize_name(p) for p in (players or []) if p.strip()}
        result = ScrapeResult()

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    list_page = self._new_page(browser)
                    player_page = self._new_page(browser)
                    list_page.goto(self.missions_url, wait_until="domcontentloaded")

                    for page_number, missions in enumerate(
                        self._iter_mission_pages(list_page), start=1
                    ):
                        result.pages_visited = page_number
                        self._progress(
                            f"Page {page_number}: {len(missions)} missions found"
                        )

                        for mission in missions:
                            if limit is not None and len(result.missions) >= limit:
                                break
                            self._process_mission(player_page, mission, wanted, result)

                        if limit is not None and len(result.missions) >= limit:
                            break
                        if max_pages is not None and page_number >= max_pages:
                            break
                except KeyboardInterrupt:
                    result.errors.append("Interrupted by the user (partial result).")
                except Exception as exc:
                    result.errors.append(f"Missions list failed: {exc}")
                finally:
                    try:
                        browser.close()
                    except Exception:
                        pass
        except KeyboardInterrupt:
            if not any("Interrupted" in e for e in result.errors):
                result.errors.append("Interrupted by the user (partial result).")
        except Exception:
            pass

        return result

    # ------------------------------------------------------------ internals
    def _new_page(self, browser: Browser) -> Page:
        page = browser.new_page()
        page.set_default_timeout(self.timeout_ms)
        page.route(
            "**/*",
            lambda route: route.abort()
            if route.request.resource_type in {"image", "font", "media"}
            else route.continue_(),
        )
        return page

    def _process_mission(
        self, page: Page, mission: Mission, wanted: set[str], result: ScrapeResult
    ) -> None:
        try:
            found = self._scrape_players(page, mission.url, wanted)
        except Exception as exc:
            message = f"{mission.name} ({mission.url}): {exc}"
            result.errors.append(message)
            self._progress(f"  ERROR  {message}")
            return
        finally:
            time.sleep(self.delay)

        if wanted and not found:
            self._progress(f"  skipped (no matching players): {mission.name}")
            return

        mission.players = found
        result.missions.append(mission)
        self._progress(
            f"  [{len(result.missions)}] {mission.name} - {len(found)} players"
        )

    def _iter_mission_pages(self, page: Page) -> Iterator[list[Mission]]:
        """Yield the missions of each page of the list, one page at a time.
        The next page is only requested when the caller asks for it."""
        page.wait_for_selector(MISSION_ROWS)
        while True:
            yield self._parse_mission_rows(page)

            next_button = page.locator(NEXT_BUTTON).first
            if next_button.count() == 0 or self._is_disabled(next_button):
                return

            first_row_text = page.locator(MISSION_ROWS).first.inner_text()
            next_button.click()
            # Wait until the table is actually showing different rows
            page.wait_for_function(
                """(previous) => {
                    const row = document.querySelector('#missions tbody tr');
                    return row && row.innerText !== previous;
                }""",
                arg=first_row_text,
            )

    @staticmethod
    def _is_disabled(button: Locator) -> bool:
        return button.evaluate(
            """el => el.classList.contains('disabled')
                  || el.disabled === true
                  || el.getAttribute('aria-disabled') === 'true'"""
        )

    @staticmethod
    def _parse_mission_rows(page: Page) -> list[Mission]:
        missions = []
        for row in page.locator(MISSION_ROWS).all():
            cells = [c.strip() for c in row.locator("td").all_inner_texts()]
            if len(cells) < MISSION_COLUMNS:  # e.g. DataTables "no data" row
                continue
            href = row.locator("td a").first.get_attribute("href")
            if not href:
                continue

            missions.append(
                Mission(
                    url=urljoin(page.url, href),
                    name=cells[0],
                    type=cells[1],
                    date=cells[2],
                    map=cells[3],
                    author=cells[4],
                    duration=cells[5],
                    bluefor=to_int(cells[6]),
                    redfor=to_int(cells[7]),
                    greenfor=to_int(cells[8]),
                    total=to_int(cells[9]),
                )
            )
        return missions

    @staticmethod
    def _scrape_players(page: Page, url: str, wanted: set[str]) -> list[Player]:
        page.goto(url, wait_until="domcontentloaded")
        # Raises on timeout: a mission with no "Players" section is reported as
        # an error instead of silently returning an empty list.
        page.wait_for_selector(PLAYERS_HEADING)

        players = []
        for row in page.locator(PLAYER_ROWS).all():
            cells = [c.strip() for c in row.locator("td").all_inner_texts()]
            if len(cells) < PLAYER_COLUMNS:
                continue
            if wanted and normalize_name(cells[0]) not in wanted:
                continue

            players.append(
                Player(
                    name=cells[0],
                    side=cells[1],
                    kills=to_int(cells[2]),
                    shots=to_int(cells[3]),
                    role=cells[4],
                    deaths=to_int(cells[5]),
                    team_kills=to_int(cells[6]),
                )
            )
        return players