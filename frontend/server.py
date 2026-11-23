import argparse
import json
import ssl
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

# sjsuparkingstatus.sjsu.edu sends only its own certificate and leaves out the
# intermediate that signed it ("InCommon RSA OV SSL CA 3"). Browsers usually
# have that one cached, but Python checks the chain strictly and refuses the
# connection ("unable to get local issuer certificate"), which shows up as the
# demo-data banner on the parking page. This is that intermediate, fetched from
# the address listed inside SJSU's certificate
# (http://crt.sectigo.com/InCommonRSAOVSSLCA3.crt) and checked with
# `openssl verify` to have signed it. It expires in November 2035.
SJSU_INTERMEDIATE_CERT = """-----BEGIN CERTIFICATE-----
MIIGIzCCBAugAwIBAgIRAJa22zsNXLm6Xd6KrItt/ncwDQYJKoZIhvcNAQEMBQAw
XzELMAkGA1UEBhMCR0IxGDAWBgNVBAoTD1NlY3RpZ28gTGltaXRlZDE2MDQGA1UE
AxMtU2VjdGlnbyBQdWJsaWMgU2VydmVyIEF1dGhlbnRpY2F0aW9uIFJvb3QgUjQ2
MB4XDTI1MTEwNjAwMDAwMFoXDTM1MTEwNTIzNTk1OVowSDELMAkGA1UEBhMCVVMx
FjAUBgNVBAoTDUluQ29tbW9uLCBMTEMxITAfBgNVBAMTGEluQ29tbW9uIFJTQSBP
ViBTU0wgQ0EgMzCCAaIwDQYJKoZIhvcNAQEBBQADggGPADCCAYoCggGBAInzD7j/
Ja1OZOvyIIe2hFOdDrois8Iiuyh+RtSKaKyQAvSRdG1b0Iz+fxOZaNPlM2RCTa9N
Ar/bs9Tts4RXTDCuLJfCPPwbRtSZMvBrZVpcPU3xVBbTUHTsYZ+SmlzB+qIwEJV6
TU8vEsdqosCwA/iOXewiRmUf5FxU2WoU4nD8iVFhu/p6h6YmI+AgswZ4lwZdNKW5
9cTvpuY8VefEWHuwvSQlzekLLBqiFJhlCu8dNrBsahT07sjMHVZVHU8Biss3bX04
FTzkDzv5eZ/U2LFA0rV2QzLpeLtIsMsXhlrEmuT4g6cbJJ3ZfWGHX77jnCIczshi
taD1BiTA9PRv9JWW6xQ+cGfHRMyHWTBNhdQI22N9UO65R+6ddwEWupViEGRUuO/O
ZbTtBSkoEBejHBfI3/BnnhLpKXTGC5N20om7nQ2UqOcgOpewiE9P+DnMrnUsqp9e
IS6NgkCCCuhS6eoHS3DwJouIK1T5CE/4xSrEuU0QTFRJfyqlIaMbKMe+awIDAQAB
o4IBbzCCAWswHwYDVR0jBBgwFoAUVnNYZJX5khqwEioEYnmhQBWIIUkwHQYDVR0O
BBYEFNoiNz/l03Ta2Xk+0XJt1ZNLIDevMA4GA1UdDwEB/wQEAwIBhjASBgNVHRMB
Af8ECDAGAQH/AgEAMBMGA1UdJQQMMAoGCCsGAQUFBwMBMBMGA1UdIAQMMAowCAYG
Z4EMAQICMFQGA1UdHwRNMEswSaBHoEWGQ2h0dHA6Ly9jcmwuc2VjdGlnby5jb20v
U2VjdGlnb1B1YmxpY1NlcnZlckF1dGhlbnRpY2F0aW9uUm9vdFI0Ni5jcmwwgYQG
CCsGAQUFBwEBBHgwdjBPBggrBgEFBQcwAoZDaHR0cDovL2NydC5zZWN0aWdvLmNv
bS9TZWN0aWdvUHVibGljU2VydmVyQXV0aGVudGljYXRpb25Sb290UjQ2LnA3YzAj
BggrBgEFBQcwAYYXaHR0cDovL29jc3Auc2VjdGlnby5jb20wDQYJKoZIhvcNAQEM
BQADggIBADoIPZD+zZzMmsZaUIc4WiV5NwHbB5nnmvSaDas20GSsyRiSnQVUwCT6
RzJJhPGJnoIHL7uYyjZDnYrB4MOL/1c0g+7BFmDY+0/csUwdHlouTOrj17T3nyrR
JjEg3/bY16ojl91ji4g4XbvB7L2tKkK2kF+dcIECRbcw+vE2gLSv7wcl78+m0jjb
3nw8Z+bs/R/W7C8kn+6bfgRrI2NGhd2wnJ579xMLUoodj/L2sXokw0/jiDrWgGAd
MijIVvVFSTaI08/8LReuluxbFCvftNBwiBVZm7UMV3hwZ97dqW+Tq4+Lh9GrbnO/
tMMSVSib+KKRMDYh5HGfjmmW9UTmaTL23oP7XPNuuOwqy0Z4RGqMWd8JYvNe0XFw
7rs73SJJN3zccKZvznDSaCzJBCjT3i3JrbbSW1cZKn0RFHhkFZmtP63HiXAo+G0n
Z7C/INTWdQcy9tJ/tYfC/ZVjap7R2C8s7XO2PR3oBvATgaRFIPF7q7+kyN0qmwfl
7Kt0O+dFw88fvjKfMIMQtnNqY7bWpGWg0XstM1L4kwi1FFNElCjFJR3rN5kpf5n1
7LqhsLc296cnFIwf/Yu9FaPkOJiGga6FewBTGqcWj8lL2KgHn95hdky0FzgIKRYw
loK8Ee0Y9wee43mVaHEdRD11fUQZYXsnXIFFtVXsIFH43LTiYfgN
-----END CERTIFICATE-----
"""


