# 🇮🇳 Indic Voice Assistant — Implementation Plan
### Offline Hindi & Bengali AI Voice Assistant on Raspberry Pi 4

> **Version:** 1.0  
> **Target Hardware:** Raspberry Pi 4 Model B (4GB RAM)  
> **Target Languages:** Hindi (हिन्दी) & Bengali (বাংলা)  
> **Constraint:** 100% offline, no cloud APIs, fully on-device

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Why We Are Building This](#2-why-we-are-building-this)
3. [System Architecture](#3-system-architecture)
4. [Hardware Requirements](#4-hardware-requirements)
5. [Software Stack Decision](#5-software-stack-decision)
6. [Memory Budget](#6-memory-budget)
7. [Phase 0 — Environment Setup (Windows)](#7-phase-0--environment-setup-windows)
8. [Phase 1 — Docker Prototype on Windows](#8-phase-1--docker-prototype-on-windows)
9. [Phase 2 — Validation & Testing](#9-phase-2--validation--testing)
10. [Phase 3 — Pi 4 Production Deployment](#10-phase-3--pi-4-production-deployment)
11. [Phase 4 — Hardening & Optimisation](#11-phase-4--hardening--optimisation)
12. [File & Folder Structure](#12-file--folder-structure)
13. [Known Limitations & Honest Trade-offs](#13-known-limitations--honest-trade-offs)
14. [Upgrade Path](#14-upgrade-path)
15. [Reference — Commands Cheat Sheet](#15-reference--commands-cheat-sheet)

---

## 1. Project Overview

### What We Are Building

A **fully offline, on-device, bilingual voice assistant** that:

- Listens to spoken Hindi or Bengali via a USB/3.5mm microphone
- Transcribes speech to text entirely on the device (no cloud STT)
- Sends the transcribed query to a local large language model
- Generates a response in the same language
- Speaks the response aloud via a speaker using on-device TTS

The assistant runs on a **Raspberry Pi 4 Model B (4GB RAM)** as a self-contained edge device — no internet connection required at runtime.

### What This Is NOT

- Not a cloud-connected assistant (no OpenAI, Google, Sarvam API calls)
- Not a streaming real-time system (push-to-talk model, not always-on)
- Not a multi-user system (single-user, sequential query/response)
- Not a fine-tuned model (uses base Sarvam 2B with prompt engineering)

---

## 2. Why We Are Building This

### Core Motivation

- **Privacy:** Voice data never leaves the device
- **Offline operation:** Works in areas with no internet or unreliable connectivity
- **Language inclusion:** Serves Hindi and Bengali speakers who are underserved by English-first AI assistants
- **Edge AI learning:** Real-world project demonstrating LLM inference, STT, and TTS on constrained hardware
- **Zero recurring cost:** No API fees, no subscriptions

### Use Cases

| Use Case | Description |
|---|---|
| Home assistant | Ask questions, get answers in Hindi/Bengali |
| Information kiosk | Rural/community info access in local language |
| Accessibility tool | Voice-first interface for low-literacy users |
| Edge AI prototype | Proof-of-concept for Indic language AI at edge |
| Learning project | Hands-on with LLM inference, STT, TTS pipelines |

---

## 3. System Architecture

### Pipeline Overview

```
┌──────────────────────────────────────────────────────────────┐
│                   RASPBERRY PI 4 (4GB RAM)                   │
│                                                              │
│  🎤 Microphone                                               │
│       │                                                      │
│       ▼                                                      │
│  ┌─────────────────────────────────────────┐                 │
│  │  STAGE 1: Speech-to-Text (STT)          │                 │
│  │  Tool:  whisper.cpp (tiny model)        │                 │
│  │  Model: ggml-tiny.bin (75MB)            │                 │
│  │  Langs: Hindi ✅  Bengali ✅             │                 │
│  │  Speed: ~3–5 sec for 5sec audio         │                 │
│  └──────────────────┬──────────────────────┘                 │
│                     │ text string                            │
│                     ▼                                        │
│  ┌─────────────────────────────────────────┐                 │
│  │  STAGE 2: LLM Inference                 │                 │
│  │  Tool:  llama-server (llama.cpp)        │                 │
│  │  Model: Sarvam 2B Q4_K_M (1.3GB)       │                 │
│  │  Langs: 10 Indic langs incl Hi + Bn     │                 │
│  │  Speed: ~4–5 tokens/sec                 │                 │
│  └──────────────────┬──────────────────────┘                 │
│                     │ response text                          │
│                     ▼                                        │
│  ┌─────────────────────────────────────────┐                 │
│  │  STAGE 3: Text-to-Speech (TTS)          │                 │
│  │  Hindi:   Piper TTS (natural voice)     │                 │
│  │  Bengali: eSpeak NG  (robotic voice)    │                 │
│  │  Speed:   near real-time                │                 │
│  └──────────────────┬──────────────────────┘                 │
│                     │ WAV audio                              │
│                     ▼                                        │
│  🔊 Speaker                                                  │
│                                                              │
│  ┌─────────────────────────────────────────┐                 │
│  │  ORCHESTRATOR (Python)                  │                 │
│  │  pipeline.py — glues all 3 stages       │                 │
│  │  Runs as systemd service on boot        │                 │
│  └─────────────────────────────────────────┘                 │
└──────────────────────────────────────────────────────────────┘
```

### Service Architecture (Docker Prototype)

```
Windows HOST                        Docker Container (port 9000)
────────────                        ────────────────────────────
client.py
  │
  ├─ Record mic WAV
  │
  ├─── POST /transcribe ──────────► whisper-cli (Stage 1)
  │    (WAV file)                        │
  │◄── {"text": "..."} ─────────────────┘
  │
  ├─── POST /chat ────────────────► llama-server :8080 (Stage 2)
  │    (text + lang)                     │
  │◄── {"response": "..."} ─────────────┘
  │
  ├─── POST /speak ───────────────► piper/espeak (Stage 3)
  │    (text + lang)                     │
  │◄── WAV bytes ───────────────────────┘
  │
  └─ Play WAV on speaker
```

---

## 4. Hardware Requirements

### Core Hardware (Pi 4 Production)

| Component | Specification | Notes |
|---|---|---|
| Board | Raspberry Pi 4 Model B 4GB | Minimum viable; 8GB preferred |
| Storage | 32GB+ Class 10 microSD OR USB SSD | SSD strongly recommended for LLM loading speed |
| Microphone | USB microphone or 3.5mm mic | USB preferred for reliability |
| Speaker | 3.5mm speaker or USB speaker | Any 3.5mm output works |
| Power | Official Pi 4 USB-C PSU (3A) | Use official PSU to avoid throttling |
| Cooling | Heatsink + small fan | LLM inference generates sustained heat |
| Case | Any open-air or fan case | Avoid sealed cases without airflow |

### Development Hardware (Windows Prototype)

| Component | Minimum | Recommended |
|---|---|---|
| OS | Windows 10 64-bit | Windows 11 |
| RAM | 8GB | 16GB |
| CPU | Any modern x86_64 | Intel i5/Ryzen 5 or better |
| GPU | Not required | NVIDIA GPU (speeds up prototype only) |
| Disk | 10GB free | 20GB free (models + Docker layers) |
| Microphone | Any USB mic | Any working Windows mic |

### Storage Breakdown on Pi

```
microSD / SSD
├── Raspberry Pi OS (headless, 64-bit)     ~2.5 GB
├── Docker runtime (if using Docker)        ~1.5 GB
├── whisper.cpp binary + tiny model          ~200 MB
├── llama.cpp / llama-server binary          ~50 MB
├── Sarvam 2B Q4_K_M model                  ~1.3 GB
├── Piper TTS binary + Hindi voice           ~120 MB
├── eSpeak NG                                ~50 MB
├── Python + dependencies                    ~200 MB
└── OS swap + logs + headroom               ~500 MB
                                    TOTAL: ~6.5 GB minimum
```

Recommended: **32GB microSD** or **64GB USB SSD** (SSD gives 5–10× faster model load time).

---

## 5. Software Stack Decision

### Why Each Tool Was Chosen

#### STT: whisper.cpp (tiny multilingual model)

| Decision Factor | Reason |
|---|---|
| Supports Hindi + Bengali | Yes — 99 language multilingual model |
| Runs on ARM/Pi 4 | Yes — NEON SIMD optimised, ~273MB RAM |
| Offline | Yes — no network calls |
| Vosk (alternative) rejected | No Bengali model available |
| faster-whisper rejected | Requires Python runtime overhead on Pi |

#### LLM: Sarvam 2B (Q4_K_M GGUF) via llama-server

| Decision Factor | Reason |
|---|---|
| Indic language quality | Purpose-built for 10 Indian languages |
| Fits in 4GB RAM | Q4_K_M ~1.3GB — leaves room for STT + TTS |
| Open source | Apache 2.0 license |
| Ollama rejected for Pi | ~150–200MB Go runtime overhead — too costly on 4GB |
| llama-server chosen | Same engine, zero wrapper overhead, same REST API |

#### Hindi TTS: Piper TTS (hi_IN-deepika-medium)

| Decision Factor | Reason |
|---|---|
| Natural voice quality | Neural ONNX model, not rule-based |
| Pi 4 optimised | Explicitly designed for Raspberry Pi 4 real-time |
| Offline | Yes — ONNX model runs on CPU |
| Model size | ~60MB — lightweight |

#### Bengali TTS: eSpeak NG

| Decision Factor | Reason |
|---|---|
| Bengali support | Yes — `espeak-ng -v bn` |
| Pi 4 compatible | ~5MB, instant, CPU only |
| Voice quality | ⚠️ Robotic — no neural Bengali TTS fits Pi 4 4GB |
| Piper Bengali | Not available |
| svara-TTS | Too heavy for Pi 4 4GB |

> **Honest note:** Bengali TTS is the weakest link. eSpeak NG output is intelligible but robotic. This is the current state of offline neural Bengali TTS on constrained hardware.

#### Inference Runtime: llama.cpp (llama-server)

Chosen over Ollama for production Pi deployment:

| | Ollama | llama-server |
|---|---|---|
| Extra RAM | ~150–200MB (Go runtime) | 0 |
| Throughput penalty | −2–8% | Baseline |
| REST API | `/api/generate` | `/v1/chat/completions` |
| Model management | Automatic | Manual |
| Best for | Windows prototype | Pi production |

---

## 6. Memory Budget

### Pi 4 4GB RAM Allocation

```
Total RAM:                                    4096 MB
────────────────────────────────────────────────────
Raspberry Pi OS (headless, no desktop):       ~500 MB
Python orchestrator + libraries:              ~150 MB
whisper.cpp (tiny model loaded):              ~273 MB
llama-server (Sarvam 2B Q4_K_M):            ~1300 MB
Piper TTS (hi voice loaded):                  ~100 MB
eSpeak NG:                                     ~10 MB
KV cache (2048 context window):               ~200 MB
OS buffers, kernel, file cache:               ~300 MB
────────────────────────────────────────────────────
Total estimated:                             ~2833 MB
Headroom remaining:                         ~1263 MB ✅
```

> Components are NOT all loaded simultaneously. whisper.cpp runs, unloads, then llama-server generates, then TTS runs. This sequential pattern keeps peak RAM well within budget.

### Context Window Constraint

Keep `llama-server` context at **2048 tokens maximum** on 4GB. Larger context = larger KV cache = less headroom. For a voice assistant with short Q&A turns, 2048 is more than sufficient.

---

## 7. Phase 0 — Environment Setup (Windows)

**Goal:** Get all tools installed on Windows before writing any code.

### 0.1 — Install Prerequisites

```powershell
# 1. Python 3.11+
# Download from https://python.org → Add to PATH during install
python --version   # verify

# 2. Docker Desktop
# Download from https://docker.com/products/docker-desktop
# Install with WSL2 backend
docker --version   # verify

# 3. Git
# Download from https://git-scm.com
git --version      # verify

# 4. Enable QEMU for ARM64 emulation
docker run --privileged --rm tonistiigi/binfmt --install all

# 5. Windows audio Python deps (for client script)
pip install sounddevice numpy requests scipy
```

### 0.2 — Create Project Folder

```powershell
New-Item -ItemType Directory -Path "C:\indic-voice-assistant"
cd "C:\indic-voice-assistant"
New-Item -ItemType Directory -Path "models", "app", "client"
```

### 0.3 — Download Models

```powershell
cd "C:\indic-voice-assistant\models"

# Sarvam 2B Q4_K_M (~1.3GB) — LLM
pip install huggingface_hub
huggingface-cli download QuantFactory/sarvam-2b-v0.5-GGUF `
    sarvam-2b-v0.5.Q4_K_M.gguf --local-dir .

# Whisper tiny (~75MB) — STT
Invoke-WebRequest `
    "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.bin" `
    -OutFile "ggml-tiny.bin"

# Piper Hindi voice (~60MB) — TTS
Invoke-WebRequest `
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx" `
    -OutFile "hi_IN-priyamvada-medium.onnx"

Invoke-WebRequest `
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx.json" `
    -OutFile "hi_IN-priyamvada-medium.onnx.json"
```

**Checkpoint:** Verify files exist before continuing.
```powershell
ls C:\indic-voice-assistant\models\
# Should show: sarvam-2b-v0.5.Q4_K_M.gguf, ggml-tiny.bin,
#              hi_IN-priyamvada-medium.onnx, hi_IN-priyamvada-medium.onnx.json
```

---

## 8. Phase 1 — Docker Prototype on Windows

**Goal:** Full pipeline running in Docker, accessible from Windows client.

### 8.1 — File Creation Checklist

Create these files exactly as specified. The order matters for the build.

```
C:\indic-voice-assistant\
├── Dockerfile                  ← create first
├── docker-compose.yml          ← create second
├── app\
│   ├── start.sh               ← container startup script
│   ├── api.py                 ← FastAPI orchestrator
│   ├── speak.py               ← TTS helper
│   └── requirements.txt       ← Python deps
├── client\
│   └── client.py              ← Windows mic/speaker controller
└── models\                    ← already populated in Phase 0
    ├── sarvam-2b-v0.5.Q4_K_M.gguf
    ├── ggml-tiny.bin
    ├── hi_IN-priyamvada-medium.onnx
    └── hi_IN-priyamvada-medium.onnx.json
```

### 8.2 — Dockerfile

```dockerfile
FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive

# System dependencies
RUN apt-get update && apt-get install -y \
    build-essential cmake git wget curl \
    python3 python3-pip \
    espeak-ng espeak-ng-data \
    libsndfile1 ffmpeg libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Build whisper.cpp
WORKDIR /opt
RUN git clone --depth 1 https://github.com/ggml-org/whisper.cpp.git
WORKDIR /opt/whisper.cpp
RUN cmake -B build && \
    cmake --build build --config Release -j$(nproc) && \
    cp build/bin/whisper-cli /usr/local/bin/whisper-cli

# Build llama.cpp (llama-server)
WORKDIR /opt
RUN git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
WORKDIR /opt/llama.cpp
RUN cmake -B build && \
    cmake --build build --config Release -j$(nproc) && \
    cp build/bin/llama-server /usr/local/bin/llama-server

# Python dependencies
RUN pip3 install fastapi uvicorn python-multipart requests aiofiles piper-tts

# App
RUN mkdir -p /models /app /tmp/voice_assistant
WORKDIR /app
COPY app/ /app/
RUN chmod +x /app/start.sh

EXPOSE 9000

CMD ["/app/start.sh"]
```

### 8.3 — docker-compose.yml

```yaml
services:
  voice-assistant:
    build:
      context: .
    platform: linux/amd64     # change to linux/arm64 for Pi emulation test
    container_name: indic-voice
    ports:
      - "9000:9000"
    volumes:
      - ./models:/models
      - ./shared:/app/shared
    restart: unless-stopped
    environment:
      - PYTHONUNBUFFERED=1
    deploy:
      resources:
        limits:
          memory: 3G           # mirror Pi 4 4GB constraint
```

### 8.4 — app/start.sh

```bash
#!/bin/bash
set -e

echo "🤖 Starting llama-server..."
llama-server \
  -m /models/sarvam-2b-v0.5.Q4_K_M.gguf \
  --host 127.0.0.1 --port 8080 \
  -c 2048 -t $(nproc) --no-mmap --log-disable &

echo "⏳ Waiting for llama-server to load model..."
until curl -sf http://127.0.0.1:8080/health > /dev/null 2>&1; do
  sleep 2
done
echo "✅ llama-server ready"

echo "🌐 Starting API on :9000..."
uvicorn api:app --host 0.0.0.0 --port 9000
```

### 8.5 — app/speak.py

```python
#!/usr/bin/env python3
# Usage: python3 speak.py <lang> <output.wav> <text...>
import sys
import wave
import subprocess

if len(sys.argv) < 4:
    print("Usage: python3 speak.py <lang> <output.wav> <text...>")
    sys.exit(1)

lang     = sys.argv[1]
out_path = sys.argv[2]
text     = " ".join(sys.argv[3:])

if not text.strip():
    sys.exit(0)

if lang == "hi":
    from piper import PiperVoice
    voice = PiperVoice.load(
        "/models/hi_IN-priyamvada-medium.onnx",
        config_path="/models/hi_IN-priyamvada-medium.onnx.json"
    )
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(voice.config.sample_rate)
        for audio_bytes in voice.synthesize_stream_raw(text):
            wf.writeframes(audio_bytes)
else:
    subprocess.run(
        ["espeak-ng", "-v", "bn", "-w", out_path, text], check=True
    )
```

### 8.6 — app/api.py

```python
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import subprocess
import os
import requests
import uuid

app = FastAPI(title="Indic Voice Assistant")
TMP_DIR = "/tmp/voice_assistant"
os.makedirs(TMP_DIR, exist_ok=True)

# ── STT ───────────────────────────────────────────────────────
@app.post("/transcribe")
async def transcribe(audio: UploadFile = File(...), lang: str = "hi"):
    input_suffix = os.path.splitext(audio.filename)[1] or ".webm"
    input_file = os.path.join(TMP_DIR, f"in_{uuid.uuid4()}{input_suffix}")
    output_wav = os.path.join(TMP_DIR, f"out_{uuid.uuid4()}.wav")
    
    try:
        with open(input_file, "wb") as f:
            f.write(await audio.read())
            
        conv = subprocess.run(
            ["ffmpeg", "-y", "-i", input_file, "-ar", "16000", "-ac", "1", output_wav],
            capture_output=True, text=True, timeout=20
        )
        if conv.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Audio transcoding failed: {conv.stderr}")
            
        r = subprocess.run(
            ["whisper-cli", "-m", "/models/ggml-tiny.bin",
             "-l", lang, "-f", output_wav, "--no-timestamps", "-nt"],
            capture_output=True, text=True, timeout=60
        )
        if r.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Transcription failed: {r.stderr}")
            
        return {"text": r.stdout.strip()}
    finally:
        if os.path.exists(input_file):
            try: os.unlink(input_file)
            except: pass
        if os.path.exists(output_wav):
            try: os.unlink(output_wav)
            except: pass

# ── LLM ───────────────────────────────────────────────────────
class ChatReq(BaseModel):
    prompt: str
    lang: str = "hi"

@app.post("/chat")
async def chat(req: ChatReq):
    if req.lang == "hi":
        prompt_text = (
            "प्रश्न: भारत की राजधानी क्या है?\n"
            "उत्तर: भारत की राजधानी नई दिल्ली है।\n\n"
            f"प्रश्न: {req.prompt}\n"
            "उत्तर:"
        )
        stop_words = ["\n", "प्रश्न:", "उत्तर:"]
    else:
        prompt_text = (
            "প্রশ্ন: ভারতের राजधानी কি?\n"
            "উত্তর: ভারতের राजधानी হলো নয়াদিল্লি।\n\n"
            f"প্রশ্ন: {req.prompt}\n"
            "उत्तर:"
        )
        stop_words = ["\n", "প্রশ্ন:", "उत्तर:", "প্রশ্ন"]

    try:
        r = requests.post("http://127.0.0.1:8080/completion", json={
            "prompt": prompt_text,
            "stop": stop_words,
            "max_tokens": 80,
            "temperature": 0.1
        }, timeout=120)
        r.raise_for_status()
        response_text = r.json()["content"].strip()
        return {"response": response_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM request failed: {str(e)}")

# ── TTS ───────────────────────────────────────────────────────
class SpeakReq(BaseModel):
    text: str
    lang: str = "hi"

@app.post("/speak")
async def speak(req: SpeakReq, background_tasks: BackgroundTasks):
    out = os.path.join(TMP_DIR, f"speech_{uuid.uuid4()}.wav")
    try:
        r = subprocess.run(
            ["python3", "/app/speak.py", req.lang, out, req.text],
            capture_output=True, text=True, timeout=30
        )
        if r.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Speech synthesis script failed: {r.stderr}")
        
        if not os.path.exists(out) or os.path.getsize(out) == 0:
            raise HTTPException(status_code=500, detail="Generated audio file is empty or missing.")
            
        background_tasks.add_task(os.unlink, out)
        return FileResponse(out, media_type="audio/wav", filename="response.wav")
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Speech synthesis failed: {str(e)}")

# ── Health ────────────────────────────────────────────────────
@app.get("/health")
def health():
    try:
        ok = requests.get("http://127.0.0.1:8080/health", timeout=3).ok
    except:
        ok = False
    return {"api": "ok", "llm": "ok" if ok else "loading", "stt": "ok", "tts": "ok"}

STATIC_DIR = "/app/static"
if os.path.exists(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
```

### 8.7 — client/client.py (Windows)

```python
import sounddevice as sd
import numpy as np
import requests, wave, tempfile, os, io
import scipy.io.wavfile as wavfile

API      = "http://localhost:9000"
LANG     = "hi"    # "hi" = Hindi | "bn" = Bengali
SR       = 16000
DURATION = 5       # seconds per recording

def record(duration=DURATION):
    print(f"\n🎤 Speak now ({duration}s)...")
    audio = sd.rec(int(duration * SR), samplerate=SR, channels=1, dtype='int16')
    sd.wait()
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    with wave.open(tmp.name, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2)
        wf.setframerate(SR); wf.writeframes(audio.tobytes())
    return tmp.name

def run():
    print(f"🇮🇳 Indic Voice Assistant | Lang: {'Hindi' if LANG=='hi' else 'Bengali'}")
    print(f"   Backend: {API} | Ctrl+C to quit\n")
    while True:
        input("▶  Press ENTER to speak...")
        wav = record()
        try:
            with open(wav, 'rb') as f:
                text = requests.post(f"{API}/transcribe",
                    files={"audio": ("q.wav", f, "audio/wav")},
                    params={"lang": LANG}).json()["text"]
            print(f"📝 {text}")
            if not text.strip(): continue
            resp = requests.post(f"{API}/chat",
                json={"prompt": text, "lang": LANG}).json()["response"]
            print(f"💬 {resp}")
            wav_resp = requests.post(f"{API}/speak",
                json={"text": resp, "lang": LANG})
            sr, data = wavfile.read(io.BytesIO(wav_resp.content))
            sd.play(data, sr); sd.wait()
        finally:
            os.unlink(wav)

if __name__ == "__main__":
    run()
```

### 8.8 — Build and Run

```powershell
cd C:\indic-voice-assistant

# Build image (first time: 15–25 min, compiles whisper + llama from source)
docker compose build

# Start container
docker compose up

# In a separate terminal — run client
python client\client.py
```

---

## 9. Phase 2 — Validation & Testing

**Goal:** Confirm every component works correctly before touching the Pi.

### 9.1 — Component Tests

Run these via `curl` or PowerShell to test each layer independently:

```powershell
# ── Health check ─────────────────────────────────────────
Invoke-RestMethod http://localhost:9000/health

# Expected:
# {"api":"ok","llm":"ok","stt":"ok","tts":"ok"}

# ── STT test (save a Hindi WAV first) ────────────────────
# Record a WAV with Windows Voice Recorder, save as test_hi.wav
$form = @{ audio = Get-Item "test_hi.wav"; lang = "hi" }
Invoke-RestMethod -Uri "http://localhost:9000/transcribe" `
    -Method Post -Form $form

# ── LLM test ─────────────────────────────────────────────
Invoke-RestMethod -Uri "http://localhost:9000/chat" `
    -Method Post -ContentType "application/json" `
    -Body '{"prompt":"भारत की राजधानी क्या है?","lang":"hi"}'

# ── TTS test ─────────────────────────────────────────────
Invoke-WebRequest -Uri "http://localhost:9000/speak" `
    -Method Post -ContentType "application/json" `
    -Body '{"text":"नमस्ते, मैं आपकी मदद कर सकता हूँ","lang":"hi"}' `
    -OutFile "test_output.wav"
# Play test_output.wav to verify voice quality
```

### 9.2 — Performance Benchmarks to Record

Fill in this table during testing — these become your baseline for Pi comparison:

| Metric | Windows (amd64) | Docker ARM64 (QEMU) | Pi 4 Target |
|---|---|---|---|
| LLM tokens/sec (2B Q4) | ___ t/s | ___ t/s | ~4–5 t/s |
| STT latency (5sec audio) | ___ sec | ___ sec | ~3–5 sec |
| TTS latency (Hindi) | ___ sec | ___ sec | ~1–2 sec |
| End-to-end (5sec query) | ___ sec | ___ sec | ~15–25 sec |
| Peak RAM (container) | ___ MB | ___ MB | ~2800 MB |

### 9.3 — Language Quality Tests

Test a variety of queries in both languages:

```
Hindi tests:
- "भारत की राजधानी क्या है?"       (factual: capital of India)
- "मौसम कैसा होता है मुंबई में?"    (weather question)
- "मुझे खाना बनाना सिखाओ"           (instructional)
- "आज कौन सा दिन है?"               (time/date — model may not know)

Bengali tests:
- "বাংলাদেশের রাজধানী কী?"         (factual)
- "আমাকে একটি কবিতা বলুন"           (creative)
- "ভারতের প্রধানমন্ত্রী কে?"        (current events — may be outdated)
```

Note which queries produce good vs poor responses — Sarvam 2B is a base model, so complex reasoning will be weaker than factual recall.

### 9.4 — ARM64 Emulation Validation

Switch docker-compose to `linux/arm64` and rebuild:

```yaml
# docker-compose.yml
platform: linux/arm64   # was linux/amd64
```

```powershell
docker compose build --no-cache
docker compose up
```

Expect 3–5× slower performance (QEMU overhead). The pipeline correctness should be identical. If anything breaks under arm64 that worked on amd64, fix it before moving to the Pi.

---

## 10. Phase 3 — Pi 4 Production Deployment

**Goal:** Move from Docker prototype to bare-metal Pi 4 deployment.

### 10.1 — Flash Raspberry Pi OS

1. Download **Raspberry Pi Imager** from https://rpi.imager.raspberrypi.com
2. Choose: **Raspberry Pi OS Lite (64-bit)** — no desktop needed
3. Click gear icon → enable SSH, set hostname (`indic-voice`), set username/password
4. Flash to microSD (32GB+) or USB SSD
5. Boot Pi, SSH in: `ssh pi@indic-voice.local`

### 10.2 — Initial Pi Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install build tools
sudo apt install -y build-essential cmake git wget curl \
    python3 python3-pip python3-venv \
    espeak-ng espeak-ng-data \
    libsndfile1 ffmpeg libgomp1 \
    portaudio19-dev python3-pyaudio \
    alsa-utils pulseaudio

# Verify audio devices
arecord -l    # list recording devices
aplay -l      # list playback devices
```

### 10.3 — Transfer Models to Pi

From your Windows machine:

```powershell
# Using SCP (install OpenSSH if needed)
scp "C:\indic-voice-assistant\models\sarvam-2b-v0.5.Q4_K_M.gguf" `
    pi@indic-voice.local:/home/pi/models/

scp "C:\indic-voice-assistant\models\ggml-tiny.bin" `
    pi@indic-voice.local:/home/pi/models/

scp "C:\indic-voice-assistant\models\hi_IN-deepika-medium.onnx" `
    pi@indic-voice.local:/home/pi/models/

scp "C:\indic-voice-assistant\models\hi_IN-deepika-medium.onnx.json" `
    pi@indic-voice.local:/home/pi/models/
```

Or use a USB drive: copy models folder to USB, plug into Pi, mount and copy.

### 10.4 — Build whisper.cpp on Pi

```bash
cd ~
git clone --depth 1 https://github.com/ggml-org/whisper.cpp.git
cd whisper.cpp
cmake -B build
cmake --build build --config Release -j4   # j4 = 4 cores
sudo cp build/bin/whisper-cli /usr/local/bin/

# Test
whisper-cli -m ~/models/ggml-tiny.bin -l hi -f test.wav
```

### 10.5 — Build llama-server on Pi

```bash
cd ~
git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
cd llama.cpp
cmake -B build
cmake --build build --config Release -j4
sudo cp build/bin/llama-server /usr/local/bin/

# Test (wait ~60–90s for model to load)
llama-server \
  -m ~/models/sarvam-2b-v0.5.Q4_K_M.gguf \
  --host 127.0.0.1 --port 8080 \
  -c 2048 -t 4 --no-mmap &

# Verify
curl http://127.0.0.1:8080/health
```

### 10.6 — Install Piper TTS on Pi

```bash
pip3 install piper-tts

# Test
echo "नमस्ते" | python3 -c "
import sys, wave
from piper import PiperVoice
v = PiperVoice.load('/home/pi/models/hi_IN-deepika-medium.onnx')
with wave.open('/tmp/test.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2)
    w.setframerate(v.config.sample_rate)
    [w.writeframes(b) for b in v.synthesize_stream_raw('नमस्ते')]
"
aplay /tmp/test.wav   # you should hear Hindi voice
```

### 10.7 — Deploy Pipeline Script on Pi

```bash
# Create app directory
mkdir -p ~/indic-voice
cd ~/indic-voice

# Copy app files from Windows (or recreate on Pi)
# app/api.py, app/speak.py, app/start.sh

pip3 install fastapi uvicorn python-multipart requests sounddevice numpy
```

### 10.8 — Configure as systemd Service (Auto-start on Boot)

```bash
sudo nano /etc/systemd/system/indic-voice.service
```

```ini
[Unit]
Description=Indic Voice Assistant
After=network.target sound.target
Wants=sound.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/indic-voice
ExecStart=/home/pi/indic-voice/start.sh
Restart=on-failure
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable indic-voice
sudo systemctl start indic-voice

# Check status
sudo systemctl status indic-voice
journalctl -u indic-voice -f   # live logs
```

### 10.9 — Pi-Native Pipeline Script

Save as `/home/pi/indic-voice/pipeline.py` — replaces the Docker+client architecture with a single standalone script:

```python
#!/usr/bin/env python3
"""
Standalone voice assistant pipeline for Raspberry Pi 4.
Runs entirely locally: STT → LLM → TTS
Supports Live Hardware Mode or File Simulation Mode.
"""
import os
import sys
import wave
import subprocess
import requests
import time

# ── Config ────────────────────────────────────────────────────
WHISPER     = "whisper-cli"
W_MODEL     = "/home/pi/models/ggml-tiny.bin"
PIPER_MODEL = "/home/pi/models/hi_IN-priyamvada-medium.onnx"
LLAMA_URL   = "http://127.0.0.1:8080/v1/chat/completions"
TMP_DIR     = "/tmp/voice_assistant"
SHARED_DIR  = "/home/pi/shared"

os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(SHARED_DIR, exist_ok=True)

# Try importing sound libraries for Live Hardware Mode
HAS_AUDIO = False
try:
    import sounddevice as sd
    import numpy as np
    if len(sd.query_devices()) > 0:
        HAS_AUDIO = True
except Exception:
    pass

def record_audio(output_path, duration=5, sr=16000):
    import sounddevice as sd
    print(f"🎤 Listening ({duration}s)... Speak now!")
    audio = sd.rec(int(duration * sr), samplerate=sr, channels=1, dtype='int16')
    sd.wait()
    with wave.open(output_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(audio.tobytes())

def play_audio(audio_path):
    try:
        subprocess.run(["aplay", audio_path], check=True)
    except Exception:
        try:
            import scipy.io.wavfile as wavfile
            import sounddevice as sd
            sr, data = wavfile.read(audio_path)
            sd.play(data, sr)
            sd.wait()
        except Exception as e:
            print(f"Warning: Could not play audio: {str(e)}")

def transcribe(audio_path, lang="hi"):
    r = subprocess.run(
        [WHISPER, "-m", W_MODEL, "-l", lang, "-f", audio_path, "--no-timestamps", "-nt"],
        capture_output=True, text=True, timeout=60
    )
    if r.returncode != 0:
        return ""
    return r.stdout.strip()

def ask_llm(prompt, lang="hi"):
    if lang == "hi":
        prompt_text = (
            "प्रश्न: भारत की राजधानी क्या है?\n"
            "उत्तर: भारत की राजधानी नई दिल्ली है।\n\n"
            f"प्रश्न: {prompt}\n"
            "उत्तर:"
        )
        stop_words = ["\n", "प्रश्न:", "उत्तर:"]
    else:
        prompt_text = (
            "প্রশ্ন: ভারতের राजधानी কি?\n"
            "উত্তর: ভারতের राजधानी হলো নয়াদিল্লি।\n\n"
            f"প্রশ্ন: {prompt}\n"
            "উত্তর:"
        )
        stop_words = ["\n", "প্রশ্ন:", "উত্তর:", "প্রশ্ন"]

    try:
        r = requests.post("http://127.0.0.1:8080/completion", json={
            "prompt": prompt_text,
            "stop": stop_words,
            "max_tokens": 80,
            "temperature": 0.1
        }, timeout=120)
        r.raise_for_status()
        return r.json()["content"].strip()
    except Exception as e:
        print(f"Error during LLM query: {str(e)}", file=sys.stderr)
        return "त्रुटि" if lang == "hi" else "ত্রুটি"

def speak(text, output_path, lang="hi"):
    if lang == "hi":
        subprocess.run(
            ["python3", "-c",
             f"from piper import PiperVoice; import wave; "
             f"v=PiperVoice.load('{PIPER_MODEL}'); "
             f"wf=wave.open('{output_path}','wb'); "
             f"wf.setnchannels(1); wf.setsampwidth(2); "
             f"wf.setframerate(v.config.sample_rate); "
             f"[wf.writeframes(b) for b in v.synthesize_stream_raw('{text}')]; "
             f"wf.close()"]
        )
    else:
        subprocess.run(["espeak-ng", "-v", "bn", "-w", output_path, text])
    return os.path.exists(output_path) and os.path.getsize(output_path) > 0

def run_hardware_pipeline(lang):
    print("\nStarting in LIVE HARDWARE MODE (Mic & Speaker)...")
    while True:
        try:
            input("▶ Press [ENTER] to speak...")
            wav_in = os.path.join(TMP_DIR, "live_in.wav")
            wav_out = os.path.join(TMP_DIR, "live_out.wav")
            record_audio(wav_in)
            text = transcribe(wav_in, lang)
            print(f"📝 You: {text}")
            if not text.strip(): continue
            resp = ask_llm(text, lang)
            print(f"💬 Assistant: {resp}")
            if speak(resp, wav_out, lang):
                play_audio(wav_out)
        except KeyboardInterrupt:
            break
        finally:
            if os.path.exists(wav_in): os.unlink(wav_in)
            if os.path.exists(wav_out): os.unlink(wav_out)

def run_file_pipeline(lang):
    input_file = os.path.join(SHARED_DIR, "input.wav")
    output_file = os.path.join(SHARED_DIR, "output.wav")
    print("\nStarting in FILE SIMULATION MODE.")
    while True:
        try:
            input("▶ Press [ENTER] to process './shared/input.wav'...")
            if not os.path.exists(input_file):
                print("❌ Error: './shared/input.wav' not found.")
                continue
            text = transcribe(input_file, lang)
            print(f"📝 You: {text}")
            if not text.strip(): continue
            resp = ask_llm(text, lang)
            print(f"💬 Assistant: {resp}")
            speak(resp, output_file, lang)
            print(f"✅ Response saved to ./shared/output.wav")
        except KeyboardInterrupt:
            break

def main():
    print("=" * 50)
    print("🇮🇳 Indic Voice Assistant — Raspberry Pi 4")
    print("=" * 50)
    
    lang = "hi"
    lang_choice = input("Select Language (1: Hindi, 2: Bengali) [Default 1]: ").strip()
    if lang_choice == "2":
        lang = "bn"
        
    if HAS_AUDIO:
        run_hardware_pipeline(lang)
    else:
        run_file_pipeline(lang)

if __name__ == "__main__":
    main()
```

---

## 11. Phase 4 — Hardening & Optimisation

**Goal:** Make the Pi deployment reliable, fast, and production-quality.

### 11.1 — Performance Tuning

```bash
# Set CPU to performance governor (prevents throttling during inference)
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Disable swap initially (use if RAM is tight)
sudo dphys-swapfile swapoff
sudo dphys-swapfile uninstall

# Or increase swap if needed (SSD only — kills SD cards)
sudo nano /etc/dphys-swapfile
# → CONF_SWAPSIZE=1024
sudo dphys-swapfile setup && sudo dphys-swapfile swapon
```

### 11.2 — LLM Tuning for Speed

```bash
# In llama-server launch flags:
-t 4          # use all 4 Pi cores
-c 1024       # reduce context from 2048 to 1024 (saves ~100MB RAM)
--no-mmap     # don't memory-map (more stable on SD card)
-b 512        # batch size for prompt processing
```

### 11.3 — Whisper Accuracy Tuning

```bash
# For better accuracy (slower): use base model instead of tiny
bash /home/pi/whisper.cpp/models/download-ggml-model.sh base

# Trade-off: base model is ~275MB RAM vs tiny's ~273MB,
# but ~140MB file vs ~75MB file, and ~2× slower transcription
```

### 11.4 — Reduce Latency (Streaming TTS)

Instead of generating full TTS then playing, stream TTS as LLM generates sentences:

```python
# Advanced: parse LLM output sentence by sentence,
# start TTS on first complete sentence while LLM continues
# This reduces perceived latency from ~20sec to ~8sec
# Implementation: use /v1/chat/completions with "stream": true
#                 buffer until "।" (Hindi) or "।" (Bengali) punctuation
#                 trigger TTS on each complete sentence
```

### 11.5 — Add Wake Word (No Push-to-Talk)

Replace push-to-talk with always-on wake word detection:

```bash
pip3 install openwakeword pyaudio

# Add to pipeline.py:
# from openwakeword.model import Model
# ww_model = Model(wakeword_models=["hey_jarvis"])
# Listen continuously for wake word → trigger recording → pipeline
```

### 11.6 — Temperature and Power Management

```bash
# Monitor CPU temperature during inference
watch -n 1 vcgencmd measure_temp

# If consistently >80°C: add a fan or heatsink
# Pi 4 throttles at 80°C, shuts down at 85°C

# Log temperature
vcgencmd measure_temp >> /var/log/pi-temp.log
```

---

## 12. File & Folder Structure

### Windows Prototype (Final)

```
C:\indic-voice-assistant\
├── Dockerfile
├── docker-compose.yml
├── models\
│   ├── sarvam-2b-v0.5.Q4_K_M.gguf      # LLM
│   ├── ggml-tiny.bin                    # STT
│   ├── hi_IN-deepika-medium.onnx        # Hindi TTS
│   └── hi_IN-deepika-medium.onnx.json   # Hindi TTS config
├── app\
│   ├── start.sh          # container entrypoint
│   ├── api.py            # FastAPI orchestrator
│   ├── speak.py          # TTS helper script
│   └── requirements.txt
└── client\
    └── client.py         # Windows mic + speaker controller
```

### Pi 4 Production (Final)

```
/home/pi/
├── models/
│   ├── sarvam-2b-v0.5.Q4_K_M.gguf
│   ├── ggml-tiny.bin
│   ├── hi_IN-deepika-medium.onnx
│   └── hi_IN-deepika-medium.onnx.json
├── whisper.cpp/          # built from source
├── llama.cpp/            # built from source
└── indic-voice/
    ├── pipeline.py       # standalone orchestrator
    ├── speak.py          # TTS helper
    └── start.sh          # launch llama-server + pipeline

/etc/systemd/system/
└── indic-voice.service   # auto-start on boot
```

---

## 13. Known Limitations & Honest Trade-offs

| Limitation | Impact | Mitigation |
|---|---|---|
| Sarvam 2B is a base model (no instruction tuning) | Responses may be less coherent; needs prompt engineering | Use clear system prompt; consider Navarasa 2B as alternative |
| Bengali TTS is robotic (eSpeak NG) | Poor user experience for Bengali voice output | Accept for now; watch for svara-TTS or Piper Bengali voice release |
| Whisper tiny accuracy | Hindi accuracy ~85%; Bengali accuracy ~70–75% | Upgrade to Whisper base model if RAM allows |
| No wake word (push-to-talk) | Less convenient than Alexa/Google Home | Add OpenWakeWord in Phase 4 |
| LLM knowledge cutoff | Cannot answer about events after training data | Expected limitation of local models |
| Sequential pipeline | Each query takes 15–25 sec end-to-end | Streaming TTS reduces perceived latency |
| 4GB RAM is tight | Little headroom for context or larger models | Upgrade to Pi 4 8GB or Pi 5 for comfort |
| SD card I/O is slow | Model loading takes 60–90 sec on boot | Use USB SSD for 5–10× faster load |

---

## 14. Upgrade Path

When you outgrow the Pi 4 4GB:

### Option A — Pi 4 8GB (~₹7,500)
- Same software, same architecture
- Can run Whisper base (better accuracy) + 3B models
- Headroom for context-length expansion

### Option B — Orange Pi 5 Plus 16GB (~$130 / ~₹11,000)
- RK3588: 8-core CPU (4× A76 + 4× A55) + 6 TOPS NPU
- 50–70% faster CPU inference than Pi 4
- Can run 7B models at 6–8 t/s
- Trade-off: less mature software ecosystem, more Linux tinkering

### Option C — Jetson Orin Nano Super 8GB (~$249 / ~₹20,000)
- 67 TOPS GPU inference, full CUDA support
- 7B model at ~14 t/s, 3B at ~28 t/s
- Real-time conversational speed — end-to-end under 5 seconds
- Best choice for production deployment beyond prototyping

### TTS Bengali Upgrade Path
- Watch: `svara-TTS` on Hugging Face — 19 Indic languages, neural quality
- Watch: Piper Bengali voice model (community contributions)
- Alternative: Build your own Piper Bengali voice with ~30 min of Bengali audio data

---

## 15. Reference — Commands Cheat Sheet

### Docker (Windows)

```powershell
# Build
docker compose build

# Start
docker compose up

# Stop
docker compose down

# Rebuild (code change, no model re-download)
docker compose build --no-cache && docker compose up

# Shell into container
docker exec -it indic-voice bash

# Check memory usage
docker stats indic-voice

# Switch to ARM64 emulation
# Edit docker-compose.yml: platform: linux/arm64
docker compose build --no-cache && docker compose up
```

### Pi 4 (SSH)

```bash
# Start assistant manually
cd ~/indic-voice && ./start.sh

# Service management
sudo systemctl start indic-voice
sudo systemctl stop indic-voice
sudo systemctl restart indic-voice
sudo systemctl status indic-voice
journalctl -u indic-voice -f        # live logs

# Check RAM usage
free -h
htop

# Check temperature
vcgencmd measure_temp

# Test individual components
whisper-cli -m ~/models/ggml-tiny.bin -l hi -f test.wav
curl http://localhost:8080/health
espeak-ng -v bn "আমি আপনাকে সাহায্য করতে পারি"
```

### API Endpoints (Docker Prototype)

| Endpoint | Method | Purpose |
|---|---|---|
| `GET /health` | GET | Check all services |
| `POST /transcribe?lang=hi` | POST (WAV file) | Speech → Text |
| `POST /chat` | POST (JSON) | Text → LLM response |
| `POST /speak` | POST (JSON) | Text → WAV speech |

---

## Summary Timeline

| Phase | Activity | Estimated Time |
|---|---|---|
| Phase 0 | Windows setup + model downloads | 1–2 hours |
| Phase 1 | Docker build + all files | 2–3 hours (build takes 20 min) |
| Phase 2 | Testing + validation | 1–2 hours |
| Phase 2b | ARM64 emulation test | 30 min |
| Phase 3 | Pi OS flash + build tools | 2–3 hours (compiling is slow on Pi) |
| Phase 3 | Model transfer + deploy | 1 hour |
| Phase 4 | Hardening + optimisation | Ongoing |

**Total to first working Pi demo: ~8–12 hours across 2–3 sessions**

---

*Document generated for Indic Voice Assistant project — Bibhash Chandra Mitra*  
*Stack: whisper.cpp + Sarvam 2B + Piper TTS + eSpeak NG + FastAPI + llama-server*  
*Target: Raspberry Pi 4 Model B 4GB | Languages: Hindi + Bengali | Mode: 100% offline*
