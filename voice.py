import asyncio
import edge_tts

SCRIPT = (
    "In this town, nobody goes outside after midnight. "
    "Every window is locked, and every streetlamp flickers at exactly twelve. "
    "They say the old clocktower hides a secret beneath the square. "
    "Last night, someone left the gate wide open. "
    "And whatever was waiting inside finally stepped onto the street."
)

def fmt_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

async def main():
    communicate = edge_tts.Communicate(SCRIPT, voice="en-US-ChristopherNeural", rate="+5%", boundary="WordBoundary")
    words = []
    audio_chunks = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_chunks.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            start = chunk["offset"] / 10_000_000
            dur = chunk["duration"] / 10_000_000
            words.append({"text": chunk["text"].upper(), "start": start, "end": start + dur})

    with open("voice.mp3", "wb") as af:
        af.write(audio_chunks)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,58,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,40,40,230,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    chunk_size = 3
    for i in range(0, len(words), chunk_size):
        group = words[i:i+chunk_size]
        for j, active in enumerate(group):
            t0 = active["start"]
            t1 = group[j+1]["start"] if j + 1 < len(group) else (words[i+chunk_size]["start"] if i + chunk_size < len(words) else active["end"] + 0.3)
            parts = []
            for k, w in enumerate(group):
                if k == j:
                    parts.append("{\\c&H0000FFFF&}" + w["text"] + "{\\c&H00FFFFFF&}")
                else:
                    parts.append(w["text"])
            events.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},Default,,0,0,0,,{' '.join(parts)}")

    with open("subtitles.ass", "w") as sf:
        sf.write(header + "\n".join(events) + "\n")

asyncio.run(main())
