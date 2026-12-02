# Итоговый инженерный отчёт DocFlow

Работа выполнена в `feature/engineering-quality-upgrade` относительно `2350d80`. 3 декабря 2026 года PR #1 слит в main с разрешения владельца обычным merge-коммитом `6c81f67`. Первоначальный main сохранён тегом `v1.0.0`; улучшенная версия выпускается как `v2.0.0`. Публичность не менялась, force push и переписывание истории не выполнялись. Открытая лицензия не добавлялась: согласие на MIT было отозвано до создания/публикации LICENSE.

## Статусы этапов

| Этап | Статус | Результат и границы |
| --- | --- | --- |
| Исходный аудит | COMPLETED | Архитектура, исходники, зависимости, тесты, локальная/удалённая версия изучены; baseline 52 passed / 1 skipped |
| Security | COMPLETED | История/исходники Gitleaks; runtime и исправленный ML-env pip-audit; ZIP/XML/SSRF/session/backpressure-регрессии. Отзыв старого ключа не подтверждён |
| Retrieval evaluation | COMPLETED | 220 запросов, 100 заголовков, dev/test по темам; TF-IDF/BM25/real MiniLM; JSON/CSV, метрики, графики, ошибки |
| Реальный CPU inference | COMPLETED | Закреплённые ONNX и safetensors; 384 измерения, pooling/norm, принудительный fallback и согласованность backend; CPU benchmarks |
| Reliability framework | COMPLETED | 48 фиксированных кандидатов, четыре режима, production validators, confusion matrix, явное разделение fixtures и LLM |
| Реальная LLM / второй reviewer | BLOCKED | Нет согласованного платного API-бюджета/подключения; реальные запросы не делались. Это не мешает воспроизведению fixture study |
| Backend | COMPLETED | Лимиты очередей/документов, readiness/health, Retry-After/jitter, безопасная трассировка, проверки ошибок |
| Docker base | COMPLETED | Сборка, непривилегированный пользователь, запуск, readiness и синтетическая DOCX-сборка проверены в Linux CI |
| Docker optional ONNX target | COMPLETED | Сборка, импорты optional-библиотек, запуск и API/DOCX smoke прошли в CI; веса в образ не включены |
| Инференс весов внутри контейнера | IMPLEMENTED / NOT VERIFIED | Веса проверены в отдельном CPU workflow; их запуск именно внутри optional-контейнера отдельно не измерялся |
| Testing и CI | COMPLETED | Ruff, coverage, unit/integration, JS, source/history secrets, runtime advisories, browser и Docker; тяжёлый CPU workflow ручной |
| Лицензия и provenance | COMPLETED | LICENSE отсутствует локально и на GitHub; зависимости/модель/документы описаны отдельно; оригиналы сохранены |
| Текущая демонстрация | COMPLETED | Настоящий Edge smoke, актуальные скриншоты/видео, synthetic direct assembly, download и реальная ошибка недоступного провайдера |
| README и исследования | COMPLETED | Английский README, архитектура/Mermaid, методики, реальные результаты, ограничения и roadmap |
| Резюме и интервью | COMPLETED | RU/EN-описания, 6 пунктов, стек/алгоритмы, формулы, вопросы с ответами и объяснимые решения |
| PR | COMPLETED | [Pull Request #1](https://github.com/Madinalllins/DocFlow/pull/1) слит в main после успешных проверок с разрешения владельца |

## Что исправлено

- Небезопасные имена ZIP-частей, выход внутренних связей за пакет, DTD независимо от кодировки, внешние объекты/шаблоны и небезопасные схемы ссылок.
- Неограниченная очередь сборки и отсутствие глобального/сеансового backpressure; добавлены ограничения индексации и документов.
- Отсутствовавшая обработка Retry-After и безопасная operational-трассировка; токен исключён из repr и маскируется в ошибках задач.
- Отсутствие readiness/liveness; отказ SQLite даёт 503 без текста внутренних ошибок.
- Отсутствие явного preprocessing version в индексе; добавлены проверяемые кеширование/инвалидация.
- Подтверждённые advisory-находки в старом экспериментальном ML-окружении: зависимости обновлены, исправленный стек проверен на Python 3.12. Optional AI теперь требует Python 3.11+.

Архитектура и существующий UI не переписаны. Новая threshold-policy исследована отдельно и не включалась в production ranking.

## Проверки

Финальный локальный запуск: **66 Python-тестов обнаружено, 64 прошли, 2 optional model tests пропущены, 0 провалено**. Все **7 JS-тестов прошли**; Ruff прошёл. Core statement coverage: **89,48%**, 1089 из 1217 исполняемых строк. [Машинная сводка](../evaluation/results/verification.json).

[Проверенный CPU/CI run 46949671080](https://github.com/Madinalllins/DocFlow/actions/runs/46949671080): 65/65 Python-тестов на указанной ревизии, без пропусков/ошибок, включая реальный ONNX и принудительный Sentence Transformers fallback. На ней же прошли Docker, browser, security и обычный quality job. Последний дополнительный backpressure-тест появился после этого экспериментального запуска; он входит в финальные обычные проверки. Это различие сохранено намеренно.

Gitleaks просканировал доступную историю и текущие исходники без находок. Дополнительный эвристический поиск распознал только явно тестовую строку в repr-regression; она классифицирована как fixture, а не реальный секрет. В исходном полном research-env audit было 92 advisory-записи в шести пакетах, включая повторяющиеся ID. Исправленное CI-окружение: **93 пакета, 0 advisory-записей**. [Сохранённый отчёт](../evaluation/results/dependency-audit.json). Старое локальное игнорируемое ML-окружение на Python 3.10 не сертифицировано как чистое и не распространяется.

## Метрики retrieval и производительности

| Система | Test Hit@1 | Recall@3 | MRR | p50 / p95 запроса |
| --- | ---: | ---: | ---: | ---: |
| TF-IDF | 0,370 | 0,205 | 0,4131 | 0,311 / 0,325 мс |
| BM25 | 0,370 | 0,210 | 0,4161 | 0,129 / 0,154 мс |
| MiniLM ONNX | 0,670 | 0,670 | 0,7710 | 3,246 / 3,681 мс |

Набор синтетический, разметка не прошла независимую экспертную проверку. Для каждого answerable-запроса есть два релевантных кандидата. No-match оценивается отдельно. MiniLM dev-threshold воздержался в 7 из 10 no-match test случаев, но уменьшил Hit@1 до 0,640 и Recall@3 до 0,570; автоматически применять его по такому набору преждевременно.

На CPU runner с четырьмя логическими CPU: batch 32, 64 заголовка, медиана трёх проходов — ONNX **528,1 заголовка/с**, Sentence Transformers **466,3**. Peak process RSS **874,2 / 1381,4 MiB**. Минимальный paired cosine **0,9999998829**, максимальное расхождение координат **1,79e-7**. Это измерение конкретной конфигурации, не универсальное преимущество ONNX.

Локальный HTTP smoke: **16/16 задач**, четыре клиента, два исполнителя, **p95 1,004 с**, **5,676 jobs/s**, включая загрузку примера, polling и проверку результата/изоляции. Реальная предельная нагрузка не измерялась.

Полные Precision/Recall@1/3/5, MAP, nDCG@3/5, coverage, thresholds, RSS, throughput и окружение находятся в [SUMMARY](../evaluation/results/SUMMARY.md), [EVALUATION](EVALUATION.md) и [BENCHMARKS](BENCHMARKS.md).

## Reliability ablation — только fixed fixtures

| Режим | False accepts / 36 invalid | False rejects / 12 valid | Quality among accepted |
| --- | ---: | ---: | ---: |
| Raw | 36 | 0 | 25,0% |
| Deterministic | 23 | 0 | 34,3% |
| Scripted semantic | 19 | 2 | 34,5% |
| Full | 7 | 2 | 58,8% |

Ноль реальных LLM-вызовов и затрат. Измеренная fixture latency не является latency провайдера. Token usage и стоимость — null, поскольку телеметрии провайдера нет. Метки качества не подменяются решением reviewer. [Методика и ограничения](RELIABILITY.md).

## Изменённые файлы

Основные production-файлы: `docflow/ai.py`, `docflow/word.py`, `docflow/server.py`, `docflow/embeddings.py`, `run.py`. Новые исследования: `evaluation/` с датасетами, метриками, retrieval/reliability/performance/plots и результатами. Проверки: `tests/test_quality_upgrade.py`, `tests/test_real_backends.py`, `scripts/`, `pyproject.toml`, `.gitleaks.toml`, workflows. Reproducibility: runtime lock, optional requirements, Dockerfile/Compose/.dockerignore. Документация и медиа: README, SECURITY, ARCHITECTURE/EVALUATION/RELIABILITY/BENCHMARKS/AUDIT/THIRD_PARTY/PORTFOLIO, `docs/demo/current/`. Полный diff будет доступен в PR.

## Действия владельца и ограничения

1. Рекомендуется отозвать старый ключ там, где он был выдан. Диагностический файл использовал Google-совместимый endpoint; проверьте Google AI Studio/Google Cloud credentials либо фактического провайдера ключа. Статус ключа неизвестен; реальными API-запросами он не проверялся. Владелец снял обязательное условие отзыва перед слиянием. [Инструкция](../SECURITY.md).
2. При желании провести real-LLM/independent-review исследование — отдельно согласовать провайдера и бюджет. Текущие результаты не выдают mock за инференс.
3. Для резюме использовать основную ссылку на [Документарий](https://github.com/Madinalllins/DocFlow); PR #1 уже слит. Публичность сохранена.
4. Для optional AI использовать Python 3.11+ и закреплённые исправленные зависимости, а не старое скопированное окружение.

Сохраняются ограничения heading-only retrieval, синтетической разметки, same-model review, session-only ownership, неполной SSRF-защиты и долгого graceful shutdown. Сам optional Docker target проверен, но запуск весов внутри него отдельно не измерялся. Нет заявления production-ready.

## Описание для резюме

**DocFlow — самостоятельно разработанное приложение сборки технических DOCX с FastAPI, собственным OOXML-движком, визуальным сопоставлением разделов, локальным MiniLM retrieval и контролируемым LLM-рерайтом. Добавлены воспроизводимая оценка retrieval на 220 синтетических запросах, исследование валидаторов, CPU backend comparison, Docker и CI-проверки безопасности/качества.** Полные формулировки и вопросы с ответами — [PORTFOLIO_RU.md](PORTFOLIO_RU.md).
