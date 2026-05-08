# Equipment AI Brave Search

Streamlit-приложение для поиска характеристик моделей оборудования.

## Что делает приложение

Пользователь вводит:

- Класс
- Подкласс
- Код модели

Приложение:

1. ищет источники через Brave Search API;
2. открывает найденные страницы;
3. передает текст страниц в open-source модель Hugging Face;
4. извлекает характеристики, значения и единицы измерения;
5. выводит таблицу;
6. дает скачать результат в CSV и XLSX.

## Почему используется Brave Search API

Прямой парсинг HTML-выдачи Google, Ya.ru и Yahoo нестабилен на Streamlit Cloud: поисковики могут возвращать капчу, защитную страницу или другую разметку. Brave Search API возвращает структурированные результаты в JSON.

## Структура проекта

```text
equipment_ai_brave_search/
├── app.py
├── requirements.txt
├── runtime.txt
├── README.md
├── CHANGELOG.md
├── .gitignore
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
└── utils/
    ├── __init__.py
    ├── brave_search.py
    ├── page_loader.py
    ├── llm_extract.py
    ├── normalize.py
    └── export.py
```

## Секреты Streamlit

В настройках Streamlit Cloud нужно добавить:

```toml
BRAVE_API_KEY = "ваш_ключ_brave"
HF_TOKEN = "ваш_токен_huggingface"
```

Не загружайте настоящий `.streamlit/secrets.toml` в GitHub.

## Локальный запуск

```bash
pip install -r requirements.txt
streamlit run app.py
```

Для локального запуска создайте файл `.streamlit/secrets.toml` на своем компьютере:

```toml
BRAVE_API_KEY = "ваш_ключ_brave"
HF_TOKEN = "ваш_токен_huggingface"
```

## Развертывание в Streamlit Cloud

1. Создайте новый репозиторий GitHub.
2. Загрузите содержимое этой папки в корень репозитория.
3. Откройте Streamlit Community Cloud.
4. Нажмите New app.
5. Выберите репозиторий.
6. Укажите Main file path: `app.py`.
7. В Secrets добавьте `BRAVE_API_KEY` и `HF_TOKEN`.
8. Нажмите Deploy.

## Ограничения

- Бесплатные API имеют лимиты.
- Некоторые сайты не отдают текст страниц серверу Streamlit.
- Если страница не загрузилась, приложение использует title и snippet из Brave Search.
- ИИ получает инструкцию не придумывать характеристики, но результаты все равно нужно проверять по источникам.
