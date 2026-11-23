# Traffic Intelligence Frontend Web APP


## Team
 
- Edric Baluyot [@SilverizedVGC]
- Eric Wang [@erickunx]
- Daniel Constantino [@Dconstantin0]
- Anthony Robinson [@bigtony-256]

**Advisor:** Frank Lin
 

## Project Description
 
TrafficIntelligence uses cameras at a garage's entrance and exit; a custom-trained YOLO26 model counts the vehicles going in and out, and a PyTorch neural network combines that live count with historical occupancy data to forecast how full SJSU's parking garages will be. The forecast is shown on a website next to SJSU's official garage status.

## Prototype Scope
 
**Works:**
 
1. **Detection** `EntranceScript.py` and `ExitScript.py` run the YOLO26 model with Ultralytics' built-in object tracker on two recorded videos, one for the garage entrance and one for the exit. Each script counts unique tracked objects per class and writes the counts to `resultsIn.txt` or `resultsOut.txt`
2. **Occupancy count** `merge.py` subtracts exits from entrances and writes the net number of spaces taken to `spaces_occupied.txt`.
3. **Prediction** `frontend/server.py` loads the trained network (`predictv2_weights.pth`). On each request to `/api/predictions` it predicts occupancy for the five weekdays at the requested time of day. When the request is for the current time on a weekday, today's row is blended with the live camera count from `spaces_occupied.txt` (the count describes the garage now, so it isn't applied to other days).
4. **Website** The server hosts the site and proxies SJSU's live garage feed (`sjsuparkingstatus.sjsu.edu`) through `/api/parking`. The Parking page displays live status cards for all four garages, refreshes every 60 seconds and displays the model's predictions for North Garage, with a picker for the arrival time (7:00 AM–9:00 PM). The Traffic page is an OpenStreetMap map with a marker for each garage.
**Incomplete:**
 
- The stages don't run automatically yet, and detection requires video files instead of ideally a live feed
- The prediction table is incomplete, and the traffic predictions are incomplete
- There is no automated test suite

| Component | Location | Role |
| --- | --- | --- |
| Object detection model | `src/Spots taken test/best.pt` | YOLO26m detecting vehicles |
| Entrance and exit counters | `src/Spots taken test/EntranceScript.py`, `ExitScript.py` | Track objects across video frames and count unique track IDs per class |
| Merge step | `src/Spots taken test/merge.py` | Computes net spaces taken |
| Prediction model | `src/prediction NeuralNetwork/` | `predictv2.py` trains a small fully connected network (1 → 16 → 16 → 5) on `parkingdata.csv`. Input: time of day (HHMM), scaled to 0–1 across 07:00–21:00. Output: occupancy for 5 weekdays, scaled to 0–1 (the scaling lives in `predictor.py` and both scripts use it). `predictor.py` loads the weights, turns the output back into percentages and blends today's row with the live count
| Web server | `frontend/server.py` | Python HTTP server hosts the site, the prediction API and the SJparking webstie proxy |
| Frontend | `frontend/*.html`, `*.js`, `styles.css` | HTML, CSS, JavaScript |
| Detection training scripts | `src/train.py`, `add_train.py`, `resume.py`, `predict.py` | Train, extend, resume and visually check the YOLO model |

### API
 
| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/predictions` | Predictions for the current time, rounded to the nearest 5 minutes. On a weekday, today's row is blended with the live camera count. Returns HTTP 400 outside 07:00–21:00 |
| GET | `/api/predictions?time=HHMM` | Model forecast for a given time between `0700` and `2100` in 5-minute increments, returns HTTP 400 if time is invalid|

Each prediction has `day`, `occupancyPercent` (the value the site shows), `forecastPercent` (the model alone), `usesLiveCount` and `liveOccupiedSpaces`. `liveCountMissing` is `true` when `spaces_occupied.txt` couldn't be read, in which case today's row is the forecast only.
| GET | `/api/parking` | HTML from SJSU's garage status page, passed through to avoid CORS blocks. returns HTTP 502 if the feed can't be reached |

## Prerequisites
 
| Requirement | Version | Notes |
| --- | --- | --- |
| Python | 3.10 or newer | tested with 3.13 |
| pip | latest |  |
| Git | any |  |
| PyTorch (`torch`) | 2.x | Tested with 2.14.1. For GPU support, install CUDA build from [pytorch.org](https://pytorch.org/get-started/locally/) |
| Ultralytics | 8.4 or newer (must support YOLO26) | Tested with 8.4.189. See [YOLO26 docs](https://docs.ultralytics.com/models/yolo26/). |
| `lap` | 0.5.12 or newer | Needed by the Ultralytics tracker |
| pandas | 2.x or newer | Tested with 3.0.5. Needed to retrain the prediction model |
| scikit-learn | 1.x | Tested with 1.9.1. Needed to retrain the prediction model |
| Web browser | any modern browser |  |
| Internet connection | — | For the live SJSU feed, map tiles and the Leaflet library |
 
**Hardware**
 
 
## Installation
 
1. Install Python 3.10 or newer and Git
2. Clone repo
```bash
   git clone https://github.com/SJSU-CMPE-195/group-project-project-group-31.git
   cd group-project-project-group-31
```
3. Create and activate a virtual environment
```bash
   python3 -m venv .venv
   source .venv/bin/activate        # macOS / Linux
   # .venv\Scripts\Activate.ps1     # Windows PowerShell
```
4. Install dependencies
```bash
   pip install torch ultralytics "lap>=0.5.12" pandas scikit-learn
```
   If you have an NVIDIA GPU, install `torch` first with the command from [pytorch.org](https://pytorch.org/get-started/locally/) to get the CUDA build.
 
## Running the Prototype
 
 
**1: count vehicles.** Run these from inside the detection folder, because the scripts use paths relative to it.
 
```bash
cd "src/Spots taken test"
py EntranceScript.py      # writes resultsIn.txt
py ExitScript.py          # writes resultsOut.txt
py merge.py               # writes spaces_occupied.txt and prints the net count
cd ../..
```
 
**2: start the server and open the site**
 
```bash
python3 frontend/server.py     # optional: --host 0.0.0.0 --port 8001
```
 
- Traffic map: <http://127.0.0.1:8001/>
- Parking availability and predictions: <http://127.0.0.1:8001/parking.html>
Stop the server with `Ctrl+C`.

Open the site through `server.py`'s address, not VS Code's Live Server or the file directly: `/api/predictions` and `/api/parking` only exist on `server.py`. If the page is opened another way, the prediction table says so.
 
The repository already includes a `spaces_occupied.txt`, so you can skip Step 1 to look at the website quickly.
 
**to retrain the models:**
 
```bash
python3 "src/prediction NeuralNetwork/predictv2.py"   # retrains the prediction network, prints its error on held-out times (about 2 points) and overwrites predictv2_weights.pth
cd src && python3 train.py                            # retrains YOLO26m (needs an NVIDIA GPU and the dataset from Installation step 7)
```
 
## Testing
 
 
| Check | Command | What it covers |
| --- | --- | --- |
| PyTorch install | `python3 src/torchtest.py` | Confirms PyTorch imports and can create a tensor |
| Detection model validation | Generated automatically by `train.py`. Results are saved in `tests/train*/`. | Precision, recall and mAP on the validation set, plus confusion matrices, PR/F1 curves and sample predictions |
| Detection on video | `cd src && python3 predict.py` (edit `source=` to point to a video) | Opens a window with live bounding boxes so you can check detections by eye |
| Pipeline | Step 1 of [Running the Prototype](#running-the-prototype) | The detection → count → merge chain produces a valid `spaces_occupied.txt` |
| Prediction API | `curl "http://127.0.0.1:8001/api/predictions?time=1315"` | Model loading, input validation and the JSON response format |
| Input validation | `curl "http://127.0.0.1:8001/api/predictions?time=2300"` | Returns HTTP 400 for times outside 07:00–21:00 |
| Live feed proxy | `curl -i http://127.0.0.1:8001/api/parking` | The SJSU feed is reachable and passed through (HTTP 200) |
 
 
## Demo
 
