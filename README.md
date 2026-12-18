

# Robotics-Image-Positional-Detection

 

**PDE3802 AI in Robotics – Assessment 2 – Group 15**

 

A Raspberry Pi 4 vision system that detects **five objects**, estimates each one's **3D pose** (position + orientation) with OpenCV `solvePnP`, and publishes every object as a uniquely named **TF frame** in ROS 2, shown live in **RViz2**.

 

- **2 objects with ArUco markers:** `laptop`, `book`

- **3 objects found by a trained YOLO11n-pose keypoint model:** `cereal`, `mug`, `phone`

 

---

 

## Results

 

| Measurement | Result |

|---|---|

| Camera calibration (chessboard 9×6 inner corners, 20 mm squares, 17 views, 640×480) | RMS re-projection error **0.80 px** |

| ArUco distance check (marker placed at 0.500 m) | measured **0.504 m** (0.8 % error) |

| Keypoint model – box mAP50 (validation) | **0.967** |

| Keypoint model – pose mAP50 (validation) | **0.876** (cereal 0.901 · mug 0.817 · phone 0.911) |

| Dataset | ~360 labelled photos (cereal, mug, phone, mixed scenes, empty backgrounds); 70/20/10 split, 3× augmentation (brightness, blur), no flips |

 

---

 

## How it works

 

```

USB camera (640x480) ──► object_pose_node ──► /tf  ──► RViz2

                         │  ArUco detector  (laptop, book)

                         │  YOLO11n-pose    (cereal, mug, phone)

                         └► solvePnP: 2D points + measured 3D points + calibration → pose

```

 

1. **Calibration** (`calib.npz`) gives the camera matrix K and lens distortion, so pixels can be turned into metres.

2. **ArUco objects:** the detector finds each marker's 4 corners; the marker size is known (0.100 m), so `solvePnP` (IPPE_SQUARE) gives the pose.

3. **Keypoint objects:** YOLO11n-pose finds 6 keypoints per object; their 3D positions were measured with a ruler and stored in `objects.yaml`; `solvePnP` (SQPNP) gives the pose. Poses with a re-projection error above 8 px are rejected.

4. Each pose is published as a TF transform from `camera_optical_frame` (z forward, x right, y down) to the object's frame. **RViz detects nothing itself** – it only draws the TF frames the node publishes. A frame fades 2 s after its object disappears.

 

### The five objects

 

| TF frame | Method | Details |

|---|---|---|

| `laptop` | ArUco | `DICT_4X4_50`, marker ID **7**, 0.100 m black square on the lid |

| `book` | ArUco | `DICT_4X4_50`, marker ID **12**, 0.100 m black square on the cover |

| `cereal` | Keypoints | 23 × 6.4 × 33 cm box; k0–k3 front corners, k4–k5 back-top corners |

| `mug` | Keypoints | Ø7 × 9 cm, handle 3 cm; rim above/opposite handle, two handle joints, handle outer point, base below handle |

| `phone` | Keypoints | iPhone 14 Pro Max (7.76 × 16.07 cm, no case, back to camera); 4 corners, camera-bump inner corner, Apple logo centre |

 

---

 

## Repository layout

 

```

pde3802_pose/                 ROS 2 Python package

├── pde3802_pose/object_pose_node.py   detection + solvePnP + TF publishing

├── pde3802_pose/pose_utils.py         helpers

├── launch/pose_demo.launch.py         node + camera static TF + RViz in one command

├── config/objects.yaml                ALL settings: camera, markers, keypoint 3D models

├── config/calib.npz                   camera calibration (640x480)

├── rviz/pose_demo.rviz                saved RViz layout

└── models/best_ncnn_model/            trained YOLO11n-pose, NCNN format

tools/

├── capture_images.py                  capture photos (no preview)

├── capture_preview.py                 capture photos WITH a live preview window

├── calibrate_camera.py                chessboard calibration → calib.npz

└── kp_pnp_check.py                    offline keypoint + PnP check

```

 

---

 

## Requirements

 

- Raspberry Pi 4 (64-bit Raspberry Pi OS) with a USB webcam at `/dev/video0`

- Docker, using the module's `pde3802/ros:jazzy-vision` image (ROS 2 Jazzy + OpenCV 4.11 + Ultralytics), built from the course `pde3802_docker` folder (Week 11 Lab 1). `~/ros2_ws` on the Pi is mounted at `/root/ros2_ws` in the container.

- On the Pi (outside Docker), for the capture/calibration tools: `sudo apt install -y python3-opencv`

 

---

 

## Installation

 

On the Pi:

 

```bash

# 1. Put this repo in the ROS workspace

cd ~/ros2_ws/src

git clone https://github.com/terryleungchew2310/Robotics-Image-Positional-.git .

#   (or, if src already has files: git init -b main && git remote add origin <url> && git pull origin main)

 

# 2. Start the container

cd ~/pde3802_docker

docker compose up -d

 

# 3. Build the package inside the container

docker compose exec ros bash

cd /root/ros2_ws

colcon build --symlink-install --packages-select pde3802_pose

source install/setup.bash

```

 

---

 

## Running the demo

 

**1. On the Pi's desktop terminal** (needed once per boot so RViz can open a window from Docker):

```bash

xclock &          # keep this small window open: it keeps the X11 display alive

xhost +local:

```

 

**2. Terminal A – start the pose node** (run each line separately; wait for the `root@` prompt after `exec`):

```bash

cd ~/pde3802_docker

docker compose exec ros bash

source install/setup.bash

ros2 run pde3802_pose object_pose_node

```

 

**3. Terminal B – start RViz with the saved layout:**

