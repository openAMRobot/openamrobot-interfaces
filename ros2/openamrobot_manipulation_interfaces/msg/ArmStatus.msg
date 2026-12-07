# Arm status for base motion permission. One publisher: the manipulation stack.
# Contract: ros2/openamrobot_manipulation_interfaces/CONTRACT.md

# stamp: time of the newest joint state used for this message.
std_msgs/Header header

# One run of the publisher. A new value is drawn at every publisher start.
# A consumer that sees a new session_id discards what it holds and waits for a
# valid message of the new session.
uint64 session_id

# Starts at 0 in each session and increases by 1 per message. A consumer drops a
# message whose sequence is not greater than the last one it accepted in that session.
uint64 sequence

ArmState left
ArmState right
