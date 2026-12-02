# Генерация тестовых сценариев с помощью llama.cpp

Небольшой Python 3-скрипт генерирует тестовые сценарии для формы регистрации пользователя и сохраняет их в Markdown.

## Требования

- Python 3.8+
- Доступный llama.cpp server с OpenAI-совместимым API
- Доступная модель (по умолчанию используется `gpt-oss-20b`)
- Доступ к API по адресу `http://192.168.1.23:8080/v1/chat/completions`

Содержимое `requirements.txt`:

```text
requests>=2.31.0,<3.0.0
```

Скрипт использует endpoint `POST /v1/chat/completions`.

## Установка

```bash
# Клонировать репозиторий
git clone <URL_ВАШЕГО_РЕПОЗИТОРИЯ>
cd ollama_test_scenarios

# Создать и активировать виртуальное окружение (необязательно, но рекомендуется)
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows

# Установить зависимости
pip install -r requirements.txt
```

## Запуск

По умолчанию скрипт генерирует 5 сценариев с моделью `gpt-oss-20b` и сохраняет их в `test_scenarios.md`:

```bash
python3 generate_tests.py
```

Количество сценариев передаётся аргументом `--count` (или `-n`):

```bash
python3 generate_tests.py --count 10
python3 generate_tests.py -n 8
```

Можно переопределить модель, адрес сервера и имя выходного файла:

```bash
python3 generate_tests.py \
  --count 5 \
  --host http://192.168.1.23:8080/v1/chat/completions \
  --model gpt-oss-20b \
  --output examples/generated.md
```

В `--host` передаётся полный URL API, включая путь endpoint. Значение по умолчанию —
`http://192.168.1.23:8080/v1/chat/completions`.



## Особенности

- Скрипт запрашивает ровно указанное количество сценариев.
- В наборе должны присутствовать позитивные и негативные сценарии; не менее 40% набора (с округлением вверх, но не больше `count - 1`) составляют позитивные сценарии.
- Результат сохраняется в Markdown.
- Используется JSON Schema в запросе к llama.cpp, чтобы сделать структуру ответа предсказуемой; приоритет обязателен и ограничен значениями `P1`, `P2`, `P3`.
- Скрипт не предполагает неизвестные правила валидации (например, минимальную длину пароля). Если правило не задано, модель должна отметить его как требующее уточнения.
- Минимальное значение `--count` — `2`, поскольку при одном сценарии невозможно одновременно представить позитивный и негативный типы.

## Структура проекта

```text
ollama_test_scenarios/
├── generate_tests.py
├── requirements.txt
├── README.md
├── test_scenarios.md
└── examples/
    └── sample_test_scenarios.md
```


