#!/usr/bin/env python3
"""
Indic Voice Assistant Pipeline.
Supports two modes:
1. Live Hardware Mode (for Pi bare-metal or container with --device /dev/snd mounted)
2. File Simulation Mode (for Windows Docker prototyping with no audio redirection)
"""
import os
import sys
import wave
import subprocess
import requests
import time

# ── Configuration ─────────────────────────────────────────────
WHISPER       = "whisper-cli"
LLM_TYPE      = os.environ.get("LLM_TYPE", "base")
LLAMA_PORT    = os.environ.get("LLAMA_PORT", "8080")
LLAMA_URL     = f"http://127.0.0.1:{LLAMA_PORT}"
W_MODEL       = os.environ.get("WHISPER_MODEL", "/models/ggml-small.bin")
PIPER_MODEL   = "/models/hi_IN-priyamvada-medium.onnx"
TMP_DIR       = "/tmp/voice_assistant"
SHARED_DIR    = "/app/shared"

os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(SHARED_DIR, exist_ok=True)

# Try importing sound libraries for Live Hardware Mode
HAS_AUDIO = False
try:
    import sounddevice as sd
    import numpy as np
    # Try querying devices to ensure a working sound card exists
    if len(sd.query_devices()) > 0:
        HAS_AUDIO = True
except Exception as e:
    # Print warning but don't crash; we will fall back to file simulation mode
    pass

def record_audio(output_path, duration=5, sr=16000):
    """Records audio from microphone (Live Hardware Mode)"""
    import sounddevice as sd
    print(f"🎤 Listening ({duration}s)... Speak now!")
    audio = sd.rec(int(duration * sr), samplerate=sr, channels=1, dtype='int16')
    sd.wait()
    print("🛑 Recording finished.")
    with wave.open(output_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(audio.tobytes())

def play_audio(audio_path):
    """Plays audio through speaker (Live Hardware Mode)"""
    try:
        # On Linux, try running standard aplay command
        subprocess.run(["aplay", audio_path], check=True)
    except Exception:
        # Fallback to sounddevice play if aplay is missing
        try:
            import scipy.io.wavfile as wavfile
            import sounddevice as sd
            sr, data = wavfile.read(audio_path)
            sd.play(data, sr)
            sd.wait()
        except Exception as e:
            print(f"Warning: Could not play audio output: {str(e)}")

def transcribe(audio_path, lang="hi"):
    """Transcribes audio file to text using whisper-cli"""
    prompt_bias = "भारत, हिन्दी, नई दिल्ली" if lang == "hi" else "বাংলাদেশ, বাংলা, ঢাকা"
    r = subprocess.run(
        [WHISPER, "-m", W_MODEL, "-l", lang, "-f", audio_path, "--no-timestamps", "-nt", "--prompt", prompt_bias],
        capture_output=True, text=True, timeout=60
    )
    if r.returncode != 0:
        print(f"Error during transcription: {r.stderr}", file=sys.stderr)
        return ""
    return r.stdout.strip()

def ask_llm(prompt, lang="hi"):
    """Queries local llama-server and returns short text response"""
    lang_name = "Hindi" if lang == "hi" else "Bengali"
    
    if LLM_TYPE == "base":
        if lang == "hi":
            prompt_text = (
                "प्रश्न: भारत की राजधानी क्या है?\n"
                "उत्तर: भारत की राजधानी नई दिल्ली है。\n\n"
                f"प्रश्न: {prompt}\n"
                "उत्तर:"
            )
            stop_words = ["\n", "प्रश्न:", "उत्तर:"]
        else:
            prompt_text = (
                "प्रश्न: ভারতের राजधानी কি?\n"
                "उत्तर: ভারতের राजधानी হলো নয়াদিল্লি।\n\n"
                f"प्रश्न: {prompt}\n"
                "उत्तर:"
            )
            stop_words = ["\n", "प्रश्न:", "उत्तर:", "प्रश्न"]

        try:
            r = requests.post(f"{LLAMA_URL}/completion", json={
                "prompt": prompt_text,
                "stop": stop_words,
                "max_tokens": 80,
                "temperature": 0.1
            }, timeout=120)
            r.raise_for_status()
            return r.json()["content"].strip()
        except Exception as e:
            print(f"Error during LLM query: {str(e)}", file=sys.stderr)
            return "त्रुटि: उत्तर प्राप्त करने में असमर्थ" if lang == "hi" else "ত্রুটি: উত্তর পেতে অক্ষম"
    else:
        # Instruct model (conversational template)
        system_prompt = (
            f"You are a helpful offline voice assistant. You must reply strictly in {lang_name}. "
            "Your reply must be very short, concise, and direct (1 to 2 sentences max). "
            "Do not output transliterations, transliterated text, or English words. Only write in the native script."
        )
        try:
            r = requests.post(f"{LLAMA_URL}/v1/chat/completions", json={
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 100,
                "temperature": 0.3
            }, timeout=120)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"Error during LLM query: {str(e)}", file=sys.stderr)
            return "त्रुटि: उत्तर प्राप्त करने में असमर्थ" if lang == "hi" else "ত্রুটি: উত্তর পেতে অক্ষম"

