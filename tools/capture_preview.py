"""Capture training images WITH a live preview window (runs on the Pi, NOT in Docker).

Usage (in a terminal on the Pi desktop, so the window can open):
    python3 capture_preview.py --name mug --count 100 --interval 0.7

Images are saved to ~/dataset/<name>/ at 640x480, same as capture_images.py.
Press Q in the preview window to stop early.
"""
import argparse   # reads the --name, --count, --interval options
import os         # builds folder paths and creates folders
import time       # timing between photos and the countdown

import cv2        # OpenCV: camera, window and image saving

# ---- Read the command-line options ----
p = argparse.ArgumentParser()
p.add_argument('--name', required=True, help='object name, used as the folder name')
p.add_argument('--count', type=int, default=80, help='how many photos to save')
p.add_argument('--interval', type=float, default=0.7, help='seconds between photos')
p.add_argument('--device', type=int, default=0, help='camera number (/dev/videoN)')
p.add_argument('--countdown', type=float, default=5.0, help='seconds before saving starts')
args = p.parse_args()

# ---- Make the output folder, e.g. ~/dataset/mug ----
out = os.path.expanduser(f'~/dataset/{args.name}')
os.makedirs(out, exist_ok=True)

# ---- Open the camera at the SAME resolution as calibration and the demo ----
cap = cv2.VideoCapture(args.device, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
if not cap.isOpened():
    raise SystemExit('Cannot open camera: is the pose node still running? Stop it first.')

window = f'Capturing {args.name} - press Q to stop'
start = time.time()                      # when the countdown began
next_shot = start + args.countdown       # time the first photo is taken
saved = 0                                # photos saved so far

while saved < args.count:
    ok, frame = cap.read()               # grab the newest camera image
    if not ok:
        print('frame grab failed')
        continue

    now = time.time()

    # Save the CLEAN image (no text drawn on it) when it is time for the next photo
    if now >= next_shot:
        path = os.path.join(out, f'{args.name}_{int(now)}_{saved:03d}.jpg')
        cv2.imwrite(path, frame)
        saved += 1
        print(f'[{saved}/{args.count}] {path}')
        next_shot = now + args.interval

    # Build the PREVIEW: a mirrored copy (feels natural, like a mirror) with text on top.
    # Only the preview is mirrored; the saved photos are NOT.
    preview = cv2.flip(frame, 1)
    if now < start + args.countdown:
        msg = f'Get ready... {args.countdown - (now - start):.0f}'
        colour = (0, 200, 255)           # orange while counting down
    else:
        msg = f'Saved {saved}/{args.count}'
        colour = (0, 220, 0)             # green while capturing
    cv2.putText(preview, msg, (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, colour, 2)

    cv2.imshow(window, preview)          # show the live preview window
    if cv2.waitKey(1) & 0xFF == ord('q'):
        print('Stopped early with Q')
        break

# ---- Tidy up ----
cap.release()
cv2.destroyAllWindows()
print(f'Done: {saved} photos saved in {out}')
