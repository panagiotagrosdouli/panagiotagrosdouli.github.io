"""Offline integration checks; real planner checks require the DynNav package."""
import math
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import deque
from dynnav_lab import WIDTH, HEIGHT, START, GOAL, WALLS, TRIGGER, world_xy, compare, check_reference
from build_synthetic_world import build
from sim_mission import control

class ContractTests(unittest.TestCase):
    def test_geometry(self):
        def distance(exclude_trigger=False):
            q=deque([(START,0)])
            seen={START}
            while q:
                c,n=q.popleft()
                if c==GOAL:
                    return n
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    v=(c[0]+dx,c[1]+dy)
                    if (not 0<=v[0]<WIDTH or not 0<=v[1]<HEIGHT or v in WALLS or v in seen
                        or (exclude_trigger and (c,v)==TRIGGER)):
                        continue
                    seen.add(v)
                    q.append((v,n+1))
        self.assertEqual(distance(),5)
        self.assertEqual(distance(True),7)
        self.assertEqual(world_xy(START),(0.,0.))

    def test_controller(self):
        self.assertEqual(control(0,0,0,(0,0)),(0.,0.,True))
        lin,ang,done=control(0,0,0,(0.8,0))
        self.assertGreater(lin,0)
        self.assertLessEqual(lin,0.16)
        self.assertAlmostEqual(ang,0)
        self.assertFalse(done)
        lin,ang,_=control(0,0,0,(0,0.8))
        self.assertEqual(lin,0)
        self.assertGreater(ang,0)
        self.assertLessEqual(ang,0.55)

    def test_world(self):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/"world.sdf"
            build(output)
            world=ET.parse(output).getroot().find("world")
            self.assertEqual(world.get("name"),"personal_robot_synthetic")
            self.assertEqual(len([m for m in world.findall("model") if m.get("name").startswith("wall_")]),len(WALLS))
            robot=world.find("model[@name='panagiota_robot']")
            self.assertEqual(robot.find("plugin[@name='gz::sim::systems::DiffDrive']/topic").text,"/personal_robot_sim/cmd_vel")
            self.assertEqual(robot.find("link[@name='chassis']/sensor/topic").text,"/personal_robot_sim/scan")

    def test_actual_dynnav(self):
        try:
            import dynnav
        except ModuleNotFoundError as e:
            if e.name=="dynnav":
                self.skipTest("Install the real DynNav package; no mock result")
            raise
        report=compare()
        check_reference(report)
        self.assertEqual(report["implementation"],"installed DynNav Python package")

if __name__=="__main__":
    unittest.main()
