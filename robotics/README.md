# Panagiota Grosdouli — robotics prototype

The public robotic avatar represents Panagiota's portfolio; it is not an autonomous persona or a certified digital twin. This directory is a separate **engineering starter**, not a claim that physical hardware exists.

## What is here

- `robot_lab.sdf`: Gazebo Harmonic differential-drive model with a simple robot face, approximate mass/inertia, two wheels, passive caster, LiDAR, and simulated odometry.
- `telemetry.py`: ROS 2 subscriptions for odometry, LiDAR and battery, with a localhost-only read-only dashboard. No motion command endpoint. Stale samples marked after 2 seconds.
- `dynnav_lab.py`: calls the installed DynNav planner and exports a reproducible synthetic comparison, without bundling private code.
- `build_synthetic_world.py`: generates a Gazebo world from the known grid.
- `sim_mission.py`: isolated simulation-only waypoint follower, with fresh odometry, LiDAR and simulation clock required; writes a trace and outcome.
- `test_simulation_contract.py`: geometry, controller bounds, generated XML and optional real-DynNav regression.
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
6. Only after these gates, integrate Nav2 and evaluate DynNav separately, starting in simulation. See [DynNav](https://github.com/panagiotagrosdouli/DynNav). The new optional local lab calls the real DynNav package when installed; neither Gazebo execution nor physical performance has yet been verified.
7. Record actual experiment logs and distinguish simulation from physical measurements.

## Integrated DynNav simulation — experimental

The new lab calls your existing **private DynNav checkout** through the Python package. It does not publish that checkout, require tokens in source code, or silently use a JavaScript substitute. The new controlled 6 × 5 grid has one bridge and a hypothetical action-triggered closure. At p=0.8 and weight=4 the regression contract expects 5 steps / 0.2 return probability for shortest and 7 steps / 1.0 for history-aware. These are expected scenario values, **not newly measured results**. The stochastic closure is not physically enacted in Gazebo. The map is known in advance; this is not SLAM or a complete Nav2 deployment.

### Install and evaluate

On Ubuntu 24.04 with ROS 2 Jazzy and Gazebo Harmonic installed, clone both repositories into a common parent folder (authenticated Git access is required for DynNav). From that parent:

```bash
source /opt/ros/jazzy/setup.bash
python3 -m venv --system-site-packages .robot-venv
source .robot-venv/bin/activate
python -m pip install -e ./DynNav
cd panagiotagrosdouli.github.io/robotics
python -m unittest -v test_simulation_contract
python dynnav_lab.py --check --output dynnav-report.json
python build_synthetic_world.py --output synthetic-world.sdf
gz sdf -k synthetic-world.sdf
```

A successful planner check must come from the installed package, not the geometry-only checks. JSON records actual planner outputs and package version. Preserve the DynNav git revision alongside the report for reproducibility.

### Isolated Gazebo mission

Disconnect physical hardware. Use the same environment variables in **every terminal** (in addition to sourcing ROS, and activating the virtualenv for Python commands):

```bash
export ROS_DOMAIN_ID=73
export ROS_LOCALHOST_ONLY=1
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export GZ_PARTITION=panagiota_personal_sim
```

Terminal 1, in the robotics directory:

```bash
gz sim -r synthetic-world.sdf
```

Terminal 2 (one-way bridges):

```bash
ros2 run ros_gz_bridge parameter_bridge \
 '/personal_robot_sim/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry' \
 '/personal_robot_sim/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan' \
 '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock' \
 '/personal_robot_sim/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist'
```

Terminal 3, from the robotics directory:

```bash
python sim_mission.py --run-simulation --mode history_aware --output history-mission.json
```

Optional terminal 4: run the existing read-only dashboard in the same ROS domain:

```bash
python telemetry.py --source simulation --namespace /personal_robot_sim
```

Open http://127.0.0.1:8765 to inspect live odometry and LiDAR. No battery publisher is included.

Restart the world at its initial pose before comparing with `--mode shortest`. Check the generated outcome, trace, waypoints, and stopping reason. The follower has bounded commands, a startup timeout, an overall timeout, a forward-range check and stop-on-stale logic. It is **not** a certified collision-avoidance controller or a replacement for a hardware E-stop. Do not bridge these topics to motors. Ctrl+C is the local operator stop; if the controller or bridge is killed abruptly, stop/pause Gazebo separately. Simulation logs are not proof of hardware measurements.

### Validation still required

Run the above locally; inspect wheel joints, frame IDs, LiDAR, bridge directions, initial odometry, goal tracking, collision-free motion, simulated sensor dropout and stop behavior. The present environment has not run ROS 2, Gazebo or the real private DynNav package. A physical implementation needs a separate reviewed controller, calibrated frames and sensors, independent watchdog and emergency stop.

References: [Gazebo differential drive](https://gazebosim.org/docs/harmonic/moving_robot/), [ROS–Gazebo bridge](https://gazebosim.org/docs/harmonic/ros2_integration/), [ROS 2 control](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html).
