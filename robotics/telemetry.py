"""Read-only local ROS 2 telemetry; no motor commands or public HTTP binding."""
import argparse
import json
import math
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan, BatteryState

def finite(v):
    return float(v) if math.isfinite(v) else None

class Telemetry(Node):
    def __init__(self, namespace=''):
        super().__init__('personal_robot_telemetry')
        self.lock = threading.Lock()
        self.samples = {}
        self.create_subscription(Odometry, namespace + '/odom', self.odom, qos_profile_sensor_data)
        self.create_subscription(LaserScan, namespace + '/scan', self.scan, qos_profile_sensor_data)
        self.create_subscription(BatteryState, namespace + '/battery_state', self.battery, qos_profile_sensor_data)

    def store(self, key, data):
        with self.lock:
            self.samples[key] = (time.monotonic(), data)

    def odom(self, msg):
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
        self.store('odometry', {'x_m': finite(p.x), 'y_m': finite(p.y),
            'yaw_rad': finite(yaw), 'linear_mps': finite(msg.twist.twist.linear.x)})

    def scan(self, msg):
        values = [r for r in msg.ranges if math.isfinite(r) and msg.range_min <= r <= msg.range_max]
        self.store('lidar', {'nearest_m': min(values) if values else None,
                            'valid_samples': len(values)})

    def battery(self, msg):
        self.store('battery', {'percentage': finite(msg.percentage*100) if 0 <= msg.percentage <= 1 else None,
                               'voltage_v': finite(msg.voltage)})

    def snapshot(self):
        now = time.monotonic()
        with self.lock:
            return {k: {'age_s': round(now-t, 2), 'stale': now-t>2, 'data': d}
                    for k, (t,d) in self.samples.items()}

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Panagiota — Local robot telemetry</title>
<style>body{background:#0b1421;color:#dbe5ed;font:18px system-ui;max-width:760px;margin:40px auto;padding:20px}pre{white-space:pre-wrap;background:#14263a;padding:20px;color:#a4f5ea}a{color:#a4f5ea}</style>
<h1>Panagiota — local robot telemetry</h1><p>Read-only dashboard. No motion controls. A data source is declared by the operator, not independently verified. Stale values are marked.</p>
<pre id="data">Connecting…</pre><script>
async function poll(){try{const r=await fetch('/api/telemetry',{cache:'no-store'});if(!r.ok)throw Error();document.getElementById('data').textContent=JSON.stringify(await r.json(),null,2)}catch(e){document.getElementById('data').textContent='Disconnected — no current telemetry'}finally{setTimeout(poll,700)}}poll();
</script>"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', choices=['simulation','hardware-unverified'], required=True)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--namespace', choices=['', '/personal_robot_sim'], default='')
    args = parser.parse_args()
    rclpy.init(args=[])
    node = Telemetry(args.namespace)
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/':
                data, kind = PAGE.encode(), 'text/html; charset=utf-8'
            elif self.path == '/api/telemetry':
                data = json.dumps({'declared_source': args.source, 'namespace': args.namespace, 'channels': node.snapshot()}, allow_nan=False).encode()
                kind = 'application/json'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def log_message(self, *_):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    print(f'Local read-only telemetry: http://127.0.0.1:{args.port}')
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
