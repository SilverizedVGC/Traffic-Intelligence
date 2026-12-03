import cv2
import torch
import time
from ultralytics import YOLO
from collections import defaultdict

model = YOLO("best.pt")

unique_ids_by_class = defaultdict(set)

device_used = "cuda" if torch.cuda.is_available() else "cpu"

# Initialize webcam using MJPEG
cap = cv2.VideoCapture(2, cv2.CAP_V4L2)

cap.set(cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(*'MJPG'))

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

if not cap.isOpened():
    raise RuntimeError("Unable to open webcam")

start_time = time.monotonic()
duration = 60

frames_with_detections = 0
frames_with_ids = 0

try:
    while time.monotonic() - start_time < duration:

        ret, frame = cap.read()

        if not ret:
            print("Failed to retrieve frame")
            continue

        #pass frame to YOLO
        results = model.track(
            source=frame,
            device=device_used,
            persist=True,
            verbose=False
        )

        result = results[0]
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

finally:
    cap.release()

# Print results
print("\n--- FINAL RESULTS ---")

print(f"Frames with detections: {frames_with_detections}")
print(f"Frames with tracking IDs: {frames_with_ids}")

total = 0

with open("resultsOut.txt", "w") as f:

    for class_id, track_ids in unique_ids_by_class.items():

        class_name = model.names[class_id]

        if class_name in ["Airplane", "Bus", "Sign", "Train"]:
            continue

        count = len(track_ids)
        total += count

    output = f"Total unique detections: {total}"

    print(output)
    f.write(output + "\n")
