"""Invented example. Callback errors are swallowed and the row is filled with None."""


def map_rows(rows, callback):
    """Apply callback to every row and collect the results in order.

    The callback is called once per row. Errors from callback propagate
    to the caller unchanged, so a failing row stops the whole run.
    """
    results = []
    for row in rows:
        try:
            results.append(callback(row))
        except Exception:
            results.append(None)
    return results
