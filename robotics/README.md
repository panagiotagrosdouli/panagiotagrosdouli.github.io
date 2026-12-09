# Panagiota Grosdouli — robotics prototype

The public robotic avatar represents Panagiota's portfolio; it is not an autonomous persona or a certified digital twin. This directory is a separate **engineering starter**, not a claim that physical hardware exists.

## What is here

- `robot_lab.sdf`: Gazebo Harmonic differential-drive model with a simple robot face, approximate mass/inertia, two wheels, passive caster, LiDAR, and simulated odometry.
- `telemetry.py`: ROS 2 subscriptions for odometry, LiDAR and battery, with a localhost-only read-only dashboard. No motion command endpoint. Stale samples marked after 2 seconds.
- Browser avatar: [website](https://panagiotagrosdouli.github.io/robot-lab.html). The optional original audio preview is local and synthetic speech is disabled.

## Simulation first

Target: Ubuntu 24.04, ROS 2 Jazzy and Gazebo Harmonic. Install ROS and Gazebo according to [official setup](https://gazebosim.org/docs/harmonic/ros_installation/), including ros_gz. The starter has not yet been executed in Gazebo or on a real robot.

From this directory, in separate terminals:

```bash
source /opt/ros/jazzy/setup.bash
gz sim -r robot_lab.sdf
```

```bash
source /opt/ros/jazzy/setup.bash
ros2 run ros_gz_bridge parameter_bridge '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry' '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan'
```

```bash
source /opt/ros/jazzy/setup.bash
python3 telemetry.py --source simulation
```

Open http://127.0.0.1:8765 and verify data is arriving. The world starts stationary. For simulation-only movement, use a separate Gazebo terminal:

```bash
gz topic -t /cmd_vel -m gz.msgs.Twist -p 'linear: {x: 0.10}'
gz topic -t /cmd_vel -m gz.msgs.Twist -p 'linear: {x: 0.0}'
```

Send the stop command explicitly; the example is not a hardware safety controller. Inspect topic names with `gz topic -l` and `ros2 topic list`. If no GPU lidar is available, check the rendering environment. No simulated battery publisher is included.

## Physical prototype — proposed, not built

Start with a low-speed tabletop/indoor wheeled robot rather than a mechanically complex biped. Suggested architecture:

| Subsystem | Proposed components |
|---|---|
| Computer | Raspberry Pi 5 or equivalent Ubuntu-capable SBC |
| Motor controller | Microcontroller with independent watchdog and encoder feedback |
| Locomotion | Two geared encoder motors, compatible current-rated motor driver, two wheels and caster |
| Perception | 2D LiDAR, IMU and camera; physical bumper switches |
| Expression | Small display for eyes and a speaker playing owner-approved original audio |
| Power | Protected battery pack, matching charger, fuse, regulated power rails and accessible physical emergency stop |

Component selection depends on dimensions, payload, available budget, motor stall current and battery requirements. Do not select wiring or power ratings until these are known. An independent physical emergency stop must disconnect motor power; local watchdog and bounded velocity must be verified before wheels touch the floor. No browser, LLM or public endpoint may command hardware.

## Integration gates

1. Load and validate SDF; inspect wheel joints, caster and scan in Gazebo.
2. Run stationary, stop and low-speed simulation tests; record odometry and scan.
3. Build chassis and power system; check motor current, polarity, E-stop and watchdog with wheels lifted.
4. Bring up local ROS 2 drivers and publish real `/odom`, `/scan` and optional `/battery_state`. Run `python3 telemetry.py --source hardware-unverified`. Operator-selected source is not proof of hardware.
5. Calibrate odometry, IMU and LiDAR; validate transforms, bumper stop and sensor dropout.
6. Only after these gates, integrate Nav2 and evaluate DynNav separately, starting in simulation. See [DynNav](https://github.com/panagiotagrosdouli/DynNav). The starter does not execute DynNav or claim real-world performance.
7. Record actual experiment logs and distinguish simulation from physical measurements.

References: [Gazebo differential drive](https://gazebosim.org/docs/harmonic/moving_robot/), [ROS–Gazebo bridge](https://gazebosim.org/docs/harmonic/ros2_integration/), [ROS 2 control](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html).
