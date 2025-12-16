from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os
import shutil
import json
import uuid
from dotenv import load_dotenv

# ---------------- LOAD ENV ----------------
load_dotenv()

# ---------------- FFMPEG CONFIG ----------------
FFMPEG_PATH = r"C:\ffmpeg\bin\ffmpeg.exe"
FFPROBE_PATH = r"C:\ffmpeg\bin\ffprobe.exe"

if not os.path.exists(FFMPEG_PATH):
    raise RuntimeError(f"FFmpeg not found at {FFMPEG_PATH}")

if not os.path.exists(FFPROBE_PATH):
    raise RuntimeError(f"FFprobe not found at {FFPROBE_PATH}")

os.environ["PATH"] += os.pathsep + r"C:\ffmpeg\bin"

from pydub import AudioSegment
AudioSegment.converter = FFMPEG_PATH
AudioSegment.ffprobe = FFPROBE_PATH

# ---------------- SERVICES ----------------
from assembly_service import transcribe_audio
from gemini_service import generate_summary
from pdf_service import generate_pdf

# ---------------- APP SETUP ----------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
PROCESSED_DIR = os.path.join(BASE_DIR, "processed")
TRANSCRIPTS_DIR = os.path.join(BASE_DIR, "transcripts")
SUMMARIES_DIR = os.path.join(BASE_DIR, "summaries")
PDFS_DIR = os.path.join(BASE_DIR, "pdfs")

for d in [UPLOAD_DIR, PROCESSED_DIR, TRANSCRIPTS_DIR, SUMMARIES_DIR, PDFS_DIR]:
    os.makedirs(d, exist_ok=True)

# ---------------- BACKGROUND PIPELINE ----------------
def process_audio_pipeline(wav_path: str, base_name: str):
    try:
        print("🎙️ Starting AssemblyAI transcription...")

        # ---- TRANSCRIPTION ----
        transcript = transcribe_audio(wav_path)

        transcript_json = {
            "audio_file": base_name,
            "full_text": transcript.text,
            "utterances": [
                {
                    "speaker": u.speaker,
                    "text": u.text,
                    "start_ms": u.start,
                    "end_ms": u.end
                }
                for u in transcript.utterances
            ]
        }

        transcript_path = os.path.join(
            TRANSCRIPTS_DIR,
            f"{base_name}.json"
        )

        with open(transcript_path, "w", encoding="utf-8") as f:
            json.dump(transcript_json, f, indent=2)

        print(f"✅ Transcript saved: {transcript_path}")

        # ---- GEMINI SUMMARY ----
        print("🧠 Generating Gemini summary...")
        summary = generate_summary(transcript_json)

        summary_path = os.path.join(
            SUMMARIES_DIR,
            f"{base_name}_summary.json"
        )

        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        print(f"✅ Summary saved: {summary_path}")

        # ---- PDF GENERATION ----
        print("📄 Generating PDF...")
        pdf_path = generate_pdf(summary_path)

        print(f"✅ PDF saved: {pdf_path}")

    except Exception as e:
        print("❌ Background pipeline failed:", str(e))
        import traceback
        traceback.print_exc()

# ---------------- API ----------------
@app.post("/upload-audio")
async def upload_audio(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    # ---- SAVE RAW AUDIO ----
    raw_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(raw_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    if os.path.getsize(raw_path) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # ---- CONVERT TO WAV ----
    base_name = os.path.splitext(file.filename)[0]
    wav_path = os.path.join(PROCESSED_DIR, f"{base_name}.wav")

    audio = AudioSegment.from_file(raw_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(wav_path, format="wav")

    # ---- RUN BACKGROUND JOB ----
    job_id = str(uuid.uuid4())

    background_tasks.add_task(
        process_audio_pipeline,
        wav_path,
        base_name
    )

    return {
        "job_id": job_id,
        "audio_name": base_name,
        "status": "processing",
        "message": "Audio received. Transcription, summarization & PDF generation running."
    }

# ---------------- PDF DOWNLOAD ----------------
@app.get("/download-pdf/{audio_name}")
def download_pdf(audio_name: str):
    pdf_path = os.path.join(
        PDFS_DIR,
        f"{audio_name}_summary.pdf"
    )

    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="PDF not found")

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=os.path.basename(pdf_path)
    )
