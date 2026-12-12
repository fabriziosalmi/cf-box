"""Tests for the command-line contract of the console scripts."""

import importlib
import os
import subprocess
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from cf_box import __version__

TOOLS = {
    "cf-data-export": ("cf_box.data_export", "export_cloudflare_data"),
    "cf-ip-manager": ("cf_box.ip_list_manager", "manage_ip_lists"),
    "cf-analytics": ("cf_box.aggregated_analytics", "export_cloudflare_analytics"),
}

# What the generated console script does, with WeasyPrint made unimportable as it is on
# hosts without its native libraries.
CONSOLE_SCRIPT = """
import sys
sys.modules["weasyprint"] = None
from {module} import main
sys.exit(main())
"""


def run(args, cwd):
    """Run a tool in a separate process, without a token and outside the repository."""
    env = {k: v for k, v in os.environ.items() if k != "CLOUDFLARE_API_TOKEN"}
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env["PYTHONPATH"] = root
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, *args], cwd=cwd, env=env, capture_output=True, encoding="utf-8"
    )


def run_console_script(prog, args, cwd):
    """Run a tool the way its console script does."""
    return run(["-c", CONSOLE_SCRIPT.format(module=TOOLS[prog][0]), *args], cwd)


@pytest.mark.parametrize("prog", TOOLS)
class TestCommandLine:
    """Exit codes and streams, measured on a real process."""

    def test_version(self, prog, tmp_path):
        """Test that --version needs no token."""
        result = run_console_script(prog, ["--version"], tmp_path)
        assert (result.returncode, result.stdout) == (0, f"{prog} {__version__}\n")
        assert result.stderr == ""

    def test_help(self, prog, tmp_path):
        """Test that --help needs no token."""
        result = run_console_script(prog, ["--help"], tmp_path)
        assert result.returncode == 0
        assert result.stdout.startswith(f"usage: {prog}")

    def test_unknown_flag(self, prog, tmp_path):
        """Test that an unknown flag is a usage error."""
        result = run_console_script(prog, ["--definitely-not-a-flag"], tmp_path)
        assert result.returncode == 2
        assert result.stderr.startswith(f"usage: {prog}")
        assert result.stdout == ""

    def test_missing_token(self, prog, tmp_path):
        """Test that a missing token fails with a message on stderr."""
        result = run_console_script(prog, [], tmp_path)
        assert result.returncode == 1
        assert "CLOUDFLARE_API_TOKEN is not set" in result.stderr

    def test_missing_token_as_module(self, prog, tmp_path):
        """Test that python -m, used by Docker, reports the same failure."""
        result = run(["-m", TOOLS[prog][0]], tmp_path)
        assert result.returncode == 1
        assert "CLOUDFLARE_API_TOKEN is not set" in result.stderr


@pytest.fixture
def tool(request, tmp_path, monkeypatch):
    """Load a tool with a token, a config file and a fake API client."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "test-token")
    (tmp_path / "config.yaml").write_text("anonymize: false\n")
    monkeypatch.setitem(sys.modules, "weasyprint", MagicMock())
    monkeypatch.delitem(sys.modules, "cf_box.pdf_generator", raising=False)

    module_name, function = TOOLS[request.param]
    module = importlib.import_module(module_name)
    client = MagicMock(
        get_accounts=AsyncMock(return_value=[{"id": "acc1", "name": "Account"}]),
        get_zones=AsyncMock(return_value=[]),
        get_dns_records=AsyncMock(return_value=[]),
        post_graphql=AsyncMock(return_value=None),
        close=AsyncMock(),
        failures=[],
    )
    with patch.object(module, "CloudflareAPIClient", return_value=client) as client_class:
        yield getattr(module, function), client
        client_class.assert_called_once_with("test-token")


@pytest.mark.parametrize("tool", TOOLS, indirect=True)
class TestExitStatus:
    """Result of a run that has a token."""

    async def test_success(self, tool):
        """Test that a completed run returns 0."""
        run_tool, _ = tool
        assert await run_tool() == 0

    async def test_no_accounts(self, tool, tmp_path, capsys):
        """Test that a run that sees no account fails and exports nothing."""
        run_tool, client = tool
        client.get_accounts.return_value = []
        assert await run_tool() == 1
        assert "accounts found" in capsys.readouterr().err
        assert not (tmp_path / "exports" / "cloudflare_export.json").exists()

    async def test_failed_request(self, tool, capsys):
        """Test that a partial result is not a success."""
        run_tool, client = tool
        client.failures.append("zones/z1/dns_records (page 1): Forbidden")
        assert await run_tool() == 1
        assert "zones/z1/dns_records (page 1): Forbidden" in capsys.readouterr().err

    async def test_accounts_not_readable(self, tool, capsys):
        """Test that a refused account list is not reported as an empty one."""
        run_tool, client = tool
        client.get_accounts.return_value = []
        client.failures.append("accounts (page 1): Invalid API Token")
        assert await run_tool() == 1
        err = capsys.readouterr().err
        assert "Invalid API Token" in err
        assert "accounts found" not in err

    async def test_runtime_error(self, tool):
        """Test that an unexpected error is not swallowed."""
        run_tool, client = tool
        client.get_accounts.side_effect = RuntimeError("boom")
        with pytest.raises(RuntimeError, match="boom"):
            await run_tool()
