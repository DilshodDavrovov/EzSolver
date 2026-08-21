"""One-request authorized check for the Licenses API Turnstile integration.

The script obtains a token only when --execute is supplied, then makes exactly
one GET request to the explicitly allowlisted endpoint.  It never writes or
logs the token.
"""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

from solver import solve

SITEKEY = "0x4AAAAAABhKSSFLQZStiS_g"
ALLOWED_HOST = "api.licenses.uz"
PATH = "/v1/register/open_source"
AUTHORIZED_PAGE_ORIGIN = "https://license.gov.uz"
DEFAULT_PAGE = f"{AUTHORIZED_PAGE_ORIGIN}/registry"


def api_url(tin: str, page: int, size: int) -> str:
    query = urllib.parse.urlencode({"tin": tin, "page": page, "size": size})
    return f"https://{ALLOWED_HOST}{PATH}?{query}"


def request_once(url: str, token: str) -> tuple[int, str]:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "x-turnstile-token": token,
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", errors="replace")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tin", required=True, help="TIN to test")
    parser.add_argument("--page", type=int, default=0)
    parser.add_argument("--size", type=int, default=10)
    parser.add_argument("--site-url", default=DEFAULT_PAGE,
                        help="Authorized Licenses web page that hosts the Turnstile sitekey")
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--execute", action="store_true",
                        help="Obtain a token and send the single API request")
    args = parser.parse_args()

    if not args.execute:
        print(json.dumps({"planned_request": api_url(args.tin, args.page, args.size)}, indent=2))
        print("No token was requested and no network request was sent. Re-run with --execute.")
        return 0
    if not (args.site_url == AUTHORIZED_PAGE_ORIGIN
            or args.site_url.startswith(f"{AUTHORIZED_PAGE_ORIGIN}/")):
        parser.error("--site-url must be an HTTPS page on license.gov.uz")

    token = solve(SITEKEY, args.site_url, args.timeout)
    status, body = request_once(api_url(args.tin, args.page, args.size), token)
    print(json.dumps({"status": status, "body": body}, ensure_ascii=False, indent=2))
    return 0 if 200 <= status < 300 else 1


if __name__ == "__main__":
    sys.exit(main())
