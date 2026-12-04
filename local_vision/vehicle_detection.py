
import cv2
import uuid
import threading
import time

from ultralytics import YOLO
from flask import Flask, Response
from flask_cors import CORS

from color_classifier import classify_color
from database import insert_vehicle_event


# --------------------------------------------------
# Flask application
# --------------------------------------------------

app = Flask(__name__)
CORS(app)

output_frame = None
frame_lock = threading.Lock()


# --------------------------------------------------
# Generate a unique ID for this pipeline run
# --------------------------------------------------

SESSION_ID = str(uuid.uuid4())

print("Pipeline Session ID:", SESSION_ID)


# --------------------------------------------------
# YOLO model and RTSP configuration
# --------------------------------------------------

# Load custom Indian traffic model
model = YOLO("yolov8m.pt")
print("MODEL CLASSES:", model.names)
rtsp_url = "rtsp://localhost:8554/traffic"


vehicle_classes = [2, 3, 5, 7]


# --------------------------------------------------
# Vehicle tracking information
# --------------------------------------------------

previous_positions = {}
vehicle_sides = {}
counted_vehicles = set()
vehicle_colors = {}

total_vehicles = 0

LINE_MARGIN = 12


# --------------------------------------------------
# Video processing
# --------------------------------------------------

def process_video():

    global output_frame, total_vehicles

    cap = cv2.VideoCapture(rtsp_url)

    if not cap.isOpened():
        print("Unable to connect to RTSP stream")
        return

    print("Vehicle Analytics Pipeline Started!")
    print("Custom Indian traffic YOLO model active.")
    print("ByteTrack and colour classification active.")
    print("Car, Bus, Motorcycle and Truck detection active.")
    print("Duplicate-resistant line crossing enabled.")
    print("Session ID:", SESSION_ID)

    try:

        while True:

            ret, frame = cap.read()

            if not ret:
                print("Unable to read RTSP frame")
                time.sleep(0.5)
                continue

            height, width = frame.shape[:2]

            # Horizontal counting line
            line_y = height // 2

            # --------------------------------------------------
            # YOLO detection and ByteTrack
            # --------------------------------------------------

            results = model.track(
                frame,
                persist=True,
                tracker="bytetrack.yaml",
                device="cpu",
                classes=vehicle_classes,
                conf=0.2,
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

            # Draw safety zone
            cv2.line(
                frame,
                (0, line_y - LINE_MARGIN),
                (width, line_y - LINE_MARGIN),
                (255, 165, 0),
                1
            )

            cv2.line(
                frame,
                (0, line_y + LINE_MARGIN),
                (width, line_y + LINE_MARGIN),
                (255, 165, 0),
                1
            )

            # --------------------------------------------------
            # Process detected vehicles
            # --------------------------------------------------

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

                    # Get vehicle category from custom model
                    vehicle_type = model.names[class_id]

                    x1, y1, x2, y2 = map(int, box)

                    # Keep coordinates inside frame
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

                    # --------------------------------------------------
                    # Vehicle colour classification
                    # --------------------------------------------------

                    if track_id not in vehicle_colors:

                        vehicle_colors[track_id] = classify_color(
                            vehicle_crop
                        )

                    color = vehicle_colors[track_id]

                    # Calculate vehicle centre
                    center_y = (y1 + y2) // 2

                    # --------------------------------------------------
                    # Reliable line-crossing detection
                    # --------------------------------------------------

                    if track_id not in vehicle_sides:

                        if center_y < line_y - LINE_MARGIN:
                            vehicle_sides[track_id] = "Up"

                        elif center_y > line_y + LINE_MARGIN:
                            vehicle_sides[track_id] = "Down"

                    else:

                        current_side = vehicle_sides[track_id]

                        crossed = (
                            (
                                current_side == "Up"
                                and center_y > line_y + LINE_MARGIN
                            )
                            or
                            (
                                current_side == "Down"
                                and center_y < line_y - LINE_MARGIN
                            )
                        )

                        if (
                            crossed
                            and track_id not in counted_vehicles
                        ):

                            direction = (
                                "Down"
                                if current_side == "Up"
                                else "Up"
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

                            # Save event with pipeline session ID
                            insert_vehicle_event(
                                track_id,
                                vehicle_type,
                                color,
                                direction,
                                SESSION_ID
                            )

                        # Update side after confirmed crossing
                        if crossed:

                            vehicle_sides[track_id] = (
                                "Down"
                                if current_side == "Up"
                                else "Up"
                            )

                    previous_positions[track_id] = center_y

                    # --------------------------------------------------
                    # Draw vehicle bounding box and label
                    # --------------------------------------------------

                    # Thin green bounding box
                    cv2.rectangle(
                        frame,
                        (x1, y1),
                        (x2, y2),
                        (0, 255, 0),
                        1
                    )

                    # Display ID, vehicle category and colour
                    label = (
                        f"ID: {track_id} | "
                        f"{vehicle_type} | {color}"
                    )

                    font = cv2.FONT_HERSHEY_SIMPLEX
                    font_scale = 0.5
                    thickness = 1

                    (text_width, text_height), baseline = cv2.getTextSize(
                        label,
                        font,
                        font_scale,
                        thickness
                    )

                    # Keep label background inside the frame
                    label_y = max(y1, text_height + 10)

                    # Black background behind label
                    cv2.rectangle(
                        frame,
                        (x1, label_y - text_height - 8),
                        (min(width - 1, x1 + text_width + 6), label_y),
                        (0, 0, 0),
                        -1
                    )

                    # White label text
                    cv2.putText(
                        frame,
                        label,
                        (x1 + 3, label_y - 5),
                        font,
                        font_scale,
                        (255, 255, 255),
                        thickness
                    )

            # --------------------------------------------------
            # Display total vehicle count
            # --------------------------------------------------

            cv2.putText(
                frame,
                f"Total Vehicles: {total_vehicles}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 0, 255),
                2
            )

            # --------------------------------------------------
            # Encode frame for React dashboard
            # --------------------------------------------------

            ret, buffer = cv2.imencode(".jpg", frame)

            if ret:

                with frame_lock:
                    output_frame = buffer.tobytes()

            time.sleep(0.03)

    except Exception as error:

        print("Video processing error:", error)

    finally:

        cap.release()

        print("Vehicle Analytics Pipeline Stopped.")


# --------------------------------------------------
# Flask video generator
# --------------------------------------------------

def generate_frames():

    global output_frame

    while True:

        with frame_lock:
            frame = output_frame

        if frame is not None:

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + frame
                + b"\r\n"
            )

        time.sleep(0.03)


# --------------------------------------------------
# React dashboard video endpoint
# --------------------------------------------------

@app.route("/video_feed")
def video_feed():

    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


# --------------------------------------------------
# Start application
# --------------------------------------------------

if __name__ == "__main__":

    processing_thread = threading.Thread(
        target=process_video,
        daemon=True
    )

    processing_thread.start()

    print(
        "Streaming annotated video at "
        "http://localhost:5001/video_feed"
    )

    app.run(
        host="0.0.0.0",
        port=5001,
        threaded=True
    )
