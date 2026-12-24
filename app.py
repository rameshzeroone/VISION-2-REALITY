from flask import Flask, render_template, request, jsonify
import cv2
import numpy as np
import base64

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    if "image" not in request.files:
        return jsonify({"error": "Please upload an image."}), 400

    file = request.files["image"]

    image_bytes = np.frombuffer(file.read(), np.uint8)
    image = cv2.imdecode(image_bytes, cv2.IMREAD_COLOR)

    if image is None:
        return jsonify({"error": "Invalid image."}), 400

    # Resize large images
    height, width = image.shape[:2]
    scale = min(1.0, 800 / max(height, width))

    if scale < 1:
        image = cv2.resize(
            image, None, fx=scale, fy=scale
        )

    # Convert to HSV color space
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Basic green leaf tissue detection
    green_mask = cv2.inRange(
        hsv,
        np.array([35, 35, 35]),
        np.array([85, 255, 255])
    )

    # Detect yellow and brown regions
    yellow_mask = cv2.inRange(
        hsv,
        np.array([15, 40, 35]),
        np.array([34, 255, 255])
    )

    brown_mask = cv2.inRange(
        hsv,
        np.array([5, 40, 20]),
        np.array([20, 255, 200])
    )

    affected_mask = cv2.bitwise_or(
        yellow_mask, brown_mask
    )

    # Approximate leaf tissue from color ranges
    leaf_mask = cv2.bitwise_or(
        green_mask, affected_mask
    )

    kernel = np.ones((3, 3), np.uint8)

    leaf_mask = cv2.morphologyEx(
        leaf_mask, cv2.MORPH_OPEN, kernel
    )

    affected_mask = cv2.bitwise_and(
        affected_mask, leaf_mask
    )

    total_pixels = cv2.countNonZero(leaf_mask)

    if total_pixels < 100:
        return jsonify({
            "error": "Could not detect enough leaf-colored tissue. "
                     "Try a clear photo against a plain background."
        }), 400

    affected_pixels = cv2.countNonZero(affected_mask)

    affected_percentage = round(
        affected_pixels / total_pixels * 100, 2
    )

    healthy_percentage = round(
        100 - affected_percentage, 2
    )

    # Highlight suspected damaged areas in red
    result = image.copy()
    red_overlay = image.copy()
    red_overlay[affected_mask > 0] = (0, 0, 255)

    blended = cv2.addWeighted(
        image, 0.55, red_overlay, 0.45, 0
    )

    result[affected_mask > 0] = blended[affected_mask > 0]

    # Convert result image to base64
    success, buffer = cv2.imencode(".jpg", result)

    if not success:
        return jsonify({"error": "Image processing failed."}), 500

    encoded_image = base64.b64encode(
        buffer.tobytes()
    ).decode("utf-8")

    if affected_percentage < 10:
        severity = "Low color-based damage estimate"
    elif affected_percentage < 30:
        severity = "Moderate color-based damage estimate"
    else:
        severity = "High color-based damage estimate"

    remedies = [
        "Inspect both sides of the leaf for spots, pests and lesions.",
        "Avoid unnecessary overhead watering.",
        "Improve airflow around the plant.",
        "Remove severely damaged leaves if appropriate.",
        "Confirm the disease before applying any pesticide."
    ]

    return jsonify({
        "plant": "Not identified yet",
        "disease": "Not diagnosed yet",
        "affected": affected_percentage,
        "healthy": healthy_percentage,
        "severity": severity,
        "remedies": remedies,
        "image": encoded_image,
        "warning": (
            "Experimental color analysis only. "
            "Yellow or brown areas are not always disease."
        )
    })


if __name__ == "__main__":
    app.run(debug=True)