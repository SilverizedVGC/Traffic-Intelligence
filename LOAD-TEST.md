# Traffic Intelligence load test

## Running the test

1. From the repository root, use the same Python environment as the application. If the dependencies are not installed, run:
   ```bash
   python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
   python -m pip install certifi
   ```
2. Run:
   ```bash
   python tests/load_test.py
   ```
   The script starts and stops its own local server. You do not need to start the website separately.
3. Results appear in `tests/load_results/`: `summary.csv`, `requests.csv` and `environment.txt`. Rerunning replaces these files. You can choose a different directory with `--output`.
4. To change the number of concurrent simulated users (1–100 per level):
   ```bash
   python tests/load_test.py --users 1 10 25 50
   ```
## What is measured

Each virtual user makes six sequential HTTP requests: the parking page, parking feed API, and each of the four garage prediction APIs. The users begin together. The models are warmed up before the timed requests. The summary records success rate, average latency, 95th percentile latency, maximum latency and throughput for each level. Raw per-request results include failures, if any. Latency includes local client overhead. Percentiles use nearest rank.

This is a short increasing-concurrency load test, not an endurance test or a determination of maximum capacity. It uses the real HTTP handlers and saved model weights/parking data, but substitutes a small simulated response for the external SJSU parking feed to avoid loading a third-party server. It does not measure live feed latency, camera detection, browser rendering or hosted deployment performance. North uses the saved occupied-space count; the other garages use their existing mock data/models. No app files are modified.

The bundled CSVs were produced in a local test environment against the uploaded `Traffic-Intelligence-main (1).zip` snapshot, not the latest GitHub main branch or Render. Rerun on your current version to obtain results for the exact code you submit. Compare measured results against your actual Report 1 performance targets; no targets are assumed here.
