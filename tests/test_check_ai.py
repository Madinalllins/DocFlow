import unittest
from unittest.mock import patch
import check_ai

class CheckAITest(unittest.TestCase):
    def test_configured_values_work_without_arguments(self):
        with patch('check_ai.API_KEY', 'secret'), patch('check_ai.MODEL', 'test'), patch('check_ai.Service.chat', return_value='OK'), patch('builtins.print'), patch('check_ai.getpass.getpass') as prompt:
            self.assertEqual(check_ai.main([]), 0)
            prompt.assert_not_called()

    def test_reports_failure_without_printing_key(self):
        with patch('check_ai.API_KEY', ''), patch('check_ai.getpass.getpass', return_value='secret'), patch('check_ai.Service.chat', side_effect=ValueError('HTTP 404')), patch('builtins.print') as output:
            result = check_ai.main(['--base', 'https://example.com/v1', '--model', 'test'])
        self.assertEqual(result, 1)
        self.assertIn('HTTP 404', str(output.call_args_list))
        self.assertNotIn('secret', str(output.call_args_list))

    def test_reports_success(self):
        with patch('check_ai.API_KEY', ''), patch('check_ai.getpass.getpass', return_value='secret'), patch('check_ai.Service.chat', return_value='OK'), patch('builtins.print'):
            self.assertEqual(check_ai.main(['--base', 'https://example.com/v1', '--model', 'test']), 0)

    def test_automatic_gemini_model_selection(self):
        from unittest.mock import MagicMock
        response = MagicMock()
        response.json.return_value = {'models': [{'name': 'models/gemini-flash', 'supportedGenerationMethods': ['generateContent']}]}
        client = MagicMock()
        client.__enter__.return_value.get.return_value = response
        with patch('check_ai.API_KEY', 'secret'), patch('check_ai.MODEL', ''), patch('check_ai.httpx.Client', return_value=client), patch('check_ai.Service.chat', return_value='OK'), patch('builtins.print') as output:
            self.assertEqual(check_ai.main([]), 0)
        self.assertIn('gemini-flash', str(output.call_args_list))
