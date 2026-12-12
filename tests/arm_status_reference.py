"""Reference reading of the ArmStatus contract (CONTRACT.md, Proposed).

Classifies one ArmState: the forbidden combinations F1-F12 and the mapping of
stale, invalid, faulted or contradictory arms to MODE_UNKNOWN. It is a test
oracle for the message contract, not a runtime component, and it decides no
base motion permission.
"""

MODE_UNKNOWN, MODE_STOWED, MODE_CARRY, MODE_MANIPULATION = 0, 1, 2, 3
EXTENDED_UNKNOWN, EXTENDED_NO, EXTENDED_YES = 0, 1, 2


def _stamp_ns(stamp):
    return stamp.sec * 1_000_000_000 + stamp.nanosec


def forbidden(arm):
    """Return the identifiers of the forbidden combinations this arm forms."""
    found = []
    if arm.mode > MODE_MANIPULATION or arm.extended > EXTENDED_YES:
        found.append("F12")
        return found
    if not arm.valid and arm.mode != MODE_UNKNOWN:
        found.append("F1")
    if not arm.valid and arm.extended != EXTENDED_UNKNOWN:
        found.append("F2")
    if arm.valid and arm.mode == MODE_UNKNOWN:
        found.append("F3")
    if arm.valid and arm.extended == EXTENDED_UNKNOWN:
        found.append("F4")
    if arm.valid and _stamp_ns(arm.stamp) == 0:
        found.append("F5")
    if arm.mode == MODE_STOWED and arm.extended == EXTENDED_YES:
        found.append("F6")
    if arm.mode == MODE_STOWED and arm.motion_active:
        found.append("F7")
    if arm.mode == MODE_STOWED and arm.holding:
        found.append("F8")
    if arm.mode == MODE_CARRY and not arm.holding:
        found.append("F9")
    if arm.mode == MODE_CARRY and arm.motion_active:
        found.append("F10")
    if arm.mode != MODE_UNKNOWN and arm.fault:
        found.append("F11")
    return found


def effective_mode(arm, now_ns, freshness_timeout_ns, max_clock_skew_ns):
    """Mode a consumer may use: UNKNOWN unless the arm is valid, fresh and consistent."""
    if not arm.valid or arm.fault or forbidden(arm):
        return MODE_UNKNOWN
    stamp = _stamp_ns(arm.stamp)
    if stamp == 0 or now_ns - stamp > freshness_timeout_ns or stamp - now_ns > max_clock_skew_ns:
        return MODE_UNKNOWN
    return arm.mode
