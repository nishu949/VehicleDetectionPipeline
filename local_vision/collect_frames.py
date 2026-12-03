
import cv2
import os

video_path = r"..\videos\demo.mp4"

output_folder = "auto_dataset/images/train"

os.makedirs(output_folder, exist_ok=True)

cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print("Unable to open video")
    exit()

fps = cap.get(cv2.CAP_PROP_FPS)

if fps <= 0:
    fps = 30

frame_interval = int(fps)  # Extract one frame per second

frame_count = 0
saved_count = 0

while True:
    ret, frame = cap.read()

    if not ret:
        break

    if frame_count % frame_interval == 0:
        filename = f"frame_{saved_count:04d}.jpg"
        filepath = os.path.join(output_folder, filename)

        cv2.imwrite(filepath, frame)
        saved_count += 1

    frame_count += 1

cap.release()

print("Frame collection completed!")
print("Total images saved:", saved_count)
