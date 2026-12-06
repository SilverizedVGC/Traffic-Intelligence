# Minimal CI setup

This adds one GitHub Actions job that installs test dependencies, runs unit,
integration and browser tests, and saves coverage reports. It does not deploy,
train AI models, run YOLO video detection, or require cameras or the live SJSU feed.

## 1. Install in the repository

Extract the ZIP into the root of Traffic Intelligence (the folder containing
`README.md`, `frontend/` and `src/`). If the previous CI package was installed,
replace its files with these versions. Keep the existing `tests/train/` folder.
Do not remove the committed neural-network weights, mock CSV or occupancy file.

From the repository root:

```sh
git add .github/workflows/tests.yml requirements-ci.txt .coveragerc tests/ci CI-SETUP.md
git commit -m "Add minimal CI and test coverage"
git push
```

If you are working on a feature branch, open a pull request and merge it into
`main` (or the repository's actual default branch) following your team's process.

## 2. Verify on GitHub

Open the repository > Actions > Traffic Intelligence Tests. Select the run on
`main` and check that every step passes. The workflow runs on pushes and pull
requests. After it is on the default branch, you can also use Run workflow.
If a test fails, inspect its log and fix the cause rather than skipping the test.

For Report 6, copy the URL of the specific successful default-branch run, not
just the general Actions page. Open Run tests and measure coverage and take a
screenshot showing coverage or the passing run for Figure 1. Download the
`coverage-reports` artifact (`unit.xml` and `integration.xml`).

## 3. Run locally (optional)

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

## 4. What is tested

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

## 5. Report 6 evidence

Link the `tests/ci/` repository folder, the passing default-branch CI run and
coverage report (or Figure 1 screenshot). Provide the actual deployment URL or
configuration and raw load/stress results separately; this CI job does not
supply those two artifacts. No automated deployment is required by the quoted
Report 6 instructions. The rubric does not specify a minimum coverage percent.

For the earlier Implementation 2 assignment, update the README Testing section
with the commands above and use `python -m pytest tests/ci` in the `test` list of
`impl.yaml`, with matching dependency and browser installation in `setup`.
The supplied impl.yaml already has malformed YAML and needs correction if you
use it for automated grading; this CI package does not edit it.
