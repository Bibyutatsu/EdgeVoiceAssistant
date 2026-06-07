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
    print("Warning: Received empty text for speech synthesis.")
    sys.exit(0)

if lang == "hi":
    try:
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
        print(f"Successfully synthesized Hindi audio to {out_path}")
    except Exception as e:
        print(f"Error in Piper Hindi synthesis: {str(e)}", file=sys.stderr)
        sys.exit(2)
else:
    # Bengali fallback using espeak-ng
    try:
        subprocess.run(
            ["espeak-ng", "-v", "bn", "-w", out_path, text], check=True
        )
        print(f"Successfully synthesized Bengali audio to {out_path}")
    except subprocess.CalledProcessError as e:
        print(f"Error running espeak-ng: {str(e)}", file=sys.stderr)
        sys.exit(3)
