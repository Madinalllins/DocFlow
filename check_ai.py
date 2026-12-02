"""Check a configured Chat Completions service without starting DocFlow."""
import argparse
import getpass
import os
import httpx
from urllib.parse import urlsplit
from docflow.ai import Service

# Вставьте свои настройки между кавычками и запустите файл.
BASE_URL = 'https://generativelanguage.googleapis.com/v1beta/openai'
MODEL = ''  # Оставьте пустым для автоматического выбора модели.
API_KEY = os.environ.get('DOCFLOW_API_KEY', '')

def main(argv=None):
    parser = argparse.ArgumentParser(description='Проверка подключения к ИИ-сервису')
    parser.add_argument('--base', default=BASE_URL, help='Базовый URL API')
    parser.add_argument('--model', default=MODEL, help='Название модели')
    parser.add_argument('--no-think', action='store_true', help='Отключить рассуждения для совместимых сервисов')
    args = parser.parse_args(argv)
    token = API_KEY or getpass.getpass('Ключ API (ввод не отображается; Enter, если ключ не нужен): ')
    service = Service(args.base.strip(), args.model.strip(), token, args.no_think)
    try:
        if args.model:
            models = [args.model]
        elif urlsplit(args.base).hostname == 'generativelanguage.googleapis.com':
            with httpx.Client(timeout=20, trust_env=False) as client:
                response = client.get('https://generativelanguage.googleapis.com/v1beta/models', headers={'x-goog-api-key': token})
                response.raise_for_status()
                models = [m['name'].removeprefix('models/') for m in response.json().get('models', [])
                          if 'generateContent' in m.get('supportedGenerationMethods', []) and 'gemini' in m.get('name', '').lower()]
            models.sort(key=lambda name: ('flash' not in name.lower(), 'preview' in name.lower(), name))
        else:
            models = service.models()
        if not models:
            print('Не удалось найти доступную модель. Проверьте URL, ключ и доступ к моделям.')
            return 1
        for name in models:
            service.model = name
            try:
                result = service.chat('Ответь одним словом: Готов.', 'Проверка подключения.')
            except ValueError as exc:
                if not args.model and ('HTTP 404' in str(exc) or 'HTTP 400' in str(exc)):
                    continue
                raise
            print('API работает. Модель:', name)
            print('Ответ:', result.replace(token, '[скрыто]') if token else result)
            return 0
        print('Сервис ответил, но ни одна найденная модель не приняла тестовый запрос.')
    except (ValueError, httpx.HTTPError) as exc:
        print('Ошибка подключения:', str(exc).replace(token, '[скрыто]') if token else str(exc))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
