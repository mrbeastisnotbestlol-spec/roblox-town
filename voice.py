"""Generate a dramatic 60-second narration with edge-tts.

Writes voice.mp3 and a matching subtitles.srt in the current directory.
Subtitle timings come from edge-tts sentence-boundary events.
"""

import asyncio
import re
from datetime import timedelta

import edge_tts

VOICE = "en-US-GuyNeural"
RATE = "-15%"
VOLUME = "+0%"

TEXT = (
    "In this town, everyone has a secret. "
    "Behind every friendly smile, a hidden past. "
    "The mayor swears he never stole a thing... but the town safe tells a different story. "
    "The baker's bread rises before dawn... because he's been up all night, burying evidence. "
    "Old Mrs. Higgins feeds her cats at midnight... or does she feed something else? "
    "The sheriff wears a clean star, but his boots are always muddy from places he refuses to name. "
    "And the new kid in town? Nobody knows where he came from. "
    "The mailman knows your name, your face, and every lock you've ever changed. "
    "And the old clock tower struck thirteen once... nobody talks about that night. "
    "Only one thing is certain: in this town, secrets never stay buried. "
    "They just wait... for someone to dig."
)

AUDIO_FILE = "voice.mp3"
SRT_FILE = "subtitles.srt"


def fmt_srt(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_subtitles(events):
    """Turn sentence-boundary events into SRT entries."""
    subs = []
    for ev in events:
        begin = ev["offset"] / 10_000_000
        end = (ev["offset"] + ev["duration"]) / 10_000_000
        end = max(end, begin + 0.6)
        subs.append((begin, end, ev["text"].strip()))

    # clamp so lines never overlap
    for i in range(1, len(subs)):
        if subs[i][0] < subs[i - 1][1] + 0.02:
            subs[i] = (subs[i - 1][1] + 0.02, subs[i][1], subs[i][2])
    return subs


async def main() -> None:
    communicate = edge_tts.Communicate(TEXT, VOICE, rate=RATE, volume=VOLUME)
    events = []

    with open(AUDIO_FILE, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "SentenceBoundary":
                events.append(chunk)

    subs = build_subtitles(events)

    with open(SRT_FILE, "w") as f:
        for i, (begin, end, text) in enumerate(subs, 1):
            f.write(f"{i}\n{fmt_srt(begin)} --> {fmt_srt(end)}\n{text}\n\n")

    print(f"wrote {AUDIO_FILE} and {SRT_FILE} ({len(subs)} subtitle lines)")


if __name__ == "__main__":
    asyncio.run(main())
