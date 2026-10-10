import argparse
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit


PARKING_FEED_URL = "https://sjsuparkingstatus.sjsu.edu/GarageStatusPlain"
FRONTEND_DIRECTORY = Path(__file__).resolve().parent


class ParkingRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIRECTORY), **kwargs)

    def do_GET(self):
        if urlsplit(self.path).path != "/api/parking":
            super().do_GET()
            return

        request = Request(
            PARKING_FEED_URL,
            headers={
                "Accept": "text/html",
                "User-Agent": "TrafficIntelligence local parking demo",
            },
        )

        try:
            with urlopen(request, timeout=15) as response:
                body = response.read()
        except HTTPError as error:
            self.log_error("SJSU parking feed returned HTTP %s", error.code)
            self.send_error(502, "The SJSU parking feed returned an error.")
            return
        except (URLError, TimeoutError) as error:
            self.log_error("Unable to reach SJSU parking feed: %s", error)
            self.send_error(502, "Unable to reach the SJSU parking feed.")
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(
        description="Serve the TrafficIntelligence frontend and proxy the SJSU parking feed."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ParkingRequestHandler)
    print(
        f"TrafficIntelligence is serving at http://{args.host}:{args.port}/",
        file=sys.stdout,
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping TrafficIntelligence server.", file=sys.stdout)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
