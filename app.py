from __future__ import annotations

import html
from typing import Dict, List

import pandas as pd
import streamlit as st

from utils.brave_search import collect_search_results
from utils.export import prepare_download_dataframe, to_xlsx_bytes
from utils.llm_extract import POPULAR_MODELS, extract_with_huggingface, extract_with_regex, rows_from_extracted
from utils.normalize import dedupe_rows
from utils.page_loader import build_source_documents


st.set_page_config(
    page_title="Поиск характеристик оборудования",
    page_icon="🔎",
    layout="wide",
)

st.markdown(
    """
<style>
.stApp {
    background: linear-gradient(135deg, #eaf6ff 0%, #d7ecff 45%, #cfe3ff 100%);
    color: #062c55;
}
html, body, [class*="css"], .stMarkdown, .stText, label, p, span, div {
    color: #062c55 !important;
}
section[data-testid="stSidebar"] {
    background: #cfe8ff !important;
}
.stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"],
.stNumberInput input {
    background-color: #dff1ff !important;
    color: #061f3d !important;
    border: 1px solid #82b7ea !important;
    border-radius: 10px !important;
}
.stButton button, .stDownloadButton button {
    background-color: #ffb3b3 !important;
    color: #4a1010 !important;
    border: 1px solid #e98f8f !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
}
.stButton button:hover, .stDownloadButton button:hover {
    background-color: #ffa0a0 !important;
    color: #350909 !important;
}
table.result-table {
    width: 100%;
    border-collapse: collapse;
    background-color: #f8fcff;
    color: #062c55;
}
table.result-table th {
    background-color: #b9dcff;
    color: #062c55;
    padding: 8px;
    border: 1px solid #79aee0;
}
table.result-table td {
    padding: 8px;
    border: 1px solid #aacbe8;
    color: #062c55;
}
table.result-table a {
    color: #003c8f !important;
    font-weight: 700;
}
.small-note {
    font-size: 0.95rem;
    color: #174a7c !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def get_secret(name: str) -> str:
    try:
        return str(st.secrets.get(name, "")).strip()
    except Exception:
        return ""


def html_result_table(rows: List[Dict[str, str]]) -> str:
    headers = ["Класс", "Подкласс", "Код модели", "Характеристика", "Значение", "Ед. изм.", "Источник"]
    parts = ["<table class='result-table'><thead><tr>"]
    for h in headers:
        parts.append(f"<th>{html.escape(h)}</th>")
    parts.append("</tr></thead><tbody>")
    for row in rows:
        parts.append("<tr>")
        for h in headers:
            if h == "Источник":
                name = html.escape(str(row.get("Источник", "")))
                url = html.escape(str(row.get("Источник URL", "")))
                value = f"<a href='{url}' target='_blank'>{name}</a>" if url else name
            else:
                value = html.escape(str(row.get(h, "")))
            parts.append(f"<td>{value}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    return "".join(parts)


st.markdown("### Поиск характеристик моделей оборудования")
st.markdown("<div class='small-note'>Поиск по открытым источникам характеристик с извлечением через ИИ.</div>", unsafe_allow_html=True)

with st.sidebar:
    st.header("Настройки")
    max_sources = st.slider("Количество источников для анализа", min_value=1, max_value=20, value=8, step=1)
    model_label = st.selectbox("Нейросеть для извлечения характеристик", list(POPULAR_MODELS.keys()))
    custom_model = st.text_input("Своя модель Hugging Face, необязательно", value="")
    use_regex_fallback = st.checkbox("Использовать резервное извлечение по шаблонам", value=True)
    st.divider()
    st.caption("Нужны два секрета Streamlit: BRAVE_API_KEY и HF_TOKEN.")

col1, col2, col3 = st.columns(3)
with col1:
    equipment_class = st.text_input("Класс", value="Насосы")
with col2:
    subclass = st.text_input("Подкласс", value="Погружные")
with col3:
    model_code = st.text_input("Код модели", value="ГНОМ 40-25")

manual_urls_text = st.text_area(
    "Дополнительные ссылки для анализа, необязательно",
    placeholder="Можно вставить прямые ссылки на страницы с характеристиками, по одной ссылке на строку.",
    height=90,
)

run = st.button("Найти характеристики", type="primary")

if run:
    brave_key = get_secret("BRAVE_API_KEY")
    hf_token = get_secret("HF_TOKEN")
    selected_model = custom_model.strip() or POPULAR_MODELS[model_label]

    if not equipment_class.strip() or not subclass.strip() or not model_code.strip():
        st.error("Заполните поля: Класс, Подкласс и Код модели.")
        st.stop()
    if not brave_key:
        st.error("Не указан BRAVE_API_KEY в Streamlit Secrets.")
        st.stop()
    if not hf_token:
        st.error("Не указан HF_TOKEN в Streamlit Secrets.")
        st.stop()

    manual_urls = [u.strip() for u in manual_urls_text.splitlines() if u.strip().startswith(("http://", "https://"))]

    with st.status("Выполняется поиск и анализ источников...", expanded=True) as status:
        st.write("1. Запрос отправляется в Brave Search API.")
        try:
            search_results = collect_search_results(
                brave_key,
                equipment_class.strip(),
                subclass.strip(),
                model_code.strip(),
                max_sources=max_sources,
            )
        except Exception as exc:
            st.error(f"Ошибка Brave Search API: {exc}")
            st.stop()

        for url in manual_urls:
            if not any(r.get("url") == url for r in search_results):
                search_results.append({"title": url, "url": url, "description": "Добавлено пользователем", "site_name": url, "query": "manual"})

        if not search_results:
            st.error("Brave Search API не вернул источники. Попробуйте другой код модели или добавьте прямые ссылки вручную.")
            st.stop()

        st.write(f"2. Найдено источников: {len(search_results)}.")
        documents = build_source_documents(search_results)
        st.write("3. Страницы загружены или заменены сниппетами из поиска.")

        all_rows: List[Dict[str, str]] = []
        errors = []
        for idx, source in enumerate(documents, start=1):
            st.write(f"4.{idx}. Анализ: {source.get('site_name', source.get('url'))}")
            text = source.get("text_for_analysis", "")
            extracted = []
            try:
                extracted = extract_with_huggingface(
                    hf_token,
                    selected_model,
                    equipment_class.strip(),
                    subclass.strip(),
                    model_code.strip(),
                    text,
                )
            except Exception as exc:
                errors.append(f"{source.get('site_name')}: {exc}")

            if not extracted and use_regex_fallback:
                extracted = extract_with_regex(text)

            all_rows.extend(rows_from_extracted(equipment_class.strip(), subclass.strip(), model_code.strip(), source, extracted))

        all_rows = dedupe_rows(all_rows)
        status.update(label="Анализ завершен", state="complete")

    with st.expander("Использованные источники", expanded=False):
        for src in documents:
            st.markdown(f"- [{src.get('site_name')}]({src.get('url')}) — {src.get('status')}")

    if errors:
        with st.expander("Предупреждения по ИИ", expanded=False):
            for err in errors[:20]:
                st.write(err)

    if not all_rows:
        st.warning("Характеристики не найдены. Попробуйте увеличить количество источников или вставить прямые ссылки на страницы с характеристиками.")
        st.stop()

    st.subheader("Итоговая таблица")
    st.markdown(html_result_table(all_rows), unsafe_allow_html=True)

    download_df = prepare_download_dataframe(all_rows)
    csv_bytes = download_df.to_csv(index=False).encode("utf-8-sig")
    xlsx_bytes = to_xlsx_bytes(download_df)

    c1, c2 = st.columns(2)
    with c1:
        st.download_button("Скачать CSV", data=csv_bytes, file_name="equipment_characteristics.csv", mime="text/csv")
    with c2:
        st.download_button(
            "Скачать XLSX",
            data=xlsx_bytes,
            file_name="equipment_characteristics.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
