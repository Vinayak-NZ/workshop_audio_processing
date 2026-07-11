import os
import csv
from pathlib import Path

from dotenv import load_dotenv
import whisperx


# --------------------------------------------------------
# Project folders
# --------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

INPUT_DIR = PROJECT_ROOT / "audio" / "clean"
OUTPUT_DIR = PROJECT_ROOT / "output" / "transcripts"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------
# Authentication
# --------------------------------------------------------

HF_TOKEN = os.getenv("HF_TOKEN")

if not HF_TOKEN:
    raise ValueError(
        "HF_TOKEN not found. Add it to the .env file in the project root."
    )


# --------------------------------------------------------
# Model settings
# --------------------------------------------------------

device = "cpu"
batch_size = 4
compute_type = "int8"
language = "ro"

min_speakers = 1
max_speakers = 8


# --------------------------------------------------------
# Test mode
# --------------------------------------------------------

# Set to True to process only one file.
# Set to False to process all cleaned WAV files recursively.
TEST_MODE = False

# Only used when TEST_MODE = True.
TEST_BATCH = "batch_00"
TEST_FILENAME = "romanian_test.wav"

TEST_FILE = INPUT_DIR / TEST_BATCH / TEST_FILENAME


# --------------------------------------------------------
# Select files to process
# --------------------------------------------------------

if TEST_MODE:
    if not TEST_FILE.exists():
        raise FileNotFoundError(
            f"Test file not found:\n{TEST_FILE}"
        )

    audio_files = [TEST_FILE]

    print("Running in TEST MODE")
    print(
        f"Processing: "
        f"{TEST_FILE.relative_to(INPUT_DIR)}"
    )

else:
    audio_files = sorted(
        INPUT_DIR.rglob("*_clean.wav")
    )

    print(
        f"Found {len(audio_files)} cleaned audio files."
    )

total_files = len(audio_files)

if total_files == 0:
    raise FileNotFoundError(
        f"No files matching '*_clean.wav' were found inside:\n"
        f"{INPUT_DIR}"
    )


# --------------------------------------------------------
# Load models once
# --------------------------------------------------------

print("Loading WhisperX model...")

model = whisperx.load_model(
    "large-v3",
    device=device,
    compute_type=compute_type,
    language=language
)

print("Loading diarisation model...")

diarize_model = whisperx.diarize.DiarizationPipeline(
    use_auth_token=HF_TOKEN,
    device=device
)


# --------------------------------------------------------
# Process each audio file
# --------------------------------------------------------

for index, audio_file in enumerate(
    audio_files,
    start=1
):
    relative_folder = (
        audio_file.parent.relative_to(INPUT_DIR)
    )

    output_folder = (
        OUTPUT_DIR / relative_folder
    )

    output_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    base_name = (
        audio_file.stem.removesuffix("_clean")
    )

    output_txt = (
        output_folder
        / f"{base_name}_transcript.txt"
    )

    output_csv = (
        output_folder
        / f"{base_name}_transcript.csv"
    )

    print("\n" + "=" * 70)
    print(
        f"[{index}/{total_files}] "
        f"{audio_file.relative_to(INPUT_DIR)}"
    )

    if (
        output_txt.exists()
        and output_csv.exists()
    ):
        print(
            "✓ Skipping — transcript files already exist"
        )
        continue

    try:
        print("Loading audio...")

        audio = whisperx.load_audio(
            str(audio_file)
        )

        print("Transcribing...")

        result = model.transcribe(
            audio,
            batch_size=batch_size,
            language=language,
            task="transcribe"
        )

        print("Running diarisation...")

        diarize_segments = diarize_model(
            str(audio_file),
            min_speakers=min_speakers,
            max_speakers=max_speakers
        )

        print("Assigning speakers...")

        result = whisperx.assign_word_speakers(
            diarize_segments,
            result
        )

        segments = result["segments"]


        # ------------------------------------------------
        # Save plain-text transcript
        # ------------------------------------------------

        with open(
            output_txt,
            "w",
            encoding="utf-8"
        ) as file:
            for segment in segments:
                speaker = segment.get(
                    "speaker",
                    "UNKNOWN"
                )

                start = segment.get(
                    "start",
                    0
                )

                end = segment.get(
                    "end",
                    0
                )

                text = segment.get(
                    "text",
                    ""
                ).strip()

                file.write(
                    f"[{start:.2f} - {end:.2f}] "
                    f"{speaker}: {text}\n"
                )


        # ------------------------------------------------
        # Save CSV transcript
        # ------------------------------------------------

        with open(
            output_csv,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.writer(file)

            writer.writerow([
                "file",
                "batch",
                "start",
                "end",
                "speaker",
                "text"
            ])

            batch_name = (
                relative_folder.as_posix()
                if relative_folder != Path(".")
                else ""
            )

            for segment in segments:
                writer.writerow([
                    audio_file.name,
                    batch_name,
                    segment.get("start", ""),
                    segment.get("end", ""),
                    segment.get(
                        "speaker",
                        "UNKNOWN"
                    ),
                    segment.get(
                        "text",
                        ""
                    ).strip()
                ])


        print(
            f"✓ Saved: "
            f"{output_txt.relative_to(PROJECT_ROOT)}"
        )

        print(
            f"✓ Saved: "
            f"{output_csv.relative_to(PROJECT_ROOT)}"
        )

    except Exception as error:
        print(
            f"✗ Failed: {audio_file.name}"
        )

        print(
            f"  Error: {error}"
        )

        print(
            "  Continuing with the next file..."
        )

        continue


print("\n" + "=" * 70)
print("Done.")
