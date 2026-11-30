# /linkedinstudio architecture (S.U.P.E.R. + Senior Architect scan)
Layer 1 `/linkedinstudio` orchestrator -> Layer 2 11 stage metaskills (`stages/ls-stage-*`) -> Layer 3 130 step skills (`skills/ls-*`) -> upstream skills in 30 pinned fork submodules (`vendor/linkedinstudio/*`).
- Single Purpose: one stage per concern; one step skill wraps one upstream skill.
- Unidirectional Flow: research -> hook -> draft -> voice -> (profile|engage) -> schedule -> ads -> measure -> loop; harness is the cross-cutting executor.
- Ports over Implementation: `routing.json` is the port; upstream repos are swappable adapters.
- Environment-Agnostic: paths relative to repo root; Aside entry is a symlinked skill.
- Replaceable Parts: replace a submodule -> regenerate `skills/` from `build/select.py`.
Boundaries: draft-only, Eden publishes after exact-text approval, LinkedIn caps per doctrine. Corpus: `corpus/shards/posts_*.json` (1,000+ posts, Social Fetch). KPIs: `kpis/kpis.json`, mirrored to Work Canvas.
Risks: upstream drift (pin submodules), private repo data must not enter skills/ (skills reference vendor only).
