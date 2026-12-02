import torch
import time
from ultralytics import YOLO
from collections import defaultdict

model = YOLO("best.pt")

unique_ids_by_class = defaultdict(set)

device_used = "cuda" if torch.cuda.is_available() else "cpu"

start_time = time.monotonic()
duration = 20

frames_with_detections = 0
frames_with_ids = 0

for result in model.track(
    source=0,
    device=device_used,
    stream=True,
    persist=True,
    verbose=False
):

    if time.monotonic() - start_time >= duration:
        break
    boxes = result.boxes

    if boxes is None or len(boxes) == 0:
        continue

    frames_with_detections += 1

    print(f"\nDetections: {len(boxes)}")

    if boxes.id is None:
        print("No tracking IDs assigned")
        continue

    frames_with_ids += 1

    track_ids = boxes.id.int().cpu().tolist()
    class_ids = boxes.cls.int().cpu().tolist()

    for track_id, class_id in zip(track_ids, class_ids):

        class_name = model.names[class_id]

        print(f"Class: {class_name}, Tracking ID: {track_id}")

        unique_ids_by_class[class_id].add(track_id)

# Print results
print("\n--- FINAL RESULTS ---")

print(f"Frames with detections: {frames_with_detections}")
print(f"Frames with tracking IDs: {frames_with_ids}")

total = 0

with open("resultsIn.txt", "w") as f:

    for class_id, track_ids in unique_ids_by_class.items():

        class_name = model.names[class_id]

        if class_name in ["Airplane", "Bus", "Sign", "Train"]:
            continue

        count = len(track_ids)
        total += count

    output = f"Total unique detections: {total}"

    print(output)
    f.write(output + "\n")
