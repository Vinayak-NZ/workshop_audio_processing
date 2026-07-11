# Offline Audio Transcription, Review, and Translation Pipeline

## Purpose

This RProject provides a reproducible, offline workflow for processing recorded co-creation workshops.

It was developed to support the **YEAH! project**, including the transcription and review of multilingual workshop recordings. The current configuration is set up for:

- Romanian audio transcription
- speaker diarisation
- human quality assurance of Romanian transcripts
- Romanian-to-English translation
- preservation of timestamps, speaker labels, and batch structure

The workflow is designed for research use. Audio is processed locally on the computer after the required models have been downloaded.

## Workflow

```text
Raw audio
   ↓
Audio preprocessing and cleaning
   ↓
Romanian transcription with speaker labels
   ↓
DOCX export for human quality assurance
   ↓
Human correction of Romanian transcript
   ↓
Romanian-to-English translation
```

The machine-readable CSV files should be preserved throughout the workflow. DOCX files are generated to make human review easier.

---

# Project structure

```text
workshop_audio_processing/
├── audio/
│   ├── raw audio files
│   └── clean/
│       ├── batch_01/
│       ├── batch_02/
│       └── ...
├── output/
│   ├── transcripts/
│   │   ├── batch_01/
│   │   ├── batch_02/
│   │   └── ...
│   ├── review/
│   │   ├── batch_01/
│   │   ├── batch_02/
│   │   └── ...
│   └── translations/
│       ├── batch_01/
│       ├── batch_02/
│       └── ...
├── scripts/
│   ├── 00_pre_process.py
│   ├── 01_transcript_audio.py
│   ├── 02_translate_transcripts.py
│   └── 04_export_review_docx.py
├── .env
├── .gitignore
├── .venv/
├── .venv-translate/
├── requirements.txt
├── requirements-translate.txt
└── README.md
```

---

# Requirements

## macOS software

The preprocessing step requires FFmpeg.

Check whether it is installed:

```bash
ffmpeg -version
ffprobe -version
```

Install it with Homebrew if needed:

```bash
brew install ffmpeg
```

## Python environments

This project uses two separate virtual environments because the transcription and translation tools require different PyTorch versions.

### Transcription environment

```text
.venv
```

Used for:

- audio preprocessing
- WhisperX transcription
- speaker diarisation
- DOCX export

### Translation environment

```text
.venv-translate
```

Used for:

- Romanian-to-English translation

Do not delete these folders while the project is in active use. They should not be committed to Git.

---

# Hugging Face access token

Speaker diarisation requires a Hugging Face access token.

Create a `.env` file in the project root:

```text
HF_TOKEN=hf_your_token_here
```

Do not add quotation marks around the token.

The `.env` file must be included in `.gitignore`:

```text
.env
.venv/
.venv-translate/
```

The token is used to download the diarisation model. Audio and transcript files remain local during processing.

---

# Starting a new RStudio session

Open the project in RStudio, then open the **Terminal** tab.

Move to the project directory if needed:

```bash
cd ~/Documents/projects/workshop_audio_processing
```

Check the current folder:

```bash
pwd
```

---

# Step 1: preprocess the audio

## Script

```text
scripts/00_pre_process.py
```

## Purpose

This script:

- finds supported audio files directly inside `audio/`
- converts them to mono 16 kHz WAV files
- applies speech-oriented filtering
- places up to three files in each batch folder
- skips files that have already been processed

Supported source formats:

```text
.m4a
.mp3
.wav
.aac
.flac
```

## Input

Place raw audio files directly inside:

```text
audio/
```

Do not place raw files inside `audio/clean/`.

## Change the number of files per batch

Edit this line in `00_pre_process.py`:

```python
FILES_PER_BATCH = 3
```

For example:

```python
FILES_PER_BATCH = 5
```

## Run the script

Activate the transcription environment:

```bash
source .venv/bin/activate
```

Run:

```bash
python scripts/00_pre_process.py
```

## Output

```text
audio/clean/batch_01/
audio/clean/batch_02/
...
```

Files are saved as:

```text
original_filename_clean.wav
```

## Audio cleaning applied

The script uses FFmpeg to:

- resample audio to 16 kHz
- convert audio to mono
- remove very low-frequency rumble
- remove unnecessary high-frequency noise
- reduce constant background noise
- normalise changing volume levels

The filter chain is:

```text
highpass=f=80,
lowpass=f=8000,
afftdn,
dynaudnorm
```

---

# Step 2: transcribe the audio

## Script

```text
scripts/01_transcript_audio.py
```

## Purpose

This script:

- searches recursively through `audio/clean/`
- transcribes each WAV file
- assigns anonymous speaker labels
- preserves the batch folder structure
- saves TXT and CSV versions
- skips files for which both output files already exist

## Run one test file

In `01_transcript_audio.py`, set:

