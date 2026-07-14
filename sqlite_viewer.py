#!/usr/bin/env python3
"""Commander SQLite viewer plugin (protocol v1).

Invoked by the host as:  sqlite_viewer.py <method> <paramsJson>
Prints one JSON object to stdout:  {"ok": true, "kind": "tables", ...}
                             or:    {"ok": false, "error": "..."}

Renders each table/view in a SQLite database as a column/row grid (the
"tables" viewer kind the frontend knows how to draw). Opens the database
read-only and immutable so it never locks or mutates the file, and never
touches the network — a pure local read.
"""
import json
import os
import sqlite3
import sys

MAX_TABLES = 50        # don't flood the UI with hundreds of tables
MAX_ROWS = 200         # rows fetched per table
MAX_COLS = 60          # columns rendered per table
MAX_CELL = 500         # chars per cell before truncation


def fail(msg):
    print(json.dumps({"ok": False, "error": str(msg)}))
    sys.exit(0)  # a handled failure is exit 0 with ok:false; the host reads it


def cell(v):
    """Coerce a SQLite value to something JSON/UI-friendly."""
    if v is None:
        return None
    if isinstance(v, (bytes, bytearray, memoryview)):
        return "<blob %d bytes>" % len(bytes(v))
    if isinstance(v, bool):
        return "true" if v else "false"
    s = v if isinstance(v, str) else str(v)
    if len(s) > MAX_CELL:
        s = s[:MAX_CELL] + "…"
    return s


def render(path):
    if not os.path.exists(path):
        fail("file not found")
    # Read-only + immutable URI: open even a DB that's in use, never lock/write.
    uri = "file:%s?mode=ro&immutable=1" % path.replace("?", "%3f").replace("#", "%23")
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=2)
    except sqlite3.Error as e:
        fail("cannot open database: %s" % e)
    conn.text_factory = lambda b: b.decode("utf-8", "replace")
    cur = conn.cursor()

    try:
        cur.execute(
            "SELECT name, type FROM sqlite_master "
            "WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' "
            "ORDER BY type, name"
        )
        objs = cur.fetchall()
    except sqlite3.Error as e:
        fail("not a SQLite database: %s" % e)

    tables = []
    truncated = False
    for name, kind in objs[:MAX_TABLES]:
        info = {"name": name, "kind": kind, "columns": [], "rows": [], "rowCount": None}
        try:
            q = '"%s"' % name.replace('"', '""')
            # Total row count (cheap enough for a preview; skip for huge views).
            try:
                cur.execute("SELECT COUNT(*) FROM %s" % q)
                info["rowCount"] = cur.fetchone()[0]
            except sqlite3.Error:
                info["rowCount"] = None
            cur.execute("SELECT * FROM %s LIMIT %d" % (q, MAX_ROWS))
            cols = [d[0] for d in (cur.description or [])][:MAX_COLS]
            info["columns"] = cols
            ncols = len(cols)
            for row in cur.fetchall():
                info["rows"].append([cell(x) for x in row[:ncols]])
            if info["rowCount"] is not None and info["rowCount"] > len(info["rows"]):
                truncated = True
        except sqlite3.Error as e:
            info["error"] = str(e)
        tables.append(info)

    if len(objs) > MAX_TABLES:
        truncated = True
    conn.close()

    meta = "SQLite · %d %s" % (len(objs), "object" if len(objs) == 1 else "objects")
    out = {"ok": True, "kind": "tables", "tables": tables, "meta": meta}
    if truncated:
        out["note"] = "Showing up to %d tables, %d rows each." % (MAX_TABLES, MAX_ROWS)
    print(json.dumps(out))


def main():
    if len(sys.argv) < 3:
        fail("usage: sqlite_viewer.py <method> <paramsJson>")
    method = sys.argv[1]
    try:
        params = json.loads(sys.argv[2])
    except (ValueError, IndexError):
        fail("bad params json")
    if method != "viewer.render":
        fail("unknown method: %s" % method)
    path = params.get("path")
    if not path:
        fail("no path")
    render(path)


if __name__ == "__main__":
    main()
