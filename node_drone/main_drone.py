import cv2
import socket
import struct
import time
import sys
import os
from ultralytics import YOLO

# append parent dir to path to find config
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import BASE_STATION_IP, VIDEO_PORT, DATA_PORT, FRAME_WIDTH, FRAME_HEIGHT, JPEG_QUALITY

class BandwidthLimiter:
    """
    Simple network throttler to simulate poor connection.
    Keeps track of actual bps for UI feedback.
    """
    def __init__(self, max_bytes_per_sec):
        self.max_bps = max_bytes_per_sec
        self.bytes_sent_this_sec = 0
        self.actual_bps = 0 
        self.last_reset_time = time.time()

    def can_send(self, packet_size):
        now = time.time()
        # reset counter every second
        if now - self.last_reset_time >= 1.0:
            self.actual_bps = self.bytes_sent_this_sec
            self.bytes_sent_this_sec = 0
            self.last_reset_time = now
            
        if self.bytes_sent_this_sec + packet_size <= self.max_bps:
            self.bytes_sent_this_sec += packet_size
            return True
        return False

# init network limiter
STEP_BYTES = 2000  # finer adjustment for up/down arrows
limiter = BandwidthLimiter(max_bytes_per_sec=1500000)

# setup udp socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# load model
print("Loading model...")
try:
    model = YOLO('best.pt')
    print("Model loaded ok.")
except Exception as e:
    print(f"Failed to load weights: {e}")
    sys.exit(1)

# init webcam
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

print(f"Streaming to {BASE_STATION_IP}")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: 
        break

    # run inference
    # forced 640 to match training imgsz
    results = model(frame, imgsz=640, conf=0.50, verbose=False)
    detections = []
    
    for r in results:
        for box in r.boxes:
            conf = float(box.conf[0])
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            cx, cy = int((x1 + x2) / 2), int((y1 + y2) / 2)
            
            # hardcode id 3 for base station parser
            detections.append({"type_id": 3, "x": cx, "y": cy, "conf": conf})

    # build binary payload for telemetry
    net_ok = limiter.max_bps > 62500 
    header = struct.pack('>d?B', time.time(), net_ok, len(detections))
    
    body = b''
    for obj in detections:
        body += struct.pack('>HHB', obj["x"], obj["y"], obj["type_id"])

    # priority 1: send telemetry
    payload = header + body
    if limiter.can_send(len(payload)):
        sock.sendto(payload, (BASE_STATION_IP, DATA_PORT))

    # priority 2: send video frame
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY]
    _, buffer = cv2.imencode('.jpg', frame, encode_param)
    
    if limiter.can_send(len(buffer)):
        sock.sendto(buffer.tobytes(), (BASE_STATION_IP, VIDEO_PORT))

    # ui overlay
    for d in detections:
        color = (0, 165, 255) # bgr orange
        cv2.drawMarker(frame, (d['x'], d['y']), color, cv2.MARKER_CROSS, 40, 3)
        cv2.rectangle(frame, (d['x']-50, d['y']-50), (d['x']+50, d['y']+50), color, 2)
        cv2.putText(frame, f"TANK {d['conf']:.2f}", (d['x']-50, d['y']-60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    # calc network stats for ui
    kbps_limit = (limiter.max_bps * 8) / 1000
    kbps_actual = (limiter.actual_bps * 8) / 1000
    
    # dynamic color based on network load
    usage_ratio = limiter.actual_bps / limiter.max_bps if limiter.max_bps > 0 else 1
    if usage_ratio > 0.90:
        net_color = (0, 0, 255)   # red (choking)
    elif usage_ratio > 0.70:
        net_color = (0, 255, 255) # yellow (getting close)
    else:
        net_color = (0, 255, 0)   # green (healthy)
    
    cv2.putText(frame, f"NET LIMIT: {kbps_limit:.1f} kbps", (15, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.putText(frame, f"TX ACTUAL: {kbps_actual:.1f} kbps", (15, 60), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, net_color, 2)

    cv2.imshow("Drone UI", frame)

    # handle inputs (waitKeyEx for arrow keys support on windows)
    key = cv2.waitKeyEx(1)
    
    if key == ord('q'): 
        break
    # up arrow or 'w' to increase bandwidth
    elif key == 2490368 or key == ord('w'):
        limiter.max_bps += STEP_BYTES
    # down arrow or 's' to decrease
    elif key == 2621440 or key == ord('s'):
        limiter.max_bps = max(100, limiter.max_bps - STEP_BYTES) # avoid negative
    
    # quick presets
    elif key == ord('1'): limiter.max_bps = 1500000 # full
    elif key == ord('2'): limiter.max_bps = 17000  # slow
    elif key == ord('3'): limiter.max_bps = 30    # jammer mode

cap.release()
cv2.destroyAllWindows()