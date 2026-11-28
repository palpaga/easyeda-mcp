# EasyEDA Standard MCP bridge

This directory contains the Python MCP server and EasyEDA Standard extension. See the [main usage guide](../README.md) for installation, client configuration, diagnostics, and troubleshooting.

## Runtime

- MCP transport: **stdio**, launched by the MCP client.
- Extension transport: **`ws://127.0.0.1:3579`**, shared by the server and `easyeda-extension/main.js`.
- Extension reconnection: every three seconds.
- Python environment: install the repository-root `requirements-lock.txt` with Python 3.12 on Windows.
- Client entry point: the absolute path to `bridge_server.py`, without `--standalone`.

Only one server process should own port `3579`. Stop the current server before switching clients or running diagnostics that start another server.

## Reference documents

- [Agent knowledge base](AGENT_KNOWLEDGE_BASE.md): placement, pin coordinates, electrical wires, junction verification, and batch operations.
- [EasyEDA API reference](easyeda_standard_api_architectural_reference.md): native editor API examples and document formats. Some examples describe upstream or exploratory APIs; check the active editor before relying on them.
- [Tool inventory](../README.md#available-tools): the current server's tools, including searches and file-transfer helpers.

Graphical lines are not electrical wires. There is no `add_wire` tool; use `eval_browser_js` with the editor's `importShape` hook and `c_etype="wire"`. Select the visible editor iframe because the first iframe can belong to a hidden document.

The large-file helpers use the repository-root `output/` directory, which is ignored by Git. They do not bypass WebSocket message-size limits. Exporting to an existing name overwrites the file.

## Upstream

The starting point is [skandapypatriot/schmemcp](https://github.com/skandapypatriot/schmemcp), revision `2f9bc16c64acc7ac7af362fa5a1b6a9347c103d9`. This repository retains the bridge layout and technical references, with local runtime changes and updated usage documentation.

`test.py` is a legacy probe with installation-specific paths. Use `../verify_connection.py` instead, after stopping any existing server. The `opencode.json` example also needs paths adjusted to your clone.
