# STATE

Read this file before any work in this repository and update it in the same PR as the work.
The PR evidence check fails when STATE.md exists and a PR neither updates it nor says
"no change" with a reason. Keep it under 60 lines; facts only, each with a date or SHA.

## Repository

- Type and lifecycle: interface, active
- Readiness: R1 (evidence: ROS 2 Jazzy workflow running `tools/verify.sh` on main, run 47718135383 at 3e2bee2)
- Owner role: software-lead
- Verification: `bash tools/verify.sh`; last PASS on main at 3e2bee2 (2026-12-06), ROS 2 Jazzy run
  47718135383; Repository quality run 47718135852 (checked 2026-12-13)

## Current work

| Work package | Branch or PR | Status | Next step |
|---|---|---|---|
| Contributor invitation (6 Dec 2026) | PR #48 | merged as 3e2bee2 (2026-12-06) | none |
| C10 dataset quality gate | PR #25 | closed unmerged, moved to openamrobot-embodied-ai#3 (PR #25 thread) | none here |
| Shared rules v2 (rollout step a, pilot) | PR #26 | merged as d048fb8 (2026-10-22) | step (b) pin the harness |
| StopState.msg (platform-sw#119) | PR #35 | merged as 50ed777 (2026-11-15) | platform-sw#90 repins to the merge SHA |
| ArmStatus per-arm mode, RC2 base interlock | PR #49 | draft, Proposed (2026-12-13) | software-lead review; RC2 uses STOWED only until a CARRY proposal is approved |
| Whole-robot status and stop scope | PR #31 | draft, Proposed (2026-12-13) | software-lead review |
| C9 canonical radians / component mapping | PR #42, PR #39 | drafts (2026-12-10, 2026-11-25) | software-lead picks one path |
| I8 base controller messages | PR #38 | draft (2026-11-22) | electrical-owner and software-lead review |
| A3/I1 common manipulation API | PR #36 | draft (2026-12-12) | software-lead review |
| SiteConfigStatus (#27) | PR #28 | ready for review (2026-11-23) | software-lead review |
| 1 Nov 2026 alignment | PR #32 | open, merge conflict with main since 2026-11-22 | author rebases the nav_msgs README change; its STATE.md facts are carried here |

## Decisions this repository implements

- CHARGING, DOCK-NO-CONTACTS, DOCKING-NOT-CHARGING (register scope includes this repository;
  `DockingStatus.msg` carries no charging or contact state). Watchdog decisions check: 0
  findings at e63311d (2026-10-17).

## Known gaps

- Harness rollout steps (b) to (e) not done as of main 3e2bee2 (checked 2026-12-13): `repository-quality`
  calls the reusable workflow at `@main`; `ros2-jazzy.yml` uses `actions/checkout@v4` and
  `actions/upload-artifact@v4` by tag, not SHA.
- C10 real-episode and production-acceptance evidence is not verified; PR #25 moved to openamrobot-embodied-ai#3.
- No runtime ownership or approved release pin is claimed for the proposed C10 reference checker.

## Not verified

- This step-(a) PR changes repository guidance only; it does not run ROS, DDS, hardware or production acceptance tests.
- No physical robot, safety-chain, released binary or cross-version deployment evidence is claimed.
