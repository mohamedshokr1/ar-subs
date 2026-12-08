<p align="center">
  <img src="docs/terminal.png" alt="ar-subs writing an Arabic .srt from a 45 second recitation" width="820">
</p>

<div align="center">
  <img src="assets/header.svg" alt="ar-subs" width="100%">
</div>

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

<img src="assets/divider.svg" width="100%" alt="">

<div dir="rtl" align="right">

## بالعربي

بتدي للبرنامج فيديو أو تسجيل صوتي، وهو يطلعلك ملف `.srt` فيه الكلام مكتوب عربي وبالتوقيت. تفتحه على أي مشغل، أو تحمّله على يوتيوب جنب الفيديو.

عملته لأني كنت محتاج ترجمة عربية لمحاضراتي وفيديوهاتي، وكل اللي لقيته يإما إنجليزي الأول يإما محتاج اشتراك.

### بيشتغل إزاي

1. `ffmpeg` بيطلع الصوت من الملف ويحوّله wav مونو 16 كيلو.
2. الملف الطويل بيتقسم أجزاء (10 دقايق افتراضيًا) عشان الخدمة تقبله.
3. كل جزء بيتبعت لخدمة تحويل الكلام لنص، وبترجع الكلمات بوقتها.
4. الكلمات بتتجمّع في جمل قصيرة (7 ثواني كحد أقصى)، وبيتقفل أي تراكب بين الجمل.
5. بيتكتب ملف `.srt`.

### اللي محتاجه

- بايثون 3.9 أو أحدث. كله من الستاندرد لايبراري، مفيش أي مكتبة تتركب.
- `ffmpeg` على الجهاز:
  - ويندوز: من ffmpeg.org، أو `winget install ffmpeg`
  - لينكس: `sudo apt install ffmpeg`
  - ماك: `brew install ffmpeg`
- مفتاح من واحدة من التلات خدمات اللي تحت.

### التشغيل

```bash
git clone https://github.com/mohamedshokr1/ar-subs.git
cd ar-subs
cp .env.example .env      # وحط المفتاح جوه
python3 -m arsubs lecture.mp4
```

الترجمة بتطلع جنب الملف الأصلي باسم `lecture.srt`. أو حدد المسار بنفسك:

```bash
python3 -m arsubs lecture.mp4 -o out/lecture.srt
```

### الخيارات

| الخيار | الافتراضي | بيعمل إيه |
| --- | --- | --- |
| `--provider` | من `.env` (`groq`) | `groq` أو `openai` أو `deepgram` |
| `--lang` | `ar` | لغة الكلام |
| `--model` | حسب المزوّد | تغيير الموديل |
| `--chunk-seconds` | `600` | يقسم الصوت كل كام ثانية |
| `--max-cue` | `7` | أطول جملة في الترجمة بالثواني |
| `--max-chars` | `42` | أقصى طول للسطر |
| `-o`، `--output` | جنب الملف الأصلي | مكان ملف الترجمة |
| `--keep-audio` | مقفول | يسيب ملفات الصوت المؤقتة |

### المفاتيح

البرنامج مش بيشتغل من غير مفتاح، ومفيش مفتاح جوه الريبو. بتحط مفتاحك في ملف `.env` جنب الكود، والملف ده مش بيترفع على جيت هاب.

**Groq — الطريقة المجانية**

1. افتح [console.groq.com](https://console.groq.com) واعمل حساب بإيميل أو بجوجل. مفيش كارت.
2. من القايمة الشمال افتح **API Keys** واضغط **Create API Key**.
3. انسخ المفتاح وحطه في `.env`:
   ```
   ARSUBS_PROVIDER=groq
   GROQ_API_KEY=gsk_...
   ```
4. شغّل زي المثال اللي فوق.

الباقة المجانية ليها حدود استخدام (حد لعدد الثواني الصوت في الساعة وفي اليوم، وملف أقصى 25 ميجا). حدودك بالظبط في صفحة Limits في حسابك، ولو عدّيت الحد بيرجع لوحده بعد شوية. في الباقة المدفوعة `whisper-large-v3` سعره 0.111 دولار لكل ساعة صوت.

**Deepgram — الأرخص للاستخدام الكتير**

1. افتح [console.deepgram.com](https://console.deepgram.com) وسجّل. بيديك **200 دولار رصيد** ومش بيطلب كارت.
2. **API Keys** ← **Create a New API Key**.
3. في `.env`:
   ```
   ARSUBS_PROVIDER=deepgram
   DEEPGRAM_API_KEY=...
   ```
4. شغّله.

الـ200 دولار بيكفوا وقت طويل، لأن Nova-3 بحوالي 0.0043 دولار للدقيقة، يعني حوالي ربع دولار لكل ساعة صوت.

**OpenAI — بفلوس**

1. اعمل مفتاح من [platform.openai.com/api-keys](https://platform.openai.com/api-keys). لازم يكون في الحساب رصيد الأول.
2. في `.env`:
   ```
   ARSUBS_PROVIDER=openai
   OPENAI_API_KEY=sk-...
   ```

موديل `whisper-1` سعره 0.006 دولار للدقيقة، يعني حوالي 0.36 دولار لكل ساعة صوت. خد بالك إن OpenAI كاتبة إن `whisper-1` بقى deprecated، بس لسه شغال ولسه هو الوحيد اللي بيرجع توقيت للكلمات، عشان كده الكود بيستخدمه.

> الأسعار دي زي ما صفحات الخدمات نفسها قالتها في ديسمبر 2026. بتتغير، فراجعها قبل ما تعتمد على رقم.

### حاجات مش بيعملها

- بيكتب اللي اتقال. مش بيترجم ومش بيعيد صياغة الكلام.
- اللهجة المصرية بتطلع أضعف من الفصحى، والتسجيل اللي فيه نويز بيطلع أضعف من النضيف.
- لما الصوت بيتقسم، كلمة على الحد بين جزء وجزء ممكن تتقطع بين جملتين.
- الملفات الطويلة بتاخد وقت قد طولها تقريبًا، حسب الخدمة.

### الاختبارات

```bash
python3 -m unittest discover -s tests
```

الاختبارات مش محتاجة إنترنت ولا مفاتيح. بتشتغل على سيرفر وهمي محلي بيرد بنفس شكل الخدمات الحقيقية.

</div>
