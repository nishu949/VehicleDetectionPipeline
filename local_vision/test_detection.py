
from ultralytics import YOLO

# Load the downloaded model
model = YOLO("yolo11n.pt")

# Detect vehicles using CPU
results = model.predict(
    source="https://ultralytics.com/images/bus.jpg",
    device="cpu",
    conf=0.4,
    save=True
)

# Display detected objects
for result in results:
    for box in result.boxes:
        class_id = int(box.cls[0])
        class_name = model.names[class_id]
        confidence = float(box.conf[0])

        print(
            f"Detected: {class_name}, "
            f"Confidence: {confidence:.2f}"
        )

print("Detection test completed!")
