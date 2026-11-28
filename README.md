# EasyEDA Standard MCP

Connect Claude Code, Codex, or another local MCP client to **EasyEDA Standard**. Read the active schematic or PCB, search LCSC parts and datasheets, place components, move objects, and execute JavaScript through EasyEDA's native editor API.

Based on [skandapypatriot/schmemcp](https://github.com/skandapypatriot/schmemcp), revision `2f9bc16c64acc7ac7af362fa5a1b6a9347c103d9`, with local connection diagnostics, loopback-only networking, request cleanup, and file-transfer helpers.

## How it works

```text
Claude Code / Codex / MCP client
              |
          MCP over stdio
              |
     bridge/bridge_server.py ------> LCSC / EasyEDA public part APIs
              |
     ws://127.0.0.1:3579
              |
     EasyEDA MCP Bridge extension
              |
     EasyEDA Standard editor API
```

The WebSocket endpoint connects the extension to the Python server. **It is not the MCP client endpoint:** configure your client to launch the Python server over **stdio**.

Only one server process can listen on port `3579`. Use one MCP client at a time. Opening the project in a second client can start a competing server even before you call a tool.

## Requirements

- Windows, Python 3.12, and Git for the instructions below.
- EasyEDA **Standard**, in the desktop app or at [easyeda.com/editor](https://easyeda.com/editor). The local installation was checked with Standard 6.5.61; EasyEDA Pro is not supported by this bridge.
- A local MCP client, such as Claude Code or Codex.
- Internet access for searches, datasheets, and library component placement.

The dependency lock records a Windows/Python 3.12 environment and includes Windows-specific packages. Other platforms and dependency combinations have not been validated here.

## 1. Install dependencies

Run in PowerShell:

```powershell
git clone https://github.com/palpaga/easyeda-mcp.git
cd easyeda-mcp
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

No virtual-environment activation is required. `requirements-lock.txt` records the tested environment; `bridge/requirements.txt` contains the upstream minimum dependency declarations.

## 2. Load the EasyEDA extension

1. Save any open design.
2. Open **Advanced > Extensions Setting** in EasyEDA Standard. Menu labels can vary by editor version.
3. Select **Load Extension**, then **Select Files**.
4. Select **all files directly inside** `bridge/easyeda-extension/`, including `manifest.json`, `main.js`, the icons, and `locale.txt`.
5. Name the extension **MCP Bridge**, then select **Load**.
6. Close and reopen the editor.

The extension connects to `ws://127.0.0.1:3579` and retries every three seconds while the server is unavailable. There is no separate browser-store extension to install. See the [official EasyEDA instructions](https://docs.easyeda.com/en/API/1-How-to-Use-API/).

## 3. Configure your MCP client

### Claude Code

From the cloned repository's root directory:

```powershell
$repoPath = (Get-Location).Path
claude mcp add --scope user --transport stdio easyeda_standard -- "$repoPath\.venv\Scripts\python.exe" "$repoPath\bridge\bridge_server.py"
```

This registers absolute paths for your user account. Start or restart Claude Code, then use `/mcp` to inspect the server. See the [Claude Code MCP guide](https://code.claude.com/docs/en/mcp).

Do not separately start `bridge_server.py`: the MCP client launches it automatically.

### Codex

Add this entry to your Codex `config.toml`, replacing both paths with the absolute location of your clone:

```toml
[mcp_servers.easyeda_standard]
command = 'C:\path\to\easyeda-mcp\.venv\Scripts\python.exe'
args = ['C:\path\to\easyeda-mcp\bridge\bridge_server.py']
```

Open a new Codex session after changing the configuration. Stop the other client's EasyEDA server first.

### Other stdio MCP clients

For clients using an `mcpServers` JSON configuration, such as Claude Desktop or Cursor:

```json
{
  "mcpServers": {
    "easyeda_standard": {
      "command": "C:\\path\\to\\easyeda-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\easyeda-mcp\\bridge\\bridge_server.py"]
    }
  }
}
```

Replace the paths and restart the client. Keep the executable and its arguments separate.

## 4. Verify the connection

Open the intended document in EasyEDA, then ask your MCP client:

> Call `easyeda_connection_status`. If connected, read the active document with `get_canvas_source(type="json")` without modifying it.

Example status:

```json
{
  "connected": true,
  "connections": 1,
  "bridge_url": "ws://127.0.0.1:3579"
}
```

`connected: true` confirms the extension's WebSocket connection. Reading a document also checks that the editor API is ready. A connected editor on its start screen may have no active document.

Keep a single editor instance connected. With multiple extension connections, the server chooses the first one; it cannot select a particular window for you.

## Available tools

| Tools | Purpose |
| --- | --- |
| `easyeda_connection_status` | Inspect the connection without editing the design. |
| `get_canvas_source` | Read the active document as `json`, `compress`, or `svg`. |
| `search_lcsc_component`, `search_component` | Search by query or feature list. |
| `search_capacitor`, `search_resistor`, `search_diode`, `search_inductor` | Search specific component families. |
| `search_datasheet` | Retrieve a part's datasheet URL and metadata. |
| `place_component` | Place a schematic component by LCSC number, such as `C123302`. |
| `move_component`, `move_component_to`, `move_components` | Move objects by absolute position or relative offset. |
| `delete_component` | Delete objects by their actual editor IDs. |
| `add_line` | Draw a graphical line, not an electrical wire. |
| `update_net_name` | Assign a net to a PCB pad or track. |
| `eval_browser_js` | Execute JavaScript in the connected editor. |
| `run_batch` | Execute supported editor operations sequentially in one round trip. |
| `browser_js_to_file` | Save a JavaScript result into `output/<name>`, returning its path and size. |
| `file_to_browser_var` | Load text from `output/<name>` into a browser global variable. |

Searches and datasheet retrieval run in Python without an editor connection. External API results do not guarantee current stock, price, pin correctness, or assembly availability.

### Design-editing workflow

1. Save the design and start with a test document.
2. Read the active canvas before editing.
3. Place components, then read back their actual IDs and pin coordinates. Placement can be asynchronous, and requested coordinates can differ from the resulting geometry.
4. Draw electrical connections using the editor's wire import hook, following the [agent knowledge base](bridge/AGENT_KNOWLEDGE_BASE.md), section 4b.
5. Read back the result and verify the netlist, junctions, and applicable ERC/DRC checks in EasyEDA.

Coordinates are internal pixels: **1 px = 10 mil = 0.254 mm**. A graphical line does not establish connectivity. There is no `add_wire` tool. JavaScript must select the visible editor iframe rather than assuming the first iframe is active.

`run_batch` does not roll back earlier edits if a later operation fails. Inspect every operation result. These tools do not automatically establish that a design is ready to manufacture.

### Local exports

The file-transfer helpers use the repository-root `output/` directory. They accept file names, not arbitrary destination directories. Exporting to an existing name overwrites that file. They do not bypass WebSocket message-size limits.

`output/` is excluded from Git, along with virtual environments, logs, caches, and local client settings. Generated board files, exports, and ongoing work remain local unless intentionally published elsewhere.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `connected: false` | Load the extension, reopen the editor, and confirm the MCP client started the server. Allow a few seconds for reconnection. |
| Port-in-use error / Windows error 10048 | Another client or diagnostic already owns port `3579`. Stop that server before starting another. |
| Connected but reading fails | Open a schematic or PCB and let the editor finish loading. |
| Edits affect the wrong document | Check the active document and close extra connected editor instances. |
| A tool times out | Check the connection and read back the canvas before retrying: the operation may already have completed. |
| Missing dependency / `MCPServer` import error | Use this repository's virtual-environment Python and install the locked requirements. |
| Updated tools do not appear | Restart the MCP client/server after saving your work. Extension changes also require reloading the extension. |

### Switching between Claude Code and Codex

Close the current client session and check that it released port `3579` before opening the other client. Do not terminate every Python process.

Identify the listener in PowerShell:

```powershell
$listener = Get-NetTCPConnection -LocalPort 3579 -State Listen -ErrorAction SilentlyContinue
$listener | Select-Object LocalAddress, LocalPort, OwningProcess
foreach ($connection in $listener) {
    Get-CimInstance Win32_Process -Filter "ProcessId = $($connection.OwningProcess)" |
        Select-Object ProcessId, Name, CommandLine |
        Format-List
}
```

If it is this repository's `bridge_server.py`, stop only that verified process with `Stop-Process -Id <verified-process-id>`. This disconnects the current client. Keep the server running while a client is working on a design.

### Command-line diagnostics

These commands **start their own server**. Run them only after your MCP clients have stopped their EasyEDA server:

```powershell
# Inspect the connection and probe the editor API if connected.
.\.venv\Scripts\python.exe .\verify_connection.py

# Simulate an editor to test stdio/WebSocket transport.
# Close EasyEDA first; this does not validate real editing operations.
.\.venv\Scripts\python.exe .\verify_connection.py --self-test
```

For extension debugging only, run the WebSocket bridge without MCP stdio:

```powershell
.\.venv\Scripts\python.exe .\bridge\bridge_server.py --standalone
```

Stop it with `Ctrl+C` before reconnecting a client. Do not use `--standalone` in your MCP configuration.

## Repository layout

```text
README.md                         Setup and usage
requirements-lock.txt             Locked Windows/Python environment
verify_connection.py              MCP and simulated-transport diagnostics
bridge/
  bridge_server.py                 MCP tools and local WebSocket server
  requirements.txt                 Upstream dependency declarations
  easyeda-extension/               EasyEDA Standard extension files
  AGENT_KNOWLEDGE_BASE.md          Wiring and editor workflows
  easyeda_standard_api_architectural_reference.md
  opencode.json                   Example OpenCode configuration
  test.py                         Legacy subprocess probe
output/                           Ignored local exports; not published
```

The bridge permits JavaScript execution and design changes through the local editor. Keep the listener bound to loopback and use trusted local clients. EasyEDA, LCSC services, and their library assets belong to their respective owners and are not bundled with this repository.
