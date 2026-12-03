
import numpy as np
from filterpy.kalman import KalmanFilter
from scipy.optimize import linear_sum_assignment


def calculate_iou(box1, box2):
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)

    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])

    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0


class SortTracker:

    def __init__(self, max_age=10, min_hits=2, iou_threshold=0.3):
        self.trackers = []
        self.next_id = 1
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold

    def update(self, detections):

        # Predict existing vehicle positions
        predictions = []

        for tracker in self.trackers:
            tracker["box"] = tracker["box"] + tracker["velocity"]
            tracker["age"] += 1
            predictions.append(tracker["box"].copy())

        # Match detections with existing tracks
        matched = []
        unmatched_detections = list(range(len(detections)))
        unmatched_trackers = list(range(len(predictions)))

        if predictions and detections:
            iou_matrix = np.zeros((len(predictions), len(detections)))

            for i, pred in enumerate(predictions):
                for j, detection in enumerate(detections):
                    iou_matrix[i, j] = calculate_iou(pred, detection[:4])

            rows, cols = linear_sum_assignment(-iou_matrix)

            for row, col in zip(rows, cols):
                if iou_matrix[row, col] >= self.iou_threshold:
                    matched.append((row, col))

            matched_tracks = [m[0] for m in matched]
            matched_dets = [m[1] for m in matched]

            unmatched_trackers = [
                i for i in unmatched_trackers if i not in matched_tracks
            ]

            unmatched_detections = [
                i for i in unmatched_detections if i not in matched_dets
            ]

        # Update matched tracks
        for tracker_index, detection_index in matched:
            tracker = self.trackers[tracker_index]
            new_box = np.array(detections[detection_index][:4], dtype=float)

            tracker["velocity"] = new_box - tracker["box"]
            tracker["box"] = new_box
            tracker["hits"] += 1
            tracker["age"] = 0

        # Create new tracks
        for index in unmatched_detections:
            box = np.array(detections[index][:4], dtype=float)

            self.trackers.append({
                "id": self.next_id,
                "box": box,
                "velocity": np.zeros(4),
                "hits": 1,
                "age": 0
            })

            self.next_id += 1

        # Remove old tracks
        self.trackers = [
            t for t in self.trackers
            if t["age"] <= self.max_age
        ]

        # Return active tracked vehicles
        output = []

        for tracker in self.trackers:
            if tracker["hits"] >= self.min_hits:
                output.append({
                    "id": tracker["id"],
                    "box": tracker["box"].astype(int).tolist()
                })

        return output
