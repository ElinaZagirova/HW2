#!/usr/bin/env python3
"""Generate registration-form test scenarios through llama.cpp's API."""

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import requests


DEFAULT_HOST = "http://192.168.1.23:8080/v1/chat/completions"
DEFAULT_MODEL = "gpt-oss-20b"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate Markdown test scenarios using llama.cpp's OpenAI-compatible API."
    )
    parser.add_argument(
        "-n", "--count", type=int, default=5,
        help="Number of scenarios to generate (minimum: 2; default: 5)."
    )
    parser.add_argument("--host", default=DEFAULT_HOST,
                        help=f"Full API URL (default: {DEFAULT_HOST}).")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help=f"Model ID (default: {DEFAULT_MODEL}).")
    parser.add_argument("-o", "--output", default="test_scenarios.md",
                        help="Output Markdown file (default: test_scenarios.md).")
    parser.add_argument("--timeout", type=int, default=180,
                        help="Request timeout in seconds (default: 180).")
    args = parser.parse_args()

    if args.count < 2:
        parser.error("--count must be at least 2 to include both positive and negative scenarios.")
    if args.timeout <= 0:
        parser.error("--timeout must be greater than zero.")
    return args


def build_schema(count):
    """JSON schema used to get predictable structured output from llama.cpp."""
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "scenarios": {
                "type": "array",
                "minItems": count,
                "maxItems": count,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "title": {"type": "string"},
                        "type": {"type": "string", "enum": ["positive", "negative"]},
                        "priority": {"type": "string", "enum": ["P1", "P2", "P3"]},
                        "preconditions": {"type": "string"},
                        "steps": {"type": "array", "items": {"type": "string"}},
                        "test_data": {"type": "string"},
                        "expected_result": {"type": "string"}
                    },
                    "required": [
                        "title", "type", "priority", "preconditions", "steps",
                        "test_data", "expected_result"
                    ]
                }
            }
        },
        "required": ["scenarios"]
    }


def request_scenarios(host, model, count, timeout):
    schema = build_schema(count)
    prompt = f"""
Ты опытный QA-инженер. Подготовь ровно {count} самостоятельных тестовых сценариев
для формы регистрации пользователя со следующими элементами:
- поле ввода имени пользователя;
- поле ввода пароля;
- поле подтверждения пароля;
- кнопка «Зарегистрировать».

1. Типы проверок:
Обязательно включи как позитивные, так и негативные сценарии
(минимум один сценарий каждого типа).
Сделай позитивные проверки заметной частью набора: включи не менее
{max(1, min(count - 1, math.ceil(count * 0.4)))} позитивных сценариев.
Ищи разные проверки успешного основного потока: регистрация с другим
валидным именем, допустимые спецсимволы в пароле, валидные граничные
значения — только если соответствующие правила заданы. Не дублируй сценарии
простой заменой тестовых значений.

2. Приоритизация:
При выборе сценариев учитывай их приоритет с точки зрения QA:
- P1 (High) — критически важные проверки основного функционала,
  успешной регистрации и ошибок, блокирующих регистрацию или
  приводящих к некорректному созданию пользователя.
- P2 (Medium) — важные проверки валидации полей, обязательности
  заполнения, несовпадения паролей и обработки некорректных данных.
- P3 (Low) — дополнительные граничные и менее критичные проверки.

В первую очередь добавляй позитивные и негативные проверки
с наивысшим приоритетом.
Не распределяй количество позитивных и негативных сценариев
поровну искусственно — их соотношение должно определяться
важностью и рисками проверяемого функционала.

Расположи сценарии в порядке приоритета: P1, P2, P3.

3. Покрытие:
Рассмотри следующие проверки:
- успешная регистрация;
- обязательность заполнения полей;
- несовпадение пароля и подтверждения пароля;
- некорректные значения имени пользователя;
- некорректные значения пароля;
- граничные значения полей;
- другие потенциально критичные ошибки регистрации.

Не выдумывай конкретные ограничения (длину, допустимые символы
и другие правила), если они не заданы.
Не выдумывай и тестовые данные, соответствие которых неизвестным правилам
нельзя подтвердить. Используй плейсхолдеры, например «<валидное имя из
утверждённого тестового набора>» и «<валидный пароль согласно требованиям>»,
и укажи, какие требования или утверждённые тестовые данные нужно предоставить.
Конкретные значения используй только если они заданы во входных требованиях
или предоставлены как одобренные тестовые данные.
Если проверка зависит от неизвестного бизнес-правила,
явно укажи это в тестовых данных или предусловиях как требование,
которое необходимо уточнить. В ожидаемом результате укажи, что правило
требует уточнения; сообщение об ошибке ожидается только если такое правило
подтверждено. Не ожидай конкретного отказа для неизвестных ограничений,
зарезервированных имён, формата или длины.
Для проверок границ используй параметр N и условную формулировку, пока
значение не определено. Не включай переводы строк в данные Markdown:
для проверки такого значения запиши escaped-последовательность в блоке кода
или явно поясни, что это два символа \\ и n, а не фактический перевод строки.
Ограничь сценарии областью валидации формы регистрации; не включай сетевые
сбои и прочие проверки инфраструктуры.

4. Требования к сценариям:
- Каждый сценарий должен быть самостоятельным и конкретным.
- Сценарии должны быть пригодны для ручного тестирования.
- Не допускай дублирования проверок.
- Шаги должны быть последовательными и однозначными.
- Ожидаемый результат должен быть проверяемым.
- Используй русский язык.

5. Формат каждого сценария:
- title — название сценария;
- type — тип сценария (positive или negative);
- priority — приоритет (P1, P2 или P3);
- preconditions — предусловия;
- steps — последовательность шагов;
- test_data — тестовые данные;
- expected_result — ожидаемый результат.

Верни ровно {count} сценариев.
Верни только данные в соответствии с JSON Schema, без пояснений
и дополнительного текста.
"""
    url = host
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Ты генерируешь качественные и проверяемые QA test cases."},
            {"role": "user", "content": prompt}
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "test_scenarios",
                "strict": True,
                "schema": schema
            }
        },
        "stream": False,
        "temperature": 0.2
    }

    response = requests.post(url, json=payload, timeout=timeout)
    response.raise_for_status()
    body = response.json()

    try:
        content = body["choices"][0]["message"]["content"]
        data = json.loads(content)
        scenarios = data["scenarios"]
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Не удалось разобрать ответ API: {exc}") from exc

    if len(scenarios) != count:
        raise RuntimeError(
            f"Модель вернула {len(scenarios)} сценариев вместо запрошенных {count}."
        )

    types = {item.get("type") for item in scenarios}
    if not {"positive", "negative"}.issubset(types):
        raise RuntimeError(
            "Модель не включила оба типа сценариев (positive и negative). "
            "Попробуйте запустить скрипт повторно или использовать другую модель."
        )

    positive_count = sum(item.get("type") == "positive" for item in scenarios)
    minimum_positive = max(1, min(count - 1, math.ceil(count * 0.4)))
    if positive_count < minimum_positive:
        raise RuntimeError(
            f"Модель вернула {positive_count} позитивных сценариев; "
            f"для набора из {count} требуется минимум {minimum_positive}. "
            "Попробуйте запустить скрипт повторно или использовать другую модель."
        )

    return scenarios


