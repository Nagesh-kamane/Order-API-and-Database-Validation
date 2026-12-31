# Order API and Database Validation

An integration test suite for a local order service. Each test sends an HTTP request, checks the response and queries SQLite independently. This catches cases where the API reports success but stores the wrong quantity, amount or state.

**Python 3.10+ · unittest · HTTP · JSON · SQLite**

[Download the project ZIP](https://github.com/Nagesh-kamane/Order-API-and-Database-Validation/archive/refs/heads/main.zip) · Extract it and open `index.html` in your browser.

![Order API results showing the repeated cancellation response and persisted order](preview.png)

## Try a live order

Run `python orders.py` with Python 3.10+ and open the exact loopback URL printed in your terminal. The server binds to a free port on 127.0.0.1. No API keys or external packages are needed.

1. Create a two-unit order. Check HTTP 201, the open state and ₹500 total.
2. Submit six units. Expect HTTP 422 and an unchanged list of orders.
3. Cancel the first order and click **Retry cancel**. Refresh the page and inspect the saved order. The same ID should still have a single cancelled record.

The sandbox sends real HTTP requests. The table underneath it shows a separate reference run. Opening the HTML file directly gives access to the reference run only. You can also use `GET /orders` to list records, newest first.

Press Ctrl+C to stop and discard the temporary database. For repeat sessions, start with `python orders.py --db demo.db`. Use a dedicated demo file. This service is for local experiments with synthetic records and has no production authentication layer.

## Verified results

All **14 reference tests passed** on the supplied implementation. The [run evidence](api_results.json) records the request, expected and observed status, response body and saved rows. Open [index.html](index.html) locally to filter the saved results by HTTP method.

| Operation | Cases | Expected behavior |
| --- | ---: | --- |
| Create | 9 | Valid quantities return 201. Malformed JSON returns 400. Invalid quantities return 422. |
| Retrieve | 2 | Existing orders return 200. Missing IDs return 404. |
| Cancel | 3 | The first and repeated cancellation return 200. A missing order returns 404. |

## Run locally

Use Python 3.10 or later with SQLite support. The project uses the standard library and needs no external database or API key.

```sh
python -m unittest -v
python test_orders.py
python build.py
```

The full suite runs 19 tests, including five [sandbox checks](test_sandbox.py) for restarts, independent orders, content types, origin validation and invalid lengths.

The [test runner](test_orders.py) starts the [service](orders.py) on an available loopback port, resets the table before each test and removes the temporary database after the suite. A successful run updates the JSON evidence. The final command embeds it into the offline dashboard.

## Example · repeated cancellation

Select **DELETE** and then **Repeat cancellation**. The setup creates an order for two units at ₹250 each and cancels it once. The test repeats the cancellation and verifies the final database state.

```sql
SELECT id, quantity, total, state FROM orders ORDER BY id;
```

| id | quantity | total (INR) | state |
| ---: | ---: | ---: | --- |
| 1 | 2 | 500 | cancelled |

Exactly one row remains. In this service, cancellation preserves the original order amount and marks the row as cancelled. Repeating the operation leaves the same state.

## Scope

This AI-assisted learning project covers request validation, response contracts and persistence with fictional orders. No production data is used. The tests do not measure concurrency, throughput or deployment readiness.

## Optional browser checks

The browser creates, inspects and cancels orders against a fresh local server. It also submits a rejected quantity, retries cancellation and reloads the list to check persistence.

Run these commands in a virtual environment with Python 3.10+ from the repository root. Playwright is only required for this browser test.

```sh
python -m pip install playwright
python -m playwright install chromium
python check_ui.py
```

## License

Released under the [MIT License](LICENSE).
