# Домашнее задание 6: статический анализ и CI

[![Static analysis and tests](https://github.com/Stop2234/okit-task6-static-analysis/actions/workflows/static-analysis.yml/badge.svg)](https://github.com/Stop2234/okit-task6-static-analysis/actions/workflows/static-analysis.yml)

Автор: Егор Двойцов, GitHub: [Stop2234](https://github.com/Stop2234).

Проект на основе предоставленного архива: исправленный Python-клиент,
исходный Java-сервер и автоматическая цепочка проверок.

## Запуск

Нужны Python 3.12 и Java 21 в PATH. Серверные JAR-файлы уже находятся в `server/`.

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
python scripts/check.py
```

Цепочка: Black → flake8 → когнитивная сложность (не более 7) → Pyrefly →
Vulture → Bandit → pytest. Любой ненулевой код обязательной проверки
останавливает цепочку. Системные тесты автоматически запускают Java-сервер
на порту 7000 и останавливают его после тестирования. Порт должен быть свободен.

Для отдельно запущенного совместимого сервера можно задать `SERVER_URL`.
Локальный прогон без системных тестов: `python -m pytest -q
--ignore=tests/ru/hse/client/TestServerClientSystem.py`; это сокращённая проверка,
для сдачи используется полный прогон без исключений.

## Отчёты

- [Аналитическая часть](reports/analysis.md): ошибки, исправления, конфигурации,
  исключения и ограничения проверки.
- [Проверка входных файлов](reports/input-check.md): скрытый текст и инструкции.
- `reports/before/`: исходный вывод анализаторов; `syntax-only-*` — отдельный
  диагностический этап с исправлением только отступа `call_register`.
- `reports/latest/report.md`: фактическая часть, создаётся автоматически при
  запуске `scripts/check.py`, вместе с сырыми логами и `status.json`.

GitHub Actions запускается на `push` и `pull_request`, публикует фактический
отчёт в Job Summary и в артефакте `static-analysis-report`.
Дополнительные проверки `tests/` сохраняют все предупреждения и реальные коды
возврата; они отделены от обязательных проверок `src/` и разобраны в отчёте.

`requirements.txt`, `pytest.ini` и `pyrefly.toml` сохранены из задания.
`requirements-lock.txt` фиксирует версии проекта, анализаторов и их зависимостей.

## Границы изменений

Java-сервер и его зависимости сохранены без изменений. Анализаторы задания
проверяют Python-код; проверка уязвимостей зависимостей и аудит серверной
реализации не входят в результаты этих шести анализаторов.
