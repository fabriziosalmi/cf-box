## IP List Manager

> [!IMPORTANT]
> This tool does **not** synchronize IP lists. It lists the Cloudflare accounts your token can see and writes a Markdown report. The synchronization code was removed on 2025-01-31, while this page kept describing it. Nothing on Cloudflare is read beyond the account list, and nothing is ever written.

```
cf-box % python3 cloudflare_ip_list_manager.py
📌 Account F************i@g****.com's Account (ID: 1e7ed1...be52)
📌 Account L********o@g****.com's Account (ID: b2f381...9a43)
📄 Report saved: reports/cf_sync_2025-01-31_11-29-56.md
```

## Requirements

`requests` and `pyyaml`:

```sh
pip install -r requirements.txt
```

## Configuration

The script reads one key of `config.yaml`:

- `anonymize`: mask email addresses and account IDs in the output and in the report. Default `false`.

The `accounts`, `lists`, `notifications` and `reporting` sections are not used.

## Usage

```sh
export CLOUDFLARE_API_TOKEN="your_cloudflare_api_token"
python cloudflare_ip_list_manager.py
```

It exits `1` when the token is missing or no account can be read.

The GitHub workflow runs it only when started by hand, and commits the report to `reports/`. If you use it, keep your repository **private** or leave `anonymize: true`.

## License
This project is licensed under the GNU Affero General Public License v3.0.
See [LICENSE](LICENSE) for the full text.

## Disclaimer
> This tool is not affiliated with or officially supported by Cloudflare.
