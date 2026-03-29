# 🛰️ ARGUS: Tactical Semantic Reconnaissance System

**ARGUS** (Advanced Reconnaissance & Ground Unit Surveillance) is a high-efficiency drone-to-base station communication system designed to maintain situational awareness in **Electronic Warfare (EW)** environments and severe **Jamming** conditions.

## 🚀 The Mission
Standard video streams require between 500kbps and 2000kbps. In a combat scenario where signal inhibitors are active, video feeds are the first to fail. **ARGUS** solves this by implementing **Binary Semantic Telemetry**:
- **Optimal Mode:** Real-time HD video feed with AI target overlay.
- **Jamming Mode (Override):** When bandwidth drops to critical levels, the system automatically cuts the video and transmits only the "essential" mission data (target coordinates) using a proprietary binary protocol of only **15-40 bytes**.

## 🧠 Artificial Intelligence (Computer Vision)
The system uses a custom-trained **YOLOv8** (You Only Look Once) model to identify tactical assets on the ground:
* **Architecture:** YOLOv8 Nano (optimized for ultra-low latency).
* **Targeting:** Specifically trained to detect **Tanks** and armored units in reconnaissance environments.
* **Efficiency:** Inference is performed locally on the drone to minimize network overhead.

## 📡 Military-Grade Binary Protocol (UDP)
To ensure the signal penetrates through radio frequency noise, ARGUS bypasses heavy formats like JSON or XML, using Python's `struct` library for bit-level packing:
* **Telemetry Payload:** ~15 bytes (Header + 1 Target).
* **Resilience:** Capable of maintaining a 2Hz tactical update with a connection speed as low as **0.6 kbps**.
* **Priority Queue:** The system prioritizes telemetry packets over video frames when the network is congested.

## 🛠️ Key Features
* **Dual-Node Architecture:** Dedicated scripts for Drone (Emitter) and Base Station (Receiver).
* **Dynamic HUD:** Tactical Heads-Up Display with a white reinforced reticle and target tracking.
* **Live Bandwidth Limiter:** A built-in network simulator to demonstrate real-time adaptation to jamming.
* **Reconstruction Panel:** The Base Station features a "Binary Stream" panel that reconstructs raw bytes into human-readable tactical data.

## ⌨️ Tactical Controls (Drone Node)
Simulate network degradation during the pitch using the following keys:
- `1`: **Full Bandwidth** (Video + Data).
- `2`: **Degraded Link** (Slow video / High latency).
- `3`: **JAMMER ACTIVE** (Semantic Override - Radar Mode Only).
- `W / S`: Manual fine-tuning of the bandwidth limit (kbps).
- `Q`: Emergency System Shutdown.

## 📦 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/your-user/drone_hackathon.git](https://github.com/your-user/drone_hackathon.git)
   cd drone_hackathon

2. **Install dependencies:**
    ```bash
    pip install ultralytics opencv-python numpy

3. **Configure IP:**
    Update config.py with your Base Station's IP address.

4. **Launch:**

    - Base Station: python node_base/main_base.py

    - Drone: python node_drone/main_drone.py

---
Developed for Hackathon 2026. "In the silence of the frequency, ARGUS still sees."
