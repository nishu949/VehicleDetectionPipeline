# Real-Time Vehicle Analytics Pipeline

### Intelligent Vehicle Detection, Tracking, Classification and Traffic Analytics

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![React](https://img.shields.io/badge/Frontend-React-61DAFB)](https://react.dev/)
[![Node.js](https://img.shields.io/badge/Backend-Node.js-green)](https://nodejs.org/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-336791)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Containerization-Docker-2496ED)](https://www.docker.com/)
[![OpenCV](https://img.shields.io/badge/Computer%20Vision-OpenCV-red)](https://opencv.org/)

---

## 1. Project Overview

The **Real-Time Vehicle Analytics Pipeline** is a computer vision-based traffic monitoring and analytics system designed to detect, track, classify, and monitor vehicles from live video streams.

The system processes video from an RTSP stream, identifies vehicles using deep learning-based object detection, assigns tracking IDs, estimates vehicle colours, and detects vehicle movement across a predefined counting line.

Vehicle events are stored in a PostgreSQL database and made available through a Node.js analytics API. A React dashboard consumes this information and presents real-time traffic statistics, vehicle colour distribution, recent detection events, and historical analytics.

The project follows a modular architecture that separates video streaming, computer vision, data persistence, API services, and dashboard visualization.

### Key Objectives

- Process live video streams using RTSP.
- Detect different categories of vehicles.
- Track detected vehicles across consecutive frames.
- Estimate vehicle colours.
- Count vehicles crossing a predefined line.
- Store vehicle detection events in PostgreSQL.
- Provide real-time analytics through REST APIs.
- Display traffic statistics through an interactive React dashboard.
- Explore an NVIDIA DeepStream-based deployment architecture.

---

## 2. System Architecture

The project is organized into independent components to make development, testing, and future scaling easier.

```text
                  VIDEO SOURCE
                Camera / MP4 File
                       |
                       v
                FFMPEG PUBLISHER
                       |
                       v
                  MEDIAMTX
                 RTSP SERVER
                       |
              RTSP: localhost:8554
                       |
                       v
             VEHICLE DETECTION ENGINE
                 Python + YOLO
                       |
               +-------+-------+
               |       |       |
               v       v       v
             Object  Vehicle  Colour
             Detect  Tracking Estimation
               |       |       |
               +-------+-------+
                       |
                       v
               LINE CROSSING LOGIC
                       |
                       v
                  PostgreSQL
                       |
                       v
                Node.js API
                 Port 5000
                       |
                       v
                React Dashboard
                 Port 5173
```

### Component Responsibilities

| Component | Responsibility |
|---|---|
| FFmpeg | Publishes video files as RTSP streams |
| MediaMTX | Receives and distributes video streams |
| Python + YOLO | Detects vehicles in video frames |
| ByteTrack | Maintains vehicle identities across frames |
| Colour classifier | Estimates vehicle colour |
| Line counter | Identifies vehicle crossing events |
| PostgreSQL | Stores vehicle analytics |
| Node.js | Provides analytics REST API |
| React | Displays live and historical analytics |
| Docker | Runs MediaMTX and PostgreSQL services |

**Note:** The architecture also contains a DeepStream integration area for the NVIDIA-based processing approach. The locally verified CPU pipeline is documented separately from that intended GPU pipeline.

---

## 3. Technology Stack

### Computer Vision and Video Processing

- Python 3.12
- Ultralytics YOLO
- OpenCV
- ByteTrack tracking
- NumPy
- FFmpeg
- MediaMTX

### Backend and Database

- Node.js
- Express.js
- PostgreSQL
- psycopg2
- REST API
- SQL

### Frontend

- React.js
- JavaScript
- CSS
- Vite
- HLS.js

### Infrastructure and Development Tools

- Docker Desktop
- Docker Compose
- Windows 11
- Visual Studio Code
- Git and GitHub
- WSL2 Ubuntu

---

## 4. Core Features and Implementation

### 4.1 RTSP Video Streaming

MediaMTX is used as the RTSP streaming server.

An MP4 video is published using FFmpeg, allowing the detection engine to consume it as a live video stream.

Example:

```bash
ffmpeg -re -stream_loop -1 -i "videos/demo.mp4" -c:v libx264 -preset ultrafast -tune zerolatency -f rtsp -rtsp_transport tcp rtsp://localhost:8554/traffic
```

**Stream endpoints:**

- RTSP: `rtsp://localhost:8554/traffic`
- HLS: `http://localhost:8888/traffic/index.m3u8`

MediaMTX provides the streaming infrastructure independently of the computer vision processing engine.

### 4.2 Vehicle Detection

The detection engine uses a custom YOLO model to identify vehicle categories.

The custom model includes the following classes:

| Class ID | Vehicle Category |
|---|---|
| 0 | Pedestrian |
| 1 | Two-wheeler |
| 2 | Three-wheeler |
| 3 | Four-wheeler |

The detection pipeline processes incoming frames and identifies objects using bounding boxes and confidence scores.

The dashboard detection pipeline uses the custom model with vehicle classes 1, 2, and 3.

### 4.3 Vehicle Tracking

ByteTrack is used to maintain vehicle identities across consecutive video frames.

Instead of treating each frame as an independent detection, tracking associates detections with existing vehicle tracks.

This helps prevent the same vehicle from being counted repeatedly while it remains visible in the video.

### 4.4 Vehicle Colour Estimation

A custom colour estimation module uses OpenCV and HSV colour-space analysis.

The process includes:

1. Extracting the detected vehicle region.
2. Converting the image region into HSV colour space.
3. Analysing the dominant colour information.
4. Assigning an estimated colour label.

This is a rule-based colour estimation approach, not a separately trained neural-network colour classifier.

### 4.5 Vehicle Line Crossing

A virtual counting line is configured within the video frame.

The system monitors tracked vehicle positions and checks whether a vehicle crosses the predefined line.

When a crossing event is identified, the system records the vehicle ID, estimated colour, direction, and session information.

This event-based approach helps avoid counting the same tracked vehicle on every frame.

### 4.6 Database Integration

PostgreSQL is used for persistent storage of vehicle crossing events.

The primary table is `vehicle_events`.

```sql
CREATE TABLE IF NOT EXISTS vehicle_events (
    id SERIAL PRIMARY KEY,
    vehicle_id INTEGER NOT NULL,
    color VARCHAR(30),
    event_timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    direction VARCHAR(20)
);
```

An additional `session_id` column is used to associate events with individual detection sessions.

The effective table structure is:

| Column | Description |
|---|---|
| id | Unique event identifier |
| vehicle_id | Tracked vehicle identifier |
| color | Estimated vehicle colour |
| event_timestamp | Event date and time |
| direction | Crossing direction |
| session_id | Detection session identifier |

Python connects to PostgreSQL using `psycopg2`.

The insertion process uses parameterized SQL queries to store vehicle events safely.

### 4.7 Backend Analytics API

The Node.js backend provides analytics through:

`GET /api/analytics`

The API provides information including:

- Total recorded vehicle events.
- Vehicle colour distribution.
- Recent vehicle events.
- Current detection session.
- Current session statistics.
- Session-wise analytics.
- Historical event information.

The API supports session-based filtering through the `session_id` query parameter.

Example:

```text
http://localhost:5000/api/analytics
```

### 4.8 React Analytics Dashboard

The React dashboard provides a centralized interface for monitoring vehicle analytics.

Implemented dashboard features include:

- Live video playback using HLS.
- Vehicle event summary.
- Colour distribution.
- Current session analytics.
- Session selection.
- Recent vehicle events.
- Historical vehicle event records.
- Search functionality.
- Last-updated information.
- API error handling.

The dashboard periodically fetches analytics from the backend, using a five-second refresh interval.

---

## 5. Project Directory Structure

```text
VehicleAnalytics/
│
├── backend/
│   ├── package.json
│   ├── package-lock.json
│   └── server.js
│
├── database/
│   └── schema.sql
│
├── deepstream/
│   ├── main.py
│   └── models/
│       └── vehicle_detector/
│           └── yolov8s.onnx
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── local_vision/
│   ├── color_classifier.py
│   ├── database.py
│   ├── detect_vehicles.py
│   ├── line_counter.py
│   ├── sort_tracker.py
│   ├── vehicle_detection.py
│   ├── collect_frames.py
│   └── other supporting scripts
│
├── videos/
│   └── demo.mp4
│
├── docker-compose.yml
└── .gitignore
```

---

## 6. Challenges Faced and Solutions Implemented

During development, several environment, integration, and performance-related issues were encountered. The following table documents the problems and the approaches used to address them.

### Challenge 1: NVIDIA GPU Unavailability

**Problem:**

The development laptop uses an Intel Core i5-12450H processor with Intel UHD integrated graphics and does not have an NVIDIA GPU.

NVIDIA DeepStream and TensorRT GPU execution could therefore not be verified locally.

**Solution:**

- Developed and tested a separate CPU-based vehicle detection pipeline using Ultralytics YOLO and OpenCV.
- Used the CPU pipeline to demonstrate detection, tracking, colour estimation, line crossing, and database integration.
- Kept the DeepStream integration area separate for the intended NVIDIA deployment.

**Learning:**

Hardware requirements must be considered when selecting a computer vision deployment environment. A CPU implementation can support functional development, but it does not replace NVIDIA DeepStream execution.

### Challenge 2: RTSP Stream Configuration

**Problem:**

The detection application initially could not consume the RTSP stream when MediaMTX had not received a published stream.

RTSP requests could return a 404 response when the publisher was not running.

**Solution:**

- Used FFmpeg to publish the MP4 file continuously.
- Configured MediaMTX as the RTSP server.
- Kept the FFmpeg publisher running while testing the detection engine.
- Used the RTSP URL consistently across the processing components.

### Challenge 3: Multiple Video Consumers

**Problem:**

Running multiple detection scripts simultaneously could result in duplicate RTSP processing and repeated database events.

**Solution:**

Separated the standalone detection script from the Flask-based dashboard detection service.

The dashboard workflow uses `vehicle_detection.py` as its processing service. The standalone `detect_vehicles.py` is used for separate visual testing.

They should not be run simultaneously against the same stream when testing database event insertion.

### Challenge 4: PostgreSQL Connection Configuration

**Problem:**

The application needed a consistent connection between the Python detection service and the PostgreSQL database running in Docker.

**Solution:**

- Configured PostgreSQL through Docker Compose.
- Exposed the container database on host port `5433`.
- Used Python's `psycopg2` library.
- Moved database connection settings into environment variables.
- Added transaction rollback and connection cleanup handling.

### Challenge 5: Existing PostgreSQL Data and Schema Changes

**Problem:**

The project required session-based analytics after the initial event table had already been created.

**Solution:**

Added a `session_id` column to the existing table using an `ALTER TABLE` statement rather than recreating the database.

This preserved the existing event records while enabling session-wise analytics.

### Challenge 6: Vehicle Counting Accuracy

**Problem:**

Counting every detection frame would result in repeated counts for vehicles that remain visible across multiple frames.

**Solution:**

- Used tracking IDs to maintain vehicle identity.
- Introduced virtual line-crossing logic.
- Recorded crossing events rather than every detection frame.

### Challenge 7: Live Stream Performance

**Problem:**

CPU processing and multiple stream consumers could create processing delays and discarded frames.

**Solution:**

- Used FFmpeg's low-latency encoding settings.
- Used a separate processing thread for the Flask-based video service.
- Avoided running multiple detection pipelines simultaneously.
- Kept the video publisher and analytics services separate.

### Challenge 8: Git Repository Containing Another Git Repository

**Problem:**

Git reported an embedded repository warning when the `DeepStream-Yolo` directory was added inside the main project.

**Solution:**

Removed the nested repository from the main Git index using:

```bash
git rm --cached -r deepstream/DeepStream-Yolo
```

Added the directory to the root `.gitignore`.

This prevents the main repository from treating the nested project as an incomplete embedded repository.

### Challenge 9: Protecting Database Credentials

**Problem:**

Database credentials were initially present directly inside the Python connection code.

Uploading these credentials to a public repository would create a security risk.

**Solution:**

- Replaced the hardcoded password with environment-variable access.
- Used `os.getenv()` to retrieve database settings.
- Kept the actual `.env` file excluded through `.gitignore`.
- Used a private local configuration for database access.

### Challenge 10: Large Files and Unnecessary Dependencies

**Problem:**

The project contained model weights, virtual environments, caches, generated outputs, and dependency directories.

Uploading these files would unnecessarily increase repository size.

**Solution:**

Configured `.gitignore` to exclude:

- Python virtual environments.
- Node.js `node_modules`.
- Model weight files (`.pt`).
- Python caches.
- Local environment files.
- Generated detection outputs.
- Nested Git repositories.

The ONNX model and demo video were retained in the repository after checking their file sizes.

---

## 7. Installation and Setup

### Prerequisites

Install the following software:

- Python 3.12
- Node.js and npm
- Docker Desktop
- Git
- FFmpeg

PostgreSQL and MediaMTX are provided through Docker Compose.

### Step 1: Clone the Repository

```bash
git clone https://github.com/nishu949/VehicleDetectionPipeline.git
cd VehicleDetectionPipeline
```

### Step 2: Start Docker Services

```bash
docker compose up -d
```

This starts:

- MediaMTX RTSP server.
- PostgreSQL database.

### Step 3: Configure Python Environment

```bash
cd local_vision

python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the required Python dependencies:

```bash
pip install ultralytics opencv-python numpy psycopg2-binary python-dotenv flask flask-cors
```

Create a private `.env` file in `local_vision` containing:

```env
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=vehicle_analytics
DB_USER=vehicle_user
DB_PASSWORD=your_database_password
```

The actual password must match the PostgreSQL configuration.

Place the required custom YOLO model file `best.pt` inside `local_vision/`. Model weights are excluded from the Git repository.

### Step 4: Configure PostgreSQL

Create the database table using:

```bash
psql -h localhost -p 5433 -U vehicle_user -d vehicle_analytics -f database/schema.sql
```

Ensure that the `session_id` column exists in the final table schema.

### Step 5: Start Vehicle Detection

From the `local_vision` directory:

```bash
python vehicle_detection.py
```

This starts the vehicle processing service and Flask video endpoint.

### Step 6: Start Node.js Backend

Open another terminal:

```bash
cd backend
npm install
node server.js
```

The analytics API runs on:

```text
http://localhost:5000
```

### Step 7: Start React Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL shown in the terminal, typically:

```text
http://localhost:5173
```

### Step 8: Publish the Video Stream

Open another terminal and run:

```bash
ffmpeg -re -stream_loop -1 -i "videos/demo.mp4" -c:v libx264 -preset ultrafast -tune zerolatency -f rtsp -rtsp_transport tcp rtsp://localhost:8554/traffic
```

Keep this terminal running while testing the application.

---

## 8. Application Verification

The following components have been developed and tested through the local CPU-based workflow:

| Component | Implementation / verification |
|---|---|
| MediaMTX | Local RTSP streaming |
| FFmpeg | MP4-to-RTSP publishing |
| YOLO | Vehicle detection |
| ByteTrack | Vehicle tracking |
| OpenCV | Colour estimation and frame processing |
| Line counter | Vehicle crossing logic |
| PostgreSQL | Event persistence |
| Node.js | Analytics API |
| React | Dashboard and analytics visualization |
| HLS.js | Browser video playback |

The NVIDIA DeepStream GPU processing workflow has not been locally verified because the development machine does not have NVIDIA GPU hardware.

---

## 9. Current Limitations

1. Vehicle detection currently uses a CPU-based Ultralytics YOLO implementation for local testing.
2. NVIDIA DeepStream and TensorRT execution require a compatible NVIDIA GPU environment and have not been verified locally.
3. Vehicle colour is estimated through HSV-based image analysis and may be affected by lighting, shadows, and vehicle appearance.
4. Detection accuracy depends on the quality of the model, camera position, lighting, and video resolution.
5. The current demo uses a prerecorded video published as a live RTSP stream rather than a physical traffic camera.
6. Dashboard analytics depend on the availability of the Node.js API and PostgreSQL service.

---

## 10. Future Enhancements

The project can be extended through the following improvements:

- Deploy the DeepStream pipeline on an NVIDIA GPU-equipped system.
- Integrate a trained secondary vehicle colour classification model.
- Improve detection accuracy for crowded traffic scenes.
- Add vehicle type-wise analytics.
- Add configurable traffic counting zones.
- Introduce advanced historical analytics and date filters.
- Support multiple camera streams.
- Add user authentication and role-based dashboard access.
- Implement automated deployment and monitoring.
- Add performance metrics such as FPS, processing latency, and detection throughput.

---

## 11. Learning Outcomes

This project provided practical experience in:

- Real-time video streaming using RTSP.
- Computer vision and deep learning-based object detection.
- Multi-object tracking.
- Image processing and colour analysis.
- Event-based traffic counting.
- Python-to-PostgreSQL integration.
- REST API development using Node.js.
- React-based dashboard development.
- Containerized infrastructure using Docker.
- Git version control and repository management.
- Troubleshooting hardware, streaming, database, and integration issues.

---

## 12. Repository

**GitHub:**  
https://github.com/nishu949/VehicleDetectionPipeline

The repository contains the source code, database schema, Docker configuration, frontend, backend, computer vision scripts, ONNX model, and demo video.

---

## 13. Conclusion

The Real-Time Vehicle Analytics Pipeline demonstrates an end-to-end approach to building a computer vision-based traffic monitoring application.

By integrating video streaming, YOLO-based vehicle detection, object tracking, colour estimation, line-crossing logic, PostgreSQL persistence, REST API services, and a React dashboard, the project establishes a modular foundation for real-time traffic analytics.

The implementation also demonstrates practical problem-solving across hardware limitations, streaming configuration, database integration, performance optimization, and secure project management.

The architecture is designed to support future deployment on NVIDIA GPU infrastructure using DeepStream and further expansion into multi-camera traffic analytics.

---

**Project:** Real-Time Vehicle Analytics Pipeline  
**Category:** Computer Vision | AI | Full-Stack Development | Real-Time Analytics  
**Repository:** VehicleDetectionPipeline
