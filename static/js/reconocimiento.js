const statusNode = document.getElementById("recognitionStatus");
const capturedImg = document.getElementById("capturedPhoto"); // <img id="capturedPhoto">

async function refreshRecognitionStatus() {
    if (!statusNode || !window.RECOGNITION_STATUS_URL) return;

      try {
        const response = await fetch(window.RECOGNITION_STATUS_URL, { cache: "no-store" });
        const data = await response.json();

        statusNode.className = data.clase || "recognition-warn";
        // Show success message when attendance is registered
        const successMsg = document.getElementById('successMessage');
        if (data.clase === 'recognition-ok' && (data.mensaje || '').startsWith('Asistencia registrada')) {
            if (successMsg) successMsg.style.display = 'block';
        } else {
            if (successMsg) successMsg.style.display = 'none';
        }
        statusNode.textContent = data.mensaje || "Esperando detección facial";


      } catch (error) {
        statusNode.className = "recognition-err";
        statusNode.textContent = "No se pudo leer el estado del reconocimiento";
      }
    }

refreshRecognitionStatus();
setInterval(refreshRecognitionStatus, 1500);




