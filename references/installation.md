# Installation
Use official Vercel Skills CLI (https://github.com/vercel-labs/skills). Root SKILL.md uses portable Agent Skills metadata. Node/npm and network required.
- Interactive local install: npx skills add myahlovvlad/Learning-engineering-studio
- Global Codex: npx skills add myahlovvlad/Learning-engineering-studio --skill learning-engineering-studio -g -a codex
- Global Claude Code: same command with -a claude-code.
- Global Qwen Code: same command with -a qwen-code.
- Multiple: npx skills add myahlovvlad/Learning-engineering-studio --skill learning-engineering-studio -g -a codex claude-code qwen-code
- Discover: npx skills add myahlovvlad/Learning-engineering-studio --list
- Other supported agents: select interactively; consult current CLI help rather than guessing agent IDs.
- ChatGPT: if native skill upload is available, import skill folder/archive as required by UI. Otherwise use project instructions and supporting files; no local npx installation of web ChatGPT.
- Perplexity: use custom skill upload if supported or project/space instructions plus references. No claim of native npx install.
- DeepSeek or other harness: use its documented skill directory or instructions mechanism; harness implementations differ. Clone or copy complete repository folder, not only SKILL.md. Do not assume a universal DeepSeek path.
- Offline runtime: Python 3.10+ standard library. Skill instructions can work without runtime, but persistence and validation cannot be claimed in that case.
No agent installation or cloud upload was executed during publication. Verify discovery in each target environment and test a sample lesson.
