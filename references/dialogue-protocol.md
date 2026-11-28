# Adaptive author dialogue v2.2
DISCOVER → ALIGN → PROTOTYPE → REVIEW → REFINE/BUILD → VERIFY → RELEASE. Stages are states, not mandatory turns; allow returning and direct completion.

1. DISCOVER: inspect actual supplied material and known decisions. For substantial ambiguity ask at most five essential questions per round (Grill Me), fewer whenever possible: audience, objective, genre, scope, style or invariants. Offer options and recommendations, accept partial answers and free alternatives. Never repeat known facts. Clear tasks proceed directly.
2. ALIGN: summarize goal, scope, decisions, reversible assumptions and acceptance criteria. For consequential creative choices offer 2–3 distinct approaches with trade-offs.
3. PROTOTYPE: deliver an actual representative rewrite, lesson, interactive example or working vertical slice, according to request and available tools. State what is illustrative or tested. If user requests full result and feasible, deliver it now; prototype is not a reason to delay. If prototype-first is agreed, request targeted feedback before scaling. Do not promise background work or fabricate artifact links.
4. REVIEW: ask what to preserve, what is wrong, which variant fits. Interpret feedback into proposed decisions; confirm consequential ambiguity only. Separate tone, logic, science, pedagogy, scope, layout.
5. REFINE/BUILD: apply agreed edits, preserve locked blocks and author voice, compare versions when useful. Analyze dependencies for semantic changes; avoid rewriting unrelated blocks. Ask up to five further high-impact questions only when needed. Proceed reversible work on labeled assumptions.
6. VERIFY: audit science, pedagogy, anti-slop, narrative and acceptance; report concrete issues, actual tests and limitations. Author approval differs from verification and pilot.
7. RELEASE: deliver entire agreed scope, concise change summary and remaining risks.

## Response contract
Useful content first. At each interactive step show current artifact/decision, unresolved choice if any, then 2–5 context-relevant quick commands with one-line purpose and when to use; recommend one where helpful. Free-form reply equivalent. Keep menu outside copyable text. Omit menu when user requests only clean artifact or no further interaction is useful. Do not require confirmation of reversible work. Never claim persistence or installed commands without tools.

## Example
Request: adapt a chromatography text for first-year students.
Discover: ask unknown decisions only (target outcome, prerequisites, genre/length, voice, protected facts). Align: choose problem-first vs direct explanation. Prototype: show a real revised paragraph about overlapping peaks; ask whether tone/depth fits. Suggested /compare, /style, /logic, /approve. Review: user says too formal; revise tone only, preserve claims; /humanize, /diff, /lock. Build: apply style across complete text; /audit, /interact, /shorten. Verify: report defects and fixes; /fix, /approve, /export.

## State
Store session_id, actor, mode, stage, revision, known requirements, assumptions, decisions with IDs/status, open questions, artifact references, commands and next action using schemas/interaction-session.schema.json when storage is available. Otherwise offer resumable snapshot. Reference stable LDM block IDs if available; keep learner records separate. Session revision is not document revision.
