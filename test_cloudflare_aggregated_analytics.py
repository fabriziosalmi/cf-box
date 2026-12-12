import unittest
from unittest.mock import patch

import cloudflare_aggregated_analytics as analytics

ACCOUNTS = [{"accountTag": "a" * 32, "name": "One"}, {"accountTag": "b" * 32, "name": "Two"}]


class TestExitCode(unittest.TestCase):
    """A run that read nothing, or not everything, is not a success."""

    def run_export(self, env, accounts=(), answers=None):
        with patch.dict("os.environ", env, clear=True), \
                patch.object(analytics, "get_cloudflare_accounts", return_value=list(accounts)), \
                patch.object(analytics, "fetch_graphql_data", side_effect=answers), \
                patch.object(analytics, "process_data", return_value=([{"zone": "z"}], {"One": {}})), \
                patch.object(analytics, "save_json") as save:
            return analytics.export_cloudflare_analytics(), save.called

    def test_missing_token(self):
        self.assertEqual(self.run_export({}), (1, False))

    def test_no_account(self):
        self.assertEqual(self.run_export({"CLOUDFLARE_API_TOKEN": "t"}), (1, False))

    def test_every_query_fails(self):
        self.assertEqual(self.run_export({"CLOUDFLARE_API_TOKEN": "t"}, ACCOUNTS, [None, None]), (1, False))

    def test_one_query_fails_and_the_rest_is_saved(self):
        self.assertEqual(self.run_export({"CLOUDFLARE_API_TOKEN": "t"}, ACCOUNTS, [{"data": 1}, None]), (1, True))

    def test_success(self):
        self.assertEqual(self.run_export({"CLOUDFLARE_API_TOKEN": "t"}, ACCOUNTS, [{"data": 1}] * 2), (0, True))


if __name__ == "__main__":
    unittest.main()
