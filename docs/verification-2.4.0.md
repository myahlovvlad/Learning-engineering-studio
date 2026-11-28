# Verification record — v2.4.0
Date: 2026-11-28. Local environment Linux, Python 3.13.5, Node 22.16.0, npm 10.9.2.
- Existing runtime + learner: 17 tests.
- New MCP subprocess tests: 10, including initialize, modern discovery, tools/list, tools/call, persistence, invalid args, question cap, stale revision, lock/dependency, opt-in and Unicode/guidance boundary (some tests cover multiple properties).
- Installer unit tests: 3 (Node version, package layout fixture and command construction).
- Final command python -m unittest discover -s tests -v: 30 tests, 0 failures/errors.
- Node launcher --help: exit 0.
- npm pack + local tarball npx --offline --yes --package=<tarball> les-mcp --db <temp DB>: exit 0. Real JSON-RPC initialize, list (15 tools), create session and SQLite file verified. Local test workspace included runtime source, not all skill references; full distribution check belongs to CI/target smoke.
- Preflight rejects installed Node 22.16.0 as below >=22.20.0, exit 2. npx --offline skills --version: ENOTCACHED. git ls-remote: DNS failure. No actual Vercel install, cloud upload or real agent activation claimed.
- Code initially failed MCP tests due to argument name mismatch; corrected and reran suite.
## Tested Git blob hashes
scripts/les_mcp.py d2406a113ed91ce2e5568be64f5c6b1a4ded95be
tests/test_mcp.py 144acc868d55cd2843ce061fdb539d34c72c2afb
scripts/install_skill.py 9b6943c81fcdb82b2cdf21a0f95a1b31cd6f2cc3
tests/test_install.py 76c42a6d4ec04fedcecc40dfdada1dabad8dcc6b
bin/les-mcp.cjs f1a3adaf520a097e22961bf28e1b7667a076dfe9
package.json 43cd6a26cb79140557ff479554a77d5a84a89a92
Prior runtime and tests matched existing Git blobs.
## Open gates
Real Vercel installation in Windows/Linux, actual Codex/Claude/Qwen tool invocation, official MCP conformance, adversarial input and multi-process load, full LDM integration, GUI, remote auth and pedagogical pilot. Human acceptance not recorded.

## First GitHub Actions run (46150736578, a371162)
Linux: all 30 unit tests, skill layout, full npm package smoke, Vercel Skills 1.5.22 discovery and actual installation from local checkout into Codex, Claude Code and Qwen Code project directories passed. Installed MCP entrypoints returned --help successfully. Windows: 30 unit tests and layout passed; npm smoke reached final success print but failed on Unicode arrow in CP1252. Replaced arrows in script output with ASCII; local regression with PYTHONIOENCODING=cp1252 passed. Windows and direct public GitHub installation require subsequent CI evidence. https://github.com/myahlovvlad/Learning-engineering-studio/actions/runs/46150736578
