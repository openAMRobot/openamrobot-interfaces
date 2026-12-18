# Auxiliary-device block on /base/aux_status. PROPOSED, not approved (I8 proposal rev 4).
# Includes lift measured and declared position, the I8 lift-permit decision, validity, homing,
# motion, stop sensors and faults; head light; Getac power-good; moving-adapter-plate E-stop.
# This ROS status topic reports the permit; CTL-017 enforces it locally over the CAN interface.
# It is not a safety function and does not prove a safety function.
# Ownership: I8 produces lift_permit; manipulation provides authoritative ArmStatus; CTL-017
# is the final local actuator gate. Numerical freshness limits and the CAN PDO/OD mapping remain open.
# 0 is UNKNOWN. Freshness comes from consumer-local receipt time, never header.stamp.
# Decision 13: position sources, homing semantics, raw/mapped fault rules and disagreement
# threshold remain open. Do not interpret proposed fields/enums as an approved device map.

std_msgs/Header header            # ROS time when available; diagnostic only, never the freshness clock

uint16 CONTRACT_VERSION=1
uint16 contract_version

uint32 boot_id                    # same value as BaseStatus; identifies the lift-permit producer boot
uint32 sequence                    # BaseAuxStatus sequence; also orders the lift-permit observations
uint64 monotonic_us

# --- supervised lift permit (I8 is the sole producer) ---
# These fields report the same permit that is enforced locally by CTL-017.
# boot_id and sequence above identify the permit producer boot and publication order.
# Consumers use local receipt time; they must not use header.stamp for permit freshness.
# A zero maximum age is invalid. The agreed non-zero limit and consumer-side ceiling remain open.
uint16 LIFT_PERMIT_REASON_NONE=0
uint16 LIFT_PERMIT_REASON_UNKNOWN=1
uint16 LIFT_PERMIT_REASON_BASE_MOVING=2
uint16 LIFT_PERMIT_REASON_BASE_FEEDBACK_INVALID=3
uint16 LIFT_PERMIT_REASON_ARM_STATUS_MISSING=4
uint16 LIFT_PERMIT_REASON_ARM_STATUS_STALE=5
uint16 LIFT_PERMIT_REASON_ARM_POSE_UNSAFE=6
uint16 LIFT_PERMIT_REASON_ARM_MOTION_ACTIVE=7
uint16 LIFT_PERMIT_REASON_ARM_CONTROLLER_FAULT=8
uint16 LIFT_PERMIT_REASON_BASE_FAULT=9
uint16 LIFT_PERMIT_REASON_CTL017_LINK_LOST=10
uint8 lift_permit                 # OBS_UNKNOWN/OBS_NO/OBS_YES; default and boot state are OBS_NO
uint16 lift_permit_reason_code    # NONE only when permitted; non-zero when denied/unknown; mapping pending
uint32 lift_permit_max_age_ms     # maximum accepted receipt age; 0 is invalid

uint8 OBS_UNKNOWN=0
uint8 OBS_NO=1
uint8 OBS_YES=2

# --- lift node link ---
uint8 LIFT_LINK_UNKNOWN=0
uint8 LIFT_LINK_OK=1
uint8 LIFT_LINK_LOST=2
uint8 lift_link

# --- lift ---
# The two values must never be substituted for one another.
float32 lift_measured_position_m  # independent physical measurement; 0 to 0.350 m
uint8 lift_measured_position_valid # OBS_YES only when the independent measurement is trustworthy
float32 lift_declared_position_m  # actuator/controller-declared position; not a measurement
uint8 lift_declared_position_valid # OBS_YES only when the declared value is trustworthy
uint8 LIFT_HOMING_UNKNOWN=0
uint8 lift_homing_state            # other values/semantics pending Decision 13
uint8 LIFT_MOTION_UNKNOWN=0
uint8 LIFT_MOTION_STOPPED=1
uint8 LIFT_MOTION_UP=2
uint8 LIFT_MOTION_DOWN=3
uint8 lift_motion
float32 lift_motor_current_a

uint8 STOP_UNKNOWN=0
uint8 STOP_NONE=1
uint8 STOP_L1000=2
uint8 STOP_L1175=3
uint8 STOP_L1350=4
uint8 lift_target_stop
uint8 lift_at_stop

uint8 lift_stop_sensor_l1000      # OBS_YES = sensor active
uint8 lift_stop_sensor_l1175
uint8 lift_stop_sensor_l1350
uint32 lift_raw_device_fault_code # raw CTL-017/device code; representation/mapping pending Decision 13
uint16 lift_fault_code             # mapped central registry code, 0=NONE; mapping pending Decision 13
# A late or stale lift target halts the lift at its current position (interfaces #31, Q10).

# --- head light ---
uint8 HEAD_LIGHT_UNKNOWN=0
uint8 HEAD_LIGHT_OFF=1
uint8 HEAD_LIGHT_ON=2
uint8 head_light_state
uint8 head_light_dim_percent      # proposed 0 to 100 percent; confirm encoding with device owner
uint16 head_light_fault_code      # BaseFault code, 0=NONE

# --- Getac ---
uint8 getac_power_good

# --- second E-stop (moving adapter plate, in the same hardwired chain) ---
uint8 SECOND_ESTOP_UNKNOWN=0      # always UNKNOWN while lift_link != LIFT_LINK_OK
uint8 SECOND_ESTOP_RELEASED=1
uint8 SECOND_ESTOP_PRESSED=2
uint8 second_estop

# --- reserved generic inputs for later arm and lift-body ToF and ultrasonic sensors ---
# No hardware yet; empty today. Adding entries later needs no field change.
BaseSubsystemStatus[<=8] reserved_inputs

# --- base stopped evidence (PROPOSAL on #38, additive; not part of the frozen I8 contract) ---
# The base controller's own evidence that the base is stopped, produced from its two wheel
# feedbacks. Rule, pending the B5 bench measurement and owner approval: the absolute speed of
# each of the two wheels is STRICTLY BELOW 1 rpm continuously for 500 ms. The first valid sample
# starts the hold and must never satisfy it at once.
# OBS_UNKNOWN: either wheel feedback is invalid or stale, or at boot (and until determined);
# UNKNOWN is never read as OBS_YES.
# OBS_NO: the feedback is valid but a wheel is not strictly below 1 rpm, or the 500 ms hold is
# still running.
# OBS_YES: both wheels strictly below 1 rpm for the whole 500 ms.
# This rule supersedes the D14 v/w candidate (0.01 m/s and 0.02 rad/s) in the I8 contract text
# of #38. It is not proof of physical standstill and not a safety function. Consumers use their
# local receipt time, never header.stamp, and must not infer standstill from a retained message
# (the same rule as for lift_permit).
uint8 base_stopped                 # OBS_UNKNOWN/OBS_NO/OBS_YES; boot state is OBS_UNKNOWN
uint32 base_stopped_max_age_ms     # maximum accepted receipt age of this observation; 0 is invalid; the agreed non-zero limit remains open
