# Installation v2.4.0
Vercel CLI: https://github.com/vercel-labs/skills and https://github.com/vercel-labs/skills/blob/main/docs/commands.md. Current upstream Node requirement >=22.20.0. Use Python >=3.10 for local runtime.
```bash
npx skills add myahlovvlad/Learning-engineering-studio --list
npx skills add myahlovvlad/Learning-engineering-studio
npx skills add myahlovvlad/Learning-engineering-studio --skill learning-engineering-studio -g -a codex claude-code qwen-code
```
Use no -g for project installation. Other agent IDs depend on current CLI; choose interactively. Do not assume DeepSeek has a universal skill path. ChatGPT/Perplexity web require available native skill upload or project instructions and references, not npx.
## Implemented install wrapper
From a cloned repository:
- python scripts/install_skill.py — preflight only; no installation.
- python scripts/install_skill.py --layout-only — check canonical metadata, required files and direct references without network.
- python scripts/install_skill.py --discover — invoke real Vercel CLI with --list.
- python scripts/install_skill.py --install --agents codex — explicitly install in current project.
- python scripts/install_skill.py --install --global --agents codex claude-code qwen-code — global user installation.
- python scripts/install_skill.py --smoke --source . — isolated temp project, actual discovery/install, check each agent's installed files and launch MCP help; removes temporary installation afterwards.
Wrapper pins known published skills@1.5.22 for reproducibility, not a claim that this is latest; override with --cli-package skills to use current release. It does not install Node itself, overwrite unrelated MCP config or silently run global installs.
## MCP is separate
See mcp.md. Vercel installation distributes instructions and scripts; register local server separately. For offline use clone/copy full source and run Python directly.
## Evidence
Local npm MCP package launch passed. Vercel CLI actual download is blocked here: Node 22.16.0 < 22.20.0; offline npm cache lacks skills package; terminal GitHub DNS unavailable. Run smoke in a network-enabled target environment. Do not report agent activation based on files alone.

GitHub Actions run 46150736578 verified installation from a local repository checkout into all three target agent directories on Linux using skills@1.5.22. The first Windows run passed unit tests and layout but failed on the npm smoke's Unicode console output; an ASCII output fix was made. Check latest CI before claiming Windows or remote-source installation.
