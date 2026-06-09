import warnings
warnings.filterwarnings("ignore")

import os
import time

from faster_whisper import WhisperModel

print("=" * 60)
print("Loading Faster Whisper Model...")
print("=" * 60)

whisper = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8",
    cpu_threads=os.cpu_count()
)

print("Model Loaded Successfully")


def transcribe(audio_file):

    start_time = time.time()

    segments, info = whisper.transcribe(
        audio_file,
        beam_size=1,
        temperature=0,
        condition_on_previous_text=False
    )

    transcript = " ".join(
        segment.text.strip()
        for segment in segments
    )

    runtime_ms = int(
        (time.time() - start_time) * 1000
    )

    return transcript, runtime_ms, info


if __name__ == "__main__":

    total_requests = 0

    while True:

        print("\n" + "=" * 60)

        audio_path = input(
            "Enter audio file path (or q to quit): "
        ).strip()

        if audio_path.lower() == "q":
            print("Exiting...")
            break

        if not os.path.exists(audio_path):
            print("File not found.")
            continue

        total_requests += 1

        transcript, runtime_ms, info = transcribe(
            audio_path
        )

        print("\n" + "=" * 60)
        print("TRANSCRIPTION RESULT")
        print("=" * 60)

        print(
            f"Detected Language : {info.language}"
        )

        print(
            f"Confidence        : "
            f"{info.language_probability:.2f}"
        )

        print(
            f"Runtime           : "
            f"{runtime_ms} ms"
        )

        print(
            f"Total Requests    : "
            f"{total_requests}"
        )

        print("\nTranscript:\n")

        print(transcript)

        print("\n" + "=" * 60)