"""Generate high-quality, natural-sounding multilingual AI voice scenarios (.mp3)
and synchronized WebVTT subtitles (.vtt) for Cordon's Audio Deepfake Awareness Lab.

Outputs directly into frontend/public/media/deepfake/ and writes manifest.json.

Design choices (following voiceover-tts & audio-mixing best practices):
- Uses native Microsoft Edge Neural TTS voices with ZERO pitch shifting (0Hz) so
  English, Hindi and Marathi stay warm, natural and free of robotic formant artifacts.
- Synthesizes each script in one continuous pass so intonation flows naturally across
  sentences (no stitched-chunk seams).
- Adds subtle, context-accurate acoustic shaping (call-center line, mobile memo,
  clean VoIP headset, or voicemail beep) plus a whisper-quiet ambient room floor
  so pauses feel like a real open call rather than dead digital silence.
- Encodes at 44.1 kHz, 96 kbps mono MP3 and normalizes to -16 LUFS / -1.5 dBTP.
- Accounts for lead-in silence / voicemail beep when shifting WebVTT cue timestamps.

Usage:
    python scripts/generate_deepfake_media.py --langs en,hi,mr --force
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.deepfake_catalog import ALL_DEEPFAKE_CASES  # noqa: E402
from app.deepfake_languages import LANGUAGE_BY_CODE, PRIORITY_LANGUAGES  # noqa: E402

MEDIA_ROOT = ROOT / "frontend" / "public" / "media" / "deepfake"
AUDIO_DIR = MEDIA_ROOT / "audio"
SUBS_DIR = MEDIA_ROOT / "subtitles"
MANIFEST_PATH = MEDIA_ROOT / "manifest.json"

SAMPLE_RATE = 44100
MP3_BITRATE = "96k"

# Per-case acoustic profile so each fictional call feels authentic to its setting.
ACOUSTIC_PROFILES: dict[str, str] = {
    "voice-bank-security-call": "call_center",
    "voice-clone-ceo-urgent-wire": "mobile_urgent",
    "voice-tech-support-call": "call_center",
    "voice-clone-family-emergency": "mobile_urgent",
    "voice-hr-recruitment-call": "clean_office",
    "voice-vendor-payment-change": "clean_office",
    "voice-tax-enforcement-call": "call_center",
    "voice-mfa-fatigue-it-call": "clean_office",
    "voice-delivery-fee-voicemail": "voicemail",
    "voice-utility-cutoff-call": "call_center",
}

# Exact lead-in offset added before speech starts (seconds), used to shift VTT cues.
LEAD_IN_SECONDS: dict[str, float] = {
    "call_center": 0.35,
    "mobile_urgent": 0.40,
    "clean_office": 0.25,
    "voicemail": 0.72,  # 0.12s pad + 0.22s beep + 0.38s pause
}


def _fmt_vtt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h = ms_total // 3_600_000
    m = (ms_total % 3_600_000) // 60_000
    s = (ms_total % 60_000) // 1000
    ms = ms_total % 1000
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def _parse_vtt_time(raw: str) -> float:
    cleaned = raw.strip().replace(",", ".")
    parts = cleaned.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return 0.0


def _probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    try:
        return round(float(out), 3)
    except ValueError:
        return 0.0


def _shift_and_clean_vtt(raw_vtt: Path, out_vtt: Path, offset_sec: float, fallback_text: str, total_dur: float) -> None:
    if not raw_vtt.exists() or raw_vtt.stat().st_size < 10:
        end_s = max(offset_sec + 1.0, total_dur - 0.25)
        out_vtt.write_text(
            f"WEBVTT\n\n1\n{_fmt_vtt_time(offset_sec)} --> {_fmt_vtt_time(end_s)}\n{fallback_text.strip()}\n",
            encoding="utf-8",
        )
        return

    text = raw_vtt.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").strip()
    blocks = re.split(r"\n\n+", text)
    out_blocks = ["WEBVTT"]
    cue_idx = 1
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if not lines or lines[0].startswith("WEBVTT") or lines[0].startswith("NOTE"):
            continue
        ts_idx = next((i for i, ln in enumerate(lines) if "-->" in ln), -1)
        if ts_idx == -1:
            continue
        start_raw, end_raw = lines[ts_idx].split("-->", 1)
        start = _parse_vtt_time(start_raw) + offset_sec
        end = _parse_vtt_time(end_raw.strip().split()[0]) + offset_sec
        cue_text = " ".join(lines[ts_idx + 1 :]).strip()
        if not cue_text or end <= start:
            continue
        out_blocks.append(f"{cue_idx}\n{_fmt_vtt_time(start)} --> {_fmt_vtt_time(end)}\n{cue_text}")
        cue_idx += 1

    if cue_idx == 1:
        end_s = max(offset_sec + 1.0, total_dur - 0.25)
        out_blocks.append(f"1\n{_fmt_vtt_time(offset_sec)} --> {_fmt_vtt_time(end_s)}\n{fallback_text.strip()}")

    out_vtt.write_text("\n\n".join(out_blocks) + "\n", encoding="utf-8")


def _synthesize_with_edge_cli(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    raw_mp3: Path,
    raw_vtt: Path,
    tmp_dir: Path,
) -> None:
    txt_file = tmp_dir / "prompt.txt"
    txt_file.write_text(text.strip(), encoding="utf-8")

    last_err = ""
    for attempt in range(4):
        try:
            cmd = [
                "uvx",
                "--from",
                "edge-tts",
                "edge-tts",
                f"--voice={voice}",
                f"--rate={rate}",
                f"--pitch={pitch}",
                f"--file={txt_file}",
                f"--write-media={raw_mp3}",
                f"--write-subtitles={raw_vtt}",
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            if raw_mp3.exists() and raw_mp3.stat().st_size > 2000:
                return
        except subprocess.CalledProcessError as exc:
            last_err = (exc.stderr or b"").decode("utf-8", errors="ignore").strip()[:280]
            print(f"    [edge retry {attempt + 1}] {voice}: {last_err}", flush=True)
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Edge TTS failed for voice={voice}: {last_err}")


def _mix_realistic_call(raw_mp3: Path, out_mp3: Path, profile: str, tmp_dir: Path) -> float:
    """Apply subtle, natural call acoustics + whisper-quiet ambient bed + -16 LUFS norm."""
    lead_sec = LEAD_IN_SECONDS.get(profile, 0.30)
    tail_sec = 0.45
    voice_dur = _probe_duration(raw_mp3)
    total_dur = max(1.5, voice_dur + lead_sec + tail_sec)
    lead_ms = int(round(lead_sec * 1000))

    # Build clean per-profile voice EQ (subtle & warm, NEVER harsh robot bandpass)
    if profile == "call_center":
        voice_eq = (
            "highpass=f=150,lowpass=f=5400,"
            "equalizer=f=2200:t=q:w=1.2:g=1.2,"
            "acompressor=threshold=-20dB:ratio=2.2:attack=10:release=130"
        )
        noise_amp = 0.0045
        noise_filter = "highpass=f=180,lowpass=f=2800"
    elif profile == "mobile_urgent":
        voice_eq = (
            "highpass=f=140,lowpass=f=6000,"
            "equalizer=f=280:t=q:w=1.0:g=1.0,"
            "acompressor=threshold=-21dB:ratio=2.4:attack=8:release=110"
        )
        noise_amp = 0.0075
        noise_filter = "highpass=f=120,lowpass=f=2200"
    elif profile == "voicemail":
        voice_eq = (
            "highpass=f=180,lowpass=f=5000,"
            "acompressor=threshold=-19dB:ratio=2.5:attack=8:release=120"
        )
        noise_amp = 0.0040
        noise_filter = "highpass=f=200,lowpass=f=2600"
    else:  # clean_office
        voice_eq = (
            "highpass=f=90,lowpass=f=7800,"
            "acompressor=threshold=-22dB:ratio=2.0:attack=12:release=140"
        )
        noise_amp = 0.0028
        noise_filter = "highpass=f=100,lowpass=f=1800"

    # Optional crisp voicemail tone beep before automated dispatch message
    if profile == "voicemail":
        filter_complex = (
            f"[0:a]aformat=sample_rates={SAMPLE_RATE}:channel_layouts=mono,"
            f"{voice_eq},adelay={lead_ms}|{lead_ms},apad=pad_dur={tail_sec}[vo];"
            f"anoisesrc=d={total_dur:.3f}:c=pink:r={SAMPLE_RATE}:a={noise_amp},"
            f"{noise_filter},afade=t=in:st=0:d=0.25,afade=t=out:st={max(0.2, total_dur - 0.35):.3f}:d=0.35[amb];"
            f"sine=frequency=1000:duration=0.22:sample_rate={SAMPLE_RATE},"
            f"volume=0.14,afade=t=in:st=0:d=0.015,afade=t=out:st=0.20:d=0.02,"
            f"adelay=120|120[beep];"
            f"[vo][amb][beep]amix=inputs=3:duration=first:normalize=0,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11[out]"
        )
    else:
        filter_complex = (
            f"[0:a]aformat=sample_rates={SAMPLE_RATE}:channel_layouts=mono,"
            f"{voice_eq},adelay={lead_ms}|{lead_ms},apad=pad_dur={tail_sec}[vo];"
            f"anoisesrc=d={total_dur:.3f}:c=pink:r={SAMPLE_RATE}:a={noise_amp},"
            f"{noise_filter},afade=t=in:st=0:d=0.25,afade=t=out:st={max(0.2, total_dur - 0.35):.3f}:d=0.35[amb];"
            f"[vo][amb]amix=inputs=2:duration=first:normalize=0,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11[out]"
        )

    mixed_wav = tmp_dir / "mixed.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(raw_mp3),
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-t",
            f"{total_dur:.3f}",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "1",
            str(mixed_wav),
        ],
        check=True,
    )

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(mixed_wav),
            "-c:a",
            "libmp3lame",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "1",
            "-b:a",
            MP3_BITRATE,
            str(out_mp3),
        ],
        check=True,
    )
    return round(_probe_duration(out_mp3), 2)


def generate_all(langs: list[str], force: bool = False) -> None:
    for d in (AUDIO_DIR, SUBS_DIR):
        d.mkdir(parents=True, exist_ok=True)

    manifest: dict = {"languages": {}, "cases": {}}
    valid_slugs = {c["slug"] for c in ALL_DEEPFAKE_CASES}

    if MANIFEST_PATH.exists() and not force:
        try:
            old = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            manifest["cases"] = {k: v for k, v in old.get("cases", {}).items() if k in valid_slugs}
        except json.JSONDecodeError:
            manifest = {"languages": {}, "cases": {}}

    for lang_code in langs:
        lang = LANGUAGE_BY_CODE.get(lang_code)
        if not lang:
            print(f"[skip] Unknown language code: {lang_code}")
            continue

        print(f"\n=== Generating audio language: {lang['name']} ({lang_code}) ===")
        for case in ALL_DEEPFAKE_CASES:
            slug = case["slug"]
            trans = case["translations"].get(lang_code)
            if not trans:
                print(f"  [skip] {slug} has no translation for {lang_code}")
                continue

            voice_slot = case.get("voice_slot", "male_bank")
            voice_cfg = (lang.get("voices") or {}).get(voice_slot) or (lang.get("voices") or {}).get("male_default")
            if not voice_cfg:
                raise RuntimeError(f"No native voice configured for {lang_code}/{voice_slot}")

            voice_id, rate, pitch = voice_cfg
            profile = ACOUSTIC_PROFILES.get(slug, "call_center")
            lead_sec = LEAD_IN_SECONDS.get(profile, 0.30)

            audio_dir = AUDIO_DIR / lang_code
            subs_dir = SUBS_DIR / lang_code
            audio_dir.mkdir(parents=True, exist_ok=True)
            subs_dir.mkdir(parents=True, exist_ok=True)

            mp3_path = audio_dir / f"{slug}.mp3"
            vtt_path = subs_dir / f"{slug}.vtt"

            if force or not mp3_path.exists() or not vtt_path.exists():
                with tempfile.TemporaryDirectory() as td:
                    tmp = Path(td)
                    raw_mp3 = tmp / "raw.mp3"
                    raw_vtt = tmp / "raw.vtt"
                    print(f"  [tts] {lang_code}/{slug} -> {voice_id} ({rate}, {pitch}) [{profile}]", flush=True)
                    _synthesize_with_edge_cli(trans["spoken_script"], voice_id, rate, pitch, raw_mp3, raw_vtt, tmp)
                    duration = _mix_realistic_call(raw_mp3, mp3_path, profile, tmp)
                    _shift_and_clean_vtt(raw_vtt, vtt_path, lead_sec, trans["spoken_script"], duration)
            else:
                duration = round(_probe_duration(mp3_path), 2)
                print(f"  [cache] {lang_code}/{slug} ({duration:.1f}s)", flush=True)

            manifest.setdefault("cases", {}).setdefault(slug, {})[lang_code] = {
                "media_url": f"/media/deepfake/audio/{lang_code}/{slug}.mp3",
                "audio_url": f"/media/deepfake/audio/{lang_code}/{slug}.mp3",
                "subtitle_url": f"/media/deepfake/subtitles/{lang_code}/{slug}.vtt",
                "voice_id": voice_id,
                "acoustic_profile": profile,
                "duration_seconds": duration,
                "audio_bytes": mp3_path.stat().st_size,
            }

    lang_summary: dict = {}
    for code, lang in LANGUAGE_BY_CODE.items():
        v_cnt = sum(
            1 for c in ALL_DEEPFAKE_CASES
            if code in manifest.get("cases", {}).get(c["slug"], {})
        )
        lang_summary[code] = {
            "name": lang["name"],
            "voice_count": v_cnt,
            "total_count": v_cnt,
            "available": v_cnt > 0,
        }
    manifest["languages"] = lang_summary

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    total_bytes = sum(p.stat().st_size for p in MEDIA_ROOT.rglob("*") if p.is_file() and p.name != "manifest.json")
    print(f"\nManifest saved to {MANIFEST_PATH}")
    print(f"Total audio media footprint: {total_bytes / (1024 * 1024):.2f} MB")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--langs", default=",".join(PRIORITY_LANGUAGES), help="Comma-separated language codes")
    parser.add_argument("--force", action="store_true", help="Regenerate cached files")
    args = parser.parse_args()
    langs = [x.strip() for x in args.langs.split(",") if x.strip()]
    generate_all(langs, force=args.force)


if __name__ == "__main__":
    main()
