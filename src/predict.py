from ultralytics import YOLO

model = YOLO("yolov26_custom.pt")

model.predict(source = "IMG_5303.mov", show = True, save = True, conf=0.5, line_width = 2, 
              save_crop = False, save_txt = False, show_labels = True, classes = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])