"""Tests for async HTTP client."""

from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from cf_box.client import CloudflareAPIClient


class TestCloudflareAPIClient:
    """Test CloudflareAPIClient class."""

    @pytest.fixture
    def client(self):
        """Create a test client."""
        return CloudflareAPIClient(api_token="test_token")

    def test_client_initialization(self, client):
        """Test client initialization."""
        assert client.api_token == "test_token"
        assert "Authorization" in client.headers
        assert client.headers["Authorization"] == "Bearer test_token"

    @pytest.mark.asyncio
    async def test_fetch_all_pages(self, client):
        """Test fetching all pages."""
        # Mock responses for pagination
        responses = [
            {"success": True, "result": [{"id": "1"}, {"id": "2"}]},
            {"success": True, "result": []},  # Empty result indicates no more pages
        ]

        with patch.object(client, "request", AsyncMock(side_effect=responses)):
            results = await client.fetch_all_pages("accounts")
            assert len(results) == 2
            assert results[0]["id"] == "1"
            assert results[1]["id"] == "2"

    @pytest.mark.asyncio
    async def test_get_accounts(self, client):
        """Test getting accounts."""
        with patch.object(
            client,
            "fetch_all_pages",
            AsyncMock(return_value=[{"id": "acc1", "name": "Account 1"}]),
        ):
            accounts = await client.get_accounts()
            assert len(accounts) == 1
            assert accounts[0]["id"] == "acc1"

    @pytest.mark.asyncio
    async def test_get_zones(self, client):
        """Test getting zones."""
        with patch.object(
            client,
            "fetch_all_pages",
            AsyncMock(return_value=[{"id": "zone1", "name": "example.com"}]),
        ):
            zones = await client.get_zones()
            assert len(zones) == 1
            assert zones[0]["name"] == "example.com"

    @pytest.mark.asyncio
    async def test_get_dns_records(self, client):
        """Test getting DNS records."""
        with patch.object(
            client,
            "fetch_all_pages",
            AsyncMock(return_value=[{"id": "rec1", "type": "A", "name": "example.com"}]),
        ):
            records = await client.get_dns_records("zone123")
            assert len(records) == 1
            assert records[0]["type"] == "A"


class TestFailures:
    """Requests that gave no usable answer are recorded, not taken for empty results."""

    @pytest.fixture
    def client(self):
        """Create a test client."""
        return CloudflareAPIClient(api_token="test_token")

    @pytest.mark.parametrize(
        ("answer", "reason"),
        [
            (None, "no valid response"),
            ({"success": False, "errors": [{"code": 9109, "message": "Unauthorized"}]}, "Unauthorized"),
            ({"success": False, "errors": []}, "refused by the API"),
        ],
    )
    async def test_second_page_fails(self, client, answer, reason):
        """Test that the pages already read are kept and the failed one is named."""
        first = {"success": True, "result": [{"id": "1"}, {"id": "2"}]}
        with patch.object(client, "request", AsyncMock(side_effect=[first, answer])):
            results = await client.fetch_all_pages("zones", per_page=2)
        assert [r["id"] for r in results] == ["1", "2"]
        assert client.failures == [f"zones (page 2): {reason}"]

    async def test_empty_result_is_not_a_failure(self, client):
        """Test that a zone without records is fine."""
        with patch.object(client, "request", AsyncMock(return_value={"success": True, "result": []})):
            assert await client.fetch_all_pages("zones/z1/dns_records") == []
        assert client.failures == []

    @pytest.mark.parametrize(
        ("answer", "reason"),
        [
            (None, "no valid response"),
            ({"data": None, "errors": [{"message": "unknown field"}]}, "unknown field"),
        ],
    )
    async def test_graphql_error_in_a_200(self, client, answer, reason):
        """Test that a GraphQL error is a failure although the HTTP status is 200."""
        with patch.object(client, "request", AsyncMock(return_value=answer)):
            assert await client.post_graphql("query {}") is None
        assert client.failures == [f"graphql: {reason}"]

    async def test_http_error(self, client):
        """Test the whole path on a real socket: 403 on one zone, the other one is read."""

        async def records(request):
            if request.match_info["zone"] == "bad":
                return web.json_response({"success": False}, status=403)
            return web.json_response({"success": True, "result": [{"id": "r1"}]})

        app = web.Application()
        app.router.add_get("/zones/{zone}/dns_records", records)
        async with TestServer(app) as server:
            client.base_url = str(server.make_url("")).rstrip("/")
            with patch("cf_box.client.asyncio.sleep", AsyncMock()):
                assert await client.get_dns_records("bad") == []
                assert await client.get_dns_records("good") == [{"id": "r1"}]
        assert client.failures == ["zones/bad/dns_records (page 1): no valid response"]
