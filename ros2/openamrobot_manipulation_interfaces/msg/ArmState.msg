# State of one arm, measured by the manipulation stack.
# Contract: ros2/openamrobot_manipulation_interfaces/CONTRACT.md
#
# POSE_UNKNOWN is 0 on purpose: a default, truncated or zero-filled message
# blocks base motion.

uint8 POSE_UNKNOWN=0   # no fresh and consistent measurement, or the arm is not ready
uint8 POSE_STOWED=1    # every joint inside the STOWED tolerance, arm at rest
uint8 POSE_CARRY=2     # every joint inside the CARRY tolerance, arm at rest
uint8 POSE_OTHER=3     # measured and valid, but neither STOWED nor CARRY
uint8 pose

# True only while the joint states behind pose are fresh and consistent for this arm.
# When false, a consumer treats the arm as POSE_UNKNOWN whatever pose says.
bool valid

# True while a trajectory executes or any joint of this arm moves.
bool motion_active

# True while this arm reports a fault or its controller is not active.
bool fault

# True while this arm holds a payload.
bool holding

# Cause, for people and logs, when pose is UNKNOWN or OTHER or when valid is false.
# Empty otherwise. Not parsed by any consumer.
string reason
