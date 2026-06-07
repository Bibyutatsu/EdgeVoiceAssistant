#!/usr/bin/env python3
"""
CLI Client for the Indic Voice Assistant.
Records audio from microphone and communicates with the FastAPI Docker backend.
"""
import sys
import os
import io
import tempfile
import wave

# Pre-flight check for dependencies to guide the user if they run this on the host
missing_deps = []
try:
    import sounddevice as sd
except ImportError:
    missing_deps.append("sounddevice")
try:
    import numpy as np
except ImportError:
    missing_deps.append("numpy")
try:
    import requests
except ImportError:
    missing_deps.append("requests")
try:
    import scipy.io.wavfile as wavfile
except ImportError:
    missing_deps.append("scipy")

if missing_deps:
    print("❌ Error: Missing required dependencies to run the CLI client on the host.")
    print("Please install them using: ")
    print(f"   pip install {' '.join(missing_deps)}")
    print("\nAlternative: Use the Web UI by opening http://localhost:9000 in your browser.")
    sys.exit(1)

API      = "http://localhost:9000"
LANG     = "hi"    # Default language: "hi" = Hindi, "bn" = Bengali
SR       = 16000   # Whisper standard sample rate
DURATION = 5       # Recording duration in seconds

def check_backend():
    try:
        r = requests.get(f"{API}/health", timeout=3)
        return r.status_code == 200
    except requests.RequestException:
        return False

def record(duration=DURATION):
    print(f"\n🎤 Listening ({duration}s)... Speak now!")
    # Record mono channel 16-bit audio
    audio = sd.rec(int(duration * SR), samplerate=SR, channels=1, dtype='int16')
    sd.wait() # Wait until recording is finished
    print("🛑 Recording finished. Processing...")
    
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    with wave.open(tmp.name, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(audio.tobytes())
    return tmp.name

def run():
    global LANG
    print("=" * 60)
    print("🇮🇳  Indic Voice Assistant | Command Line Client")
    print(f"    Backend: {API}")
    print("=" * 60)
    
    if not check_backend():
        print(f"❌ Error: Backend API at {API} is not reachable.")
        print("Please ensure the Docker container is running (`docker compose up`).")
        sys.exit(1)
    
    # Simple language toggle
    lang_choice = input("Select Language (1: Hindi, 2: Bengali) [Default 1]: ").strip()
    if lang_choice == "2":
        LANG = "bn"
        lang_name = "Bengali"
    else:
        LANG = "hi"
        lang_name = "Hindi"
        
    print(f"Language configured to: {lang_name}")
    print("Press Enter to speak. Ctrl+C to exit.\n")
    
    try:
        while True:
            input("▶ Press [ENTER] to start recording...")
            wav_path = record()
            try:
                # 1. Upload audio for transcription (STT)
                print("⏳ Transcribing...")
                with open(wav_path, 'rb') as f:
                    resp = requests.post(
                        f"{API}/transcribe",
                        files={"audio": ("query.wav", f, "audio/wav")},
                        params={"lang": LANG}
                    )
                resp.raise_for_status()
                text = resp.json()["text"]
                print(f"📝 You said: {text}")
                
                if not text.strip():
                    print("⚠️ No speech detected. Try again.")
                    continue
                
                # 2. Get LLM response
                print("⏳ Thinking...")
                chat_resp = requests.post(
                    f"{API}/chat",
                    json={"prompt": text, "lang": LANG}
                )
                chat_resp.raise_for_status()
                reply = chat_resp.json()["response"]
                print(f"💬 Assistant: {reply}")
                
                # 3. Fetch synthesized TTS voice
                print("⏳ Generating speech...")
                speak_resp = requests.post(
                    f"{API}/speak",
                    json={"text": reply, "lang": LANG}
                )
                speak_resp.raise_for_status()
                
                # Play response audio
                sr, data = wavfile.read(io.BytesIO(speak_resp.content))
                print("🔊 Playing response...")
                sd.play(data, sr)
                sd.wait()
                
            except Exception as e:
                print(f"❌ Error processing pipeline: {str(e)}")
            finally:
                if os.path.exists(wav_path):
                    os.unlink(wav_path)
    except KeyboardInterrupt:
        print("\nExiting. Goodbye!")

if __name__ == "__main__":
    run()
