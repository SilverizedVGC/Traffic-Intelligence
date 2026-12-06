import ssl
import certifi
import argparse
import csv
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
PREDICTION_DIRECTORY = FRONTEND_DIRECTORY.parent / "src" / "prediction NeuralNetwork"
sys.path.insert(0, str(PREDICTION_DIRECTORY))

SUPPORTED_GARAGES = {"north-garage", "west-garage", "south-garage", "south-campus-garage"}


# Temporary display data only, until garage-specific models are available.
# Reuse the existing mock CSV with illustrative (not calibrated) scaling.
MOCK_GARAGE_SCALE = {"west-garage": 0.9, "south-campus-garage": 0.35}


def mock_predictions(garage_id, time_value):
    with (PREDICTION_DIRECTORY / "parkingdata_south_mock.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            if int(row["200"]) == time_value:
                return [
                    max(0.0, min(100.0, float(row[str(column)]) * MOCK_GARAGE_SCALE[garage_id]))
                    for column in range(201, 206)
                ]
    raise ValueError("No mock predictions exist for this time.")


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
                "User-Agent": "TrafficIntelligence local parking demo",
            },
        )

        try:
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            certificate_path = FRONTEND_DIRECTORY / "InCommonRSAOVSSLCA3.pem"
            if certificate_path.exists():
                ssl_context.load_verify_locations(cafile=str(certificate_path))

            with urlopen(request, timeout=15, context=ssl_context) as response:
                body = response.read()

        except HTTPError as error:
            self.log_error("SJSU parking feed returned HTTP %s", error.code)
            self.send_error(502, "The SJSU parking feed returned an error.")
            return
        except (URLError, TimeoutError, OSError) as error:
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
        garage_id = query.get("garageId", ["north-garage"])[0].replace("_", "-")
        if garage_id not in SUPPORTED_GARAGES:
            self.send_json(400, {"error": "Unknown garage.", "garageId": garage_id})
            return

        supplied_time = query.get("time", [None])[0]
        time_adjusted = False
        if supplied_time is None:
            now = datetime.now()
            rounded_minute = ((now.minute + 2) // 5) * 5
            if rounded_minute == 60:
                now += timedelta(hours=1)
                rounded_minute = 0
            time_value = now.hour * 100 + rounded_minute
            # Show the closest supported forecast time outside model hours.
            adjusted_time = max(700, min(2100, time_value))
            time_adjusted = adjusted_time != time_value
            time_value = adjusted_time
        else:
            try:
                time_value = int(supplied_time)
            except ValueError:
                self.send_json(400, {"error": "The time parameter must be HHMM."})
                return

        hour, minute = divmod(time_value, 100)
        if not (700 <= time_value <= 2100 and 0 <= minute < 60 and minute % 5 == 0):
            self.send_json(400, {"error": "Prediction time must be between 0700 and 2100 in 5-minute increments."})
            return

        try:
            if garage_id == "north-garage":
                from predictor import predict_occupancy
                values = predict_occupancy(time_value)
            elif garage_id == "south-garage":
                from predictor_south import predict_occupancy
                values = predict_occupancy(time_value)
            else:
                values = mock_predictions(garage_id, time_value)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        except FileNotFoundError as error:
            self.log_error("Missing prediction file: %s", error)
            missing_file = Path(error.filename).name if error.filename else "unknown file"
            self.send_json(503, {"error": f"Missing prediction file: {missing_file}.", "garageId": garage_id})
            return
        except (ImportError, RuntimeError) as error:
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
                "isMock": garage_id != "north-garage",
                "timeAdjusted": time_adjusted,
                "inputTime": f"{time_value // 100:02d}:{time_value % 100:02d}",
                "predictions": [
                    {"targetColumn": str(201 + index), "occupancyPercent": round(value, 1)}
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
