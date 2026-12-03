"""runs
    python run_pipeline.py                  # detection -> merge -> server
    python run_pipeline.py --skip-detection # reuse the last spaces_occupied.txt

  1. EntranceScript.py and ExitScript.py run at the same time
  2. merge.py runs once both have finished successfully
  3. frontend/server.py starts
"""

import argparse
import importlib.util
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DETECTION_DIR = ROOT / "src" / "Spots taken test"
SERVER_SCRIPT = ROOT / "frontend" / "server.py"
LOG_DIR = ROOT / "logs"  # already ignored by .gitignore
PYTHON = sys.executable  # same interpreter / venv that launched this script

DETECTION_SCRIPTS = {
    "EntranceScript.py": "entrance.log",
    "ExitScript.py": "exit.log",
}
PARKING_CAPACITY = 1445  # must match predictor.py
DELAY_BETWEEN_SCRIPTS = 8


def format_elapsed(seconds):
    hours, remainder = divmod(int(seconds), 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def show_log_tail(log_path, lines=20):
    try:
        tail = log_path.read_text(errors="replace").splitlines()[-lines:]
    except OSError:
        return
    print(f"\n--- last {len(tail)} lines of {log_path} ---")
    print("\n".join(tail))
    print("--- end of log ---\n")


def check_python_packages():
    # check for torch and ultralytics
    missing = [m for m in ("torch", "ultralytics") if importlib.util.find_spec(m) is None]
    if not missing:
        return
    print(f"Python can't find: {', '.join(missing)}")
    sys.exit(1)


def run_detection():
    check_python_packages()
    print("1/3: running EntranceScript.py and ExitScript.py...")
    LOG_DIR.mkdir(exist_ok=True)

    processes = {}
    log_files = []
    start = time.monotonic()
    next_report = 10

    def state(name):
        if name not in processes:
            return "waiting"
        return "running" if processes[name].poll() is None else "done"

    try:
        for index, (script, log_name) in enumerate(DETECTION_SCRIPTS.items()):
            if index > 0:
                print(f"  waiting before starting {script}...")
                time.sleep(DELAY_BETWEEN_SCRIPTS)
            log_file = open(LOG_DIR / log_name, "w")
            log_files.append(log_file)
            # cwd matters: the scripts open best.pt, the .mp4 files and the
            # results*.txt files with relative paths. - tony
            processes[script] = subprocess.Popen(
                [PYTHON, script],
                cwd=DETECTION_DIR,
                stdout=log_file,
                stderr=subprocess.STDOUT,
            )

            while processes[script].poll() is None:
                time.sleep(0.5)
                elapsed = time.monotonic() - start
                if elapsed >= next_report:
                    status = ", ".join(f"{name}: {state(name)}" for name in DETECTION_SCRIPTS)
                    print(f"  {format_elapsed(elapsed)} - {status}")
                    next_report = (int(elapsed) // 10 + 1) * 10

            if processes[script].returncode != 0:
                break
            print(f"  {format_elapsed(time.monotonic() - start)} - {script} finished")
    except KeyboardInterrupt:
        print("\ninterrupted. stopping detection scripts.")
        for p in processes.values():
            if p.poll() is None:
                p.terminate()
        raise
    finally:
        for log_file in log_files:
            log_file.close()

    failed = [name for name, p in processes.items() if p.returncode != 0]
    if failed:
        for name in failed:
            print(f"{name} failed (exit code {processes[name].returncode}).")
            show_log_tail(LOG_DIR / DETECTION_SCRIPTS[name])
        sys.exit(1)

    print(f"  Both scripts finished in {format_elapsed(time.monotonic() - start)}.")
    for results in ("resultsIn.txt", "resultsOut.txt"):
        print(f"  {results}:")
        for line in (DETECTION_DIR / results).read_text().splitlines():
            print(f"    {line}")


def run_merge():
    print("2/3: running merge.py...")
    result = subprocess.run([PYTHON, "merge.py"], cwd=DETECTION_DIR)
    if result.returncode != 0:
        print(f"merge.py failed (exit code {result.returncode}).")
        sys.exit(1)

    occupied = int((DETECTION_DIR / "spaces_occupied.txt").read_text().strip())
    print(f"  spaces_occupied.txt = {occupied}")
    if not 0 <= occupied <= PARKING_CAPACITY:
        print(f"  Warning: {occupied} is outside 0-{PARKING_CAPACITY}")


def run_server(server_args):
    print("3/3: starting the server...")
    server = subprocess.Popen([PYTHON, str(SERVER_SCRIPT), *server_args])
    try:
        server.wait()
    except KeyboardInterrupt:
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.terminate()
    return server.returncode


def main():
    parser = argparse.ArgumentParser(
    )
    parser.add_argument(
        "--skip-detection",
        action="store_true",
        help="skip steps 1 and 2 and start the server with the existing spaces_occupied.txt",
    )
    args, server_args = parser.parse_known_args()

    try:
        if not args.skip_detection:
            run_detection()
            run_merge()
        sys.exit(run_server(server_args) or 0)
    except KeyboardInterrupt:
        print("Stopped")
        sys.exit(130)


if __name__ == "__main__":
    main()