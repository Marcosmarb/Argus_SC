import cv2
import socket
import numpy as np
import struct
import sys
import os
import time
import json

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import VIDEO_PORT, DATA_PORT, FRAME_WIDTH, FRAME_HEIGHT

# 1. Sockets Setup
sock_video = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_video.bind(('0.0.0.0', VIDEO_PORT))
sock_video.settimeout(0.02)  

sock_data = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_data.bind(('0.0.0.0', DATA_PORT))
sock_data.settimeout(0.02)

# Create window once and make it resizable
cv2.namedWindow("ARGUS - Mission Control", cv2.WINDOW_NORMAL)

print("💻 ARGUS Base Station operational. Fixed Layout Enabled.")

# State variables
ultima_telemetria = None
ultimo_frame_valido = None
tiempo_ultimo_video = 0 
PANEL_DATOS_WIDTH = 380 
TOTAL_WIDTH = FRAME_WIDTH + PANEL_DATOS_WIDTH

# Tactical Dictionary
THREAT_TYPES = {
    0: "HUMAN",
    1: "INFANTRY", 
    2: "LIGHT VEHICLE", 
    3: "TANK"
}

def draw_hud(img, active_width):
    """ HUD with thick white lines """
    h = img.shape[0]
    w = active_width
    c_x, c_y = w // 2, h // 2
    color = (255, 255, 255) 
    thickness = 2           
    length = 45             
    gap = 20                

    # Corners
    cv2.line(img, (gap, gap), (gap + length, gap), color, thickness)
    cv2.line(img, (gap, gap), (gap, gap + length), color, thickness)
    cv2.line(img, (w - gap, gap), (w - gap - length, gap), color, thickness)
    cv2.line(img, (w - gap, gap), (w - gap, gap + length), color, thickness)
    cv2.line(img, (gap, h - gap), (gap + length, h - gap), color, thickness)
    cv2.line(img, (gap, h - gap), (gap, h - gap - length), color, thickness)
    cv2.line(img, (w - gap, h - gap), (w - gap - length, h - gap), color, thickness)
    cv2.line(img, (w - gap, h - gap), (w - gap, h - gap - length), color, thickness)

    # Center Cross
    cv2.line(img, (c_x - 15, c_y), (c_x + 15, c_y), color, thickness)
    cv2.line(img, (c_x, c_y - 15), (c_x, c_y + 15), color, thickness)

while True:
    tiempo_actual = time.time()
    
    canvas = np.zeros((FRAME_HEIGHT, TOTAL_WIDTH, 3), dtype=np.uint8)

    # --- 1. RECEIVE BINARY TELEMETRY ---
    try:
        data, _ = sock_data.recvfrom(65535)
        cabecera = data[:10]
        timestamp, estado_red_bool, num_objetivos = struct.unpack('>d?B', cabecera)
        
        objetivos = []
        offset = 10
        for _ in range(num_objetivos):
            obj_data = data[offset:offset+5]
            x, y, tipo_id = struct.unpack('>HHB', obj_data)
            nombre_amenaza = THREAT_TYPES.get(tipo_id, "UNKNOWN")
            objetivos.append({"type": nombre_amenaza, "x": x, "y": y})
            offset += 5
            
        ultima_telemetria = {
            "timestamp": round(timestamp, 2),
            "link_status": "OPTIMAL" if estado_red_bool else "DEGRADED",
            "targets_count": num_objetivos,
            "targets": objetivos
        }
    except: pass

    # --- 2. RECEIVE VIDEO ---
    video_present = False
    try:
        data_v, _ = sock_video.recvfrom(65535)
        np_arr = np.frombuffer(data_v, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is not None:
            ultimo_frame_valido = frame
            tiempo_ultimo_video = tiempo_actual 
    except: pass

    # --- 3. RENDERING LOGIC ---
    
    # Check link health
    if (tiempo_actual - tiempo_ultimo_video) < 1 and ultimo_frame_valido is not None:
        video_present = True
        canvas[0:FRAME_HEIGHT, 0:FRAME_WIDTH] = ultimo_frame_valido.copy()
        draw_hud(canvas, FRAME_WIDTH) # HUD on top of video

        # Draw detections on video
        if ultima_telemetria and ultima_telemetria.get("targets"):
            for obj in ultima_telemetria["targets"]:
                cv2.circle(canvas, (obj["x"], obj["y"]), 10, (0, 0, 255), -1)
                cv2.putText(canvas, f"[{obj['type']}]", (obj["x"]+15, obj["y"]), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        cv2.putText(canvas, "LINK: OPTIMAL (VIDEO FEED)", (25, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    else:
        # JAMMING MODE - Video stays black, but HUD is drawn
        draw_hud(canvas, FRAME_WIDTH)
        cv2.putText(canvas, "ALRT: JAMMING DETECTED - SEMANTIC OVERRIDE", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        if ultima_telemetria and ultima_telemetria.get("targets"):
            for obj in ultima_telemetria["targets"]:
                color = (0, 165, 255) if obj["type"] == "TANK" else (0, 255, 0)
                cv2.drawMarker(canvas, (obj["x"], obj["y"]), color, cv2.MARKER_CROSS, 20, 2)
                cv2.putText(canvas, f"{obj['type']}", (obj["x"]+10, obj["y"]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

    # --- PANEL DERECHO PERSISTENTE ---
    # Línea blanca divisoria (siempre está ahí)
    cv2.line(canvas, (FRAME_WIDTH, 0), (FRAME_WIDTH, FRAME_HEIGHT), (255, 255, 255), 1)

    x_panel = FRAME_WIDTH + 15
    if video_present:
        # Texto de relleno en modo Normal (Mantiene la estética sin saturar)
        cv2.putText(canvas, "ENCRYPTED DATA STREAM:", (x_panel, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        cv2.putText(canvas, "> STATUS: SYSTEMS NOMINAL", (x_panel, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 180, 0), 1)
        cv2.putText(canvas, "> BANDWIDTH: 1250 KBPS", (x_panel, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 180, 0), 1)
        cv2.putText(canvas, "---------------------------", (x_panel, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 180, 0), 1)
        cv2.putText(canvas, "WAITING FOR EW EVENT...", (x_panel, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 100, 0), 1)
    else:
        # Texto real en modo Jamming (Reconstrucción binaria)
        cv2.putText(canvas, "RECONSTRUCTED DATA (BINARY STREAM):", (x_panel, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        if ultima_telemetria:
            texto_json = json.dumps(ultima_telemetria, indent=2)
            y_offset = 60
            for linea in texto_json.split('\n'):
                cv2.putText(canvas, linea.upper(), (x_panel, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)
                y_offset += 20

    cv2.imshow("ARGUS - Mission Control", canvas)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

sock_video.close()
sock_data.close()
cv2.destroyAllWindows()