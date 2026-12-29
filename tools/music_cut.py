#!/usr/bin/env python3
"""End a shipped music file earlier, with a fade (for applause after the last note of a live recording).

  python3 -I tools/music_cut.py <audio/name.m4a> <fade start s> <end s> <out.m4a>

Decodes the file, keeps 0 to <end>, fades from <fade start> to silence at <end>, and encodes mono AAC-LC
at 96 kbps: twice the rate of tools/music.py, so that this second encoding adds no audible loss. Level
and start stay as they were. Then update the sha256 and `conversion` in audio/LOCK.json. Needs ffmpeg.
"""
import subprocess, sys

def main(src, fade, end, out):
    fade, end = float(fade), float(end)
    assert 0 < fade < end and src != out
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src,
                    "-af", f"atrim=end={end},afade=t=out:st={fade}:d={end - fade}:curve=hsin",
                    "-map_metadata", "-1", "-c:a", "aac", "-b:a", "96k", "-ac", "1", "-ar", "44100",
                    "-fflags", "+bitexact", "-flags:a", "+bitexact", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
