const imageInput = document.getElementById("imageInput");
const cameraInput = document.getElementById("cameraInput");
const cameraBtn = document.getElementById("cameraBtn");
const analyzeBtn = document.getElementById("analyzeBtn");

const preview = document.getElementById("preview");
const result = document.getElementById("result");
const statusText = document.getElementById("status");

let selectedFile = null;
let previewUrl = null;

function selectImage(file) {
    if (!file) return;

    if (!file.type.startsWith("image/")) {
        statusText.textContent = "Please select an image.";
        return;
    }

    selectedFile = file;

    if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
    }

    previewUrl = URL.createObjectURL(file);
    preview.src = previewUrl;

    result.hidden = true;
    statusText.textContent = "Image ready for analysis.";
}

imageInput.addEventListener("change", function () {
    selectImage(this.files[0]);
});

cameraBtn.addEventListener("click", function () {
    cameraInput.click();
});

cameraInput.addEventListener("change", function () {
    selectImage(this.files[0]);
});

analyzeBtn.addEventListener("click", async function () {
    if (!selectedFile) {
        statusText.textContent = "Please select a leaf image.";
        return;
    }

    const formData = new FormData();
    formData.append("image", selectedFile);

    analyzeBtn.disabled = true;
    result.hidden = true;
    statusText.textContent = "Analyzing image...";

    try {
        const response = await fetch("/analyze", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Analysis failed.");
        }

        document.getElementById("plant").textContent =
            data.plant;

        document.getElementById("disease").textContent =
            data.disease;

        document.getElementById("affected").textContent =
            data.affected;

        document.getElementById("healthy").textContent =
            data.healthy;

        document.getElementById("severity").textContent =
            data.severity;

        document.getElementById("resultImage").src =
            "data:image/jpeg;base64," + data.image;

        const remediesList = document.getElementById("remedies");
        remediesList.replaceChildren();

        data.remedies.forEach(function (remedy) {
            const li = document.createElement("li");
            li.textContent = remedy;
            remediesList.appendChild(li);
        });

        document.getElementById("warning").textContent =
            data.warning;

        result.hidden = false;
        statusText.textContent = "Analysis completed.";

    } catch (error) {
        statusText.textContent = error.message;
    } finally {
        analyzeBtn.disabled = false;
    }
});