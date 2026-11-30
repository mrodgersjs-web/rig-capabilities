---
adapter_id: reflection-rewoo-react
repo: sanikacentric/Agents_Reflection_Rewoo_ReAct
url: https://github.com/sanikacentric/Agents_Reflection_Rewoo_ReAct
cognitive_layer: rewoo_planning_and_reflection
mapped_metaskills:
  - meta-04
  - meta-05
  - meta-06
  - meta-10
mapped_stages:
  - think
  - decide
  - verify
jake_owen_role: council_and_roast_room_planner
callable_verb: plan-rewoo-and-reflect
---

# 21. Reflection + ReWOO + ReAct Adapter (`sanikacentric/Agents_Reflection_Rewoo_ReAct`)

## Architectural Pattern Absorbed

Codifies the decoupled Reasoning WithOut Observation (ReWOO) upfront dependency-DAG planning pattern paired with a structured Reflection critique loop from `sanikacentric/Agents_Reflection_Rewoo_ReAct`. Instead of burning repeated ReAct turns rediscovering tool chains mid-flight, JakeBrain compiles an upfront `#E1..#En` evidence-variable plan, checks every `#E` dependency reference for forward/unresolved bugs, flags any outward tool requiring Gate-D, and emits a Reflection verdict (`READY_TO_EXECUTE` or `REVISE_PLAN`) before execution starts.

Key local behaviors implemented:
- Deterministic ReWOO plan compilation binding each step to `#E1`, `#E2`, ... plus extracted `depends_on` references and a `SYNTHESIZE(...)` solver expression.
- Automated Reflection critic checking for empty plans, unresolved variable references (e.g., `#E3` referenced before definition), and outward tool verbs (`OUTWARD_ACTION_VERBS`).
- Explicit `reflection_findings` list with severity tags so the planner knows exactly which step to fix before dispatching workers.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Compiles and critiques the active task's dependency graph before tool execution.
  - **Procedural**: Aligns with RIG's "no fake waiting" rule by exposing true step dependencies (`depends_on`) so independent steps can run in parallel.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-04` (Reasoning & Synthesis): Structures multi-tool reasoning into explicit variable chains.
  - `meta-05` (Decision & Change Cards): Validates plans before committing turns or worker slots.
  - `meta-06` (Planning & Execution Design): Core upfront planner for complex multi-step objectives.
  - `meta-10` (Critique & Roast-Room): Runs deterministic pre-flight critique before Roast-Room or Goldfish review.
- **95-Step Stages**: Wires into **Think** (`jb-think-orient-rotation`, `jb-think-gap-plan`), **Decide** (`jb-decide-move-quality`, `jb-decide-council`), and **Verify** (`jb-verify-judge-done`).
- **Council / Roast-Room & Owen Bridge**: Used in Jake's Council and Roast-Room to pre-critique multi-step plans before handing executable slices to Owen.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "goal": "Validate and index new runbook safely",
  "plan_steps": [
    {"tool": "nmem", "input": "Screen incoming runbook text"},
    {"tool": "agent-memory-mcp", "input": "Index screened text from #E1 into FTS5"},
    {"tool": "cognitive-core-skills", "input": "Validate skill card against #E2"}
  ]
}
```

### Output Payload
```json
{
  "goal": "Validate and index new runbook safely",
  "rewoo_plan": [
    {"var": "#E1", "tool": "nmem", "input": "Screen incoming runbook text", "depends_on": []},
    {"var": "#E2", "tool": "agent-memory-mcp", "input": "Index screened text from #E1 into FTS5", "depends_on": ["#E1"]},
    {"var": "#E3", "tool": "cognitive-core-skills", "input": "Validate skill card against #E2", "depends_on": ["#E2"]}
  ],
  "solver_expression": "SYNTHESIZE(#E1, #E2, #E3)",
  "reflection_criteria": ["verifiable_output", "disjoint_dependencies", "inward_boundary"],
  "reflection_findings": [],
  "reflection_verdict": "READY_TO_EXECUTE"
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke reflection-rewoo-react \
  --payload '{"goal":"Check unresolved ref","plan_steps":[{"tool":"nmem","input":"Use #E2 before it exists"}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Treats step inputs purely as structural strings for `#E` reference parsing; executes zero tools during planning/reflection.
- **Gate-D Inward-Only Boundary**: Any step naming an outward tool verb automatically adds a `high` severity finding (`outward_tool_requires_gate_d:<tool>`) and flips `reflection_verdict` to `REVISE_PLAN`.
- **Parallelism Honesty**: Steps with empty `depends_on` are immediately visible as parallelizable, enforcing RIG's standing "no fake waiting" rule.
