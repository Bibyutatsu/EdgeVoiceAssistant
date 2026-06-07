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

# Load environment configuration
LLM_TYPE = os.environ.get("LLM_TYPE", "base")
LLAMA_PORT = os.environ.get("LLAMA_PORT", "8080")
LLAMA_URL = f"http://127.0.0.1:{LLAMA_PORT}"
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "/models/ggml-small.bin")

# ── STT ───────────────────────────────────────────────────────
@app.post("/transcribe")
async def transcribe(audio: UploadFile = File(...), lang: str = "hi"):
    input_suffix = os.path.splitext(audio.filename)[1] or ".webm"
    input_file = os.path.join(TMP_DIR, f"in_{uuid.uuid4()}{input_suffix}")
    output_wav = os.path.join(TMP_DIR, f"out_{uuid.uuid4()}.wav")
    
    try:
        # Save the uploaded file
        with open(input_file, "wb") as f:
            f.write(await audio.read())
            
        # Transcode to 16kHz mono WAV using ffmpeg
        conv = subprocess.run(
            ["ffmpeg", "-y", "-i", input_file, "-ar", "16000", "-ac", "1", output_wav],
            capture_output=True, text=True, timeout=20
        )
        if conv.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Audio transcoding failed: {conv.stderr}")
            
        # Copy to shared folder for host debugging of microphone audio issues
        debug_wav = "/app/shared/debug_last_input.wav"
        import shutil
        try:
            shutil.copy2(output_wav, debug_wav)
        except:
            pass

        # Use prompt bias to strictly enforce target script/language
        prompt_bias = "भारत, हिन्दी, नई दिल्ली" if lang == "hi" else "বাংলাদেশ, বাংলা, ঢাকা"

        # Run transcription with whisper-cli
        r = subprocess.run(
            ["whisper-cli", "-m", WHISPER_MODEL,
             "-l", lang, "-f", output_wav, "--no-timestamps", "-nt",
             "--prompt", prompt_bias],
            capture_output=True, text=True, timeout=60
        )
        if r.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Transcription failed: {r.stderr}")
            
        return {"text": r.stdout.strip()}
    finally:
        # Clean up files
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
    lang_name = "Hindi" if req.lang == "hi" else "Bengali"
    
    if LLM_TYPE == "base":
        if req.lang == "hi":
            prompt_text = (
                "प्रश्न: भारत की राजधानी क्या है?\n"
                "उत्तर: भारत की राजधानी नई दिल्ली है。\n\n"
                f"प्रश्न: {req.prompt}\n"
                "उत्तर:"
            )
            stop_words = ["\n", "प्रश्न:", "उत्तर:"]
        else:
            prompt_text = (
                "प्रश्न: ভারতের राजधानी কি?\n"
                "उत्तर: ভারতের राजधानी হলো নয়াদিল্লি。\n\n"
                f"प्रश्न: {req.prompt}\n"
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
            response_text = r.json()["content"].strip()
            return {"response": response_text}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"LLM request failed: {str(e)}")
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
                    {"role": "user", "content": req.prompt}
                ],
                "max_tokens": 100,
                "temperature": 0.3
            }, timeout=120)
            r.raise_for_status()
            response_text = r.json()["choices"][0]["message"]["content"].strip()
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
            
        # Delete file after it is successfully served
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
        ok = requests.get(f"{LLAMA_URL}/health", timeout=3).ok
    except:
        ok = False
    return {"api": "ok", "llm": "ok" if ok else "loading", "stt": "ok", "tts": "ok"}

# Serve Frontend static files - MUST be at the end to avoid shadowing api routes
STATIC_DIR = "/app/static"
if os.path.exists(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
