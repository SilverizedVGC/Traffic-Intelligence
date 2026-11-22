import torch
from ultralytics import YOLO
from collections import defaultdict
#library to create working list of classes based on 

model = YOLO("best.pt")

# Store unique track IDs separately for each class
unique_ids_by_class = defaultdict(set)

device_used = "cuda" if torch.cuda.is_available() else "cpu"

# Comment out the following line to use live video feed instead of a video file
for result in model.track("parkinggaragetest.mp4", device=device_used, stream=True):

# for result in model.track(source=1, stream=True):  # Use this line for live video feed from webcam
    if result.boxes.id is not None:
        track_ids = result.boxes.id.int().cpu().tolist()
        class_ids = result.boxes.cls.int().cpu().tolist()

        for track_id, class_id in zip(track_ids, class_ids):
            unique_ids_by_class[class_id].add(track_id)

# Print and save results
with open("resultsOut.txt", "w") as f:
    total = 0

    for class_id, track_ids in unique_ids_by_class.items():
        class_name = model.names[class_id]
        # Note: Ignore signs and planes (not vechicles) and VTA buses / light rail (those do not park in the garage)
        if class_name in ["Airplane", "Bus", "Sign", "Train"]:
            continue
        count = len(track_ids)
        total += count

        output = f"{class_name}: {count} unique detections"
        print(output)
        f.write(output + "\n")

    output = f"Total unique detections: {total}"
    print(output)
    f.write(output + "\n")