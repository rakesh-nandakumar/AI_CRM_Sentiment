import os, json, re
from typing import Tuple
from langdetect import detect
from google import genai

_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-lite")
JSON_SYSTEM = (
    "You are a translation function. Return ONLY compact JSON: "
    '{"src":"<iso639-1>","dst":"en","translated":"<text>"} . '
    "Rules: keep URLs unchanged; preserve hashtags and @handles; preserve brand names; "
    "strip surrounding quotes if input is quoted. No commentary."
)

def _strict_json(s: str) -> dict:
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Unparseable JSON from Gemini")
    return json.loads(s[start:end+1])

def detect_lang(text: str) -> str:
    try:
        return detect(text)
    except Exception:
        if re.search(r"[\u0D80-\u0DFF]", text):  # Sinhala
            return "si"
        if re.search(r"[\u0B80-\u0BFF]", text):  # Tamil
            return "ta"
        return "en"

class GeminiTranslator:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not configured")
        self.client = genai.Client(api_key=key)
        self.model = model or _GEMINI_MODEL

    def translate_to_en(self, text: str, src: str | None = None) -> Tuple[str, str]:
        src_lang = src or detect_lang(text)
        if src_lang == "en":
            return text, "en"
        user_json = json.dumps({"src": src_lang, "dst": "en", "text": text}, ensure_ascii=False)
        resp = self.client.models.generate_content(model=self.model, contents=[JSON_SYSTEM, f"INPUT:{user_json}"])
        raw = getattr(resp, "text", "") or ""
        data = _strict_json(raw)
        if data.get("dst") != "en" or "translated" not in data:
            raise ValueError("Invalid translation payload")
        return data["translated"], data.get("src", src_lang)