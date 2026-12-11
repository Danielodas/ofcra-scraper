"""Interactive console menu. All printing/input lives here."""

from .exporter import export_json
from .models import Mission
from .scraper import ScrapeResult, Scraper
from .utils import clear_screen
from .filters import PLAYERS_FILE, load_players

ASCII_LOGO = r"""
                &&&$XXXX$&&&                
           &$Xx+ .;: +.+   :xxX$&           
         &X; x +  ;; + ;   ++  x+X&         
       $x+++ +: ;+xXXXXXX+:.;  x+++x$       
     $x++++++;x+:          :+++++++++x$     
   &$x+++++xx            ..    xx+++++x$&   
  &X+++++xx  ;.        :++x:    .xx+++++X&  
  $x++++x;   :++.     .+xx++      ;x++++x$  
 &+++++x:            .++xx+xx      :x+++++& 
&X+++x+x            :x+++.++.       +++;x+X&
$x+  +x:        ;x. .;;+x.;++       :x+  ;x$
$x;. +$       ;x+x.  ;x+:.:x;        $+ ::x$
$x+  +X       ..;++.+++x++++        .$+  ;x$
$x+  xx;        ;+X$Xx++++++.::     :x+  +x$
&X+++++x.       :X$$$Xxx++++++x:    ++++++X&
 &+++++x;   .++;+$$$Xx++:+++++x:   :x+++++& 
  $x++++x+ .;+++xx;. ;:;+;.+x+:   ;x++++x$  
  &X+++++xX.;+xx+..  :. .;..++...xx+++++X&  
   &$x++.x+xx.          ..   .;Xx+.:x+x$&   
     $x+: .++xx+;.        .;xxx;..: ;x$     
       $x+.:  ;+++xxXXXXxx+::.+. xxx$       
        &$Xxx;.+:+. : ::.. :..++xx$&        
           &$Xx+x+++;:++;+xxxxX$&           
                &&&$XXXX$$&&                
"""

MAX_ERRORS_SHOWN = 10


def pause(message: str = "\nPress Enter to continue...") -> None:
    input(message)


def ask_positive_int(prompt: str, allow_blank: bool = False) -> int | None:
    """Ask until the user types a positive integer. Blank returns None if allowed."""
    while True:
        raw = input(prompt).strip()
        if not raw and allow_blank:
            return None
        if raw.isdigit() and int(raw) > 0:
            return int(raw)
        print("Please enter a number greater than 0.")


class Menu:
    @staticmethod
    def show_ascii() -> None:
        print(ASCII_LOGO)

    @staticmethod
    def main_menu(player_filter: list[str], scraped: int) -> str:
        print("\t\tOFCRA SCRAPER")
        print("\t============================")
        Menu.show_ascii()
        print("\t============================\n")
        filter_text = ", ".join(player_filter) if player_filter else "none (all players)"
        print(f"Player filter: {filter_text}")
        print(f"Missions in memory: {scraped}\n")
        print("1. Scrape a number of pages")
        print("2. Scrape a number of missions")
        print("3. Set player filter")
        print("4. Export to JSON")
        print("5. Help")
        print("6. Exit")
        return input("\nEnter the desired option: ").strip()

    @staticmethod
    def help() -> None:
        clear_screen()
        print("1. Scrape a number of pages of https://aar.ofcra.org/stats/missions.php")
        print("   (each page has 10 missions; leave it blank to scrape ALL pages)")
        print("2. Scrape a number of missions, e.g. 1 for the latest mission")
        print("   (leave it blank to scrape all missions)")
        print("3. Only keep specific players. Enter names separated by commas;")
        print("   leave it blank to clear the filter. Names are matched exactly")
        print("   but ignoring upper/lower case. With a filter active, missions")
        print("   where none of those players took part are skipped and do not")
        print("   count towards the number of missions in option 2.")
        print("4. Export everything scraped so far to missions.json")
        print("5. Show this help")
        print("6. Exit the program")
        pause()


class App:
    def __init__(self) -> None:
        self.missions: list[Mission] = []
        self.player_filter: list[str] = []

    def run(self) -> None:
        try:
            while True:
                clear_screen()
                option = Menu.main_menu(self.player_filter, len(self.missions))

                match option:
                    case "1":
                        self.scrape_pages()
                    case "2":
                        self.scrape_missions()
                    case "3":
                        self.set_player_filter()
                    case "4":
                        self.export()
                    case "5":
                        Menu.help()
                    case "6":
                        break
                    case _:
                        print("\nInvalid option.")
                        pause()
        except (KeyboardInterrupt, EOFError):
            print()

        print("\nExiting the program...")

    # ------------------------------------------------------------- actions
    def scrape_pages(self) -> None:
        pages = ask_positive_int(
            "\nHow many pages? (blank = all pages): ", allow_blank=True
        )
        self._scrape(max_pages=pages)

    def scrape_missions(self) -> None:
        limit = ask_positive_int(
            "\nHow many missions? (blank = all missions): ", allow_blank=True
        )
        self._scrape(limit=limit)

    def set_player_filter(self) -> None:
        print("\n1. Type names separated by commas")
        print(f"2. Load names from {PLAYERS_FILE.name}")
        print("3. Clear the filter")
        choice = input("\nChoose an option: ").strip()

        match choice:
            case "1":
                raw = input("\nNames separated by commas: ")
                self.player_filter = [n.strip() for n in raw.split(",") if n.strip()]
                print("\nFilter saved." if self.player_filter else "\nFilter cleared.")
            case "2":
                try:
                    self.player_filter = load_players()
                    print(f"\nLoaded {len(self.player_filter)} player(s) from {PLAYERS_FILE.name}.")
                except FileNotFoundError:
                    print(f"\nFile not found: {PLAYERS_FILE}")
                except (OSError, ValueError) as exc:
                    print(f"\nCould not read {PLAYERS_FILE.name}: {exc}")
            case "3":
                self.player_filter = []
                print("\nFilter cleared.")
            case _:
                print("\nInvalid option.")
        pause()

    def export(self) -> None:
        if not self.missions:
            print("\nThere are no missions to export. Scrape something first.")
            pause()
            return

        path = export_json(self.missions)
        print(f"\nExported {len(self.missions)} missions to {path}.")
        pause()

    # ------------------------------------------------------------ internals
    def _scrape(self, max_pages: int | None = None, limit: int | None = None) -> None:
        clear_screen()
        print("Scraping missions + players... (Ctrl+C stops and keeps what is done)\n")

        scraper = Scraper(progress=print)
        result = scraper.scrape(
            max_pages=max_pages, limit=limit, players=self.player_filter
        )

        self.missions = result.missions
        self._print_summary(result)
        pause()

    @staticmethod
    def _print_summary(result: ScrapeResult) -> None:
        print(
            f"\nDone: {len(result.missions)} missions scraped "
            f"from {result.pages_visited} page(s)."
        )
        if result.errors:
            print(f"\n{len(result.errors)} error(s):")
            for error in result.errors[:MAX_ERRORS_SHOWN]:
                print(f"  - {error}")
            hidden = len(result.errors) - MAX_ERRORS_SHOWN
            if hidden > 0:
                print(f"  ... and {hidden} more")