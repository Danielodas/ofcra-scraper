"""Local web server for the frontend viewer.

Like scraper.py, nothing here prints or asks for input: the caller decides
what to show to the user.
"""

import functools
import os
import webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 127.0.0.1 = reachable only from this computer. "0.0.0.0" would expose the
# server to everyone on the local network.
HOST = "127.0.0.1"
DEFAULT_PORT = 8000
PORT_ATTEMPTS = 10  # if 8000 is busy, try 8001, 8002... up to 10 ports
START_PATH = "/frontend/"

# Only these top-level folders are served, not the source code, players.json,
# .git, the virtual environment...
ALLOWED_DIRS = {"frontend", "output"}


class ViewerHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        # Check the real file that would be served, not the text of the URL:
        # tricks like "/frontend/../main.py" end up resolved to /main.py here.
        target = Path(self.translate_path(self.path)).resolve()

        if target == PROJECT_ROOT:  # "/" -> go to the viewer
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", START_PATH)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None

        if not any(target.is_relative_to(PROJECT_ROOT / name) for name in ALLOWED_DIRS):
            self.send_error(HTTPStatus.NOT_FOUND)
            return None

        return super().send_head()

    def end_headers(self):
        # Never cache: after exporting again, refreshing the page shows the new data
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        pass  # one log line per request would ruin the console menu


class ViewerServer(ThreadingHTTPServer):
    # On Linux/macOS this lets you restart the server right after stopping it.
    # On Windows it would let two programs bind the same port, so a busy port
    # would go unnoticed: keep it off there.
    allow_reuse_address = os.name != "nt"


def _create_server(port: int) -> ViewerServer:
    handler = functools.partial(ViewerHandler, directory=str(PROJECT_ROOT))

    last_error: OSError | None = None
    for candidate in range(port, port + PORT_ATTEMPTS):
        try:
            return ViewerServer((HOST, candidate), handler)
        except OSError as error:  # port in use, or not allowed on this system
            last_error = error

    last_port = port + PORT_ATTEMPTS - 1
    raise OSError(f"no free port between {port} and {last_port} ({last_error})")


def serve_viewer(
    port: int = DEFAULT_PORT,
    open_browser: bool = True,
    on_start: Callable[[str], None] | None = None,
) -> None:
    """Serve the viewer and block until the user presses Ctrl+C.

    on_start receives the final URL (the port can differ from `port` if it
    was busy). Raises OSError if no port is available.
    """
    server = _create_server(port)
    url = f"http://{HOST}:{server.server_address[1]}{START_PATH}"

    try:
        if on_start:
            on_start(url)
        if open_browser:
            webbrowser.open(url)  # returns False if there is no browser: not fatal
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()