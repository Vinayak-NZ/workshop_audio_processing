#!/bin/bash

mkdir -p audio/clean

FILES=(
"04_05_2026_01.m4a"
"04_05_2026_02.m4a"
"04_05_2026_03.m4a"
"05_05_2026_01.m4a"
"05_05_2026_02.m4a"
"11_05_2026.m4a"
"12_05_2026_01.m4a"
"12_05_2026_02.m4a"
"19_05_2026.mp3"
"21_05_2026.m4a"
"25_05_2026.m4a"
"27_05_2026.m4a"
)

for FILE in "${FILES[@]}"
do
    BASENAME=$(basename "$FILE")
    NAME="${BASENAME%.*}"

    echo "Processing $FILE..."

    ffmpeg -y \
        -i "audio/$FILE" \
        -ar 16000 \
        -ac 1 \
        -af "highpass=f=80,lowpass=f=8000,loudnorm" \
        "audio/clean/${NAME}_clean.wav"

done

echo "Finished!"