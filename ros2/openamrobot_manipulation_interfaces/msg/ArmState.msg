# State of one arm, measured by the manipulation stack.
# Contract: ros2/openamrobot_manipulation_interfaces/CONTRACT.md (Proposed)
#
# Every *_UNKNOWN constant is 0 on purpose: a default, truncated or zero-filled
# message reads as UNKNOWN. This message carries no base motion permission.

# Per-arm mode. Single-arm carry is CARRY (arm that holds) + STOWED (free arm).
# Bimanual and two-box carry are CARRY + CARRY.
uint8 MODE_UNKNOWN=0        # invalid, stale, faulted or contradictory state
uint8 MODE_STOWED=1         # inside the STOWED band for the hold time, at rest, holds nothing
uint8 MODE_CARRY=2          # holds a payload in the carry pose, at rest
uint8 MODE_MANIPULATION=3   # valid, but neither STOWED nor CARRY (working, moving, in between)
uint8 mode

# Geometric condition, set independently of mode: whether any part of the arm or
# of a held payload is outside the base footprint polygon named in CONTRACT.md.
uint8 EXTENDED_UNKNOWN=0
uint8 EXTENDED_NO=1
uint8 EXTENDED_YES=2
uint8 extended

# True only while the joint states behind mode and extended are present and
# consistent for this arm. When false, mode and extended are UNKNOWN.
bool valid

# Time of the newest joint state of this arm used for mode and extended.
# Never the publish time. Zero only while valid is false.
builtin_interfaces/Time stamp

# True while a trajectory executes or any joint of this arm moves.
bool motion_active

# True while this arm reports a fault or its controller is not active.
bool fault

# True while this arm holds a payload.
bool holding

# Cause, for people and logs, when mode is UNKNOWN or MANIPULATION. Not parsed by
# any consumer.
string reason
