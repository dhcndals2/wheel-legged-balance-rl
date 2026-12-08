import collections
import os
import threading

import numpy as np
import onnxruntime as ort
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Imu, JointState
from std_msgs.msg import Bool, Float32MultiArray


PER_FRAME_DIM = 2 + 4 + 3 + 3 + 4  # 16
CMD_DIM = 4
ACTION_DIM = 4


def projected_gravity_from_quat(qx, qy, qz, qw):
    # R^T @ (0, 0, -1) for unit quat (qx, qy, qz, qw).
    # Matches IsaacLab math_utils.quat_rotate_inverse(q, [0, 0, -1]).
    return np.asarray([
        2.0 * (qw * qy - qx * qz),
        -2.0 * (qw * qx + qy * qz),
        2.0 * (qx * qx + qy * qy) - 1.0,
    ], dtype=np.float32)


class PolicyNode(Node):
    def __init__(self):
        super().__init__('policy_node')

        self.declare_parameter('model_path', '/config/policy.onnx')
        self.declare_parameter('rate_hz', 50.0)

        # micro-ROS topic names
        self.declare_parameter('imu_topic', '/motor_controller/imu/data')
        self.declare_parameter('joint_states_topic', '/motor_controller/joint_states')
        self.declare_parameter('joint_commands_topic', '/motor_controller/joint_commands')
        self.declare_parameter('enable_topic', '/motor_controller/enable')
        self.declare_parameter('cmd_vel_topic', '/cmd_vel')

        self.declare_parameter('shoulder_joint_names',
                               ['left_shoulder_joint', 'right_shoulder_joint'])
        self.declare_parameter('wheel_joint_names',
                               ['left_wheel_joint', 'right_wheel_joint'])

        # Init shoulder pose per JETSON_ORIN_NANO_DEPLOYMENT_SPEC §6 (-0.5236 rad).
        # Only applied to obs/action when use_default_offset=true.
        self.declare_parameter('default_shoulder_pos', [-0.5236, -0.5236])
        self.declare_parameter('use_default_offset', False)
        self.declare_parameter('obs_shoulder_pos_sign', [-1.0, 1.0])
        self.declare_parameter('obs_shoulder_vel_sign', [-1.0, 1.0])
        self.declare_parameter('obs_wheel_vel_sign', [-1.0, -1.0])
        self.declare_parameter('obs_wheel_vel_multiplier', [1.0, 1.0])

        # JETSON_ORIN_NANO_DEPLOYMENT_SPEC §4.
        self.declare_parameter('shoulder_action_scale', 1.0)
        self.declare_parameter('wheel_action_scale', 40.0)
        self.declare_parameter('out_shoulder_sign', [-1.0, 1.0])
        self.declare_parameter('out_wheel_sign', [-1.0, 1.0])

        # Safety clamps applied to the published target.
        # Shoulder uses an asymmetric mechanical range (link travel limits);
        # wheel uses a symmetric ±limit (runtime example default — conservative,
        # raise toward 40 once stable).
        self.declare_parameter('shoulder_target_min', -0.7610)
        self.declare_parameter('shoulder_target_max', 0.0)
        self.declare_parameter('wheel_ref_limit', 25.0)

        # Obs scales — REAL_ROBOT_OBSERVATION_SPEC §1A.
        self.declare_parameter('joint_vel_scale', 0.15)
        self.declare_parameter('ang_vel_scale', 0.25)

        # Command obs scales — REAL_ROBOT_OBSERVATION_SPEC §1B.
        self.declare_parameter('cmd_lin_x_scale', 2.0)
        self.declare_parameter('cmd_yaw_rate_scale', 0.25)
        self.declare_parameter('default_pos_z_cmd', 0.0)

        self.declare_parameter('num_stacks', 3)
        self.declare_parameter('stack_oldest_first', True)
        self.declare_parameter('use_cuda', False)

        # Safety: only publish /joint_commands while /enable=true (link-damage guard).
        self.declare_parameter('gate_on_enable', True)

        model_path = self.get_parameter('model_path').value
        rate_hz = float(self.get_parameter('rate_hz').value)
        imu_topic = self.get_parameter('imu_topic').value
        joint_states_topic = self.get_parameter('joint_states_topic').value
        joint_commands_topic = self.get_parameter('joint_commands_topic').value
        enable_topic = self.get_parameter('enable_topic').value
        cmd_vel_topic = self.get_parameter('cmd_vel_topic').value
        self.shoulder_names = list(self.get_parameter('shoulder_joint_names').value)
        self.wheel_names = list(self.get_parameter('wheel_joint_names').value)
        default_shoulder = list(self.get_parameter('default_shoulder_pos').value)
        self.use_default_offset = bool(self.get_parameter('use_default_offset').value)
        obs_shoulder_pos_sign = list(self.get_parameter('obs_shoulder_pos_sign').value)
        obs_shoulder_vel_sign = list(self.get_parameter('obs_shoulder_vel_sign').value)
        obs_wheel_vel_sign = list(self.get_parameter('obs_wheel_vel_sign').value)
        obs_wheel_vel_multiplier = list(self.get_parameter('obs_wheel_vel_multiplier').value)
        self.shoulder_action_scale = float(self.get_parameter('shoulder_action_scale').value)
        self.wheel_action_scale = float(self.get_parameter('wheel_action_scale').value)
        out_shoulder_sign = list(self.get_parameter('out_shoulder_sign').value)
        out_wheel_sign = list(self.get_parameter('out_wheel_sign').value)
        self.shoulder_target_min = float(self.get_parameter('shoulder_target_min').value)
        self.shoulder_target_max = float(self.get_parameter('shoulder_target_max').value)
        self.wheel_ref_limit = float(self.get_parameter('wheel_ref_limit').value)
        if self.shoulder_target_min >= self.shoulder_target_max:
            raise RuntimeError(
                f'shoulder_target_min ({self.shoulder_target_min}) must be < '
                f'shoulder_target_max ({self.shoulder_target_max})')
        self.joint_vel_scale = float(self.get_parameter('joint_vel_scale').value)
        self.ang_vel_scale = float(self.get_parameter('ang_vel_scale').value)
        self.cmd_lin_x_scale = float(self.get_parameter('cmd_lin_x_scale').value)
        self.cmd_yaw_rate_scale = float(self.get_parameter('cmd_yaw_rate_scale').value)
        self.default_pos_z_cmd = float(self.get_parameter('default_pos_z_cmd').value)
        self.num_stacks = int(self.get_parameter('num_stacks').value)
        self.stack_oldest_first = bool(self.get_parameter('stack_oldest_first').value)
        self.gate_on_enable = bool(self.get_parameter('gate_on_enable').value)
        use_cuda = bool(self.get_parameter('use_cuda').value)

        if len(self.shoulder_names) != 2 or len(self.wheel_names) != 2:
            raise RuntimeError('shoulder_joint_names and wheel_joint_names must each have 2 entries')
        if len(default_shoulder) != 2:
            raise RuntimeError('default_shoulder_pos must have 2 entries')
        if len(obs_shoulder_pos_sign) != 2 or len(obs_shoulder_vel_sign) != 2:
            raise RuntimeError('obs_shoulder_pos_sign and obs_shoulder_vel_sign must each have 2 entries')
        if len(obs_wheel_vel_sign) != 2:
            raise RuntimeError('obs_wheel_vel_sign must have 2 entries')
        if len(obs_wheel_vel_multiplier) != 2:
            raise RuntimeError('obs_wheel_vel_multiplier must have 2 entries')
        if len(out_shoulder_sign) != 2 or len(out_wheel_sign) != 2:
            raise RuntimeError('out_shoulder_sign and out_wheel_sign must each have 2 entries')
        if self.num_stacks < 1:
            raise RuntimeError('num_stacks must be >= 1')

        self.default_shoulder = np.asarray(default_shoulder, dtype=np.float32)
        self.obs_shoulder_pos_sign = np.asarray(obs_shoulder_pos_sign, dtype=np.float32)
        self.obs_shoulder_vel_sign = np.asarray(obs_shoulder_vel_sign, dtype=np.float32)
        self.obs_wheel_vel_sign = np.asarray(obs_wheel_vel_sign, dtype=np.float32)
        self.obs_wheel_vel_multiplier = np.asarray(obs_wheel_vel_multiplier, dtype=np.float32)
        self.out_shoulder_sign = np.asarray(out_shoulder_sign, dtype=np.float32)
        self.out_wheel_sign = np.asarray(out_wheel_sign, dtype=np.float32)
        self.expected_obs_dim = PER_FRAME_DIM * self.num_stacks + CMD_DIM

        if not os.path.isfile(model_path):
            raise RuntimeError(f'ONNX model not found at {model_path}')
        avail = ort.get_available_providers()
        wanted = ['CUDAExecutionProvider', 'CPUExecutionProvider'] if use_cuda else ['CPUExecutionProvider']
        providers = [p for p in wanted if p in avail] or ['CPUExecutionProvider']
        self.session = ort.InferenceSession(model_path, providers=providers)
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        self.get_logger().info(
            f'Loaded {model_path} (providers={providers}); '
            f'expected obs dim={self.expected_obs_dim} '
            f'(per_frame={PER_FRAME_DIM} x {self.num_stacks} + cmd={CMD_DIM}); '
            f'use_default_offset={self.use_default_offset}, gate_on_enable={self.gate_on_enable}; '
            f'ONNX in={self.session.get_inputs()[0].shape} '
            f'out={self.session.get_outputs()[0].shape}')

        self.lock = threading.Lock()
        self.latest_imu = None
        self.latest_joint_state = None
        # /cmd_vel cache: (lin_x, lin_y, yaw_rate). lin_y is force-zeroed downstream.
        self.last_command = np.zeros(3, dtype=np.float32)
        self.last_action = np.zeros(ACTION_DIM, dtype=np.float32)
        self.frame_buffer = collections.deque(maxlen=self.num_stacks)
        self.shoulder_idx = None
        self.wheel_idx = None
        self.enabled = False
        self._waiting_logged = False
        self._index_warning_logged = False

        # Spec QoS: imu/joint_states/joint_commands = best_effort; enable = reliable.
        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )
        cmd_qos = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )
        enable_qos = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )

        self.create_subscription(Imu, imu_topic, self._on_imu, sensor_qos)
        self.create_subscription(JointState, joint_states_topic, self._on_joint_state, sensor_qos)
        self.create_subscription(Twist, cmd_vel_topic, self._on_cmd_vel, cmd_qos)
        self.create_subscription(Bool, enable_topic, self._on_enable, enable_qos)
        self.action_pub = self.create_publisher(Float32MultiArray, joint_commands_topic, sensor_qos)
        self.timer = self.create_timer(1.0 / rate_hz, self._step)

    def _on_imu(self, msg: Imu):
        with self.lock:
            self.latest_imu = msg

    def _on_joint_state(self, msg: JointState):
        with self.lock:
            self.latest_joint_state = msg
            if self.shoulder_idx is None or self.wheel_idx is None:
                names = list(msg.name)
                try:
                    self.shoulder_idx = [names.index(n) for n in self.shoulder_names]
                    self.wheel_idx = [names.index(n) for n in self.wheel_names]
                    self.get_logger().info(
                        f'Joint indices — shoulders={self.shoulder_idx}, wheels={self.wheel_idx}')
                except ValueError as e:
                    if not self._index_warning_logged:
                        self.get_logger().warn(f'Joint name not in /joint_states: {e}')
                        self._index_warning_logged = True
                    self.shoulder_idx = None
                    self.wheel_idx = None

    def _on_cmd_vel(self, msg: Twist):
        with self.lock:
            self.last_command = np.asarray(
                [msg.linear.x, msg.linear.y, msg.angular.z], dtype=np.float32)

    def _on_enable(self, msg: Bool):
        with self.lock:
            prev = self.enabled
            self.enabled = bool(msg.data)
            transition = prev != self.enabled
        if transition:
            # Reset stack on every enable transition so the policy gets a clean
            # warmup with the latest robot state (no stale pre-disable frames).
            with self.lock:
                self.frame_buffer.clear()
                self.last_action[:] = 0.0
            self.get_logger().info(f'/enable transition: {prev} -> {self.enabled}')

    def _build_frame(self, imu, js, shoulder_idx, wheel_idx, last_action):
        max_pos_idx = max(shoulder_idx)
        max_vel_idx = max(max(shoulder_idx), max(wheel_idx))
        if len(js.position) <= max_pos_idx or len(js.velocity) <= max_vel_idx:
            return None
        sh_pos = np.asarray([js.position[i] for i in shoulder_idx], dtype=np.float32)
        sh_pos = sh_pos * self.obs_shoulder_pos_sign
        sh_vel = np.asarray([js.velocity[i] for i in shoulder_idx], dtype=np.float32)
        sh_vel = sh_vel * self.obs_shoulder_vel_sign
        wh_vel = np.asarray([js.velocity[i] for i in wheel_idx], dtype=np.float32)
        wh_vel = wh_vel * self.obs_wheel_vel_sign * self.obs_wheel_vel_multiplier
        ang_vel = np.asarray([
            imu.angular_velocity.x,
            imu.angular_velocity.y,
            imu.angular_velocity.z,
        ], dtype=np.float32)
        proj_g = projected_gravity_from_quat(
            imu.orientation.x, imu.orientation.y, imu.orientation.z, imu.orientation.w)

        if self.use_default_offset:
            sh_pos = sh_pos - self.default_shoulder

        print("[INPUT]")
        print(f"obs_joint_pos: {sh_pos[0]:.4f} {sh_pos[1]:.4f}")
        print(f"obs_joint_vel: {sh_vel[0]:.4f} {(sh_vel[1]):.4f} {(wh_vel[0]):.4f} {(wh_vel[1]):.4f}")
        print(f"imu_ang_vel: {ang_vel[0]:.4f} {ang_vel[1]:.4f} {ang_vel[2]:.4f}")
        print(f"imu_proj_g: {proj_g[0]:.4f} {proj_g[1]:.4f} {proj_g[2]:.4f}")
        print(f"last action: {last_action}")

        return np.concatenate([
            sh_pos,
            np.concatenate([sh_vel, wh_vel]) * self.joint_vel_scale,
            ang_vel * self.ang_vel_scale,
            proj_g,
            last_action,
        ]).astype(np.float32, copy=False)

    def _step(self):
        with self.lock:
            imu = self.latest_imu
            js = self.latest_joint_state
            sh_idx = self.shoulder_idx
            wh_idx = self.wheel_idx
            cmd = self.last_command.copy()
            last_action = self.last_action.copy()
            enabled = self.enabled

        if self.gate_on_enable and not enabled:
            # Per spec, /joint_states only flows after the first enable=true,
            # and shoulder targets far from the current pose risk link damage.
            # Hold off entirely until enable rises.
            return

        if imu is None or js is None or sh_idx is None or wh_idx is None:
            if not self._waiting_logged:
                self.get_logger().info(
                    'Waiting for /motor_controller/imu/data and /motor_controller/joint_states…')
                self._waiting_logged = True
            return

        frame = self._build_frame(imu, js, sh_idx, wh_idx, last_action)
        if frame is None or frame.shape[0] != PER_FRAME_DIM:
            self.get_logger().warn('Failed to build per-frame obs; skipping step')
            return

        # Warmup: pad the buffer with the current frame so the first inference
        # has a full stack. Triggered on cold start and on every enable rise.
        if len(self.frame_buffer) == 0:
            for _ in range(self.num_stacks):
                self.frame_buffer.append(frame.copy())
        else:
            self.frame_buffer.append(frame)

        frames = list(self.frame_buffer)
        if not self.stack_oldest_first:
            frames = list(reversed(frames))
        stacked = np.concatenate(frames)

        cmd_block = np.asarray([
            cmd[0] * self.cmd_lin_x_scale,
            0.0,
            cmd[2] * self.cmd_yaw_rate_scale,
            self.default_pos_z_cmd,
        ], dtype=np.float32)

        obs = np.concatenate([stacked, cmd_block]).astype(np.float32, copy=False)
        if obs.shape[0] != self.expected_obs_dim:
            self.get_logger().warn(
                f'obs dim {obs.shape[0]} != expected {self.expected_obs_dim}; '
                f'check num_stacks / joint_names')
            return

        action = self.session.run(
            [self.output_name], {self.input_name: obs[None, :]})[0].reshape(-1)
        action = np.clip(action, -1.0, 1.0).astype(np.float32, copy=False)

        with self.lock:
            self.last_action = action

        sh_target = action[:2] * self.shoulder_action_scale
        if self.use_default_offset:
            sh_target = sh_target + self.default_shoulder
        sh_target = np.clip(sh_target, self.shoulder_target_min, self.shoulder_target_max)

        wh_target = action[2:4] * self.wheel_action_scale
        wh_target = np.clip(wh_target, -self.wheel_ref_limit, self.wheel_ref_limit)

        out = Float32MultiArray()
        out.data = [
            float(sh_target[0] * self.out_shoulder_sign[0]),
            float(sh_target[1] * self.out_shoulder_sign[1]),
            float(wh_target[0] * self.out_wheel_sign[0]),
            float(wh_target[1] * self.out_wheel_sign[1]),
        ]
        self.action_pub.publish(out)
        formatted_debug_output = "  ".join(f"{val:.4f}" for val in out.data)
        print(formatted_debug_output)


def main():
    print("version pub")
    rclpy.init()
    node = PolicyNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
