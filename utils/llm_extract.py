from __future__ import annotations

import json
import re
from typing import Dict, List

import requests

from utils.normalize import normalize_unit, normalize_value


HF_CHAT_ENDPOINT = "https://router.huggingface.co/v1/chat/completions"

POPULAR_MODELS = {
    "Qwen 2.5 7B Instruct": "Qwen/Qwen2.5-7B-Instruct",
    "Mistral 7B Instruct v0.3": "mistralai/Mistral-7B-Instruct-v0.3",
    "Zephyr 7B Beta": "HuggingFaceH4/zephyr-7b-beta",
    "Phi-3 Mini 4K Instruct": "microsoft/Phi-3-mini-4k-instruct",
}

CHARACTERISTICS = [
    "производительность", "подача", "расход", "мощность", "масса", "вес", "напор",
    "давление", "напряжение", "частота", "ток", "диаметр", "длина", "ширина",
    "высота", "глубина", "температура", "обороты", "скорость", "степень защиты",
    "класс защиты", "материал", "объем", "емкость", "габариты", "размер", "подключение",
]

UNIT_PATTERN = r"(кВт|Вт|кг|т|м3/ч|м³/ч|м3/мин|м³/мин|л/с|л/мин|мм|см|м|бар|МПа|Па|В|кВ|А|Гц|об/мин|rpm|°C|C)"


def _extract_json_array(text: str) -> List[Dict[str, str]]:
    if not text:
        return []
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE).strip()
        text = re.sub(r"```$", "", text).strip()
    match = re.search(r"\[[\s\S]*\]", text)
    if not match:
        return []
    try:
        data = json.loads(match.group(0))
    except Exception:
        return []
    if not isinstance(data, list):
        return []
    cleaned = []
    for item in data:
        if not isinstance(item, dict):
            continue
        characteristic = str(item.get("characteristic", "") or item.get("Характеристика", "")).strip()
        value = str(item.get("value", "") or item.get("Значение", "")).strip()
        unit = str(item.get("unit", "") or item.get("Ед. изм.", "")).strip()
        if characteristic and value:
            cleaned.append({"characteristic": characteristic, "value": value, "unit": unit})
    return cleaned


def extract_with_huggingface(token: str, model: str, equipment_class: str, subclass: str, model_code: str, source_text: str) -> List[Dict[str, str]]:
    if not token:
        raise ValueError("Не указан HF_TOKEN в Streamlit Secrets.")

    source_text = (source_text or "")[:12000]
    system_prompt = (
        "Ты извлекаешь технические характеристики оборудования из текста источника. "
        "Возвращай только JSON-массив. Не придумывай значения. "
        "Если значение или единица измерения прямо не указаны в тексте, не добавляй строку."
    )
    user_prompt = f"""
Класс: {equipment_class}
Подкласс: {subclass}
Код модели: {model_code}

Текст источника:
{source_text}

Найди характеристики именно для модели {model_code}.
Верни строго JSON-массив объектов:
[
  {{"characteristic": "Производительность", "value": "40", "unit": "м3/ч"}},
  {{"characteristic": "Мощность", "value": "4", "unit": "кВт"}}
]
""".strip()

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
        "max_tokens": 900,
    }

    response = requests.post(HF_CHAT_ENDPOINT, headers=headers, json=payload, timeout=60)
    if response.status_code == 401:
        raise RuntimeError("Hugging Face не принял токен. Проверьте HF_TOKEN.")
    if response.status_code in (402, 429, 503):
        raise RuntimeError(f"Hugging Face временно недоступен или исчерпан лимит: HTTP {response.status_code}.")
    response.raise_for_status()
    payload = response.json()
    content = payload.get("choices", [{}])[0].get("message", {}).get("content", "")
    return _extract_json_array(content)


def extract_with_regex(source_text: str) -> List[Dict[str, str]]:
    text = source_text or ""
    rows: List[Dict[str, str]] = []
    char_part = "|".join(re.escape(c) for c in CHARACTERISTICS)
    patterns = [
        rf"(?P<char>{char_part})\s*[:\-–—]?\s*(?:до\s*)?(?P<value>\d+(?:[,.]\d+)?(?:\s*[xх×]\s*\d+(?:[,.]\d+)?)*)\s*(?P<unit>{UNIT_PATTERN})",
        rf"(?P<char>{char_part})[^\d]{{0,80}}(?P<value>\d+(?:[,.]\d+)?)\s*(?P<unit>{UNIT_PATTERN})",
    ]
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            rows.append(
                {
                    "characteristic": match.group("char").strip().capitalize(),
                    "value": normalize_value(match.group("value")),
                    "unit": normalize_unit(match.group("unit")),
                }
            )
    return rows[:80]


def rows_from_extracted(equipment_class: str, subclass: str, model_code: str, source: Dict[str, str], extracted: List[Dict[str, str]]) -> List[Dict[str, str]]:
    rows = []
    for item in extracted:
        characteristic = str(item.get("characteristic", "")).strip()
        value = normalize_value(str(item.get("value", "")))
        unit = normalize_unit(str(item.get("unit", "")))
        if not characteristic or not value:
            continue
        rows.append(
            {
                "Класс": equipment_class,
                "Подкласс": subclass,
                "Код модели": model_code,
                "Характеристика": characteristic,
                "Значение": value,
                "Ед. изм.": unit,
                "Источник": source.get("site_name") or source.get("title") or source.get("url"),
                "Источник URL": source.get("url", ""),
            }
        )
    return rows
