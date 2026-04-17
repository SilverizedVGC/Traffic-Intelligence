from ultralytics import YOLO

# model = YOLO("yolov26_custom.pt")
model = YOLO("runs/detect/train2/weights/best.pt") 

model.predict(source = "500_test_small.mp4", show = True, save = True, conf=0.6, line_width = 2, save_crop = False, save_txt = False, show_labels = True, classes = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])

# model.predict(source = "test_vid.mp4", show = True, save = True, conf=0.5, line_width = 2, save_crop = False, save_txt = False, show_labels = True, classes = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])

# "IMG_4851.mov", "IMG_3306.mov", "IMG_3376.mov"