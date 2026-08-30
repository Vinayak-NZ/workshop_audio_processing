from pathlib import Path
import math
import subprocess

# --------------------------------------------------------
# Project folders
# --------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "audio"
OUTPUT_DIR = INPUT_DIR / "clean"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------
# Settings
# --------------------------------------------------------

FILES_PER_BATCH = 3

AUDIO_EXTENSIONS = {
    ".m4a",
    ".mp3",
    ".mp4",
    ".mov",
    ".wav",
    ".aac",
    ".flac",
}

# Video-container formats that should use safer preprocessing.
VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
}

# --------------------------------------------------------
# Find source audio files
# --------------------------------------------------------

# Only look directly inside audio/.
# This prevents the script from processing files already inside audio/clean/.
audio_files = sorted(
    file
    for file in INPUT_DIR.iterdir()
    if file.is_file() and file.suffix.lower() in AUDIO_EXTENSIONS
)

total_files = len(audio_files)
total_batches = (
    math.ceil(total_files / FILES_PER_BATCH)
    if total_files
    else 0
)

print(f"Found {total_files} source audio files.")
print(
    f"Creating {total_batches} batches of up to "
    f"{FILES_PER_BATCH} files.\n"
)

if total_files == 0:
    raise FileNotFoundError(
        f"No supported audio files were found directly inside:\n"
        f"{INPUT_DIR}"
    )

# --------------------------------------------------------
# Process each file
# --------------------------------------------------------

successful = 0
skipped = 0
failed = 0

for index, audio_file in enumerate(audio_files):

    # Batch numbering starts at 1:
    # files 1–3 -> batch_01
    # files 4–6 -> batch_02
    # etc.
    batch_number = (index // FILES_PER_BATCH) + 1
    batch_name = f"batch_{batch_number:02d}"

    batch_dir = OUTPUT_DIR / batch_name
    batch_dir.mkdir(parents=True, exist_ok=True)

    output_file = batch_dir / f"{audio_file.stem}_clean.wav"

    print("=" * 70)
    print(
        f"[{index + 1}/{total_files}] "
        f"{audio_file.name} -> {batch_name}"
    )

    if output_file.exists():
        print(
            f"✓ Skipping: "
            f"{output_file.relative_to(PROJECT_ROOT)}"
        )
        skipped += 1
        continue

    file_extension = audio_file.suffix.lower()

    # ----------------------------------------------------
    # MP4/MOV: extract audio without denoising or dynamic
    # normalisation, as these filters caused fading in at
    # least one video-derived recording.
    # ----------------------------------------------------

    if file_extension in VIDEO_EXTENSIONS:
        print(
            "  Video container detected: extracting audio "
            "without denoising or dynamic normalisation."
        )

        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(audio_file),

            # Ignore any video stream.
            "-vn",

            # Use the first available audio stream.
            "-map",
            "0:a:0",

            # Convert to mono, 16 kHz WAV.
            "-ar",
            "16000",
            "-ac",
            "1",

            str(output_file),
        ]

    # ----------------------------------------------------
    # Other audio files: use the original speech-oriented
    # cleaning chain.
    # ----------------------------------------------------

    else:
        print(
            "  Audio file detected: applying speech-oriented "
            "cleaning."
        )

        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(audio_file),

            # Convert to mono, 16 kHz WAV.
            "-ar",
            "16000",
            "-ac",
            "1",

            # Speech-oriented filtering.
            "-af",
            (
                "highpass=f=80,"
                "lowpass=f=8000,"
                "afftdn,"
                "dynaudnorm"
            ),

            str(output_file),
        ]

    try:
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )

        print(
            f"✓ Saved: "
            f"{output_file.relative_to(PROJECT_ROOT)}"
        )
        successful += 1

    except subprocess.CalledProcessError as error:
        print(f"✗ Failed: {audio_file.name}")

        if error.stderr:
            # Show only the final FFmpeg messages.
            error_lines = error.stderr.strip().splitlines()
            print("\n".join(error_lines[-8:]))

        failed += 1
        print("Continuing with the next file...")

# --------------------------------------------------------
# Summary
# --------------------------------------------------------

print("\n" + "=" * 70)
print("Preprocessing complete.")
print(f"Successfully processed: {successful}")
print(f"Already existed:       {skipped}")
print(f"Failed:                {failed}")
