# ArmStatus contract: per-arm state for the base interlock

Status: **Proposed.** Contract change request: openAMRobot/openamrobot-manipulation#7.
Owners: manipulation owners (contract and producer), navigation owner (base consumer),
electrical owner and platform lead (CARRY limits and footprint, SAFETY-PROPOSAL).

This is a software interlock input. It is development evidence at most. It is not a safety
function, and it does not replace the hardwired stop chain. Functional telemetry is never
safety evidence.

## What ArmStatus is, and what it is not

ArmStatus reports, for each arm separately, three independent things:

| Field | Meaning |
|---|---|
| `mode` | What the arm is doing: STOWED, CARRY, MANIPULATION or UNKNOWN |
| `extended` | Geometry: whether the arm or its payload leaves the base footprint polygon |
| `valid`, `stamp` | Whether the measurement behind `mode` and `extended` is usable, and how old it is |

Base motion permission is **not** part of ArmStatus. No field says "the base may move", and no
field carries a speed, acceleration or footprint limit. The base consumer derives its decision
from these fields with the rule below.

## Per-arm mode

| Mode | Value | Producer sets it when |
|---|---|---|
| `MODE_UNKNOWN` | 0 | `valid` is false, the arm faults, or no other mode applies safely |
| `MODE_STOWED` | 1 | Every joint has been inside the STOWED entry band for the hold time, the arm is at rest and holds nothing; it stays STOWED until a joint passes the exit band |
| `MODE_CARRY` | 2 | The arm holds a payload in the carry pose and is at rest |
| `MODE_MANIPULATION` | 3 | The measurement is valid, but the arm is neither STOWED nor CARRY (working, moving, between bands) |

