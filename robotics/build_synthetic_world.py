"""Generate the known synthetic Gazebo map; no hardware interfaces."""
from pathlib import Path
import xml.etree.ElementTree as ET
from dynnav_lab import WALLS, CELL_M, world_xy

HERE = Path(__file__).resolve().parent

def build(output):
    root = ET.parse(HERE / "robot_lab.sdf")
    world = root.getroot().find("world")
    assert world is not None
    world.set("name", "personal_robot_synthetic")
    for model in list(world.findall("model")):
        if model.get("name") == "obstacle":
            world.remove(model)
    robot = world.find("model[@name='panagiota_robot']")
    assert robot is not None
    sensor = robot.find("link[@name='chassis']/sensor")
    sensor.find("topic").text = "/personal_robot_sim/scan"
    plugin = robot.find("plugin[@name='gz::sim::systems::DiffDrive']")
    plugin.find("topic").text = "/personal_robot_sim/cmd_vel"
    plugin.find("odom_topic").text = "/personal_robot_sim/odom"
    ET.SubElement(plugin, "frame_id").text = "personal_robot_sim/odom"
    ET.SubElement(plugin, "child_frame_id").text = "personal_robot_sim/base_link"
    for i, cell in enumerate(sorted(WALLS)):
        x, y = world_xy(cell)
        element = ET.fromstring(f"""<model name="wall_{i}"><static>true</static>
          <pose>{x} {y} 0.25 0 0 0</pose><link name="wall">
          <collision name="collision"><geometry><box><size>{CELL_M} {CELL_M} 0.5</size></box></geometry></collision>
          <visual name="visual"><geometry><box><size>{CELL_M} {CELL_M} 0.5</size></box></geometry>
          <material><diffuse>0.45 0.49 0.55 1</diffuse></material></visual>
          </link></model>""")
        world.append(element)
    ET.indent(root)
    root.write(output, encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("synthetic-world.sdf"))
    args = parser.parse_args()
    build(args.output)
    print(args.output.resolve())
