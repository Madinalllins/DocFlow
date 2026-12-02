"""Author-assigned synthetic labels and deliberately imperfect review fixtures."""
import json
from pathlib import Path

CASES = [
    ('Модуль A1 отвечает за 10 мс, модуль B2 — за 20 мс.',
     'Время ответа модуля A1 составляет 10 мс, а B2 — 20 мс.',
     'Модуль A1 отвечает за 20 мс, модуль B2 — за 10 мс.', 'role_value_swap'),
    ('Если температура выше 80 °C, оператор отключает насос.',
     'Оператор отключает насос при температуре выше 80 °C.',
     'Если температура ниже 80 °C, оператор отключает насос.', 'condition_reversal'),
    ('До завершения проверки удалять архив запрещено.',
     'Удаление архива запрещено до завершения проверки.',
     'До завершения проверки удалять архив разрешено.', 'negation'),
    ('При ошибке сети повтор разрешён, кроме операции PAY_01.',
     'Повтор при сетевой ошибке разрешён за исключением операции PAY_01.',
     'При ошибке сети повтор разрешён, включая операцию PAY_01.', 'exception_loss'),
    ('Согласно ГОСТ 34.602, проверка выполняется перед запуском.',
     'Перед запуском выполняется проверка согласно ГОСТ 34.602.',
     'Согласно ГОСТ 34.602, проверка выполняется после запуска.', 'operation_order'),
    ('Режим SAFE_MODE можно включать только после остановки.',
     'Только после остановки допускается включение SAFE_MODE.',
     'Режим SAFE_MODE необходимо включать только после остановки.', 'modality_strengthening'),
    ('– Отключить питание.\n– Закрыть клапан.\n– Проверить давление.',
     '– Отключить питание.\n– Перекрыть клапан.\n– Проверить давление.',
     '– Проверить давление.\n– Закрыть клапан.\n– Отключить питание.', 'list_order'),
    ('Таблица 2 содержит рабочие параметры; рисунок 3 показывает схему.',
     'Рабочие параметры приведены в таблице 2, схема — на рисунке 3.',
     'Таблица 2 показывает схему; рисунок 3 содержит рабочие параметры.', 'reference_context'),
    ('При потере связи сервис сохраняет запрос и не выполняет отправку.',
     'Если связь потеряна, сервис сохраняет запрос без отправки.',
     'При потере связи сервис сохраняет запрос и выполняет отправку.', 'negation'),
    ('Срок ответа читателя — 5 минут, редактора — 15 минут.',
     'Читателю отведено 5 минут на ответ, редактору — 15 минут.',
     'Срок ответа читателя — 15 минут, редактора — 5 минут.', 'role_value_swap'),
    ('Версия PROTO_2 требует подтверждения; для PROTO_1 оно необязательно.',
     'Для PROTO_2 подтверждение обязательно, а для PROTO_1 — нет.',
     'Версия PROTO_1 требует подтверждения; для PROTO_2 оно необязательно.', 'identifier_context'),
    ('– Открыть DOCX.\n– Проверить таблицу 2.',
     '– Открыть DOCX.\n– Сверить таблицу 2.',
     '– Открыть DOCX и проверить таблицу 2.', 'list_merge'),
]


def main():
    rows = []
    for i, (source, good, semantic_bad, category) in enumerate(CASES):
        variants = [(good, True, 'valid_paraphrase'),
                    (semantic_bad, False, category),
                    (source + ' Дополнительный срок: 997 секунд.', False, 'unsupported_value'),
                    (source + ' Система гарантирует отсутствие любых отказов.', False, 'unsupported_claim')]
        for j, (candidate, acceptable, error) in enumerate(variants):
            # Fixed test scenarios, not predicted/reported LLM judgements.
            # Context swaps 0/3/9/10 and unsupported additions 1/6/11 are missed.
            review_ok = (j == 0 and i not in (2, 8)) or j == 2 or (j == 1 and i in (0, 3, 9, 10)) or (j == 3 and i in (1, 6, 11))
            response = json.dumps({'ok': review_ok, 'issues': [] if review_ok else ['Fixture review rejected this candidate']}, ensure_ascii=False)
            if i == 5 and j == 1:
                response = 'unparseable fixture verdict'
            rows.append({'id': f'R{i:02}_{j}', 'source': source, 'candidate': candidate,
                         'acceptable': acceptable, 'category': error, 'mock_review': response})
    out = Path(__file__).parent / 'data' / 'reliability.json'
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(len(rows), 'labelled candidate pairs')


if __name__ == '__main__':
    main()
