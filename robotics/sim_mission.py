"""Simulation-only route follower for the known synthetic Gazebo scenario.

This is NOT a physical robot controller, localization system or safety certification.
It never uses generic /cmd_vel and requires a separate local ROS domain.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import time
from pathlib import Path
from dynnav_lab import compare, world_xy

def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))

def control(x, y, yaw, target):
    dx, dy = target[0]-x, target[1]-y
    distance = math.hypot(dx, dy)
    if distance <= 0.09:
        return 0.0, 0.0, True
    error = wrap(math.atan2(dy, dx)-yaw)
    angular = max(-0.55, min(0.55, 1.4*error))
    linear = min(0.16, 0.6*distance) if abs(error) < 0.22 else 0.0
    return linear, angular, False

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=["shortest", "history_aware"], default="history_aware")
    p.add_argument("--run-simulation", action="store_true")
    p.add_argument("--output", type=Path, default=Path("simulation-mission.json"))
    args = p.parse_args()
    if not args.run_simulation:
        p.error("Explicit --run-simulation required. Never use on hardware.")
    if os.getenv("ROS_DOMAIN_ID") != "73" or os.getenv("ROS_LOCALHOST_ONLY") != "1":
        p.error("Use dedicated ROS_DOMAIN_ID=73 and ROS_LOCALHOST_ONLY=1; disconnect hardware.")
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    from rosgraph_msgs.msg import Clock
    report = compare()
    path = report["results"][args.mode]["path"]
    targets = [world_xy(c) for c in path]

    class Mission(Node):
        def __init__(self):
            super().__init__("personal_robot_sim_mission")
            self.pub = self.create_publisher(Twist, "/personal_robot_sim/cmd_vel", 10)
            self.create_subscription(Odometry, "/personal_robot_sim/odom", self.odom_cb, qos_profile_sensor_data)
            self.create_subscription(LaserScan, "/personal_robot_sim/scan", self.scan_cb, qos_profile_sensor_data)
            self.create_subscription(Clock, "/clock", self.clock_cb, qos_profile_sensor_data)
            self.pose = None
            self.odom_t = self.scan_t = self.clock_t = 0.0
            self.clock_value = None
            self.front = None
            self.start = time.monotonic()
            self.last_trace = 0.0
            self.started = False
            self.index = 0
            self.result = None
            self.trace = []
            self.create_timer(0.1, self.tick)

        def odom_cb(self, msg):
            if msg.header.frame_id != "personal_robot_sim/odom":
                return
            pos, q = msg.pose.pose.position, msg.pose.pose.orientation
            yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
            if all(math.isfinite(v) for v in (pos.x,pos.y,yaw)):
                self.pose = (pos.x,pos.y,yaw)
                self.odom_t = time.monotonic()

        def scan_cb(self, msg):
            valid = []
            for i, r in enumerate(msg.ranges):
                angle = msg.angle_min + i*msg.angle_increment
                if abs(wrap(angle)) <= 0.50:
                    if math.isfinite(r) and msg.range_min <= r <= msg.range_max:
                        valid.append(r)
                    elif r == math.inf and math.isfinite(msg.range_max):
                        valid.append(msg.range_max)
            self.front = min(valid) if valid else None
            self.scan_t = time.monotonic()

        def clock_cb(self, msg):
            stamp = (msg.clock.sec, msg.clock.nanosec)
            if self.clock_value is not None and stamp < self.clock_value:
                self.finish("clock_reset")
            if stamp != self.clock_value:
                self.clock_t = time.monotonic()
                self.clock_value = stamp

        def send(self, linear=0.0, angular=0.0):
            msg = Twist()
            msg.linear.x, msg.angular.z = float(linear), float(angular)
            self.pub.publish(msg)

        def finish(self, status):
            if self.result is None:
                self.result = status
                self.get_logger().info(status)
            self.send()

        def tick(self):
            now = time.monotonic()
            if self.result is not None:
                self.send()
                return
            if now-self.start > 150:
                self.finish("timeout")
                return
            ready = (self.pose is not None and self.front is not None
                     and now-self.odom_t < 0.8 and now-self.scan_t < 0.8
                     and now-self.clock_t < 0.8)
            if not ready:
                self.send()
                if self.started or now-self.start > 15:
                    self.finish("sensor_or_sim_clock_unavailable")
                return
            x,y,yaw = self.pose
            if not self.started:
                if math.hypot(x,y) > 0.12:
                    self.finish("unexpected_start_pose")
                    return
                self.started = True
            if now-self.last_trace >= 0.25:
                self.trace.append({"t_s":round(now-self.start,3),"x_m":x,"y_m":y,
                                   "yaw_rad":yaw,"front_m":self.front,"target_index":self.index})
                self.last_trace = now
            linear, angular, reached = control(x,y,yaw,targets[self.index])
            if reached:
                self.index += 1
                self.send()
                if self.index == len(targets):
                    self.finish("goal_reached")
                return
            if self.front < 0.24:
                self.finish("front_obstacle_stop")
                return
            self.send(linear,angular)

    rclpy.init(args=[])
    node = Mission()
    try:
        while rclpy.ok() and node.result is None:
            rclpy.spin_once(node, timeout_sec=0.2)
    except KeyboardInterrupt:
        node.finish("operator_stop")
    finally:
        if node.result is None:
            node.finish("interrupted")
        for _ in range(5):
            if rclpy.ok():
                node.send()
                time.sleep(0.1)
        log = {"evidence_type":"gazebo_simulation_execution_unverified",
               "status":node.result,"mode":args.mode,"planner":report,
               "waypoints_reached":node.index,"trace":node.trace,
               "limitations":"Known map, simulated odometry; no stochastic closure physically enacted."}
        args.output.write_text(json.dumps(log,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    print(f"Mission status: {log['status']}; {args.output}")
    return 0 if log["status"] == "goal_reached" else 1

if __name__ == "__main__":
    raise SystemExit(main())
