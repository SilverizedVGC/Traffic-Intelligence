# Traffic Intelligence 

> Artifical Intelligence Models trained to predict future outcomes such as parking lot availability or closures based on prior and real time data

## Team

| Name | GitHub | Email |
|------|--------|-------|
| Edric Baluyot | [@SilverizedVGC](https://github.com/SilverizedVGC) | emeiredric.baluyot@sjsu.edu |
| Eric Wang | [@erickunx](https://github.com/erickunx) | eric.h.wang@sjsu.edu |
| Daniel Constantino | [@Dconstantin0](https://github.com/Dconstantin0) | daniel.constantino@sjsu.edu |
| Anthony Robinson | [@bigtony-256](https://github.com/bigtony-256) | anthony.robinson@sjsu.edu |

**Advisor:** Frank Lin

---

## Problem Statement

The problem we are addressing is the issue with apps that report traffic being delayed. This problem exists because by the time traffic shows up or an accident shows up on the map, you are already stuck in the traffic. This is due to there being a gap in time of map apps gathering data from the users, compiling it, and then realizing that a road is slow and showing up that is is red or orange. Not only this but they would also be reported that there is an accident by its users or when first responders get notified of the accident. By the time these markers get sent to those on the road, they are already stuck in the traffic and are unable to take a detour to reduce the amount of pileup. People that experience this are anyone that needs to commute on the road, not only those in personal passenger cars; even those taking public transportation, such as the bus, would have to go through this traffic.
---

## Solution
Two AI models are trained to work together. The first will deal with real time object detection to get an idea for how many vehicles are entering, exiting, and if there are any objects like signs or weather conditions to possibly indicate any slowdowns. This output is then forwarded to another AI model that will mak a prediction based on the data from the previous model, as well as prior data it is trained on. This prediction is then uploaded onto a website for users to view. This prediction will be updated fairly frequently to give drivers the best chance at avoiding slowdowns. 
---

## Prototype Scope 
In its current state, the project does not work automatically, but runs in pieces. The workflow is as such: Two python scripts run the detection model with an mp4 to test (this will easily be changed to a live feed at a later date) and get a count of how many objects are detected after an interval of times (5 minutes, for example). The result gets put in two text files, one representing detections at the entrance of the garage, one representing detections at the exit of the garage. A python script subtracts the exits detected from the entrance to get a total number of new spots taken, which outputs to another easily readible text file. This then gets passed to the neural network module, which pulls data from the SJSU Parking status update website (https://sjsuparkingstatus.sjsu.edu/) and makes a prediction for that garage for the next 5 days based off prior data. 

What remains to be done for the expo is the full automation of the entire process, as its current state mostly showcases all parts working individually. 

### Key Features

- Real time data collection and identiifcation using AI Model You Only Look Once Version 26 (YOLOv26) 
- Rapid prediction updates from a trained neural network model to give drivers an advanced heads up
- Live website to display predictions and data collected 

---

## Demo

Demo Video for real time object detection on pre-recorded video: https://drive.google.com/file/d/1Cmow_LZmfxy9R-_aKQzl_-F69hc_cAtv/view?usp=sharing

---

## Screenshots
Link to base dataset used to train image detection model: https://drive.google.com/drive/folders/1clK4JSH8ECryUWrFyeg-8dnlhJAnp3bU?usp=drive_link

| Feature | Screenshot |
|---------|------------|
| [Feature 1] | ![Screenshot](docs/screenshots/feature1.png) |
| [Feature 2] | ![Screenshot](docs/screenshots/feature2.png) |

---

## Resources
Basic neural network model was based off a series of tutorials from John Elder:
https://www.youtube.com/watch?v=JHWqWIoac2I



## Technical Stack

| Category | Technology |
|----------|------------|
| Frontend | HTML website, implementing OpenStreetMap |
| Backend | yoloV26 AI model, basic Neural Network using Pytorch, Pandas, scikit-learn|
| Database | |
| Deployment | |

---

## Getting Started

### Prerequisites

- [Prerequisite 1] Ultralytics Suite: Yolov26 Model https://docs.ultralytics.com/models/yolo26/
- [Prerequisite 2] python3
- (Optional, but makes running the model for the demo faster) Nvidia GPU (Ideally RTX 2000 and Higher) 

### Installation

```bash
# Clone the repository
git clone https://github.com/SJSU-CMPE-195/group-project-project-group-31.git
cd group-project-project-group-31

# Note: Some files are too large for GitHub so those need to be manually placed into the cloned repository (downloaded from Google Drive).

# Install dependencies
pip install ultralytics


Run python file to test with video file named "test_vid.mp4" in the directory, or replace title with test video
from ultralytics import YOLO

# model = YOLO("yolov26_custom.pt")
model = YOLO("runs/detect/train2/weights/best.pt") 

# model.predict(source = "500_test_small.mp4", show = True, save = True, conf=0.6, line_width = 2, save_crop = False, save_txt = False, show_labels = True, classes = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])

model.predict(source = "test_vid.mp4", show = True, save = True, conf=0.5, line_width = 2, save_crop = False, save_txt = False, show_labels = True, classes = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])

# "IMG_4851.mov", "IMG_3306.mov", "IMG_3376.mov"

# Run database migrations (if applicable)
[migration command]
```


## What's Next (195B)
- We plan on training and implementing the prediction phase of the project going forward. The real time image detection model appears to work pretty well. The main concern going forward is what we can do with that data using a model that makes predictions, and how fast that can update on a hosted website. For next semester then, both the prediction model and website should be functioning. More data will also be used to train the real time iamge detection model to ensure proper accuracy. 

### Running Locally

```bash
git clone https://github.com/SJSU-CMPE-195/group-project-project-group-31.git
cd group-project-project-group-31
py -m pip install ultralytics torch pandas scikit-learn
py frontend\server.py
Traffic Intelligence is serving at http://xxx.x.x.x:xxxx/

```

### Running Tests

```bash
[test command]
```

---

## API Reference

<details>
<summary>Click to expand API endpoints</summary>

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/resource` | Get all resources |
| GET | `/api/resource/:id` | Get resource by ID |
| POST | `/api/resource` | Create new resource |
| PUT | `/api/resource/:id` | Update resource |
| DELETE | `/api/resource/:id` | Delete resource |

</details>

---

## Project Structure

```
.
├── frontend/           # Front end webpages
├── src/                # Source code files
├── tests/              # Test files
├── docs/               # Documentation files
└── README.md
```

---

## Contributing

1. Create a feature branch (`git checkout -b feature/amazing-feature`)
2. Commit your changes (`git commit -m 'Add amazing feature'`)
3. Push to the branch (`git push origin feature/amazing-feature`)
4. Open a Pull Request

### Branch Naming

- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation updates
- `refactor/` - Code refactoring

### Commit Messages

Use clear, descriptive commit messages:
- `Add user authentication endpoint`
- `Fix database connection timeout issue`
- `Update README with setup instructions`

---

## Acknowledgments

- Real Time object detection model by Ultralytics; Yolo26 (https://docs.ultralytics.com/models/yolo26/)
- 


---

## License



---



*CMPE 195A/B - Senior Design Project | San Jose State University | Spring 2026*
