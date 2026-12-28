# IntelliSurveil

Multi-camera surveillance and facial tracking with real-time alerts.

Faces are detected with **MTCNN**, matched against a registered set using **dlib's ResNet face-recognition embeddings**, and a match raises an alert — an email carrying the captured frame and the record, plus a spoken notification at the console.

Published as:

> **Intellisurveil: Multi Camera Surveillance and Facial Tracking System with Real Time Security Alerts using MTCNN and ResNet**
> Bharani M, Pavithra G, Rajeshwari T, Rubashree V, Sakthi Sri B M
> *2025 8th International Conference on Computing Methodologies and Communication (ICCMC)*, IEEE
> https://ieeexplore.ieee.org/document/11140709

---

## What it does

Manual CCTV review does not scale — detection accuracy drops sharply after about twenty minutes of continuous watching, and a match still has to be confirmed by a person before anyone can act. This system does the matching continuously and sends the alert itself.

- **Register** a person with their photographs and case details
- **Search a still image** against the registered set
- **Process an uploaded video**, frame by frame, and mark every match
- **Track a live camera feed** and alert on a match as it happens
- **Review detections** with the time and the camera they came from

## How it works

| Stage | Implementation |
|---|---|
| Face detection | `MTCNN` — multi-task cascaded CNN, handles varied pose and lighting |
| Alignment | `dlib` 68-point facial landmarks |
| Recognition | `dlib_face_recognition_resnet_model_v1` — ResNet embeddings, compared by Euclidean distance |
| Capture | OpenCV `VideoCapture`, for both files and live cameras |
| Alerting | SMTP email with the matched frame attached; gTTS for the spoken notification |
| Storage | SQLite |

`check.py` is a standalone experiment using MediaPipe Face Mesh for eye-landmark tracking.

## Running it

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Download the two dlib models into the project root:

- [`shape_predictor_68_face_landmarks.dat`](http://dlib.net/files/shape_predictor_68_face_landmarks.dat)
- [`dlib_face_recognition_resnet_model_v1.dat`](http://dlib.net/files/dlib_face_recognition_resnet_model_v1.dat)

Then configure and run:

```bash
cp .env.example .env     # fill in your own values
python app.py
```

Alert email uses a Google **app password**, not an account password.

## Adding faces

`image_folder/<id>/` holds several photographs per person, matching the id in the database.

**This repository ships with no face images.** The faces used while developing it belong to real people and are not mine to publish. Use your own photographs, or an openly licensed dataset.

## Limitations

- Recognition degrades in poor light and under partial occlusion, which is the hard case in real deployments
- No persistent multi-object tracker — detection runs per frame, so identity is not carried between frames
- The distance threshold is fixed, and wants tuning per camera
- Single-process Flask; not built for many concurrent streams

## Pushing this to GitHub

```bash
cd D:/Sott/intellisurveil
git init
git add .
git commit -m "IntelliSurveil: multi-camera facial recognition with real-time alerts"
git branch -M main
git remote add origin https://github.com/PAVITHRA-G19/intellisurveil.git
git push -u origin main
```

Create the empty repository at **github.com/PAVITHRA-G19** first, without a README, so the push is clean.

## Licence

MIT. The paper is the authors'; please cite it rather than this repository.