Carry cases (owner decision of 7 Dec 2026, recorded in the PR #49 review):

| Case | Left | Right |
|---|---|---|
| No payload | STOWED | STOWED |
| Single-arm carry | CARRY (the arm that holds) | STOWED (the free arm), or mirrored |
| Bimanual carry of one item | CARRY | CARRY |
| Two-box carry | CARRY | CARRY |

`MODE_UNKNOWN` is 0, so a default, truncated or zero-filled message reads as UNKNOWN.

## EXTENDED: geometry, independent of mode

`extended` is a separate geometric field. The producer computes it from the same joint states
and the held payload's model, without looking at `mode`:

- `EXTENDED_YES`: some point of the arm or of the held payload lies outside the base footprint
  polygon.
- `EXTENDED_NO`: everything lies inside it.
- `EXTENDED_UNKNOWN` (0): not computable, which is the case whenever `valid` is false.

The base footprint polygon is the unpadded base outline of the approved motion profile, the
same outline as the stop-zone polygons of openamr-platform-sw #113. It is not the costmap
footprint, which Nav2 pads by 0.01 m by default. Checks against the STOWED band use the exit
edge of the band, so a STOWED arm never reports EXTENDED_YES. The 16 mm gripper overrun past
the front chamfer found at the exit edge (platform-sw #113) must be resolved before any value
in the parameter table is approved.

## Validity and freshness, per arm

Each arm carries its own `valid` flag and its own `stamp`: the time of the newest joint state
of that arm used for `mode` and `extended`, never the publish time. `header.stamp` is the publish
time of the whole message and is not used for freshness.

A consumer treats an arm as `MODE_UNKNOWN` (and `EXTENDED_UNKNOWN`) whenever any of these holds:

1. `valid` is false;
2. `fault` is true;
3. `stamp` is zero, older than `freshness_timeout_s`, or later than the consumer's clock by more
   than `max_clock_skew_s`;
4. the arm's fields form a forbidden combination (next section);
5. no message of the current `session_id` has arrived.

Stale or invalid data never keeps a previous mode alive.

## Forbidden combinations

A producer never publishes these. A consumer that receives one treats that arm as
`MODE_UNKNOWN`. Each one is covered by `tests/test_arm_status_contract.py`.

| # | Combination | Why it is contradictory |
|---|---|---|
| F1 | `valid` false and `mode` not UNKNOWN | Invalid data cannot classify the arm |
| F2 | `valid` false and `extended` not UNKNOWN | Invalid data cannot locate the arm |
| F3 | `valid` true and `mode` UNKNOWN | Valid data is always classified; MANIPULATION is the catch-all |
| F4 | `valid` true and `extended` UNKNOWN | Valid data always locates the arm |
| F5 | `valid` true and `stamp` zero | A valid measurement has a time |
| F6 | `mode` STOWED and `extended` YES | STOWED lies inside the footprint at the exit edge |
| F7 | `mode` STOWED and `motion_active` true | STOWED requires rest for the hold time |
| F8 | `mode` STOWED and `holding` true | The arm that holds is in CARRY, not STOWED |
| F9 | `mode` CARRY and `holding` false | CARRY is the mode of the arm that holds |
| F10 | `mode` CARRY and `motion_active` true | CARRY requires rest |
| F11 | `mode` not UNKNOWN and `fault` true | A faulted arm is not classified |
| F12 | `mode` above 3 or `extended` above 2 | Undefined value |

## RC2 rule for the base (documented here, enforced on the platform side)

For RC2 the base may move only when **both arms are STOWED, valid and fresh**, together with
every other applicable motion condition of the platform. Single-arm carry (CARRY + STOWED),
bimanual and two-box carry (CARRY + CARRY), MANIPULATION and UNKNOWN all block base motion in
RC2. Driving with a payload needs the CARRY limits and the CARRY footprint, which are a
SAFETY-PROPOSAL and not part of this contract.

| Event | Expected base reaction (platform side) |
|---|---|
| Start-up, no message yet | Blocked |
| An arm turns stale, invalid, faulted or contradictory, also while moving | Stop, locked |
| An arm leaves STOWED while the base moves | Stop, locked |
| New `session_id` | Blocked until a fresh, valid message of the new session |
| `sequence` not greater than the last accepted one | Message dropped |
| After any stop | No automatic resume; the existing release request is accepted only when the RC2 rule holds |

The platform-side interlock is a **documented follow-up, not part of this PR**:

- Engaging the stop lock from arm state (lock trigger) is new logic in `safety_stop_gate_node.py`
  of openamr-platform-sw. The release condition would be a fourth blocker next to the three of
  `_release_blockers()`. Both are safety-path changes: a person writes them, and they need two
  human approvals including the platform lead. No agent authors them.
- The enforcement point for any future CARRY limit is one place after the mux. The velocity
  smoother is the proposed place; the navigation owner confirms it (platform-sw #37, not built).
  `nav2_msgs/SpeedLimit` reaches only the controller server and caps only linear speed, so it
  misses rotation, docking and manual driving.
- The collision monitor stays the only publisher of `/cmd_vel`.

## Topic, producer, consumers

| Item | Value |
|---|---|
| Topic | `/manipulation/arm_status` (proposed name) |
| Producer | One node of the manipulation stack. No second publisher |
| QoS | Reliable, keep last 1, volatile. Published periodically, not only on change |
| Base consumer | The stop gate of openamr-platform-sw, as a lock trigger and release condition (follow-up above) |
| Other consumers | Operator UI (read only); lift guard in simulation; base controller as one input of the lift permit |

The lift permit is a separate signal. The base controller firmware is its only producer, and the
lift controller enforces it. This contract does not define it.

## Parameters

Values live in the approved motion profile, not in code and not in this file. Every value below
is a **documented proposal only**; none is approved. The STOWED values stay proposals until the
16 mm overrun of platform-sw #113 is resolved.

| Parameter | Proposed value | Basis |
|---|---|---|
| `stowed_enter_tolerance_rad` | 0.05 | Manipulation owner proposal, PR #49 thread, 8 Dec 2026: worst MoveIt return 0.0301 rad from park (CI run 46210289250, 4 samples, simulation) |
| `stowed_exit_tolerance_rad` | 0.08 | Same proposal: leave band so the mode does not flap; must be greater than the entry tolerance |
| `stowed_hold_time_s` | 0.5 | Same proposal; joint speed below 0.02 rad/s as placeholder, no data |
| `publish_rate_hz` | 10 | Same rate as the base status of the base controller |
| `freshness_timeout_s` | 0.5 | Same as the command watchdog agreed for the base controller |
| `max_clock_skew_s` | 0.05 | Placeholder; the navigation owner confirms |

STOWED is entered only when every joint is within `stowed_enter_tolerance_rad` of the STOWED
pose for `stowed_hold_time_s` at rest, and left as soon as any joint is beyond
`stowed_exit_tolerance_rad`. The STOWED pose is the SRDF group state; no pose value is typed
into code.

CARRY parameters (names only; values belong to the SAFETY-PROPOSAL that the manipulation and
navigation owners write and the firmware owner and platform lead approve):
`carry_max_linear_mps`, `carry_max_linear_accel_mps2`, `carry_max_angular_radps`, and a CARRY
footprint polygon per payload. None of them is used in RC2.

Proposed `reason` strings (from the lift guard of CTL-017, not parsed by consumers):
`ARM_STATE_STALE`, `ARM_STATE_INVALID`, `ARM_FAULT`, `ARM_NOT_STOWED_LEFT`,
`ARM_NOT_STOWED_RIGHT`, `ARM_STATE_CONTRADICTORY`.

## How comparable robots do it

| Project | Practice | Read |
|---|---|---|
| Hello Robot Stretch | Arm stowed for navigation; `base.sentry_max_velocity` caps the base outside its stowed envelope | `stretch_body`, `robot_params_SE3.py`, 7 Dec 2026 |
| Nav2 | `nav2_msgs/SpeedLimit` reaches the controller server only. The collision monitor approach polygon follows the footprint topic; fixed polygons do not | Nav2 jazzy, 7 Dec 2026 |
| PAL TIAGo, Fetch | The arm is tucked by a named motion before navigation starts | Public documentation; not read again |
| Boston Dynamics Spot | A grasp carries a carry state that decides whether the arm may stow and the robot may walk | Public SDK documentation; not read again |

## Not verified

- No hardware run. The STOWED values come from 4 samples of one simulation CI run.
- The topic name and the reason strings wait for the manipulation owner.
- No producer or consumer implements this contract yet.
