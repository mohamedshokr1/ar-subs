# ar-subs

Give it a video or an audio file and it writes an Arabic `.srt` subtitle file with timings. Open the result in any player, or upload it next to your video on YouTube.

I built it because I needed Arabic subtitles for lectures and videos, and everything I found was either English-first or wanted a subscription.

## How it works

1. `ffmpeg` pulls the audio out and converts it to 16 kHz mono wav.
2. Long files are cut into chunks (10 minutes by default) so the service accepts them.
3. Each chunk goes to a speech-to-text service and comes back with word timings.
4. Words are grouped into short cues (7 seconds at most), and cues that overlap between chunks are fixed.
5. The `.srt` file is written.

## What you need

- Python 3.9 or newer. Standard library only, nothing to install.
- `ffmpeg` on your machine:
  - Windows: from ffmpeg.org, or `winget install ffmpeg`
  - Linux: `sudo apt install ffmpeg`
  - macOS: `brew install ffmpeg`
- A key from one of the three services below.

## Run it

```bash
git clone https://github.com/mohamedshokr1/ar-subs.git
cd ar-subs
cp .env.example .env      # put your key in there
python3 -m arsubs lecture.mp4
```

The subtitles land next to the input file as `lecture.srt`. Or pick the path yourself:

```bash
python3 -m arsubs lecture.mp4 -o out/lecture.srt
```

Real output from a 64 second Arabic recording (Deepgram):

```
1
00:00:00,320 --> 00:00:03,520
بسم الله الرحمن الرحيم

2
00:00:08,880 --> 00:00:15,505
اله الا هو الحي القيوم لا تاخذه

3
00:00:15,505 --> 00:00:18,305
سنه ولا نوم
```

## Options

| Option | Default | What it does |
| --- | --- | --- |
| `--provider` | from `.env` (`groq`) | `groq`, `openai` or `deepgram` |
| `--lang` | `ar` | spoken language |
| `--model` | provider default | change the model |
| `--chunk-seconds` | `600` | cut the audio every N seconds |
| `--max-cue` | `7` | longest subtitle in seconds |
| `--max-chars` | `42` | max characters per line |
| `-o`, `--output` | next to the input | where to write the `.srt` |
| `--keep-audio` | off | keep the temporary wav files |

## Keys

Nothing runs without a key, and there is no key in this repo. You put yours in a `.env` file next to the code. `.env` is gitignored.

### Groq - the free way

1. Open [console.groq.com](https://console.groq.com) and sign up with an email or a Google account. No card.
2. In the left menu open **API Keys**, then **Create API Key**.
3. Copy the key into `.env`:
   ```
   ARSUBS_PROVIDER=groq
   GROQ_API_KEY=gsk_...
   ```
4. Run it as in the example above.

The free plan has rate limits (there is a cap on audio seconds per hour and per day, and files up to 25 MB). You can see your exact numbers on the Limits page in your account; if you go over, it recovers on its own after a while. On the paid plan `whisper-large-v3` is $0.111 per hour of audio.

### Deepgram - cheapest for heavy use

1. Open [console.deepgram.com](https://console.deepgram.com) and sign up. You get **$200 of credit** and it does not ask for a card.
2. **API Keys**, then **Create a New API Key**.
3. In `.env`:
   ```
   ARSUBS_PROVIDER=deepgram
   DEEPGRAM_API_KEY=...
   ```
4. Run it.

The $200 credit lasts a long time, because Nova-3 is about $0.0043 per minute, roughly a quarter of a dollar per hour of audio.

### OpenAI - paid

1. Create a key at [platform.openai.com/api-keys](https://platform.openai.com/api-keys). You need credit on the account first.
2. In `.env`:
   ```
   ARSUBS_PROVIDER=openai
   OPENAI_API_KEY=sk-...
   ```

`whisper-1` is $0.006 per minute, about $0.36 per hour of audio. Note that OpenAI marks `whisper-1` as deprecated. It still works, and it is still the only OpenAI transcription model that returns word timings, which is why the code uses it.

> Prices are what the providers' own pricing pages said in December 2026. They change, so check before you rely on a number.

## Things it will not do

- It writes what was said. It does not translate and it does not rewrite the text.
- Egyptian dialect comes out worse than formal Arabic, and noisy recordings come out worse than clean ones.
- When the audio is cut into chunks, a word sitting exactly on the cut can come out split between two cues.
- Long files take a while. Roughly the length of the audio, depending on the service.

## Tests

```bash
python3 -m unittest discover -s tests
```

The tests need no internet and no keys. They run against a local fake server that answers the same way the real services do.
