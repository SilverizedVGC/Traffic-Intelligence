import argparse
from importlib import import_module
import json
import sys
from datetime import datetime, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import parse_qs, urlsplit


PARKING_FEED_URL = "https://sjsuparkingstatus.sjsu.edu/GarageStatusPlain"
FRONTEND_DIRECTORY = Path(__file__).resolve().parent
# The model's five outputs (CSV columns 201-205) are weekday occupancy percentages.
PREDICTION_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
PREDICTION_DIRECTORY = FRONTEND_DIRECTORY.parent / "src" / "prediction NeuralNetwork"
sys.path.insert(0, str(PREDICTION_DIRECTORY))


class ParkingRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIRECTORY), **kwargs)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/predictions":
            self.serve_predictions()
            return

        if path != "/api/parking":
            super().do_GET()
            return

        request = Request(
            PARKING_FEED_URL,
            headers={
                "Accept": "text/html",
                "User-Agent": "Traffic Intelligence local parking demo",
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

    def serve_predictions(self):
        query = parse_qs(urlsplit(self.path).query)
        garage_id = query.get("garageId", ["north_garage"])[0].replace("_", "-")
        if garage_id == "north-garage":
            predictor_module = "predictor"
        elif garage_id == "south-garage":
            predictor_module = "predictor_south"
        else:
            self.send_json(
                400,
                {"error": "Predictions are only available for North Garage and South Garage."},
            )
            return

        supplied_time = query.get("time", [None])[0]
        if supplied_time is None:
            now = datetime.now()
            rounded_minute = ((now.minute + 2) // 5) * 5
            if rounded_minute == 60:
                now += timedelta(hours=1)
                rounded_minute = 0
            time_value = now.hour * 100 + rounded_minute
        else:
            try:
                time_value = int(supplied_time)
            except ValueError:
                self.send_json(400, {"error": "The time parameter must be HHMM."})
                return

        try:
            predict_occupancy = import_module(predictor_module).predict_occupancy
            values = predict_occupancy(time_value)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        except (ImportError, FileNotFoundError, RuntimeError) as error:
            self.log_error("Unable to load prediction model: %s", error)
            self.send_json(
                503,
                {"error": "Prediction model unavailable. Check the Python dependencies and model weights."},
            )
            return

        self.send_json(
            200,
            {
                "garageId": garage_id,
                "inputTime": f"{time_value // 100:02d}:{time_value % 100:02d}",
                "predictions": [
                    {
                        "day": PREDICTION_DAYS[index],
                        "targetColumn": str(201 + index),
                        "occupancyPercent": round(value, 1),
                    }
                    for index, value in enumerate(values)
                ],
            },
        )

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(
        description="Serve the Traffic Intelligence frontend and proxy the SJSU parking feed."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ParkingRequestHandler)
    print(
        f"Traffic Intelligence is serving at http://{args.host}:{args.port}/",
        file=sys.stdout,
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Traffic Intelligence server.", file=sys.stdout)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()