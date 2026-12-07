# ArmStatus contract: arm state for base motion permission

Status: Proposed. Contract change request: openAMRobot/openamrobot-manipulation#7.
Owners: manipulation owners (contract and producer), navigation owner (base consumer),
electrical owner (lift permit, CARRY limits together with the platform lead).

This is a software interlock. It is development evidence at most. It is not a safety
function and it does not replace the hardwired stop chain.

## Rule

The base moves only when both arms report STOWED or CARRY. Any other state blocks base
motion. There is no automatic resume after a stop.

| Driving | Arm poses | Base limits |
|---|---|---|
| Without payload | Both arms STOWED | STOWED limits of the approved profile |
| With a single item | Both arms in the tucked CARRY pose; one holds, one is empty | CARRY limits |
| With a crate | Both arms in the tucked CARRY pose; both hold | CARRY limits |
| One arm STOWED, one CARRY | Allowed | CARRY limits |

CARRY keeps the arms as close to the STOWED envelope as the held item allows, with the item
inside the base footprint. Both poses are SRDF group states; no pose value is typed into
code.

## Messages

| Message | Content |
|---|---|
| `ArmStatus` | `header`, `session_id`, `sequence`, `left`, `right` |
| `ArmState` | `pose` (UNKNOWN 0, STOWED 1, CARRY 2, OTHER 3), `valid`, `motion_active`, `fault`, `holding`, `reason` |

UNKNOWN is 0, so a default or truncated message blocks. Validity is separate per arm.

## Topic, producer, consumers

| Item | Value |
|---|---|
| Topic | `/manipulation/arm_status` (proposed name) |
| Producer | One node of the manipulation stack. No second publisher |
| QoS | Reliable, keep last 1, volatile. Published periodically, not only on change |
| Base consumer | The stop gate of openamr-platform-sw (`/safety/stop_lock`, `StopState`). Arm status is a lock trigger and a release condition |
| Other consumers | Operator UI (read only); lift guard in simulation; base controller as one input of the lift permit |

The lift permit is a separate signal. The base controller firmware is its only producer, and
the lift controller enforces it. This contract does not define it.

## How the producer sets the state

1. `POSE_STOWED` or `POSE_CARRY`: every joint of the arm is inside the tolerance of that
   pose, the arm is at rest, and this has held for `pose_hold_time_s`.
2. `POSE_OTHER`: the measurement is valid, and the arm is in neither pose or is moving.
3. `POSE_UNKNOWN` with `valid` false: joint states are stale, missing or inconsistent, the
   controller is not active, or the arm type is not supported. `reason` says which.
4. `motion_active` is true from trajectory start until the arm is at rest.
5. `header.stamp` is the time of the newest joint state used, never the publish time.

## How the base consumer decides

Motion is permitted only when all of these hold:

1. A message of the current session arrived within `freshness_timeout_s` (by `header.stamp`).
2. Both arms: `valid` true, `fault` false, `motion_active` false.
3. Both arms: `pose` is STOWED or CARRY.

The limits are CARRY when either arm reports CARRY or `holding`. Otherwise STOWED.

| Event | Base reaction |
|---|---|
| Start-up, no message yet | Blocked |
| Message older than `freshness_timeout_s`, also while moving | Stop, locked |
| New `session_id` | Blocked until a valid message of the new session; if moving: stop, locked |
| `sequence` not greater than the last accepted one | Message dropped |
| Gap in `sequence` | Newer message accepted, gap counted in diagnostics |
| Any arm UNKNOWN, OTHER, invalid, faulted or moving, while the base moves | Stop, locked |
| `holding` changes while the base moves | Stop, locked |
| Change between STOWED and CARRY | Only at standstill: the arm motion itself blocks the base |
| After any stop | No automatic resume. The existing release request is accepted only when the three conditions above hold; otherwise `STATE_RELEASE_REFUSED` with the reason |

Stop means zero velocity through the existing stop lock. The collision monitor stays the only
publisher of `/cmd_vel`.

## Parameters

Values live in the approved motion profile, not in code and not in this file. The initial
values below are proposals. The CARRY limits and the CARRY footprint take effect only after
the electrical owner and the platform lead approve them as a SAFETY-PROPOSAL.

| Parameter | Initial value | Basis |
|---|---|---|
| `publish_rate_hz` | 10 | Same rate as the base status of the base controller |
| `freshness_timeout_s` | 0.5 | Same as the command watchdog agreed for the base controller |
| `pose_hold_time_s` | 0.5 | Initial value. The manipulation owner confirms it with the pose tolerance |
| Pose tolerance | From the park against MoveIt check | No number here |
| STOWED linear and angular limit | As configured in openamr-platform-sw: 0.20 m/s, 0.5 rad/s | Existing configuration |
| `carry_max_linear_mps` | 0.10 | Hello Robot Stretch limits the base to 0.1 m/s outside its stowed envelope |
| `carry_max_linear_accel_mps2` | 0.15 | Same source |
| `carry_max_angular_radps` | 0.25 | Half of the configured STOWED value. No external source |
| CARRY footprint | Base footprint plus the held item | Published on the costmap footprint topic, so the collision monitor follows it |

The CARRY limit applies in the velocity chain that every source passes (velocity smoother,
then collision monitor), so it covers Nav2, docking and manual driving. A limit placed only
in the Nav2 controller would not cover manual driving.

## How comparable robots do it

| Project | Practice | Read |
|---|---|---|
| Hello Robot Stretch | Arm stowed for navigation. `base.sentry_max_velocity` caps the base at 0.1 m/s and 0.15 m/s2 under its arm, lift and wrist thresholds | `stretch_body`, `robot_params_SE3.py`, 7 Dec 2026 |
| Nav2 | `nav2_msgs/SpeedLimit` sets a limit in percent or in m/s. The collision monitor approach polygon follows the footprint topic | Nav2 jazzy, 7 Dec 2026 |
| PAL TIAGo, Fetch | The arm is tucked by a named motion before navigation starts | Public documentation; not read again on 7 Dec |
| Boston Dynamics Spot | A grasp carries a carry state (not carriable, carriable, carriable and stowable) that decides whether the arm may stow and the robot may walk | Public SDK documentation; not read again on 7 Dec |

## Not verified

- Nothing in this package was built or run. The type hashes for `compatibility/jazzy.json`
  come from `tools/check_compatibility.py` in a Jazzy environment.
- The topic name, the hold time and the pose tolerance wait for the manipulation owner.
- The CARRY values are proposals until approved.
