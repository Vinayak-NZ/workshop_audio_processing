# Offline Audio Transcription, Review, and Translation Pipeline

## TL;DR: Setup and run the pipeline

To use this code:

1. Click **`<> Code`** on GitHub and select **Download ZIP**.
2. Unzip the downloaded file.
3. Open the `workshop_audio_processing` RStudio Project.
4. Create a free Hugging Face account: https://huggingface.co/join
5. Create a Hugging Face **Read** access token:
   - https://huggingface.co/settings/tokens
   - Click **New token**
   - Give the token a name
   - Select **Read**
   - Copy the generated token.
6. In the project root, create a file named `.env` containing:

   ```text
   HF_TOKEN=hf_your_token_here
   ```

   Replace `hf_your_token_here` with your own token.

7. While signed in to the same Hugging Face account, accept the access conditions for the following models:

   - https://huggingface.co/pyannote/speaker-diarization-3.1
   - https://huggingface.co/pyannote/segmentation-3.0

8. Open the project in **RStudio** and switch to the **Terminal** tab.

---

9. Type the following into the **Terminal** tab if running transcription for the first time:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

*For future sessions when running transcription, simply activate the existing environment:*

```bash
source .venv/bin/activate
```

---

10. Edit the transcription language. 

Open:

```text
scripts/01_transcript_audio.py
```

Edit:

```python
language = "ro"
```

Common Whisper language codes:

| Language | Code |
|----------|------|
| Romanian | `ro` |
| Greek | `el` |
| English | `en` |
| German | `de` |
| French | `fr` |
| Spanish | `es` |
| Italian | `it` |
| Dutch | `nl` |

---

11. Add the audio files. 

Place all original recordings inside:

```text
audio/
```

---

12. Pre-process audio files. 

```bash
python scripts/00_pre_process.py
```

---

13. Test the transcription and then run. 

For a single test recording, edit the aforementioned python script:

```python
TEST_MODE = True
```

For all recordings, edit the aforementioned python script:

```python
TEST_MODE = False
```

Type the following into the **Terminal** tab:

```bash
python scripts/01_transcript_audio.py
```

---

14. Export transcripts for human review. Type the following into the **Terminal** tab:  

```bash
python scripts/02_export_review_docx.py
```

Reviewers should:

- edit **only** the spoken transcript paragraphs
- not edit timestamps
- not edit speaker labels
- not edit headings
- not use Track Changes

---

15. Create the translation environment (only once)

Deactivate the transcription environment in the **Terminal** tab:

```bash
deactivate
```

Create the translation environment in the **Terminal** tab:

```bash
python3 -m venv .venv-translate
source .venv-translate/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-translate.txt
```

For future sessions, simply activate it:

```bash
source .venv-translate/bin/activate
```

---

16. Specify the translation model. 

Open:

```text
scripts/02_translate_transcripts.py
```

Current settings:

```python
MODEL_NAME = "Helsinki-NLP/opus-mt-roa-en"
TARGET_LANGUAGE_PREFIX = ">>eng<< "
```

---

16. Translate the reviewed transcripts. 

For a single transcript:

```python
TEST_MODE = True
```

For all transcripts:

```python
TEST_MODE = False
```

Run:

```bash
python scripts/02_translate_transcripts.py
```

