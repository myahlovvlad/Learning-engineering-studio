# LES MCP v2.5.0
Local stdio tools adapter over the existing SQLite Runtime and LearnerStore. Python >=3.10, standard library. No network listener, no LLM API key, no shell execution from tool calls. The transport implements the basic tools subset of handshake-based MCP 2025-03-26/2025-06-18/2025-11-25 and per-request 2026-07-28 discovery/tools; local raw JSON-RPC tests cover 2025-11-25 and 2026-07-28, not full official conformance or all clients. References: https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle and https://modelcontextprotocol.io/specification/2026-07-28/server/discover.

## Windows PowerShell, from a cloned repository
```powershell
$server = (Resolve-Path .\scripts\les_mcp.py).Path
$python = (Get-Command python).Source
$state = Join-Path $HOME "LES-data"
New-Item -ItemType Directory -Force $state | Out-Null
$db = Join-Path $state "project.sqlite"
codex mcp add les -- $python $server --db $db
codex mcp list
```
For Claude Code:
```powershell
claude mcp add --scope user --transport stdio les -- $python $server --db $db
claude mcp list
```
For Qwen Code or other compatible local clients, merge the following example into their documented MCP configuration (do not overwrite existing entries; substitute real absolute paths):
```json
{"mcpServers":{"les":{"command":"C:/path/to/python.exe","args":["C:/path/to/repository/scripts/les_mcp.py","--db","C:/path/to/LES-data/project.sqlite"]}}}
```
Cloud ChatGPT/Perplexity require separately hosted remote MCP with authorization or their native skill import. No cloud endpoint is provided. DeepSeek harness configuration varies. Use its documented stdio configuration only if supported. Avoid invoking npx directly as a Windows stdio command when a direct Python executable is available.

## Optional npm launcher
```bash
npx --yes --package=github:myahlovvlad/Learning-engineering-studio les-mcp --db /absolute/path/project.sqlite
```
Requires Node >=20 for launcher, Python >=3.10 and network for Git source. Set LES_PYTHON to an absolute Python executable if automatic discovery fails. No package is published to npm. For reproducible deployments pin a full Git commit in the package spec. The launcher writes diagnostics to stderr and forwards stdio.
Local npm pack/npx was tested; GitHub download and target-agent registration are not yet tested.

## Tools
| Tool | Purpose |
|---|---|
| les_guidance | Read SKILL or bundled reference by module name, no arbitrary path |
| les_create_session | Initialize project, revision 0 |
| les_get_session | Read content, stage, revision and explained quick commands |
| les_transition | Apply allowed workflow transition |
| les_add_question | Add up to five unresolved questions |
| les_resolve_questions | Explicitly close the round |
| les_preview_options | Validate structural completeness of author choice previews; no generation |
| les_record_decision | Record explicit approval |
| les_add_block | Create semantic block with prerequisites |
| les_edit_block | Edit unlocked block, mark dependencies for review when semantic |
| les_control_block | Lock/unlock/approve after author instruction |
| les_impact | Compute transitive dependencies |
| les_history | Read recent revisions |
| les_render | Return Markdown |
| les_feedback | Provisional support recommendation, no diagnosis |
| les_record_attempt | Opt-in learner evidence, requires separate --learner-db |
| les_learner_summary | Opt-in learner history and descriptive calibration |

## Example interaction
Call les_create_session with session=HPLC-01; read quick_commands. Use les_preview_options with question, options (each id, purpose, example, tradeoff), recommended and reason. Show results to author and wait for an explicit choice when consequential. Record accepted decision via les_record_decision(session, base, id, text). On every mutation use latest revision from tool response. For semantic edits call les_impact first and then les_edit_block with semantic=true; never silently rewrite dependent or locked blocks. Stale revision and invalid transitions return isError without mutation. Use les_render for the learner-facing artifact.

## Privacy and limitations
The local client can access configured author DB. Learner tools are hidden unless explicitly started with --learner-db /separate/path/learner.sqlite; never point them at author DB. Host must enforce user confirmation and trust boundary. Do not expose local server to the Internet; no authentication/multi-tenant isolation or encrypted store. Do not commit DB files. Feedback thresholds are provisional. Runtime internal block format is not full prior LDM schema. No GUI or official conformance suite. MCP does not independently generate pedagogical content or verify its scientific correctness.

## Developmental audit tools
Eight tools use the same local author database. See [contract](developmental-engine.md). No external document write, authentication of author statements, or independent pedagogical assessment.
