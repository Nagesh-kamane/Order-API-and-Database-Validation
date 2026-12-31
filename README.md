# Order API and Database Validation

An integration test suite for a local order service. Each test sends an HTTP request, checks the response and queries SQLite independently. This catches cases where the API reports success but stores the wrong quantity, amount or state.

**Python 3.10+ · unittest · HTTP · JSON · SQLite**

![Order API results showing the repeated cancellation response and persisted order](preview.png)

## Verified results

All **14 tests passed** on the supplied implementation. The [run evidence](api_results.json) records the request, expected and observed status, response body and saved rows. Open [index.html](index.html) locally to filter the saved results by HTTP method.

| Operation | Cases | Expected behavior |
| --- | ---: | --- |
| Create | 9 | Valid quantities return 201. Malformed JSON returns 400. Invalid quantities return 422. |
| Retrieve | 2 | Existing orders return 200. Missing IDs return 404. |
| Cancel | 3 | The first and repeated cancellation return 200. A missing order returns 404. |

## Run locally

Use Python 3.10 or later with SQLite support. The project uses the standard library and needs no external database or API key.

```sh
python test_orders.py
python build.py
```

The [test runner](test_orders.py) starts the [service](orders.py) on an available loopback port, resets the table before each test and removes the temporary database after the suite. A successful run updates the JSON evidence. The second command embeds it into the offline dashboard.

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

## License

Released under the [MIT License](LICENSE).
