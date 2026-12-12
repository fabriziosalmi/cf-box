import os
import unittest
from unittest.mock import DEFAULT, MagicMock, mock_open, patch

import cloudflare_data_export as exporter
from cloudflare_data_export import (
    anonymize_account_id,
    anonymize_data,
    anonymize_email,
    clean_data_for_sql,
    export_cloudflare_data,
    fetch_all_pages,
    load_config,
    load_previous_export,
    request_with_retries,
    save_csv_if_changed,
    save_json_if_changed,
    save_pdf,
    save_to_mysql_file,
    save_to_sqlite,
    save_xls,
)


class TestCloudflareDataExport(unittest.TestCase):

    @patch("builtins.open", new_callable=mock_open, read_data="anonymize: true")
    def test_load_config(self, mock_file):
        config = load_config("config.yaml")
        self.assertEqual(config, {"anonymize": True})
        mock_file.assert_called_with("config.yaml", 'r')

    @patch("os.path.exists", return_value=True)
    @patch("builtins.open", new_callable=mock_open, read_data='{"key": "value"}')
    def test_load_previous_export(self, mock_file, mock_exists):
        data = load_previous_export("test.json")
        self.assertEqual(data, {"key": "value"})
        mock_file.assert_called_with(os.path.join("exports", "test.json"), "r")

    @patch("os.path.exists", return_value=False)
    def test_load_previous_export_no_file(self, mock_exists):
        data = load_previous_export("test.json")
        self.assertEqual(data, [])

    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_json_if_changed(self, mock_json_dump, mock_file):
        data = {"key": "value"}
        with patch("cloudflare_data_export.load_previous_export", return_value={}):
            result = save_json_if_changed(data, "test.json")
            self.assertTrue(result)
            mock_file.assert_called_with(os.path.join("exports", "test.json"), "w")
            mock_json_dump.assert_called_with(data, mock_file(), indent=2)

    @patch("builtins.open", new_callable=mock_open)
    @patch("csv.DictWriter")
    def test_save_csv_if_changed(self, mock_csv_writer, mock_file):
        data = [{"key": "value"}]
        with patch("cloudflare_data_export.load_previous_export", return_value={}):
            result = save_csv_if_changed(data, "test.csv")
            self.assertTrue(result)
            mock_file.assert_called_with(os.path.join("exports", "test.csv"), "w", newline="")
            mock_csv_writer().writeheader.assert_called_once()
            mock_csv_writer().writerows.assert_called_with(data)

    @patch("pandas.DataFrame.to_excel")
    def test_save_xls(self, mock_to_excel):
        data = [{"key": "value"}]
        save_xls(data, "test.xlsx")
        mock_to_excel.assert_called_once()

    @patch("reportlab.pdfgen.canvas.Canvas.save")
    def test_save_pdf(self, mock_save):
        data = {"section": [{"key": "value"}]}
        save_pdf(data, "test.pdf")
        mock_save.assert_called_once()

    def test_clean_data_for_sql(self):
        data = [{"key": {"nested": "value"}}]
        cleaned_data = clean_data_for_sql(data)
        self.assertEqual(cleaned_data, [{"key": '{"nested": "value"}'}])

    @patch("sqlite3.connect")
    @patch("pandas.DataFrame.to_sql")
    def test_save_to_sqlite(self, mock_to_sql, mock_connect):
        data = [{"key": "value"}]
        save_to_sqlite(data, "test.db", "test_table")
        mock_connect.assert_called_with(os.path.join("exports", "test.db"))
        mock_to_sql.assert_called_once()

    @patch("builtins.open", new_callable=mock_open)
    def test_save_to_mysql_file(self, mock_file):
        data = [{"key": "value"}]
        save_to_mysql_file(data, "test.sql", "test_table")
        mock_file.assert_called_with(os.path.join("exports", "test.sql"), "w")

    @patch("requests.request")
    def test_request_with_retries(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"key": "value"}
        mock_request.return_value = mock_response

        result = request_with_retries("http://example.com", {})
        self.assertEqual(result, {"key": "value"})

    @patch("cloudflare_data_export.request_with_retries")
    def test_fetch_all_pages(self, mock_request_with_retries):
        mock_request_with_retries.side_effect = [
            {"success": True, "result": [{"key": "value"}]},
            {"success": True, "result": []}
        ]
        result = fetch_all_pages("http://example.com", {})
        self.assertEqual(result, [{"key": "value"}])

    def test_anonymize_email(self):
        email = "test@example.com"
        anonymized_email = anonymize_email(email)
        self.assertEqual(anonymized_email, "t**t@e******.com")

    def test_anonymize_account_id(self):
        account_id = "1234567890abcdef"
        anonymized_id = anonymize_account_id(account_id)
        self.assertEqual(anonymized_id, "123456...cdef")

    def test_anonymize_data(self):
        data = {"accounts": [{"name": "test@example.com", "id": "1234567890abcdef"}]}
        anonymized_data = anonymize_data(data)
        self.assertEqual(anonymized_data, {"accounts": [{"name": "t**t@e******.com", "id": "123456...cdef"}]})

    @patch("os.getenv", return_value="dummy_token")
    @patch("cloudflare_data_export.load_config", return_value={"anonymize": True})
    @patch("cloudflare_data_export.fetch_all_pages", return_value=[{"id": "1234567890abcdef", "name": "test@example.com"}])
    @patch("cloudflare_data_export.save_json_if_changed")
    @patch("cloudflare_data_export.save_csv_if_changed")
    @patch("cloudflare_data_export.save_xls")
    @patch("cloudflare_data_export.save_pdf")
    def test_export_cloudflare_data(self, mock_save_pdf, mock_save_xls, mock_save_csv, mock_save_json, mock_fetch_all_pages, mock_load_config, mock_getenv):
        export_cloudflare_data()
        mock_getenv.assert_called_with("CLOUDFLARE_API_TOKEN")
        mock_load_config.assert_called_with("config.yaml")
        mock_fetch_all_pages.assert_called()
        mock_save_json.assert_called()
        mock_save_csv.assert_called()
        mock_save_xls.assert_called()
        mock_save_pdf.assert_called()


