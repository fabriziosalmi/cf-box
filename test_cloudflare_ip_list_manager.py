import unittest
from unittest.mock import mock_open, patch

import cloudflare_ip_list_manager as manager
from cloudflare_ip_list_manager import anonymize_account_id, anonymize_email, load_config


class TestCloudflareIPListManager(unittest.TestCase):

    @patch("builtins.open", new_callable=mock_open, read_data="anonymize: true")
    def test_load_config(self, mock_file):
        config = load_config("config.yaml")
        self.assertEqual(config, {"anonymize": True})
        mock_file.assert_called_once_with("config.yaml", 'r')

    def test_anonymize_email(self):
        email = "test@example.com"
        anonymized_email = anonymize_email(email)
        self.assertEqual(anonymized_email, "t**t@e******.com")

    def test_anonymize_account_id(self):
        account_id = "1234567890abcdef1234567890abcdef"
        anonymized_id = anonymize_account_id(account_id)
        self.assertEqual(anonymized_id, "123456...cdef")

    def test_anonymize(self):
        email = "test@example.com"
        account_id = "1234567890abcdef1234567890abcdef"
        anonymized_email = anonymize_email(email)
        anonymized_id = anonymize_account_id(account_id)
        self.assertEqual(anonymized_email, "t**t@e******.com")
        self.assertEqual(anonymized_id, "123456...cdef")


class TestExitCode(unittest.TestCase):
    """The daily workflow runs this script: a run that did nothing must turn it red."""

    def run_main(self, env, accounts=None, config=None):
        with patch.dict("os.environ", env, clear=True), \
                patch.object(manager, "load_config", return_value={"anonymize": True} if config is None else config), \
                patch.object(manager, "get_cloudflare_accounts", return_value=accounts), \
                patch.object(manager, "generate_markdown_report") as report:
            return manager.main(), report.called

    def test_missing_token(self):
        self.assertEqual(self.run_main({}), (1, False))

    def test_empty_config(self):
        self.assertEqual(self.run_main({"CLOUDFLARE_API_TOKEN": "t"}, config={}), (1, False))

    def test_accounts_not_readable(self):
        self.assertEqual(self.run_main({"CLOUDFLARE_API_TOKEN": "t"}, accounts=None), (1, False))

    def test_success(self):
        accounts = [{"id": "a" * 32, "name": "Account"}]
        self.assertEqual(self.run_main({"CLOUDFLARE_API_TOKEN": "t"}, accounts=accounts), (0, True))
