import whisper
import sys
import os

AUDIO = sys.argv[1]

model = whisper.load_model("medium")

def format_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def write_srt(filename, segments):
    with open(filename, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            f.write(f"{i}\n")
            f.write(f"{format_time(seg['start'])} --> {format_time(seg['end'])}\n")
            f.write(seg["text"].strip() + "\n\n")

# FR
result_fr = model.transcribe(AUDIO, language="fr", task="transcribe")
write_srt("output_fr.srt", result_fr["segments"])

# EN
result_en = model.transcribe(AUDIO, task="translate")
write_srt("output_en.srt", result_en["segments"])

print("✔ Transcription terminée")
