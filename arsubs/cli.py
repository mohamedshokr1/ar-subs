"""Command line entry point."""

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

from . import audio, config, cues, providers
from .srt import Segment, build, merge_short, tidy


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="arsubs",
        description="Turn a video or audio file into an Arabic SRT subtitle file.",
    )
    parser.add_argument("input", help="video or audio file")
    parser.add_argument("-o", "--output", help="where to write the .srt (default: next to the input)")
    parser.add_argument("--provider", choices=providers.PROVIDERS, help="which service to use")
    parser.add_argument("--lang", default="ar", help="spoken language (default: ar)")
    parser.add_argument("--model", help="model name, overrides the provider default")
    parser.add_argument(
        "--chunk-seconds", type=int, default=600, help="split long audio every N seconds (default 600)"
    )
    parser.add_argument("--max-chars", type=int, default=42, help="max characters per subtitle line")
    parser.add_argument(
        "--max-cue", type=float, default=7.0, help="longest subtitle in seconds (default 7)"
    )
    parser.add_argument("--keep-audio", action="store_true", help="keep the extracted wav files")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    config.load_env()

    provider = args.provider or config.get("ARSUBS_PROVIDER", "groq")
    if provider not in providers.PROVIDERS:
        print(f"unknown provider: {provider}", file=sys.stderr)
        return 2
    model = args.model or config.get("ARSUBS_MODEL") or providers.DEFAULT_MODELS[provider]

    source = Path(args.input)
    if not source.is_file():
        print(f"file not found: {source}", file=sys.stderr)
        return 2
    target = Path(args.output) if args.output else source.with_suffix(".srt")

    workdir = tempfile.mkdtemp(prefix="arsubs-")
    try:
        print(f"[1/3] extracting audio from {source.name}")
        parts, offsets, audio_dir = audio.prepare(source, args.chunk_seconds, workdir=workdir)

        segments = []
        for index, (part, offset) in enumerate(zip(parts, offsets), start=1):
            print(f"[2/3] transcribing part {index}/{len(parts)} with {provider}:{model}")
            found = providers.transcribe(
                part, provider=provider, language=args.lang, model=model
            )
            limit = offset + audio.duration(part)
            for item in cues.build(found, max_duration=args.max_cue):
                start = min(item.start + offset, limit)
                end = min(item.end + offset, limit)
                if end > start:
                    segments.append(Segment(start, end, item.text))

        segments = tidy(merge_short(segments))
        if not segments:
            print("nothing was transcribed", file=sys.stderr)
            return 1
        target.write_text(build(segments, args.max_chars), encoding="utf-8")
        print(f"[3/3] wrote {target} ({len(segments)} subtitles)")
        if args.keep_audio:
            print(f"audio kept in {audio_dir}")
        return 0
    except (audio.AudioError, providers.ProviderError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        if args.keep_audio:
            pass
        else:
            shutil.rmtree(workdir, ignore_errors=True)
