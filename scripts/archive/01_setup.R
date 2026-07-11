# Install R packages
install.packages(c("reticulate", "fs", "here"))

# Load packages
library(reticulate)
library(fs)
library(here)

# Create folders if needed
dir_create(here("audio"))
dir_create(here("output"))

# Create a local Python environment for this project
virtualenv_create("transcribe-env")

# Tell R to use it
use_virtualenv("transcribe-env", required = TRUE)

# Install Python packages
py_install(c(
  "faster-whisper",
  "whisperx",
  "torch",
  "torchaudio"
), envname = "transcribe-env", pip = TRUE)