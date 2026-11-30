---
adapter_id: agent-orchestrator
repo: OrchestratorInc/agent-orchestrator
url: https://github.com/OrchestratorInc/agent-orchestrator
cognitive_layer: worktree_parallel_supervision
mapped_metaskills:
  - meta-07
  - meta-09
  - meta-10
  - meta-18
mapped_stages:
  - act
  - verify
  - build_checks
jake_owen_role: jake_plans_owen_supervises
callable_verb: plan-worktree-batch
---

# 13. Agent Orchestrator Adapter (`OrchestratorInc/agent-orchestrator`)

## Architectural Pattern Absorbed

Codifies the parallel isolated git-worktree execution and supervisor verification pattern from `OrchestratorInc/agent-orchestrator`. Before fanning out a multi-slice build across parallel workers or coding agents, JakeBrain validates that every task's `write_scope` is strictly disjoint (no equal paths, no parent-child overlap), mints deterministic branch names and `.worktrees/<task_id>` paths, and binds an explicit `supervisor_verify_cmd` to each slice.

Key local behaviors implemented:
- Normalized path prefix collision detector (`scope_collisions`) that halts parallel execution (`blocked_fix_scope_overlap`) whenever two slices could touch the same file or directory tree.
- Deterministic worktree plan generation (`jb/wt-<task_id>-<sha6>`) aligned with `/swarm` and `/agentsroom` worktree isolation rules.
- Mandatory per-slice `supervisor_verify_cmd` binding so no worker merges without an independent verification check.

## JakeBrain Integration Map

- **4-Tier Memory Bus**:
  - **Working**: Holds active parallel batch topology and scope leases.
  - **Procedural**: Standardizes worktree creation and supervisor verification contracts.
- **MetaSkills (`meta-01`..`meta-18`)**:
  - `meta-07` (Action & Delegation): Plans parallel delegation batches cleanly before posting board cards.
  - `meta-09` (Swarm & Multi-Lane Context): Enforces disjoint write scopes across concurrent workers.
  - `meta-10` (Critique & Roast-Room): Hands finished worktree diffs to an independent verifier rather than the author.
  - `meta-18` (Build Checks & Preflight): Verifies per-slice checks before merge proposals.
- **95-Step Stages**: Wires into **Act** (`jb-act-board-queue`, `jb-act-mission-add`), **Verify** (`jb-verify-verify-py`, `jb-verify-judge-done`), and **Build Checks** (`jb-build-programs-dryrun`).
- **Council / Roast-Room & Owen Bridge**: Jake generates the disjoint worktree plan; Owen supervises parallel execution on `rig96gb` and verifies each worktree via its independent `supervisor_verify_cmd`.

## Input / Output Contract (JSON)

### Input Payload
```json
{
  "repo_root": "/Users/rig128gb/Developer/rig-demo",
  "tasks": [
    {"task_id": "slice_1", "write_scope": "core/memory", "verify_cmd": "pytest tests/test_memory.py"},
    {"task_id": "slice_2", "write_scope": "integrations/github", "verify_cmd": "python3 adapter_runner.py --self-test"}
  ]
}
```

### Output Payload
```json
{
  "disjoint_scopes_verified": true,
  "scope_collisions": [],
  "worktree_plan": [
    {
      "task_id": "slice_1",
      "branch": "jb/wt-slice_1-7f1e2d",
      "worktree_path": "/Users/rig128gb/Developer/rig-demo/.worktrees/slice_1",
      "write_scope": "core/memory",
      "supervisor_verify_cmd": "pytest tests/test_memory.py"
    },
    {
      "task_id": "slice_2",
      "branch": "jb/wt-slice_2-3c4b5a",
      "worktree_path": "/Users/rig128gb/Developer/rig-demo/.worktrees/slice_2",
      "write_scope": "integrations/github",
      "supervisor_verify_cmd": "python3 adapter_runner.py --self-test"
    }
  ],
  "execution_mode": "parallel_isolated_worktrees"
}
```

## Callable Local Execution

```bash
/usr/bin/python3 /Users/rig128gb/.aside/u/0/skills/user/jakebrain/integrations/github-cognitive-skills/adapter_runner.py \
  --invoke agent-orchestrator \
  --payload '{"repo_root":"/Users/rig128gb/Developer/rig-work","tasks":[{"task_id":"s1","write_scope":"a/b"},{"task_id":"s2","write_scope":"c/d"}]}' \
  --json
```

## Safety & Governance Boundary

- **nmem-immune Defense**: Never executes `verify_cmd` or `git worktree` directly from untrusted payloads; emits a pure declarative plan for operator/supervisor inspection first.
- **Gate-D Inward-Only Boundary**: Plans local worktree isolation only; never runs `git push`, merges to protected branches, or touches live `app/jake_brain/**` directories.
- **Zero Overlap Law**: Any scope collision forces `disjoint_scopes_verified: false` and `execution_mode: "blocked_fix_scope_overlap"`.