def speak(text, output_path, lang="hi"):
    """Synthesizes text to WAV file using speak.py"""
    r = subprocess.run(
        ["python3", "/app/speak.py", lang, output_path, text],
        capture_output=True, text=True, timeout=30
    )
    if r.returncode != 0:
        print(f"Error during TTS synthesis: {r.stderr}", file=sys.stderr)
        return False
    return os.path.exists(output_path) and os.path.getsize(output_path) > 0

def run_hardware_pipeline(lang):
    """Executes the voice assistant pipeline in Live Hardware Mode"""
    print("\nStarting in LIVE HARDWARE MODE (using direct Mic & Speakers)...")
    print("Press Ctrl+C to exit.\n")
    
    while True:
        input("▶ Press [ENTER] to record query...")
        wav_in = os.path.join(TMP_DIR, "live_input.wav")
        wav_out = os.path.join(TMP_DIR, "live_output.wav")
        
        try:
            record_audio(wav_in, duration=5)
            text = transcribe(wav_in, lang)
            print(f"📝 Transcribed: {text}")
            
            if not text.strip():
                print("⚠️ No speech detected. Try again.")
                continue
                
            reply = ask_llm(text, lang)
            print(f"💬 Assistant: {reply}")
            
            if speak(reply, wav_out, lang):
                play_audio(wav_out)
            else:
                print("❌ Failed to synthesize response.")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"❌ Pipeline Error: {str(e)}")
        finally:
            if os.path.exists(wav_in): os.unlink(wav_in)
            if os.path.exists(wav_out): os.unlink(wav_out)

def run_file_pipeline(lang):
    """Executes the voice assistant pipeline in File Simulation Mode"""
    input_file = os.path.join(SHARED_DIR, "input.wav")
    output_file = os.path.join(SHARED_DIR, "output.wav")
    
    print("\nStarting in FILE SIMULATION MODE.")
    print(f"- Input path (host):  ./shared/input.wav")
    print(f"- Output path (host): ./shared/output.wav")
    print("--------------------------------------------------")
    print("Place a query WAV file at './shared/input.wav' on your host,")
    print("then press Enter to run the pipeline.")
    print("Press Ctrl+C to exit.\n")
    
    while True:
        input("▶ Press [ENTER] to process './shared/input.wav'...")
        
        if not os.path.exists(input_file):
            print("❌ Error: './shared/input.wav' not found.")
            print("Please place a 16kHz mono WAV recording (e.g. from your host) and try again.")
            continue
            
        print("⏳ Step 1/3: Transcribing audio file (STT)...")
        text = transcribe(input_file, lang)
        print(f"📝 Transcribed Text: {text}")
        
        if not text.strip():
            print("⚠️ Transcription was empty. Check audio file.")
            continue
            
        print("⏳ Step 2/3: Thinking (LLM)...")
        reply = ask_llm(text, lang)
        print(f"💬 Assistant Reply: {reply}")
        
        print("⏳ Step 3/3: Synthesizing voice response (TTS)...")
        if speak(reply, output_file, lang):
            print(f"✅ Success! Response audio written to ./shared/output.wav")
            print("You can play this file on your host machine to hear the voice response.")
        else:
            print("❌ Speech synthesis failed.")
        print("-" * 50)

def main():
    print("=" * 60)
    print("🇮🇳  Indic Voice Assistant | Containerised Pipeline")
    print("=" * 60)
    
    # Check if llama-server is online
    print(f"Checking llama-server health on {LLAMA_URL}/health...")
    connected = False
    for _ in range(5):
        try:
            if requests.get(f"{LLAMA_URL}/health", timeout=3).ok:
                connected = True
                break
        except:
            pass
        time.sleep(2)
        
    if not connected:
        print(f"❌ Error: Cannot connect to local llama-server on {LLAMA_URL}.")
        print("Please ensure llama-server is started and loaded the model.")
        sys.exit(1)
        
    print("✅ llama-server connected.")
    
    # Select language
    lang = "hi"
    lang_choice = input("Select Language (1: Hindi, 2: Bengali) [Default 1]: ").strip()
    if lang_choice == "2":
        lang = "bn"
    
    # Run pipeline based on audio availability
    if HAS_AUDIO:
        run_hardware_pipeline(lang)
    else:
        run_file_pipeline(lang)

if __name__ == "__main__":
    main()
