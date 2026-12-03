
import uuid
import cv2
from ultralytics import YOLO

from color_classifier import classify_color
from database import insert_vehicle_event


# Generate a unique session ID
SESSION_ID = str(uuid.uuid4())

print("Pipeline Session ID:", SESSION_ID)


# Load custom Indian traffic YOLO model
model = YOLO("best.pt")


# MediaMTX RTSP stream
rtsp_url = "rtsp://localhost:8554/traffic"

cap = cv2.VideoCapture(rtsp_url)

if not cap.isOpened():
    print("Unable to connect to RTSP stream")
    exit()


# Vehicle class IDs:
# 0 = Pedestrian
# 1 = 2-wheeler
# 2 = 3-wheeler
# 3 = 4-wheeler
vehicle_classes = [1, 2, 3]


# Store previous vehicle positions
previous_positions = {}

# Store vehicles already counted
counted_vehicles = set()

# Store estimated colour for each vehicle
vehicle_colors = {}

total_vehicles = 0


print("Vehicle Analytics Pipeline Started!")
print("Custom YOLO model, ByteTrack and colour classification active.")
print("2-wheeler, 3-wheeler and 4-wheeler detection active.")
print("Press Q to stop.")


try:
    while True:

        ret, frame = cap.read()

        if not ret:
            print("Unable to read RTSP frame")
            break

        height, width = frame.shape[:2]

        # Horizontal counting line
        line_y = height // 2

        # Run YOLO detection and ByteTrack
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

        # Draw counting line
        cv2.line(
            frame,
            (0, line_y),
            (width, line_y),
            (0, 255, 255),
            2
        )

        if result.boxes is not None and result.boxes.id is not None:

            boxes = result.boxes.xyxy.cpu().numpy()

            track_ids = (
                result.boxes.id.int().cpu().tolist()
            )

            # Get detected vehicle class IDs
            class_ids = (
                result.boxes.cls.int().cpu().tolist()
            )

            for box, track_id, class_id in zip(
                boxes, track_ids, class_ids
            ):

                # Get vehicle category
                vehicle_type = model.names[class_id]

                # Bounding box coordinates
                x1, y1, x2, y2 = map(int, box)

                # Keep coordinates inside the frame
                x1 = max(0, x1)
                y1 = max(0, y1)
                x2 = min(width, x2)
                y2 = min(height, y2)

                if x2 <= x1 or y2 <= y1:
                    continue

                # Crop vehicle
                vehicle_crop = frame[y1:y2, x1:x2]

                if vehicle_crop.size == 0:
                    continue

                # Estimate colour once per tracking ID
                if track_id not in vehicle_colors:

                    vehicle_colors[track_id] = classify_color(
                        vehicle_crop
                    )

                color = vehicle_colors[track_id]

                # Calculate vehicle centre
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                # Check line crossing
                if track_id in previous_positions:

                    previous_y = previous_positions[track_id]

                    crossed_down = (
                        previous_y < line_y
                        and center_y >= line_y
                    )

                    crossed_up = (
                        previous_y > line_y
                        and center_y <= line_y
                    )

                    if (
                        (crossed_down or crossed_up)
                        and track_id not in counted_vehicles
                    ):

                        direction = (
                            "Down" if crossed_down else "Up"
                        )

                        total_vehicles += 1
                        counted_vehicles.add(track_id)

                        print(
                            f"CROSSED | Vehicle ID: {track_id} | "
                            f"Type: {vehicle_type} | "
                            f"Colour: {color} | "
                            f"Direction: {direction} | "
                            f"Total: {total_vehicles}"
                        )

                        # Save crossing event to PostgreSQL
                        insert_vehicle_event(
                            track_id,
                            color,
                            direction,
                            SESSION_ID
                        )

                # Update vehicle position
                previous_positions[track_id] = center_y

                # Thin green bounding box
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                # Display ID, vehicle category and colour
                label = (
                    f"ID: {track_id} | "
                    f"{vehicle_type} | {color}"
                )

                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 0.55
                font_thickness = 2

                # Calculate label dimensions
                (text_width, text_height), baseline = cv2.getTextSize(
                    label,
                    font,
                    font_scale,
                    font_thickness
                )

                # Position label above the vehicle
                label_y = max(text_height + 10, y1)

                # Black background behind text
                cv2.rectangle(
                    frame,
                    (x1, label_y - text_height - 10),
                    (min(width - 1, x1 + text_width + 10), label_y + baseline - 4),
                    (0, 0, 0),
                    -1
                )

                # White text
                cv2.putText(
                    frame,
                    label,
                    (x1 + 5, label_y - 5),
                    font,
                    font_scale,
                    (255, 255, 255),
                    font_thickness,
                    cv2.LINE_AA
                )

        # Display total crossing count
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

finally:
    cap.release()
    cv2.destroyAllWindows()

    print("Final vehicle count:", total_vehicles)
    print("Vehicle Analytics Pipeline Stopped.")
