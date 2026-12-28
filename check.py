import cv2
import mediapipe as mp

# Initialize MediaPipe Face Mesh
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1, min_detection_confidence=0.5)

# Video capture from webcam (use 'video.mp4' for video file)
cap = cv2.VideoCapture(0)  # Change 0 to file path for video

# Define left and right eye landmark indices (approximate ranges)
LEFT_EYE_LANDMARKS = [33, 133, 160, 159, 158, 157, 173, 246]
RIGHT_EYE_LANDMARKS = [362, 263, 387, 386, 385, 384, 398, 466]

# Loop over video frames
while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    h, w, _ = frame.shape
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(frame_rgb)

    if results.multi_face_landmarks:
        for face_landmarks in results.multi_face_landmarks:
            # Get coordinates of left and right eyes
            left_eye_points = []
            right_eye_points = []

            for idx in LEFT_EYE_LANDMARKS:
                x = int(face_landmarks.landmark[idx].x * w)
                y = int(face_landmarks.landmark[idx].y * h)
                left_eye_points.append((x, y))
                cv2.circle(frame, (x, y), 2, (0, 255, 0), -1)

            for idx in RIGHT_EYE_LANDMARKS:
                x = int(face_landmarks.landmark[idx].x * w)
                y = int(face_landmarks.landmark[idx].y * h)
                right_eye_points.append((x, y))
                cv2.circle(frame, (x, y), 2, (0, 0, 255), -1)

            # Crop face based on bounding box
            all_points = [landmark for landmark in face_landmarks.landmark]
            x_coords = [int(p.x * w) for p in all_points]
            y_coords = [int(p.y * h) for p in all_points]
            x_min, x_max = min(x_coords), max(x_coords)
            y_min, y_max = min(y_coords), max(y_coords)
            face_crop = frame[y_min:y_max, x_min:x_max]

            # Crop left eye
            lx_min = min([p[0] for p in left_eye_points])
            ly_min = min([p[1] for p in left_eye_points])
            lx_max = max([p[0] for p in left_eye_points])
            ly_max = max([p[1] for p in left_eye_points])
            left_eye_crop = frame[ly_min:ly_max, lx_min:lx_max]

            # Crop right eye
            rx_min = min([p[0] for p in right_eye_points])
            ry_min = min([p[1] for p in right_eye_points])
            rx_max = max([p[0] for p in right_eye_points])
            ry_max = max([p[1] for p in right_eye_points])
            right_eye_crop = frame[ry_min:ry_max, rx_min:rx_max]

            # Display cropped images (Optional)
            if face_crop.size != 0:
                cv2.imshow("Face Crop", face_crop)
            if left_eye_crop.size != 0:
                cv2.imshow("Left Eye Crop", left_eye_crop)
            if right_eye_crop.size != 0:
                cv2.imshow("Right Eye Crop", right_eye_crop)

    # Display frame with landmarks
    cv2.imshow("Frame", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
