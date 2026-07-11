import csv
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


# --------------------------------------------------------
# Project folders
# --------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "output" / "transcripts"
OUTPUT_DIR = PROJECT_ROOT / "output" / "review"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------
# Export settings
# --------------------------------------------------------

# Set to True to export only one test transcript.
# Set to False to export all transcript CSV files.
TEST_MODE = False

# Only used when TEST_MODE = True.
TEST_BATCH = "batch_00"
TEST_FILENAME = "romanian_test_transcript.csv"

DOCUMENT_LANGUAGE = "Romanian"
GENERATED_BY = "WhisperX"

# If both the CSV and DOCX already exist, the DOCX is not overwritten.
SKIP_EXISTING = True


# --------------------------------------------------------
# Timestamp formatting
# --------------------------------------------------------

def format_timestamp(seconds) -> str:
    """
    Convert numeric seconds into HH:MM:SS.mmm format.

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
        return str(seconds)

    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    remaining_seconds = total_seconds % 60

    return (
        f"{hours:02d}:"
        f"{minutes:02d}:"
        f"{remaining_seconds:06.3f}"
    )


# --------------------------------------------------------
# DOCX formatting helpers
# --------------------------------------------------------

def set_cell_or_paragraph_keep_with_next(paragraph) -> None:
    """
    Prevent a label paragraph from becoming separated from the
    paragraph that follows it.
    """
    paragraph.paragraph_format.keep_with_next = True


def set_paragraph_bottom_border(paragraph) -> None:
    """
    Add a light horizontal border underneath a paragraph.
    """
    paragraph_properties = paragraph._p.get_or_add_pPr()

    paragraph_borders = paragraph_properties.find(
        qn("w:pBdr")
    )

    if paragraph_borders is None:
        paragraph_borders = OxmlElement("w:pBdr")
        paragraph_properties.append(paragraph_borders)

    bottom_border = OxmlElement("w:bottom")
    bottom_border.set(qn("w:val"), "single")
    bottom_border.set(qn("w:sz"), "4")
    bottom_border.set(qn("w:space"), "8")
    bottom_border.set(qn("w:color"), "D9D9D9")

    paragraph_borders.append(bottom_border)


def configure_document_styles(document: Document) -> None:
    """
    Configure document-wide fonts, spacing and margins.
    """
    section = document.sections[0]

    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.3)
    section.right_margin = Cm(2.3)

    normal_style = document.styles["Normal"]
    normal_style.font.name = "Arial"
    normal_style.font.size = Pt(11)

    normal_style.paragraph_format.space_after = Pt(6)
    normal_style.paragraph_format.line_spacing_rule = (
        WD_LINE_SPACING.SINGLE
    )

    for style_name in [
        "Title",
        "Heading 1",
        "Heading 2"
    ]:
        style = document.styles[style_name]
        style.font.name = "Arial"

    document.styles["Title"].font.size = Pt(20)
    document.styles["Heading 1"].font.size = Pt(15)
    document.styles["Heading 2"].font.size = Pt(12)


def add_metadata_line(
    document: Document,
    label: str,
    value: str
) -> None:
    """
    Add one bold-label metadata line.
    """
    paragraph = document.add_paragraph()

    label_run = paragraph.add_run(f"{label}: ")
    label_run.bold = True

    paragraph.add_run(value)


def add_segment(
    document: Document,
    segment_number: int,
    start_time: str,
    end_time: str,
    speaker: str,
    transcript_text: str
) -> None:
    """
    Add one editable transcript segment to the DOCX.

    The reviewer should edit only the transcript paragraph.
    The segment heading, timestamps and speaker label provide
    stable markers for importing the reviewed document later.
    """
    heading = document.add_heading(
        f"Segment {segment_number:04d}",
        level=2
    )
    set_cell_or_paragraph_keep_with_next(heading)

    time_label = document.add_paragraph()
    time_run = time_label.add_run("Time")
    time_run.bold = True
    set_cell_or_paragraph_keep_with_next(time_label)

    time_value = document.add_paragraph(
        f"{start_time} - {end_time}"
    )
    time_value.paragraph_format.space_after = Pt(5)

    speaker_label = document.add_paragraph()
    speaker_run = speaker_label.add_run("Speaker")
    speaker_run.bold = True
    set_cell_or_paragraph_keep_with_next(speaker_label)

    speaker_value = document.add_paragraph(
        speaker or "UNKNOWN"
    )
    speaker_value.paragraph_format.space_after = Pt(5)

    transcript_label = document.add_paragraph()
    transcript_run = transcript_label.add_run(
        "Romanian transcript — edit this paragraph"
    )
    transcript_run.bold = True
    set_cell_or_paragraph_keep_with_next(
        transcript_label
    )

    transcript_paragraph = document.add_paragraph(
        transcript_text
    )

    transcript_paragraph.paragraph_format.left_indent = (
        Cm(0.5)
    )
    transcript_paragraph.paragraph_format.right_indent = (
        Cm(0.5)
    )
    transcript_paragraph.paragraph_format.space_after = (
        Pt(12)
    )
    transcript_paragraph.paragraph_format.line_spacing = (
        1.15
    )

    set_paragraph_bottom_border(
        transcript_paragraph
    )


# --------------------------------------------------------
# Select transcript files
# --------------------------------------------------------

if TEST_MODE:
    test_file = (
        INPUT_DIR
        / TEST_BATCH
        / TEST_FILENAME
    )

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
        f"Found {len(transcript_files)} "
        f"transcript files."
    )

if not transcript_files:
    raise FileNotFoundError(
        f"No transcript CSV files were found inside:\n"
        f"{INPUT_DIR}"
    )


# --------------------------------------------------------
# Export each transcript
# --------------------------------------------------------

total_files = len(transcript_files)

successful = 0
skipped = 0
failed = 0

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

    output_docx = (
        output_folder
        / f"{base_name}_review.docx"
    )

    print("\n" + "=" * 70)
    print(
        f"[{file_index}/{total_files}] "
        f"{input_csv.relative_to(INPUT_DIR)}"
    )

    if SKIP_EXISTING and output_docx.exists():
        print("✓ Skipping — review document already exists")
        skipped += 1
        continue

    try:
        # utf-8-sig supports CSVs with or without a BOM and
        # helps preserve Romanian diacritics.
        with open(
            input_csv,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:
            reader = csv.DictReader(file)
            rows = list(reader)

        if not rows:
            raise ValueError(
                "The transcript CSV contains no data rows."
            )

        required_columns = {
            "start",
            "end",
            "speaker",
            "text"
        }

        missing_columns = (
            required_columns
            - set(rows[0].keys())
        )

        if missing_columns:
            raise KeyError(
                "The transcript CSV is missing required "
                f"columns: {sorted(missing_columns)}"
            )

        document = Document()
        configure_document_styles(document)

        # ------------------------------------------------
        # Document title and instructions
        # ------------------------------------------------

        document.add_heading(
            f"Transcript review: {base_name}",
            level=0
        )

        batch_name = (
            relative_folder.as_posix()
            if relative_folder != Path(".")
            else ""
        )

        add_metadata_line(
            document,
            "Source CSV",
            input_csv.name
        )

        add_metadata_line(
            document,
            "Batch",
            batch_name or "No batch"
        )

        add_metadata_line(
            document,
            "Language",
            DOCUMENT_LANGUAGE
        )

        add_metadata_line(
            document,
            "Generated by",
            GENERATED_BY
        )

        add_metadata_line(
            document,
            "Segments",
            str(len(rows))
        )

        document.add_paragraph()

        instructions_heading = document.add_heading(
            "Reviewer instructions",
            level=1
        )

        instructions = document.add_paragraph()
        instructions.add_run(
            "Please listen to the corresponding audio and "
            "correct only the Romanian transcript paragraph "
            "under each segment. "
        )
        instructions.add_run(
            "Do not change the segment headings, timestamps, "
            "speaker labels, or the label "
            "“Romanian transcript — edit this paragraph”, "
            "because these fields will be used to transfer "
            "the reviewed text back into CSV."
        ).bold = True

        document.add_page_break()

        # ------------------------------------------------
        # Transcript segments
        # ------------------------------------------------

        for segment_number, row in enumerate(
            rows,
            start=1
        ):
            start_time = format_timestamp(
                row.get("start", "")
            )

            end_time = format_timestamp(
                row.get("end", "")
            )

            speaker = (
                row.get("speaker", "UNKNOWN")
                or "UNKNOWN"
            ).strip()

            transcript_text = (
                row.get("text", "")
                or ""
            ).strip()

            add_segment(
                document=document,
                segment_number=segment_number,
                start_time=start_time,
                end_time=end_time,
                speaker=speaker,
                transcript_text=transcript_text
            )

        # ------------------------------------------------
        # Save
        # ------------------------------------------------

        document.save(output_docx)

        print(
            f"✓ Saved: "
            f"{output_docx.relative_to(PROJECT_ROOT)}"
        )

        successful += 1

    except Exception as error:
        print(f"✗ Failed: {input_csv.name}")
        print(f"  Error: {error}")
        print("  Continuing with the next file...")

        failed += 1
        continue


# --------------------------------------------------------
# Summary
# --------------------------------------------------------

print("\n" + "=" * 70)
print("DOCX export complete.")
print(f"Successfully exported: {successful}")
print(f"Already existed:       {skipped}")
print(f"Failed:                {failed}")
