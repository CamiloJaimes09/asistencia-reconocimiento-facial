const preview = document.getElementById("cameraPreview");
const canvas = document.getElementById("captureCanvas");
const fotoData = document.getElementById("fotoData");
const startButton = document.getElementById("startCamera");
const takeButton = document.getElementById("takePhoto");
const statusText = document.getElementById("captureStatus");

let stream = null;

async function startCamera() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    preview.srcObject = stream;
    statusText.textContent = "Cámara activa. Centra el rostro y captura la referencia.";
  } catch (error) {
    statusText.textContent = "No se pudo acceder a la cámara. Puedes cargar una imagen desde archivo.";
  }
}

function takePhoto() {
  if (!preview.srcObject) {
    statusText.textContent = "Activa la cámara antes de capturar.";
    return;
  }

  const width = preview.videoWidth || 640;
  const height = preview.videoHeight || 480;
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d");
  context.drawImage(preview, 0, 0, width, height);
  fotoData.value = canvas.toDataURL("image/jpeg", 0.92);
  statusText.textContent = "Foto capturada y lista para guardar.";
}

if (startButton && takeButton) {
  startButton.addEventListener("click", startCamera);
  takeButton.addEventListener("click", takePhoto);
}

