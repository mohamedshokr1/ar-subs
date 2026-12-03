"""Speech-to-text backends. Every backend returns the same list of segments."""

import json
import os
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field

from .srt import Segment


@dataclass
class Word:
    start: float
    end: float
    text: str


@dataclass
class Transcript:
    """Whatever timing detail the service gave us. Words are better than sentences."""

    words: list = field(default_factory=list)
    segments: list = field(default_factory=list)

GROQ_BASE = "https://api.groq.com/openai/v1"
OPENAI_BASE = "https://api.openai.com/v1"
DEEPGRAM_BASE = "https://api.deepgram.com/v1"

DEFAULT_MODELS = {
    "groq": "whisper-large-v3",
    "openai": "whisper-1",
    "deepgram": "nova-3",
}

ENV_KEYS = {
    "groq": "GROQ_API_KEY",
    "openai": "OPENAI_API_KEY",
    "deepgram": "DEEPGRAM_API_KEY",
}

PROVIDERS = tuple(DEFAULT_MODELS)


class ProviderError(RuntimeError):
    pass


def transcribe(path, provider="groq", language="ar", model=None, api_key=None, base_url=None):
    if provider not in PROVIDERS:
        raise ProviderError(f"unknown provider: {provider}")
    key = api_key or os.environ.get(ENV_KEYS[provider], "").strip()
    if not key:
        raise ProviderError(
            f"{ENV_KEYS[provider]} is not set. Copy .env.example to .env and put your key there."
        )
    model = model or DEFAULT_MODELS[provider]
    if provider in ("groq", "openai"):
        base = base_url or (GROQ_BASE if provider == "groq" else OPENAI_BASE)
        return _whisper_compatible(path, base, key, model, language, provider)
    base = base_url or DEEPGRAM_BASE
    return _deepgram(path, base, key, model, language)


# --- whisper style endpoints (Groq and OpenAI share the same API) ---------------

def _whisper_compatible(path, base, key, model, language, provider):
    fields = {
        "model": model,
        "language": language,
        "response_format": "verbose_json",
        "temperature": "0",
    }
    if provider == "openai":
        fields["timestamp_granularities[]"] = "word"
    data = _post_multipart(
        base.rstrip("/") + "/audio/transcriptions",
        fields,
        path,
        {"Authorization": f"Bearer {key}"},
    )
    words = [
        Word(float(item.get("start", 0.0)), float(item.get("end", 0.0)), (item.get("word") or "").strip())
        for item in data.get("words") or []
        if (item.get("word") or "").strip()
    ]
    segments = []
    for item in data.get("segments") or []:
        text = (item.get("text") or "").strip()
        if text:
            segments.append(
                Segment(float(item.get("start", 0.0)), float(item.get("end", 0.0)), text)
            )
    if not segments and not words:
        whole = (data.get("text") or "").strip()
        if not whole:
            raise ProviderError("the service returned no text (silent audio?)")
        segments.append(Segment(0.0, float(data.get("duration") or 0.0), whole))
    return Transcript(words=words, segments=segments)


# --- deepgram ------------------------------------------------------------------

def _deepgram(path, base, key, model, language):
    query = (
        f"?model={model}&language={language}"
        "&smart_format=true&paragraphs=true&utterances=true"
    )
    with open(path, "rb") as handle:
        payload = handle.read()
    data = _request(
        base.rstrip("/") + "/listen" + query,
        payload,
        {"Authorization": f"Token {key}", "Content-Type": "audio/wav"},
    )
    return _deepgram_segments(data)


def _deepgram_segments(data):
    try:
        alternative = data["results"]["channels"][0]["alternatives"][0]
    except (KeyError, IndexError, TypeError):
        raise ProviderError("unexpected Deepgram response: no channels")
    words = [
        Word(float(item.get("start", 0.0)), float(item.get("end", 0.0)),
             (item.get("punctuated_word") or item.get("word") or "").strip())
        for item in alternative.get("words") or []
        if (item.get("word") or item.get("punctuated_word") or "").strip()
    ]
    out = []
    paragraphs = (alternative.get("paragraphs") or {}).get("paragraphs") or []
    for paragraph in paragraphs:
        for sentence in paragraph.get("sentences") or []:
            text = (sentence.get("text") or "").strip()
            if text:
                out.append(
                    Segment(float(sentence.get("start", 0.0)), float(sentence.get("end", 0.0)), text)
                )
    if out:
        return Transcript(words=words, segments=out)
    for utterance in data.get("results", {}).get("utterances") or []:
        text = (utterance.get("transcript") or "").strip()
        if text:
            out.append(Segment(float(utterance.get("start", 0.0)), float(utterance.get("end", 0.0)), text))
    if out:
        return Transcript(words=words, segments=out)
    whole = (alternative.get("transcript") or "").strip()
    if not whole:
        raise ProviderError("the service returned no text (silent audio?)")
    total = float((data.get("metadata") or {}).get("duration") or 0.0)
    return Transcript(words=words, segments=[Segment(0.0, total, whole)])


# --- http helpers --------------------------------------------------------------

def _request(url, payload, headers, timeout=900):
    request = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:400]
        raise ProviderError(f"HTTP {error.code} from {url.split('?')[0]}: {detail}")
    except urllib.error.URLError as error:
        raise ProviderError(f"could not reach {url.split('?')[0]}: {error.reason}")
    try:
        return json.loads(body)
    except ValueError:
        raise ProviderError(f"the service did not return JSON: {body[:200]}")


def _post_multipart(url, fields, path, headers):
    boundary = "----arsubs" + uuid.uuid4().hex
    chunks = []
    for name, value in fields.items():
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        )
    filename = os.path.basename(path)
    chunks.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: audio/wav\r\n\r\n".encode()
    )
    with open(path, "rb") as handle:
        chunks.append(handle.read())
    chunks.append(f"\r\n--{boundary}--\r\n".encode())
    all_headers = dict(headers)
    all_headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    return _request(url, b"".join(chunks), all_headers)
