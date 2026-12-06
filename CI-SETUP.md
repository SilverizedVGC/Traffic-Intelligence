
Use Python 3.13, preferably in a virtual environment. On Windows or Linux:

```sh
python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-ci.txt
python -m playwright install chromium
python -m pytest tests/ci/test_unit.py --cov --cov-report=term --cov-report=xml:coverage/unit.xml
python -m pytest tests/ci/test_integration.py --cov --cov-report=term --cov-report=xml:coverage/integration.xml
python -m pytest tests/ci/test_e2e.py
```

On macOS, use `python -m pip install torch==2.10.0` instead of the CPU index
command. On Linux, Chromium may also require `python -m playwright install --with-deps chromium`.
To run all three test groups together without separate coverage:
`python -m pytest tests/ci`.

## What is tested

- Unit: prediction validation, occupancy parsing, blending and bounds, mock data.
- Integration: actual prediction weights, four garage API responses, feed proxy,
  error handling, and the saved occupancy-to-prediction path.
- End-to-end: the parking page, garage selection, weekday forecasts and refresh
  during a simulated feed outage.

Local results against the supplied repository snapshot:

| Test type | Tests | Statement coverage | Tool |
| --- | ---: | ---: | --- |
| Unit | 25 passed | 33.43% | pytest / pytest-cov |
| Integration | 16 passed | 56.98% | pytest / pytest-cov |
| End-to-end | 2 attempted, blocked | N/A | Playwright |

Coverage is measured separately over the same 344 executable statements in
server.py, predictor.py, predictor_south.py, merge.py and run_pipeline.py.
These values are not additive. This is not whole-repository coverage and does
not measure model accuracy or YOLO detection quality. The browser was blocked
by the local environment (ERR_BLOCKED_BY_ADMINISTRATOR); its results and the
GitHub-hosted workflow have not been verified. Update the table after a real run.

