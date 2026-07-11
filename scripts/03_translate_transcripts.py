import csv
from pathlib import Path

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


# --------------------------------------------------------
# Project folders
# --------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "output" / "transcripts"
OUTPUT_DIR = PROJECT_ROOT / "output" / "translations"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------
# Translation settings
# --------------------------------------------------------

MODEL_NAME = "Helsinki-NLP/opus-mt-roa-en"

# This multilingual Marian model expects a target-language prefix.
TARGET_LANGUAGE_PREFIX = ">>eng<< "

# Set to True to translate one test transcript.
# Set to False to translate all transcript CSV files.
TEST_MODE = True

# Only used when TEST_MODE = True.
TEST_BATCH = "batch_00"
TEST_FILENAME = "romanian_test_transcript.csv"


# --------------------------------------------------------
# Timestamp formatting
# --------------------------------------------------------

def format_timestamp(seconds) -> str:
    """
    Convert seconds into HH:MM:SS.mmm format.

    Examples:
        0.031   -> 00:00:00.031
        125.4   -> 00:02:05.400
        3723.25 -> 01:02:03.250
    """
    if seconds in ("", None):
        return ""

    try:
        total_seconds = float(seconds)
    except (TypeError, ValueError):
        return ""

    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    remaining_seconds = total_seconds % 60

    return (
        f"{hours:02d}:"
        f"{minutes:02d}:"
        f"{remaining_seconds:06.3f}"
    )


# --------------------------------------------------------
# Select transcript files
# --------------------------------------------------------

if TEST_MODE:
    test_file = INPUT_DIR / TEST_BATCH / TEST_FILENAME

    if not test_file.exists():
        raise FileNotFoundError(
            f"Test transcript not found:\n{test_file}"
        )

    transcript_files = [test_file]

    print("Running in TEST MODE")
    print(
        f"Processing: "
        f"{test_file.relative_to(INPUT_DIR)}"
    )

else:
    transcript_files = sorted(
        INPUT_DIR.rglob("*_transcript.csv")
    )

    print(
        f"Found {len(transcript_files)} transcript files."
    )

if not transcript_files:
    raise FileNotFoundError(
        f"No transcript CSV files were found inside:\n"
        f"{INPUT_DIR}"
    )


# --------------------------------------------------------
# Load translation model once
# --------------------------------------------------------

print("Loading Romanian-to-English translation model...")

tokenizer = AutoTokenizer.from_pretrained(
    MODEL_NAME
)

model = AutoModelForSeq2SeqLM.from_pretrained(
    MODEL_NAME,
    low_cpu_mem_usage=False
)

model.eval()

print("Translation model loaded.")


# --------------------------------------------------------
# Translation function
# --------------------------------------------------------

def translate_text(text: str) -> str:
    """
    Translate one Romanian transcript segment into English.
    """
    text = text.strip()

    if not text:
        return ""

    # Add the English target-language prefix required by this model.
    prefixed_text = TARGET_LANGUAGE_PREFIX + text

    inputs = tokenizer(
        prefixed_text,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    with torch.inference_mode():
        translated_tokens = model.generate(
            **inputs,
            max_new_tokens=512,
            num_beams=4
        )

    translation = tokenizer.batch_decode(
        translated_tokens,
        skip_special_tokens=True
    )[0]

    return translation.strip()


# --------------------------------------------------------
# Process transcript files
# --------------------------------------------------------

total_files = len(transcript_files)

for file_index, input_csv in enumerate(
    transcript_files,
    start=1
):
    relative_folder = (
        input_csv.parent.relative_to(INPUT_DIR)
    )

    output_folder = OUTPUT_DIR / relative_folder
    output_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    base_name = input_csv.stem.removesuffix(
        "_transcript"
    )

    output_csv = (
        output_folder
        / f"{base_name}_translated.csv"
    )

    output_txt = (
        output_folder
        / f"{base_name}_translated.txt"
    )

    print("\n" + "=" * 70)
    print(
        f"[{file_index}/{total_files}] "
        f"{input_csv.relative_to(INPUT_DIR)}"
    )

    if output_csv.exists() and output_txt.exists():
        print(
            "✓ Skipping — translated files already exist"
        )
        continue

    try:
        # Read transcript CSV.
        with open(
            input_csv,
            "r",
            encoding="utf-8-sig"
        ) as file:
            reader = csv.DictReader(file)
            rows = list(reader)

        if not rows:
            print("✗ Transcript CSV is empty")
            print("  Continuing with the next file...")
            continue

        if "text" not in rows[0]:
            raise KeyError(
                "The transcript CSV does not contain "
                "a column named 'text'."
            )

        translated_rows = []

        for row_index, row in enumerate(
            rows,
            start=1
        ):
            romanian_text = row.get(
                "text",
                ""
            ).strip()

            print(
                f"  Translating segment "
                f"{row_index}/{len(rows)}"
            )

            english_text = translate_text(
                romanian_text
            )

            translated_row = dict(row)

            # Preserve original timestamps in seconds.
            translated_row["start_time"] = (
                format_timestamp(
                    row.get("start", "")
                )
            )

            translated_row["end_time"] = (
                format_timestamp(
                    row.get("end", "")
                )
            )

            # Preserve Romanian text and add English translation.
            translated_row["text_ro"] = romanian_text
            translated_row["text_en"] = english_text

            translated_rows.append(
                translated_row
            )

        # Keep original columns and add translated columns.
        fieldnames = list(rows[0].keys())

        for column in [
            "start_time",
            "end_time",
            "text_ro",
            "text_en"
        ]:
            if column not in fieldnames:
                fieldnames.append(column)

        # Save translated CSV.
        with open(
            output_csv,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )

            writer.writeheader()
            writer.writerows(translated_rows)

        # Save readable English transcript.
        with open(
            output_txt,
            "w",
            encoding="utf-8"
        ) as file:
            for row in translated_rows:
                start_time = row.get(
                    "start_time",
                    ""
                )

                end_time = row.get(
                    "end_time",
                    ""
                )

                speaker = row.get(
                    "speaker",
                    "UNKNOWN"
                )

                english_text = row.get(
                    "text_en",
                    ""
                )

                file.write(
                    f"[{start_time} - {end_time}] "
                    f"{speaker}: "
                    f"{english_text}\n"
                )

        print(
            f"✓ Saved: "
            f"{output_csv.relative_to(PROJECT_ROOT)}"
        )

        print(
            f"✓ Saved: "
            f"{output_txt.relative_to(PROJECT_ROOT)}"
        )

    except Exception as error:
        print(f"✗ Failed: {input_csv.name}")
        print(f"  Error: {error}")
        print("  Continuing with the next file...")
        continue


print("\n" + "=" * 70)
print("Translation complete.")
