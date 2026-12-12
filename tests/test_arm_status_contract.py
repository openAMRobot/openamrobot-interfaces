"""ArmStatus contract tests against the generated Jazzy message classes.

Runs in the generated-interfaces stage of tools/verify.sh, with the built
openamrobot_manipulation_interfaces underlay sourced.
"""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arm_status_reference import effective_mode, forbidden  # noqa: E402

from builtin_interfaces.msg import Time  # noqa: E402
from openamrobot_manipulation_interfaces.msg import ArmState, ArmStatus  # noqa: E402

NOW = 1_000 * 1_000_000_000
FRESH = 500_000_000   # freshness_timeout_s proposal 0.5 s
SKEW = 50_000_000     # max_clock_skew_s placeholder 0.05 s


def stamp(ns):
    return Time(sec=ns // 1_000_000_000, nanosec=ns % 1_000_000_000)


def arm(mode=ArmState.MODE_STOWED, extended=ArmState.EXTENDED_NO, valid=True,
        at=NOW - 100_000_000, motion_active=False, fault=False, holding=False):
    return ArmState(mode=mode, extended=extended, valid=valid, stamp=stamp(at),
                    motion_active=motion_active, fault=fault, holding=holding)


def usable(state):
    return effective_mode(state, NOW, FRESH, SKEW)


class ArmStatusShapeTests(unittest.TestCase):
    def test_mode_constants(self):
        self.assertEqual(
            (ArmState.MODE_UNKNOWN, ArmState.MODE_STOWED, ArmState.MODE_CARRY,
             ArmState.MODE_MANIPULATION), (0, 1, 2, 3))

    def test_extended_is_a_separate_field(self):
        self.assertEqual(
            (ArmState.EXTENDED_UNKNOWN, ArmState.EXTENDED_NO, ArmState.EXTENDED_YES), (0, 1, 2))
        fields = ArmState.get_fields_and_field_types()
        self.assertEqual(fields["mode"], "uint8")
        self.assertEqual(fields["extended"], "uint8")

    def test_validity_and_freshness_are_per_arm(self):
        fields = ArmState.get_fields_and_field_types()
        self.assertEqual(fields["valid"], "boolean")
        self.assertEqual(fields["stamp"], "builtin_interfaces/Time")

    def test_no_motion_permission_or_limit_in_arm_status(self):
        names = set(ArmStatus.get_fields_and_field_types()) | set(
            ArmState.get_fields_and_field_types())
        for word in ("permi", "allow", "speed", "limit", "velocity", "footprint", "base"):
            self.assertFalse([n for n in names if word in n], word)
        self.assertEqual(set(ArmStatus.get_fields_and_field_types()),
                         {"header", "session_id", "sequence", "left", "right"})

    def test_default_message_reads_unknown(self):
        state = ArmState()
        self.assertEqual(state.mode, ArmState.MODE_UNKNOWN)
        self.assertEqual(state.extended, ArmState.EXTENDED_UNKNOWN)
        self.assertEqual(forbidden(state), [])
        self.assertEqual(usable(state), ArmState.MODE_UNKNOWN)
        status = ArmStatus()
        self.assertEqual(usable(status.left), ArmState.MODE_UNKNOWN)
        self.assertEqual(usable(status.right), ArmState.MODE_UNKNOWN)


class ForbiddenCombinationTests(unittest.TestCase):
    CASES = {
        "F1": dict(valid=False, mode=ArmState.MODE_STOWED, extended=ArmState.EXTENDED_UNKNOWN),
        "F2": dict(valid=False, mode=ArmState.MODE_UNKNOWN, extended=ArmState.EXTENDED_NO),
        "F3": dict(mode=ArmState.MODE_UNKNOWN),
        "F4": dict(mode=ArmState.MODE_MANIPULATION, extended=ArmState.EXTENDED_UNKNOWN),
        "F5": dict(mode=ArmState.MODE_MANIPULATION, at=0),
        "F6": dict(mode=ArmState.MODE_STOWED, extended=ArmState.EXTENDED_YES),
        "F7": dict(mode=ArmState.MODE_STOWED, motion_active=True),
        "F8": dict(mode=ArmState.MODE_STOWED, holding=True),
        "F9": dict(mode=ArmState.MODE_CARRY, holding=False),
        "F10": dict(mode=ArmState.MODE_CARRY, holding=True, motion_active=True),
        "F11": dict(mode=ArmState.MODE_MANIPULATION, fault=True),
        "F12": dict(mode=4),
    }

    def test_each_forbidden_combination_is_detected_and_maps_to_unknown(self):
        for rule, kwargs in self.CASES.items():
            with self.subTest(rule=rule):
                state = arm(**kwargs)
                self.assertIn(rule, forbidden(state))
                self.assertEqual(usable(state), ArmState.MODE_UNKNOWN)

    def test_extended_value_out_of_range(self):
        self.assertIn("F12", forbidden(arm(extended=3)))

    def test_every_documented_rule_is_tested(self):
        contract = (Path(__file__).resolve().parents[1] / "ros2" /
                    "openamrobot_manipulation_interfaces" / "CONTRACT.md").read_text()
        documented = {f"F{i}" for i in range(1, 30) if f"| F{i} |" in contract}
        self.assertEqual(documented, set(self.CASES))


class ConsistentStateTests(unittest.TestCase):
    def test_single_arm_carry_is_carry_plus_stowed(self):
        left = arm(mode=ArmState.MODE_CARRY, holding=True, extended=ArmState.EXTENDED_YES)
        right = arm(mode=ArmState.MODE_STOWED)
        self.assertEqual((forbidden(left), forbidden(right)), ([], []))
        self.assertEqual((usable(left), usable(right)),
                         (ArmState.MODE_CARRY, ArmState.MODE_STOWED))

    def test_bimanual_and_two_box_carry_is_carry_plus_carry(self):
        for extended in (ArmState.EXTENDED_NO, ArmState.EXTENDED_YES):
            state = arm(mode=ArmState.MODE_CARRY, holding=True, extended=extended)
            self.assertEqual(forbidden(state), [])
            self.assertEqual(usable(state), ArmState.MODE_CARRY)

    def test_extended_is_independent_of_carry_and_manipulation(self):
        for mode in (ArmState.MODE_MANIPULATION, ArmState.MODE_CARRY):
            for extended in (ArmState.EXTENDED_NO, ArmState.EXTENDED_YES):
                state = arm(mode=mode, extended=extended, holding=mode == ArmState.MODE_CARRY)
                self.assertEqual(forbidden(state), [], (mode, extended))

    def test_manipulation_may_move(self):
        state = arm(mode=ArmState.MODE_MANIPULATION, motion_active=True, holding=True)
        self.assertEqual(forbidden(state), [])
        self.assertEqual(usable(state), ArmState.MODE_MANIPULATION)


class FreshnessTests(unittest.TestCase):
    def test_fresh_stowed_is_stowed(self):
        self.assertEqual(usable(arm(at=NOW - FRESH)), ArmState.MODE_STOWED)

    def test_stale_arm_is_unknown(self):
        self.assertEqual(usable(arm(at=NOW - FRESH - 1)), ArmState.MODE_UNKNOWN)

    def test_future_stamp_beyond_skew_is_unknown(self):
        self.assertEqual(usable(arm(at=NOW + SKEW + 1)), ArmState.MODE_UNKNOWN)

    def test_invalid_arm_is_unknown(self):
        state = arm(valid=False, mode=ArmState.MODE_UNKNOWN, extended=ArmState.EXTENDED_UNKNOWN)
        self.assertEqual(forbidden(state), [])
        self.assertEqual(usable(state), ArmState.MODE_UNKNOWN)

    def test_arms_are_judged_independently(self):
        status = ArmStatus(left=arm(), right=arm(at=NOW - 10 * FRESH))
        self.assertEqual(usable(status.left), ArmState.MODE_STOWED)
        self.assertEqual(usable(status.right), ArmState.MODE_UNKNOWN)


if __name__ == "__main__":
    unittest.main()
