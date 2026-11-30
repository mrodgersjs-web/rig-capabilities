---
id: meta-24
name: search-reasoning
tier: think
owner: jake
co_owner: owen
triggers:
  - on_open_ended_problem_needs_best_answer
  - on_competing_options_need_a_winner
  - on_prompt_contains_plus_plus_plus_decorator
memory_tiers: [working, episodic, semantic, graveyard]
pipeline_stages: [think, decide, verify]
hard_gates:
  - gate_d_exact_text_approval
  - no_oracle_floor
  - jev_before_done
  - licensed_sources_only
source:
  fork: https://github.com/mrodgersjs-web/rig-reasoning-skills
  upstream: https://github.com/smkalami/skills
  pinned_sha: 1f180f3d0f2f8a726fcd01eac447b5deafe9449d
  license: MIT
  local_clone: /Users/rig128gb/Developer/rig-reasoning-skills
installed: 2026-11-28
---

# MetaSkill 24: Search Reasoning (Evolutionary, Tournament, Prompt Decorators)

## Purpose
Give Jake three structured ways to reach a better answer on open-ended problems, vendored from smkalami/skills (MIT).

## Route
| Need | Skill | File |
|-|-|-|
| Deep exploration, best answer on a multi-dimensional problem (population, rubric, selection/crossover/mutation) | evo-search | `../integrations/rig-reasoning-skills/evo-search/SKILL.md` |
| Fast clear winner among alternatives (knockout bracket, hybrid child per match) | tournament-search | `../integrations/rig-reasoning-skills/tournament-search/SKILL.md` |
| Prompt carries `+++` markers (+++Reasoning, +++Critique, +++Debate, +++FactCheck, ...) | prompt-decorators | `../integrations/rig-reasoning-skills/prompt-decorators/SKILL.md` |

## Ownership boundaries
- Hard strategic calls still go to the Council / `/swarmenhanced`; use evo or tournament as the candidate generator inside stage 2-3 of the High-Reasoning Protocol, not as the verdict.
- Rubric scores are self-scores: never a done claim. Jev gates the winner before done.
- Outputs are drafts or internal briefs; nothing outward from here.