```python
TEST_MODE = True
```

Then edit:

```python
TEST_BATCH = "batch_00"
TEST_FILENAME = "romanian_test.wav"
```

The filename must exactly match a file inside:

```text
audio/clean/<batch name>/
```

## Run every cleaned file

Set:

```python
TEST_MODE = False
```

## Change the transcription language

Edit this line:

```python
language = "ro"
```

Common Whisper language codes include:

```text
Romanian   ro
Greek      el
English    en
German     de
French     fr
Spanish    es
Italian    it
Dutch      nl
Danish     da
```

The same value is passed to both model loading and transcription.

## Change the expected number of speakers

Edit:

```python
min_speakers = 1
max_speakers = 8
```

Use a realistic range for the recording. For example:

```python
min_speakers = 2
max_speakers = 6
```

The labels such as `SPEAKER_00` and `SPEAKER_05` are arbitrary acoustic clusters. The numbering does not indicate the order in which speakers first appear, and the same label is not guaranteed to identify the same person in different recordings.

## Run the script

Activate the transcription environment:

```bash
source .venv/bin/activate
```

Run normally:

```bash
python scripts/01_transcript_audio.py
```

For a long or overnight run:

```bash
caffeinate -i python scripts/01_transcript_audio.py
```

Keep the Mac connected to power and leave the lid open.

## Output

```text
output/transcripts/batch_01/
output/transcripts/batch_02/
...
```

Each recording produces:

```text
filename_transcript.txt
filename_transcript.csv
```

CSV columns:

```text
file
batch
start
end
speaker
text
```

The `start` and `end` values are stored in seconds.

## Restarting after interruption

The script skips a recording when both its TXT and CSV files already exist.

If the script is stopped after completing several files, run the same command again. Completed files will be skipped and processing will continue with the next incomplete file.

---

# Step 3: export transcripts for human review

## Script

```text
scripts/04_export_review_docx.py
```

## Purpose

This script converts transcript CSV files into DOCX documents that are easier for a human reviewer to read and correct.

Each segment contains:

- segment number
- formatted timestamp
- speaker label
- one editable Romanian transcript paragraph

## Test one transcript

Set:

```python
TEST_MODE = True
```

Then edit:

```python
TEST_BATCH = "batch_00"
TEST_FILENAME = "romanian_test_transcript.csv"
```

## Export all transcripts

Set:

```python
TEST_MODE = False
```

## Change the document language label

Edit:

```python
DOCUMENT_LANGUAGE = "Romanian"
```

For another language, for example:

```python
DOCUMENT_LANGUAGE = "Greek"
```

## Run the script

Use the transcription environment:

```bash
source .venv/bin/activate
python scripts/04_export_review_docx.py
```

## Output

```text
output/review/batch_01/
output/review/batch_02/
...
```

Files are saved as:

```text
filename_review.docx
```

## Reviewer instructions

The reviewer should:

- listen to the corresponding audio
- edit the Romanian transcript paragraph directly
- correct words, punctuation, spelling, omissions, and additions
- save the DOCX after editing

The reviewer must not:

- use Track Changes
- use comments as a substitute for corrections
- edit segment headings
- edit timestamps
- edit speaker labels
- delete or rename the transcript label
- move paragraphs between segments

Only the spoken transcript paragraph should be edited.

---

# Step 4: import the reviewed DOCX files

A separate import script is needed to transfer the corrected Romanian paragraphs from the reviewed DOCX files back into structured CSV files.

The intended future script name is:

```text
scripts/05_import_review_docx.py
```

The reviewed Romanian text should be imported before translation. Translation should not be run on the unreviewed machine transcript when human quality assurance is required.

Recommended output:

```text
output/transcripts_reviewed/
```

The original ASR transcript should be retained for auditability.

---

# Step 5: translate reviewed transcripts into English

## Script

```text
scripts/02_translate_transcripts.py
```

> Although the file is currently numbered `02`, translation should take place only after Romanian quality assurance and import of the reviewed text.

## Purpose

This script:

- reads transcript CSV files
- translates Romanian text into English
- keeps the original seconds columns
- adds readable timestamps
- preserves Romanian and English text
- saves TXT and CSV outputs
- preserves the batch folder structure

The current translation model is:

```text
Helsinki-NLP/opus-mt-roa-en
```

## Translation environment

Deactivate another environment first if necessary:

```bash
deactivate
```

Activate the translation environment:

```bash
source .venv-translate/bin/activate
```

## Test one transcript

Set:

```python
TEST_MODE = True
```

Then edit:

```python
TEST_BATCH = "batch_00"
TEST_FILENAME = "romanian_test_transcript.csv"
```

## Translate all transcripts

Set:

```python
TEST_MODE = False
```

## Run the script

```bash
python scripts/02_translate_transcripts.py
```

