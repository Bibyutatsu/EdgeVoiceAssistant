# 🇮🇳 Indic Voice Assistant

An offline, on-device bilingual voice assistant designed to run on constrained edge devices like the Raspberry Pi 4/5. It supports spoken Hindi (हिन्दी) and Bengali (বাংলা) queries, transcribing speech to text, generating answers via a local LLM, and playing the synthesized speech response.

---

## 🚀 Features

*   **100% Offline & Private:** No cloud APIs (OpenAI, Google, etc.). All voice data and processing remain completely local.
*   **Highly Optimized:** Tailored to run sequentially on 4GB-8GB RAM constraints.
*   **Bilingual Capability:** Detects, processes, and speaks in Hindi and Bengali.
*   **Modular Architecture:** Uses highly efficient, industry-standard C/C++ engines wrapped in a lightweight FastAPI service.

---

## 🛠️ System Architecture

```mermaid
graph TD
    A[🎤 User Speech / Mic] -->|WAV file| B(FastAPI Server)
    B -->|Whisper.cpp Tiny| C[📝 Speech-to-Text STT]
    C -->|Transcribed Text| D[🧠 LLM Inference: Sarvam 2B Q4 GGUF]
    D -->|Response Text| E[🔊 Text-to-Speech TTS]
    E -->|Piper / eSpeak-NG| F[🎵 Output Audio / Speaker]
```

### Software Stack Decisions
1.  **STT:** `whisper.cpp` (multilingual tiny model, ~75MB) chosen for minimal RAM overhead (~273MB) and native execution.
2.  **LLM:** `llama-server` (llama.cpp) running `Sarvam 2B` (Q4_K_M GGUF, ~1.3GB) optimized for 10 Indian languages.
3.  **TTS:**
    *   **Hindi:** `Piper TTS` (neural voice `hi_IN-priyamvada-medium`, ~60MB) for natural sound.
    *   **Bengali:** `eSpeak NG` (fast, lightweight text-to-speech) as an offline alternative.

---

## 📁 Repository Structure

```
.
├── Dockerfile                  # Builds the base container with whisper.cpp, llama.cpp, and Piper TTS
├── docker-compose.yml          # Local amd64/x86_64 prototyping compose file
├── docker-compose-pi5.yml      # Optimized docker-compose configuration for Raspberry Pi 5
├── download_models.ps1         # PowerShell script to download models from Hugging Face
├── IMPLEMENTATION_PLAN.md      # Detailed system specifications and deployment notes
├── app/                        # FastAPI orchestrator server code
│   ├── api.py                  # API endpoints for /transcribe, /chat, and /speak
│   ├── speak.py                # Wrapper helper invoking Piper TTS or eSpeak NG
│   └── requirements.txt        # Container python requirements
└── client/                     # Local microphone input / speaker output client
    └── client.py               # Main terminal application for testing the voice assistant loop
```

---

## 📥 Setup & Installation

### Step 1: Download Models
Before launching the service, you need to download the required models. 

On Windows, run the helper script in PowerShell:
```powershell
./download_models.ps1
```

If you are on Linux or want to download manually, fetch these files and place them in the `./models/` directory:
*   **Sarvam 2B (LLM):** `sarvam-2b-v0.5.Q4_K_M.gguf` (from `QuantFactory/sarvam-2b-v0.5-GGUF` on Hugging Face)
*   **Whisper Tiny (STT):** `ggml-tiny.bin` (from `ggerganov/whisper.cpp` on Hugging Face)
*   **Piper Hindi Voice (TTS):** `hi_IN-priyamvada-medium.onnx` & `hi_IN-priyamvada-medium.onnx.json` (from `rhasspy/piper-voices` on Hugging Face)

---

### Step 2: Run the Backend Services (Docker)

To prototype locally or run the server in a containerized environment, run:

```bash
# Build and start the container
docker compose up --build
```
This starts the backend API on port `9000`. You can check the service health by visiting `http://localhost:9000/health`.

For **Raspberry Pi 5**, run:
```bash
docker compose -f docker-compose-pi5.yml up --build
```

---

### Step 3: Run the Client Application

The client handles recording audio from your microphone, sending it to the FastAPI backend, and playing back the response.

1. Install client dependencies on your host machine:
   ```bash
   pip install sounddevice numpy requests scipy
   ```
2. Run the client:
   ```bash
   python client/client.py
   ```
3. Press **ENTER**, speak your query, and listen to the reply! (You can toggle between languages by changing the `LANG` variable to `"hi"` or `"bn"` in `client/client.py`).

---

## 📈 Raspberry Pi 4/5 Deployment Notes

To run bare-metal on Raspberry Pi OS (64-bit Lite):

1. **System Dependencies:**
   ```bash
   sudo apt update && sudo apt upgrade -y
   sudo apt install -y build-essential cmake git wget curl python3 python3-pip espeak-ng libsndfile1 ffmpeg
   ```
2. **Build Engines From Source:**
   * Build `whisper.cpp` to get `whisper-cli`.
   * Build `llama.cpp` to get `llama-server`.
3. **Configure systemd Service:**
   Set up `start.sh` or configure a systemd service to launch the FastAPI app and llama-server sequentially at boot.

*Refer to [IMPLEMENTATION_PLAN.md](file:///d:/Work/GitHub/EdgeVoiceAssistant/IMPLEMENTATION_PLAN.md) for step-by-step production setup details and optimization flags.*