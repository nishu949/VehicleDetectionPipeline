
import cv2
from ultralytics import YOLO
from local_vision.color_classifier import detect_vehicle_color
from db_writer import save_vehicle_event
model = YOLO("yolo11n.pt")

rtsp_url = "rtsp://localhost:8554/traffic"
cap = cv2.VideoCapture(rtsp_url)

if not cap.isOpened():
    print("Unable to connect to RTSP stream")
    exit()

vehicle_classes = [2, 3, 5, 7]

previous_positions = {}
counted_vehicles = set()
vehicle_colors = {}

total_vehicles = 0

print("Vehicle detection, tracking and colour detection started!")
print("Press Q to stop.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Unable to read video frame")
        break

    height, width = frame.shape[:2]
    line_y = height // 2

    results = model.track(
        frame,
        persist=True,
        tracker="bytetrack.yaml",
        device="cpu",
        classes=vehicle_classes,
        conf=0.4,
        verbose=False
    )

    result = results[0]

    cv2.line(
        frame,
        (0, line_y),
        (width, line_y),
        (0, 255, 255),
        2
    )

    if result.boxes is not None and result.boxes.id is not None:

        boxes = result.boxes.xyxy.cpu().numpy()
        track_ids = result.boxes.id.int().cpu().tolist()

        for box, track_id in zip(boxes, track_ids):

            x1, y1, x2, y2 = map(int, box)

            # Keep coordinates inside the image
            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(width, x2)
            y2 = min(height, y2)

            # Crop the detected vehicle
            vehicle_crop = frame[y1:y2, x1:x2]
            cv2.imshow("Vehicle Colour Crop", vehicle_crop)

            # Estimate colour once per tracking ID
            if track_id not in vehicle_colors and vehicle_crop.size > 0:
                vehicle_colors[track_id] = detect_vehicle_color(
                    vehicle_crop
                )

            color = vehicle_colors.get(track_id, "Unknown")

            # Calculate vehicle centre
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2

            # Detect top-to-bottom line crossing
            if track_id in previous_positions:

                previous_y = previous_positions[track_id]

                if (
                    previous_y < line_y
                    and center_y >= line_y
                    and track_id not in counted_vehicles
                ):
                    total_vehicles += 1
                    counted_vehicles.add(track_id)

                    print(
                        f"Vehicle ID: {track_id}, "
                        f"Colour: {color}, "
                        f"Total: {total_vehicles}"
                    )
                    save_vehicle_event(track_id, color, "Down")

            previous_positions[track_id] = center_y

            # Draw bounding box
            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            # Display ID and colour
            cv2.putText(
                frame,
                f"ID: {track_id} | {color}",
                (x1, max(20, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    cv2.putText(
        frame,
        f"Total Vehicles: {total_vehicles}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 0, 255),
        2
    )

    cv2.imshow("Vehicle Analytics", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

print("Final vehicle count:", total_vehicles)
print("Vehicle analytics stopped.")