For a long run:

```bash
caffeinate -i python scripts/02_translate_transcripts.py
```

## Output

```text
output/translations/batch_01/
output/translations/batch_02/
...
```

Each transcript produces:

```text
filename_translated.txt
filename_translated.csv
```

The translated CSV includes:

```text
file
batch
start
end
speaker
text
start_time
end_time
text_ro
text_en
```

## Change the translation language

The currently selected Marian model translates Romance languages, including Romanian, into English.

Current settings:

```python
MODEL_NAME = "Helsinki-NLP/opus-mt-roa-en"
TARGET_LANGUAGE_PREFIX = ">>eng<< "
```

To translate another source or target language, both the model and, where required, the target-language prefix must be changed.

Do not change only the prefix without confirming that the selected model supports the desired language pair.

Examples of model naming patterns on Hugging Face include:

```text
Helsinki-NLP/opus-mt-roa-en
Helsinki-NLP/opus-mt-en-ro
Helsinki-NLP/opus-mt-de-en
Helsinki-NLP/opus-mt-fr-en
```

Before changing models:

1. confirm the source and target languages supported by the model
2. check whether a language prefix is required
3. test one reviewed transcript with `TEST_MODE = True`
4. manually compare a sample of the output with the source transcript

---

# Recommended script order

The recommended sequence is:

```bash
source .venv/bin/activate
python scripts/00_pre_process.py
python scripts/01_transcript_audio.py
python scripts/04_export_review_docx.py
```

Then complete human Romanian transcript review.

After a reviewed-DOCX import script has been implemented and run:

```bash
deactivate
source .venv-translate/bin/activate
python scripts/02_translate_transcripts.py
```

For overnight transcription:

```bash
source .venv/bin/activate
caffeinate -i python scripts/01_transcript_audio.py
```

For overnight translation:

```bash
deactivate
source .venv-translate/bin/activate
caffeinate -i python scripts/02_translate_transcripts.py
```

---

# Test mode

Several scripts include a test mode.

Use:

```python
TEST_MODE = True
```

to process only one named file.

Use:

```python
TEST_MODE = False
```

to process every matching file recursively.

Always run a representative test file before processing an entire dataset.

---

# Re-running scripts

The scripts generally skip outputs that already exist.

This makes interrupted runs resumable. However:

- preprocessing skips an output WAV that already exists
- transcription skips a file only when both TXT and CSV outputs exist
- DOCX export skips an existing review document when `SKIP_EXISTING = True`
- translation skips a file only when both translated TXT and CSV outputs exist

Delete or rename an existing output if it needs to be regenerated.

---

# Data handling

Recommended practice:

- retain the original audio
- retain the cleaned audio
- retain the original ASR transcript
- retain the human-reviewed Romanian transcript
- retain the English translation
- do not overwrite original files
- do not commit audio, transcripts, tokens, or participant data to a public Git repository
- store identifiable research data according to the approved data-management and ethics procedures

Suggested `.gitignore` entries:

```text
.env
.venv/
.venv-translate/
audio/
output/
.DS_Store
```

---

# Reproducibility

Keep separate dependency files for the two environments:

```text
requirements.txt
requirements-translate.txt
```

Install transcription dependencies with:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

Install translation dependencies with:

```bash
source .venv-translate/bin/activate
pip install -r requirements-translate.txt
```

FFmpeg is installed separately through Homebrew and is not managed by `pip`.

---

# Troubleshooting

## The script cannot find a file

Check the current directory:

```bash
pwd
```

List scripts:

```bash
ls -la scripts
```

List hidden files and environments:

```bash
ls -la
```

Check the active Python:

```bash
which python
```

For transcription, it should point to:

```text
.../workshop_audio_processing/.venv/bin/python
```

For translation, it should point to:

```text
.../workshop_audio_processing/.venv-translate/bin/python
```

## The Mac sleeps during processing

Run the script through `caffeinate`:

```bash
caffeinate -i python scripts/<script_name>.py
```

Keep the Mac connected to power and leave the lid open.

## Romanian characters look corrupted in Excel

The transcript CSV is written using UTF-8. Import the CSV explicitly as UTF-8 rather than opening it with a legacy encoding.

Review the file in RStudio, VS Code, LibreOffice, or another UTF-8-aware editor to determine whether the file itself is corrupted or only displayed incorrectly.

## A script appears to do nothing

Look for an error above the terminal prompt. Model downloads and model loading can take several minutes on the first run.

---

# Current limitations

- speaker labels are anonymous and recording-specific
- diarisation can make mistakes when voices overlap or speakers sound similar
- transcription quality depends strongly on microphone placement, noise, reverberation, and overlapping speech
- translation models reproduce errors present in the source transcript
- human quality assurance is therefore required before final translation and analysis
- the reviewed-DOCX import step still needs to be implemented

---


