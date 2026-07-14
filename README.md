# SQLite Viewer for Commander

A small, cross-platform [Commander](https://enver.bisevac.com/commander) protocol-v1
plugin that previews SQLite databases as browsable tables in Quick View and the F3
viewer. It lists the database's tables and renders their rows without you ever
opening a shell or a separate database tool.

It reads `.sqlite`, `.sqlite3`, `.db`, and `.db3` files through Python's built-in
`sqlite3` module — no third-party packages, so it runs the same on macOS, Linux, and
Windows.

## Install

Python 3.9 or newer is recommended.

```sh
./install.sh
```

Restart Commander, then select a supported database and open Quick View or press F3.
The viewer reads local files only and opens the database read-only; the original file
is never changed.

To install manually, copy this directory to Commander's user plugin folder:

- macOS: `~/Library/Application Support/Commander/plugins/sqlite-viewer`
- Linux: `${XDG_DATA_HOME:-~/.local/share}/commander/plugins/sqlite-viewer`
- Windows: `%APPDATA%\Commander\plugins\sqlite-viewer`

## Test and develop

Run the plugin directly against a database file:

```sh
python3 sqlite_viewer.py viewer.render '{"path":"/absolute/path/data.db"}'
```

The program writes exactly one JSON reply to stdout. Diagnostics belong on stderr.
A handled problem returns exit status 0 with `{"ok":false,"error":"..."}`, allowing
Commander to fall back safely.

## Protocol

Commander drives a plugin as a one-shot subprocess: `<exec...> <method> <paramsJson>`,
reading one JSON object from stdout. This plugin implements `viewer.render` and returns
Commander's `tables` kind. The full wire protocol and catalog schema live in the
[Commander documentation](https://enver.bisevac.com/commander).

## Packaging

A marketplace entry points at a zip of `plugin.json` + the executable at its root, plus
the archive's SHA-256 checksum. The [commander-plugins](https://github.com/enverbisevac/commander-plugins)
catalog builds that automatically from the pinned submodule.

## License

MIT.
