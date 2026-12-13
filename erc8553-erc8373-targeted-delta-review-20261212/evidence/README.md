# ERC-8553 × ERC-8373 Acceptance Repair Evidence

This is a separate additive acceptance-repair package. The prior ZIP with SHA-256 `e257ec9ed919d3fa2d90c112c5109c2ce5c76ce0aed3b4e17a3bbce82162e2cd` remains unchanged.

The repair fixes only the independent oracle's recovery-lift accounting. Each incident lift is bound to its concrete recovery successor and becomes effective only when that successor is active at the event time.

Results are 40/40 targeted controls, 42/42 cycle regressions, and one physical premature-lift mutation semantically killed. O1 remains partially resolved because the normative text needs a formal disposition vocabulary separating definitively ignored from unresolved. O3–O5 normative status remains separate from implementation conformance. Seed identity absence is a coverage gap. Production remains `HOLD`.
