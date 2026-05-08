from __future__ import annotations

import re
from typing import Dict

UNIT_REPLACEMENTS: Dict[str, str] = {
    "квт": "кВт",
    "kw": "кВт",
    "кw": "кВт",
    "вт": "Вт",
    "kg": "кг",
    "кг.": "кг",
    "килограмм": "кг",
    "килограмма": "кг",
    "килограммов": "кг",
    "тонна": "т",
    "тонны": "т",
    "т.": "т",
    "м3/ч": "м3/ч",
    "м³/ч": "м3/ч",
    "м3/час": "м3/ч",
    "м³/час": "м3/ч",
    "куб.м/ч": "м3/ч",
    "куб. м/ч": "м3/ч",
    "м3/мин": "м3/мин",
    "м³/мин": "м3/мин",
    "л/с": "л/с",
    "л/мин": "л/мин",
    "мм": "мм",
    "см": "см",
    "м": "м",
    "бар": "бар",
    "мпа": "МПа",
    "па": "Па",
    "в": "В",
    "кв": "кВ",
    "а": "А",
    "гц": "Гц",
    "об/мин": "об/мин",
    "rpm": "об/мин",
    "°c": "°C",
    "c": "°C",
}


def normalize_unit(unit: str) -> str:
    raw = (unit or "").strip()
    if not raw:
        return ""
    key = raw.lower().replace(" ", " ")
    key = re.sub(r"\s+", " ", key)
    return UNIT_REPLACEMENTS.get(key, raw)


def normalize_value(value: str) -> str:
    value = (value or "").strip()
    value = value.replace(",", ".")
    value = re.sub(r"\s+", " ", value)
    return value


def dedupe_rows(rows):
    seen = set()
    out = []
    for row in rows:
        key = (
            row.get("Класс", "").strip().lower(),
            row.get("Подкласс", "").strip().lower(),
            row.get("Код модели", "").strip().lower(),
            row.get("Характеристика", "").strip().lower(),
            row.get("Значение", "").strip().lower(),
            row.get("Ед. изм.", "").strip().lower(),
            row.get("Источник URL", "").strip().lower(),
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out
