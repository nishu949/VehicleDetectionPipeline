
import sys
from pathlib import Path

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib


# --------------------------------------------------
# Project paths and RTSP source
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"

RTSP_URL = "rtsp://localhost:8554/traffic"

PRIMARY_CONFIG = CONFIG_DIR / "config_infer_primary.txt"
TRACKER_CONFIG = CONFIG_DIR / "config_tracker.yml"
SECONDARY_CONFIG = CONFIG_DIR / "config_infer_secondary.txt"
ANALYTICS_CONFIG = CONFIG_DIR / "config_analytics.txt"

# This library path may need to change depending on
# the DeepStream version and installation on the NVIDIA machine.
TRACKER_LIBRARY = (
    "/opt/nvidia/deepstream/deepstream/lib/"
    "libnvds_nvmultiobjecttracker.so"
)


# --------------------------------------------------
# Helper: create a GStreamer element
# --------------------------------------------------

def create_element(factory_name, element_name):
    element = Gst.ElementFactory.make(factory_name, element_name)

    if not element:
        print(f"Could not create element: {factory_name}")
        sys.exit(1)

    return element


# --------------------------------------------------
# Link the video decoder to nvstreammux
# --------------------------------------------------

def on_decoder_pad_added(decoder, pad, stream_mux):
    caps = pad.get_current_caps()

    if not caps:
        caps = pad.query_caps(None)

    if not caps or caps.get_size() == 0:
        return

    media_type = caps.get_structure(0).get_name()

    if not media_type.startswith("video/"):
        return

    mux_sink_pad = stream_mux.request_pad_simple("sink_0")

    if not mux_sink_pad:
        print("Could not get nvstreammux sink pad")
        return

    result = pad.link(mux_sink_pad)

    if result != Gst.PadLinkReturn.OK:
        print(f"Could not link decoder to streammux: {result}")
    else:
        print("Video decoder connected to nvstreammux")


# --------------------------------------------------
# Build the DeepStream pipeline
# --------------------------------------------------

def build_pipeline():

    pipeline = Gst.Pipeline.new("vehicle-analytics-pipeline")

    if not pipeline:
        print("Could not create pipeline")
        sys.exit(1)

    # 1. Read and decode the RTSP stream
    source = create_element("uridecodebin", "video-source")
    source.set_property("uri", RTSP_URL)

    # 2. Combine video frames into batches
    stream_mux = create_element("nvstreammux", "stream-mux")
    stream_mux.set_property("batch-size", 1)
    stream_mux.set_property("width", 1280)
    stream_mux.set_property("height", 720)
    stream_mux.set_property("batched-push-timeout", 40000)
    stream_mux.set_property("live-source", 1)

    # 3. Primary vehicle detector
    primary_detector = create_element("nvinfer", "primary-detector")
    primary_detector.set_property(
        "config-file-path", str(PRIMARY_CONFIG)
    )

    # 4. Vehicle tracker
    tracker = create_element("nvtracker", "vehicle-tracker")
    tracker.set_property("ll-lib-file", TRACKER_LIBRARY)
    tracker.set_property(
        "ll-config-file", str(TRACKER_CONFIG)
    )
    tracker.set_property("tracker-width", 640)
    tracker.set_property("tracker-height", 384)

    # 5. Secondary vehicle colour classifier
    secondary_classifier = create_element(
        "nvinfer", "secondary-colour-classifier"
    )
    secondary_classifier.set_property(
        "config-file-path", str(SECONDARY_CONFIG)
    )

    # 6. Line-crossing analytics
    analytics = create_element("nvdsanalytics", "vehicle-analytics")
    analytics.set_property(
        "config-file", str(ANALYTICS_CONFIG)
    )

    # 7. Temporary output sink.
    # This lets us build the processing pipeline without
    # requiring a video display window.
    sink = create_element("fakesink", "pipeline-output")
    sink.set_property("sync", False)

    elements = [
        source,
        stream_mux,
        primary_detector,
        tracker,
        secondary_classifier,
        analytics,
        sink
    ]

    for element in elements:
        pipeline.add(element)

    # Connect the decoder's video output dynamically
    source.connect(
        "pad-added",
        on_decoder_pad_added,
        stream_mux
    )

    # Link the DeepStream processing elements
    processing_elements = [
        stream_mux,
        primary_detector,
        tracker,
        secondary_classifier,
        analytics,
        sink
    ]

    for index in range(len(processing_elements) - 1):
        if not processing_elements[index].link(
            processing_elements[index + 1]
        ):
            print(
                "Could not link:",
                processing_elements[index].get_name(),
                "to",
                processing_elements[index + 1].get_name()
            )
            sys.exit(1)

    return pipeline


# --------------------------------------------------
# Handle pipeline messages
# --------------------------------------------------

def on_bus_message(bus, message, loop):

    message_type = message.type

    if message_type == Gst.MessageType.EOS:
        print("End of video stream")
        loop.quit()

    elif message_type == Gst.MessageType.ERROR:
        error, debug_info = message.parse_error()
        print("Pipeline error:", error)
        print("Debug information:", debug_info)
        loop.quit()


# --------------------------------------------------
# Main program
# --------------------------------------------------

def main():

    Gst.init(None)

    # Check that configuration files exist
    required_configs = [
        PRIMARY_CONFIG,
        TRACKER_CONFIG,
        SECONDARY_CONFIG,
        ANALYTICS_CONFIG
    ]

    for config_file in required_configs:
        if not config_file.exists():
            print(f"Configuration file not found: {config_file}")
            print("We will create these files in the next steps.")
            return

    pipeline = build_pipeline()

    loop = GLib.MainLoop()

    bus = pipeline.get_bus()
    bus.add_signal_watch()
    bus.connect("message", on_bus_message, loop)

    print("Starting DeepStream vehicle analytics pipeline...")

    pipeline.set_state(Gst.State.PLAYING)

    try:
        loop.run()
    except KeyboardInterrupt:
        print("Stopping pipeline...")

    pipeline.set_state(Gst.State.NULL)
    print("Pipeline stopped")


if __name__ == "__main__":
    main()
