# Reader Interaction Design
## Principles
Text is a learning environment: reading, predicting, explaining, calculating, comparing, annotating, testing and revising are different cognitive activities. ICAP mode follows actual activity, not widget type. No mandatory linear progression. Provide unbroken reading path and optional support; do not force interruptions at every paragraph. Distinguish learner's own understanding from performance with assistance.
## Interaction catalog
| Type | Action | Evidence | Feedback |
|---|---|---|---|
| Prediction | Commit expected result before disclosure | Answer + reason | Compare with observation, explain discrepancy |
| Retrieval | Recall without rereading | Short response | Corrective explanation, revisit if needed |
| Self-explanation | Explain why or how in own words | Generated rationale | Rubric and missing causal link |
| Worked-example completion | Fill missing step | Calculation or decision | Hint, partial solution, worked explanation |
| Compare models | Choose/contrast explanations | Criteria + justification | Counterexample and boundary conditions |
| Error diagnosis | Identify flaw in example | Location + correction | Explain cause, then analogous task |
| Manipulate model | Change parameter, predict, run | Prediction and observed data | Compare, explain, report assumptions |
| Evidence challenge | Assess claim against data | Evidence-based judgment | Clarify uncertainty and alternative interpretations |
| Transfer | Apply to unfamiliar situation | Independent solution | Rubric after attempt |
| Reflection | State strategy and remaining uncertainty | Learning record | Suggest targeted follow-up |
| Co-construction | Revise reasoning with peer or tutor | Changes and rationale | Genuine reciprocal contribution, not mere chat |
## Interaction contract
ID, segment ID, objective ID, learner state/prerequisites, trigger, prompt, expected action/product, accepted answers/rubric, likely misconception branches, feedback timing, hint ladder, retry and bypass policy, next state, accessibility, static fallback. For numeric tasks include units, tolerance and rationale; never fabricate measurement data.
## State machine
READ → OPTIONAL/REQUIRED_TASK → ATTEMPT → FEEDBACK or HINT → RETRY/EXPLANATION → CONTINUE/REMEDIATE → TRANSFER. For assessment lock policy before starting; distinguish practice and assessment. Let reader request explanation, skip optional activity, revisit and resume. Do not infer competence, motivation or cognitive load solely from latency or clicks. For repeated struggle switch explanation or worked example. Never force failure.
## Feedback and disclosure
Immediate for procedural mistakes or safety; for reasoning may allow time for prediction and self-correction. Reveal solutions after attempt or on explicit request in practice; give separate answer key in assessment. Do not require a fixed waiting time. For plain Markdown use questions followed by separated answer sections; do not claim hidden/revealable content unless platform supports it. For LMS use supported question types and verified grading; for web implement keyboard navigation, focus, accessible labels, non-color cues, persistence and fallback.
## Worked case (illustrative, synthetic)
Lesson: UV-Vis absorbance. Before showing formula ask: two samples transmit 50% and 25% of incident light; does absorbance double? Ask learner to predict and justify. Reveal A=-log10(T), T as fraction; values 0.3010 and 0.6021. Explain logarithmic relationship; ask new case 10% and 1% T, and distinguish mathematical transform from Beer–Lambert concentration assumptions. If learner uses percentage directly, procedural feedback; if assumes linear T-A relationship, conceptual counterexample. No actual measurements claimed.
## Validation
Check all branches including correct, partial, common wrong, no response, repeated failure, hint, skip and resume. Verify question unambiguity, solution correctness and accessibility. Measure learning with independent tasks; interaction count alone is not evidence.