- **Demo video**:
- **Screenshots folder:** 
- **Training dataset:**


**Sample logs**
 
Detection and merge (contents of `resultsIn.txt` and `resultsOut.txt`, then `merge.py` output):
 
```text
$ cat resultsIn.txt                     $ cat resultsOut.txt
Sign: 2 unique detections               Car: 5 unique detections
Car: 50 unique detections               Suv: 1 unique detections
Truck: 5 unique detections              Police: 3 unique detections
Suv: 9 unique detections                Total unique detections: 9
Police: 3 unique detections
Bus: 1 unique detections
Total unique detections: 70
 
$ python3 merge.py
61
```
 
Counts can differ slightly between runs on different hardware or Ultralytics versions
 
Server and prediction API:
 
```text
$ python3 frontend/server.py
TrafficIntelligence is serving at http://127.0.0.1:8001/
 
$ curl "http://127.0.0.1:8001/api/predictions?time=1315"
{"garageId": "north-garage", "inputTime": "13:15", "isNow": false, "liveCountMissing": false, "predictions": [
 {"day": "Monday", "targetColumn": "201", "occupancyPercent": 97.6, "forecastPercent": 97.6, "usesLiveCount": false, "liveOccupiedSpaces": null},
 {"day": "Tuesday", "targetColumn": "202", "occupancyPercent": 96.7, "forecastPercent": 96.7, "usesLiveCount": false, "liveOccupiedSpaces": null},
 {"day": "Wednesday", "targetColumn": "203", "occupancyPercent": 96.7, "forecastPercent": 96.7, "usesLiveCount": false, "liveOccupiedSpaces": null},
 {"day": "Thursday", "targetColumn": "204", "occupancyPercent": 97.0, "forecastPercent": 97.0, "usesLiveCount": false, "liveOccupiedSpaces": null},
 {"day": "Friday", "targetColumn": "205", "occupancyPercent": 57.2, "forecastPercent": 57.2, "usesLiveCount": false, "liveOccupiedSpaces": null}]}
 
$ curl "http://127.0.0.1:8001/api/predictions?time=2300"
{"error": "Prediction time must be between 0700 and 2100 in 5-minute increments."}
```
 
## Technical Stack
 
| Category | Technology |
| --- | --- |
| Languages | Python, JavaScript, HTML, CSS |
| Object detection | Ultralytics YOLO26 (fine-tuned `yolo26m`), Ultralytics built-in tracker, OpenCV|
| Prediction | PyTorch, pandas, scikit-learn |
| Backend | Python standard-library `http.server` (`ThreadingHTTPServer`), no framework |
| Frontend | Plain HTML, CSS and JavaScript; Leaflet 1.9.4; OpenStreetMap tiles |
| External data | SJSU Parking Status feed (`sjsuparkingstatus.sjsu.edu/GarageStatusPlain`) |
| Data storage | Plain-text files (`resultsIn.txt`, `resultsOut.txt`, `spaces_occupied.txt`) and CSV training data; no database |
| Hosting | Runs locally (`127.0.0.1:8001`) |
| Hardware | NVIDIA GPU with CUDA for training and fast detection; entrance and exit cameras for the finished product |
 
## What's Next
 
 
- [ ] Automate the pipeline
- [ ] Use a live camera
- [ ] Prediction functionality for multiple garages
- [ ] Model improvements
- [ ] Map display

## Acknowledgments
 
- Object detection with [Ultralytics YOLO26](https://docs.ultralytics.com/models/yolo26/)
- Prediction network based on John Elder's PyTorch tutorial series: <https://www.youtube.com/watch?v=JHWqWIoac2I>
- Live garage data from [SJSU Parking Status](https://sjsuparkingstatus.sjsu.edu/)
- Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors
---
 