```bash

cd ~/pde3802_docker

docker compose exec ros bash

rviz2 -d /root/ros2_ws/src/pde3802_pose/rviz/pose_demo.rviz

```

 

*Alternative:* `ros2 launch pde3802_pose pose_demo.launch.py` starts the node, the camera static transform and RViz together.

 

### Expected output

 

The node prints:

```

[INFO] [object_pose_node]: Loaded config /root/ros2_ws/src/pde3802_pose/config/objects.yaml

[INFO] [object_pose_node]: Camera open at 640x480

```

In RViz (Fixed Frame `camera_optical_frame`): a red/green/blue axis set labelled `laptop`, `book`, `cereal`, `mug` or `phone` appears for each visible object, follows it as it moves, and fades ~2 s after it is hidden. The Image panel (`/object_pose/image`) shows the camera with detections drawn on.

 

**Working distances** (the webcam has a narrow ~35° view): mug/phone 0.4–1 m, cereal box 0.8–1.2 m, markers 0.4–1.2 m.

 

Check a pose numerically:

```bash

ros2 run tf2_ros tf2_echo camera_optical_frame laptop     # last Translation value = distance in metres

```

 

---

 

## Re-training the keypoint model

 

1. **Capture** (on the Pi, not in Docker; stop the node first – only one program can use the camera):

  ```bash

  cd ~/ros2_ws/src/tools

  python3 capture_preview.py --name mug --count 100 --interval 1.0      # run in the Pi desktop terminal for a live preview

  ```

  Repeat for `cereal`, `phone`, `mixed` (60) and `background` (20). Move, then hold still for each photo; good lighting avoids blur.

2. **Label** in Roboflow (Keypoint Detection project, classes `cereal`, `mug`, `phone`, 6 keypoints each **in the same order as `objects.yaml`**). Label each object's own corners however it is rotated; drag hidden points to their estimated position and mark them *Occluded*; mark empty photos *Null*.

3. **Version:** 70/20/10 split, Auto-Orient, no resize to a square, brightness ±20 %, blur ≤ 1 px, 3× multiplier, **no flip**.

4. **Train** in Google Colab (T4 GPU) with Ultralytics:

  ```python

  YOLO("yolo11n-pose.pt").train(data=yaml_path, epochs=150, imgsz=416, batch=16,

                                fliplr=0.0, degrees=10.0, patience=30)

  ```

  then `best.export(format="ncnn", imgsz=416)`.

5. **Deploy:** copy `best_ncnn_model/` into `pde3802_pose/models/` and set `keypoint_model.enabled: true` in `objects.yaml`.

 

The Roboflow API key must never be committed.

 

---

 

## Configuration (`pde3802_pose/config/objects.yaml`)

 

All behaviour is set here, not in code: camera device/resolution and calibration file; ArUco dictionary, marker size and `id: frame_name` map; keypoint model path, `imgsz`, confidence thresholds, `max_reproj_px`, and for each class its TF frame and 6 measured 3D keypoints in metres (same order as the Roboflow skeleton). `smoothing_alpha` (0.6) smooths jitter.

 

---

 

## Troubleshooting

 

| Problem | Cause / fix |

|---|---|

| `rpicam-hello` says *No cameras available* | Our camera is a USB webcam; `rpicam` only sees ribbon cameras. Check with `lsusb` and `v4l2-ctl --list-devices`. |

| Container name `/ros_dev` already in use | An old stopped container exists: `docker rm ros_dev`, then `docker compose up -d`. |

| RViz: *Authorization required… could not connect to display :0* | On the Pi **desktop** terminal: `xclock &` then `xhost +local:` and keep xclock open (Wayland only runs X11 while an app uses it). |

| RViz *No tf data* / Fixed Frame missing | No object seen yet, or the node is not running. Hold up an object, or run `ros2 run tf2_ros static_transform_publisher --frame-id camera_link --child-frame-id camera_optical_frame --roll -1.5708 --yaw -1.5708`. |

| RViz Image panel says *No Image* | The node is not running. Pasting several lines after `docker compose exec ros bash` loses them – run commands one at a time. |

| `Cannot open camera` when capturing | The pose node (or another capture) is using the camera – stop it first. |

| `Permission denied` under `/root` | You are on the Pi, not in the container – run `docker compose exec ros bash` first. |

| Poses at the wrong distance | Re-calibrate with the board moved into all corners and tilted; check `marker_length_m`; check the 3D keypoints. |

| Keypoint frames flicker or flip | Keep objects in the working distance, move slowly (Pi runs a few FPS), keep the mug handle visible and the phone's back to the camera. |

| `scp` cannot resolve `pde3802-pi15.local` | Use the IP from `hostname -I` on the Pi; laptop and Pi must be on the same network. |

| Colab: `best.pt` not found | Newer Ultralytics saves under `runs/pose/...`; search with `glob("/content/**/weights/best.pt", recursive=True)`. |

 

---

 

## Contributions

 

| Member | Contributions |

|---|---|

| **Ore Orekoya** | Raspberry Pi, Docker and ROS 2 setup; camera calibration; ArUco objects, TF frames and RViz configuration; keypoint design and 3D measurements for cereal box, mug and phone; `objects.yaml`; image capture tools; training and deploying the YOLO11n-pose model; repository and README |

| **Terry Leung Chew** | Dataset for training the keypoint model, trained previous models used to test, initialise the raspberry on the computer including both laptops and aided with finding objects such as books, phone and more. Also working adding the bounding boxes and key points on the image datasets.|

 

---

 

## Acknowledgements

 

The `pde3802_pose` node, launch file and tools are based on the PDE3802 Week 11 starter package provided by the module team; configuration, calibration, dataset, trained model and the live-preview capture tool are our own work.

EOF

