# Developmental Pedagogy Engine 2.5.0

Python 3.10+, standard library, existing author SQLite database. New tables dev_audits and dev_audit_events; no migration of previous project tables. Audit IDs independent of project session IDs. Original source and scope frozen; exact literal replacements only. All mutating calls use the latest base revision (except create). History contains full snapshots; sensitive materials must remain local.

| MCP | Arguments / result |
|---|---|
| les_audit_create | audit, artifact, scope, source → state revision 0 |
| les_audit_evidence | audit, base, phase before/after, indicator, level absent/partial/full/unknown/na, locator, observation, rationale → state |
| les_audit_score | audit → scores, group breakdown, assessed/unknown/na weights |
| les_audit_propose | audit, base, id, indicators, old, new, rationale, depends → immutable proposal |
| les_audit_approve | audit, base, id, decision accepted/rejected, author_statement → state |
| les_audit_validate | audit, base, ids, source_sha256, commit=false → preview; true → frozen revised snapshot |
| les_audit_compare | audit → comparable, delta or null, remaining indicators |
| les_audit_export | audit → JSON report with snapshot, scores and history |

Workflow: create → record all 19 before → propose → explicit author decisions → preview → commit → record all 19 after → compare → export. All proposals use original-source coordinates and must have a unique nonempty old fragment; overlapping edits fail. Dependencies must refer to existing proposals and be selected for application. New proposal version requires new ID; reject old version. No change of NA status after application. Unknown evidence blocks comparable delta. An accepted but unselected proposal is not applied. Pure additions/deletions can be expressed via replacement of a surrounding nonempty fragment. No fuzzy matching.

Weights are maintained in schemas/developmental-weights.json and the descriptive rubric. Earned points = weight × level (0, 0.5, 1). Unknown and NA are not scored as zero; range is earned through earned+unknown; normalized_assessed is descriptive and never a psychometric estimate. A missing indicator is unknown. A score does not classify OOD or establish learning effects.

Validation is structural: evidence statements and author consent are supplied by the host agent, not authenticated. No ability to prevent an agent from editing an external file directly; the host must enforce confirmation and compare file hash. No independent source verification, pedagogical pilot, cryptographic append-only ledger, or multi-user access control. The schema describes reports, not a proof of validity of their content. Runtime checks arithmetic and transitions. Source limit per MCP call 100000 characters. For large courses use separate scoped audits, not an unweighted mean of scores.

Testing: python -m unittest discover -s tests -v ; python scripts/install_skill.py --layout-only ; python scripts/smoke_npm.py. CI matrix Windows/Linux runs existing workflow. Tests and release status must be distinguished from actual passing CI.