def build_feed_ssl_context(extra_ca_pem=SJSU_INTERMEDIATE_CERT):
    # Keeps every certificate Python already trusts and adds the missing one.
    context = ssl.create_default_context()
    try:
        import certifi

        context.load_verify_locations(cafile=certifi.where())
    except ImportError:
        pass
    context.load_verify_locations(cadata=extra_ca_pem)
    # Let the chain end at that certificate even if this Python install has no
    # root certificates loaded (common with the python.org installer on macOS).
    if hasattr(ssl, "VERIFY_X509_PARTIAL_CHAIN"):
        context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    return context


FEED_SSL_CONTEXT = build_feed_ssl_context()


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
            with urlopen(request, timeout=15, context=FEED_SSL_CONTEXT) as response:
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
        supplied_time = query.get("time", [None])[0]
        is_now = supplied_time is None
        if is_now:
            now = datetime.now()
            rounded_minute = ((now.minute + 2) // 5) * 5
            if rounded_minute == 60:
                now += timedelta(hours=1)
                rounded_minute = 0
            time_value = now.hour * 100 + rounded_minute
            # The live camera count only says something about today, so it is
            # blended into today's row only (Monday = 0; weekends have no row).
            live_day_index = now.weekday() if now.weekday() < 5 else None
        else:
            try:
                time_value = int(supplied_time)
            except ValueError:
                self.send_json(400, {"error": "The time parameter must be HHMM."})
                return
            live_day_index = None

        live_count_missing = False
        try:
            from predictor import predict_occupancy

            try:
                rows = predict_occupancy(time_value, live_day_index)
            except FileNotFoundError as error:
                # No camera count yet: still show the model's forecast.
                self.log_error("Live camera count unavailable: %s", error)
                live_count_missing = live_day_index is not None
                rows = predict_occupancy(time_value)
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
                "garageId": "north-garage",
                "inputTime": f"{time_value // 100:02d}:{time_value % 100:02d}",
                "isNow": is_now,
                "liveCountMissing": live_count_missing,
                "predictions": [
                    {
                        "day": row["day"],
                        "targetColumn": str(201 + index),
                        "occupancyPercent": round(row["occupancyPercent"], 1),
                        "forecastPercent": round(row["forecastPercent"], 1),
                        "usesLiveCount": row["usesLiveCount"],
                        "liveOccupiedSpaces": row["liveOccupiedSpaces"],
                    }
                    for index, row in enumerate(rows)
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