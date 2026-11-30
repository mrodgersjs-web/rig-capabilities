"""Compute KPI current values from runs/ approval packets. External KPIs (impressions, views, DMs) stay null until an analytics source exists."""
import glob, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
packets = [open(p).read() for p in glob.glob(f"{R}/runs/*/*/APPROVAL-PACKET.md")]
st = lambda s: sum(1 for p in packets if re.search(rf"status: {s}\b", p))
cur = {"posts_approved_wk": st("approved"), "posts_held": st("held"), "drafts_total": len(packets),
       "comments_drafted_wk": len(glob.glob(f"{R}/runs/*/engage/*.md")),
       "slop_flags_per_post": None, "loop_improvements_merged_wk": len(glob.glob(f"{R}/runs/*/loop/*.md")),
       "median_impressions": None, "engagement_rate": None, "profile_views_wk": None,
       "connection_accept_rate": None, "inbound_dms_wk": None, "hook_test_win_rate": None}
json.dump(cur, open(f"{R}/kpis/current.json", "w"), indent=1); print(json.dumps(cur)); sys.exit(0)
