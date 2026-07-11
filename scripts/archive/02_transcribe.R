library(reticulate)
library(here)

use_virtualenv("transcribe-env", required = TRUE)

fw <- import("faster_whisper")

model <- fw$WhisperModel(
  "distil-large-v3",
  device="cpu",
  compute_type="int8"
)

audio_file <- here("audio", "greek_test.m4a")

result <- model$transcribe(
  audio_file,
  language = "el",
  task = "transcribe"
)

segments <- result[[1]]

transcript <- c()

for (segment in iterate(segments)) {
  line <- sprintf(
    "[%.2f - %.2f] %s",
    segment$start,
    segment$end,
    segment$text
  )
  print(line)
  transcript <- c(transcript, line)
}

writeLines(transcript, here("output", "transcript_test.txt"))