def render_markdown(scenarios, model):
    lines = [
        "# Тестовые сценарии: форма регистрации пользователя",
        "",
        f"- **Модель:** `{model}`",
        f"- **Дата генерации:** {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')}",
        f"- **Количество сценариев:** {len(scenarios)}",
        "",
        "> Примечание: бизнес-правила формы (например, допустимая длина и формат имени "
        "пользователя и пароля) не были предоставлены. Такие проверки отмечены как "
        "требующие уточнения.",
        ""
    ]

    type_labels = {"positive": "Позитивный", "negative": "Негативный"}
    for index, scenario in enumerate(scenarios, start=1):
        lines.extend([
            f"## TC-{index:02d}: {scenario['title']}",
            "",
            f"- **Тип:** {type_labels.get(scenario['type'], scenario['type'])}",
            f"- **Приоритет:** {scenario['priority']}",
            f"- **Предусловия:** {scenario['preconditions']}",
            f"- **Тестовые данные:** {scenario['test_data']}",
            "",
            "**Шаги:**",
            ""
        ])
        lines.extend(f"{step_no}. {step}" for step_no, step in enumerate(scenario["steps"], start=1))
        lines.extend([
            "",
            f"**Ожидаемый результат:** {scenario['expected_result']}",
            "",
            "---",
            ""
        ])
    return "\n".join(lines).rstrip() + "\n"


def main():
    args = parse_args()
    try:
        scenarios = request_scenarios(args.host, args.model, args.count, args.timeout)
        markdown = render_markdown(scenarios, args.model)
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown, encoding="utf-8")
        print(f"Готово: создано {len(scenarios)} сценариев — {output_path.resolve()}")
    except requests.exceptions.ConnectionError:
        print(
            f"Ошибка подключения к API: {args.host}. Проверьте адрес, порт "
            "и доступность сервера.",
            file=sys.stderr
        )
        return 1
    except requests.exceptions.Timeout:
        print("API не ответил за отведённое время. Увеличьте --timeout.", file=sys.stderr)
        return 1
    except requests.exceptions.HTTPError as exc:
        details = exc.response.text if exc.response is not None else str(exc)
        print(f"Ошибка HTTP от API: {details}", file=sys.stderr)
        return 1
    except (RuntimeError, ValueError, KeyError) as exc:
        print(f"Ошибка генерации: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