class TestExitCode(unittest.TestCase):
    """A run that read nothing, or not everything, is not a success."""

    def setUp(self):
        exporter.FAILED_REQUESTS.clear()
        self.addCleanup(exporter.FAILED_REQUESTS.clear)

    def test_missing_token(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(exporter.export_cloudflare_data(), 1)

    def run_export(self, answers):
        saved = ["save_json_if_changed", "save_csv_if_changed", "save_xls", "save_pdf"]
        with patch.dict("os.environ", {"CLOUDFLARE_API_TOKEN": "t"}), \
                patch.object(exporter, "load_config", return_value={"anonymize": True}), \
                patch.object(exporter, "request_with_retries", side_effect=lambda url, headers: answers(url)), \
                patch.multiple(exporter, **dict.fromkeys(saved, DEFAULT)) as mocks:
            return exporter.export_cloudflare_data(), mocks["save_json_if_changed"].called

    @staticmethod
    def account(url):
        return {"success": True, "result": [{"id": "a" * 32, "name": "Account"}]}

    def test_no_account(self):
        self.assertEqual(self.run_export(lambda url: None), (1, False))

    def test_one_failed_request_keeps_the_rest(self):
        self.assertEqual(self.run_export(lambda url: self.account(url) if "/accounts" in url else None), (1, True))

    def test_success(self):
        empty = {"success": True, "result": []}
        self.assertEqual(self.run_export(lambda url: self.account(url) if "/accounts" in url else empty), (0, True))

    def test_every_page_is_asked_for_when_the_url_has_a_query(self):
        asked = []

        def answer(url, headers):
            asked.append(url)
            self.assertLess(len(asked), 5, "the same page is requested forever")
            return {"success": True, "result": [{"id": i} for i in range(2 if "page=1" in url.split("&") else 1)]}

        with patch.object(exporter, "request_with_retries", side_effect=answer):
            rows = exporter.fetch_all_pages("https://x/zones?account.id=1", {}, per_page=2)
        self.assertEqual(len(rows), 3)
        self.assertEqual([u.split("&")[-1] for u in asked], ["page=1", "page=2"])


if __name__ == "__main__":
    unittest.main()
