# # import time
# # import yaml
# # import cv2
# # import numpy as np
# # from flask import Flask, Response, render_template_string
# # from pathlib import Path
# # from dataclasses import dataclass
# # from typing import Optional

# # from core.camera_manager import CameraManager
# # from core.face_detection import FaceDetector
# # from core.database import FaceDatabaseMySQL
# # from core.alert_system import AlertSystem

# # # ==============================
# # # CONFIG
# # # ==============================
# # CONFIG_PATH = "config/config.yaml"
# # CAMERA_CONFIG_PATH = "config/camera_config.yaml"

# # with open(CONFIG_PATH, "r", encoding="utf-8") as f:
# #     config = yaml.safe_load(f)

# # # ==============================
# # # DATABASE
# # # ==============================
# # db = FaceDatabaseMySQL(
# #     host=config["app"]["mysql_host"],
# #     user=config["app"]["mysql_user"],
# #     password=config["app"]["mysql_password"],
# #     database=config["app"]["mysql_db"]
# # )

# # # ==============================
# # # CAMERA MANAGER
# # # ==============================
# # camera_manager = CameraManager(CAMERA_CONFIG_PATH)
# # camera_manager.start_all_cameras()

# # # ==============================
# # # FACE DETECTOR
# # # ==============================
# # face_detector = FaceDetector(config)
# # face_detector.load_known_faces(config["app"]["known_faces_dir"])

# # # ==============================
# # # ALERT SYSTEM
# # # ==============================
# # alert_system = AlertSystem(config)

# # # ==============================
# # # EVENT DATACLASS
# # # ==============================
# # @dataclass
# # class FaceEvent:
# #     timestamp: float
# #     camera_id: int
# #     camera_name: str
# #     face_name: str
# #     age: Optional[int]
# #     gender: Optional[str]
# #     confidence: float
# #     screenshot_path: Optional[str]

# # # ==============================
# # # DRAW INFO ON FRAME
# # # ==============================
# # def draw_face_info_on_frame(frame, face, known_face, confidence):
# #     x1, y1, x2, y2 = map(int, face.bbox)
    
# #     if known_face:
# #         color = (0, 255, 0)
# #         name = known_face.name
# #     else:
# #         color = (0, 0, 255)
# #         name = "Unknown"
    
# #     age = face.age if hasattr(face, 'age') else "N/A"
# #     gender = face.gender if hasattr(face, 'gender') else "N/A"
    
# #     label = f"{name} ({confidence:.2f}) Age:{age} Gender:{gender}"
    
# #     # رسم المربع
# #     cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
# #     # كتابة النص فوق المربع
# #     cv2.putText(frame, label, (x1, y1 - 10),
# #                 cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    
# #     return frame

# # # ==============================
# # # FLASK APP
# # # ==============================
# # app = Flask(__name__)

# # HTML_PAGE = """
# # <!DOCTYPE html>
# # <html>
# # <head>
# # <title>Multi-Cam Face Tracker</title>
# # <style>
# # body { background:#111; color:#eee; font-family:Arial; text-align:center; }
# # .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(480px,1fr)); gap:10px; padding:10px; }
# # .cam { border:1px solid #333; padding:6px; background:#222; }
# # img { width:100%; }
# # </style>
# # </head>
# # <body>
# # <h2>📷 Multi-Camera Face Tracker</h2>
# # <div class="grid">
# # {% for cam in cams %}
# #     <div class="cam">
# #         <p>{{ cam.name }}</p>
# #         <img src="/video/{{cam.id}}">
# #     </div>
# # {% endfor %}
# # </div>
# # </body>
# # </html>
# # """

# # @app.route("/")
# # def index():
# #     cams = [{"id": cam.id, "name": cam.name} for cam in camera_manager.cameras.values() if cam.enabled]
# #     return render_template_string(HTML_PAGE, cams=cams)

# # # ==============================
# # # STREAMING + PROCESSING
# # # ==============================
# # def generate_frames(cam_id):
# #     screenshot_dir = Path(config["app"]["screenshot_dir"])
# #     screenshot_dir.mkdir(parents=True, exist_ok=True)

# #     while True:
# #         frame = camera_manager.get_frame(cam_id)
# #         if frame is None:
# #             time.sleep(0.01)
# #             continue

# #         faces = face_detector.detect_faces(frame)
# #         recognized_faces = face_detector.recognize_faces(faces)

# #         timestamp = time.time()
# #         cam_name = camera_manager.cameras[cam_id].name

# #         for face, known_face, confidence in recognized_faces:
# #             # رسم المعلومات على كل فريم
# #             frame = draw_face_info_on_frame(frame, face, known_face, confidence)

# #             if known_face:
# #                 # حفظ صورة كاملة للفريم مع رسم المربع
# #                 filename = f"{int(timestamp)}_cam{cam_id}_{known_face.name}.jpg"
# #                 filepath = screenshot_dir / filename
# #                 cv2.imwrite(str(filepath), frame)

# #                 # تسجيل الحدث في قاعدة البيانات
# #                 event = FaceEvent(
# #                     timestamp=timestamp,
# #                     camera_id=cam_id,
# #                     camera_name=cam_name,
# #                     face_name=known_face.name,
# #                     age=face.age,
# #                     gender=face.gender,
# #                     confidence=float(confidence),
# #                     screenshot_path=str(filepath)
# #                 )
# #                 db.log_face_event(event)

# #                 # إطلاق تنبيهات إذا لزم الأمر
# #                 alert_system.trigger_alert(cam_id, cam_name, known_face.name, face, confidence, frame)

# #         # ترميز الفريم للبث
# #         ret, buff = cv2.imencode(".jpg", frame)
# #         if not ret:
# #             continue

# #         yield (b"--frame\r\n"
# #                b"Content-Type: image/jpeg\r\n\r\n" + buff.tobytes() + b"\r\n")

# # @app.route("/video/<int:cam_id>")
# # def video(cam_id):
# #     return Response(generate_frames(cam_id),
# #                     mimetype="multipart/x-mixed-replace; boundary=frame")

# # # ==============================
# # # MAIN
# # # ==============================
# # if __name__ == "__main__":
# # #     app.run(host="0.0.0.0", port=8000, threaded=True)

# import time
# import yaml
# import cv2
# import threading
# from flask import Flask, Response, render_template_string
# from pathlib import Path
# from dataclasses import dataclass
# from typing import Optional

# from core.camera_manager import CameraManager
# from core.face_detection import FaceDetector
# from core.database import FaceDatabaseMySQL
# from core.alert_system import AlertSystem

# # ==============================
# # CONFIG
# # ==============================
# CONFIG_PATH = "config/config.yaml"
# CAMERA_CONFIG_PATH = "config/camera_config.yaml"

# with open(CONFIG_PATH, "r", encoding="utf-8") as f:
#     config = yaml.safe_load(f)

# # ==============================
# # DATABASE
# # ==============================
# db = FaceDatabaseMySQL(
#     host=config["app"]["mysql_host"],
#     user=config["app"]["mysql_user"],
#     password=config["app"]["mysql_password"],
#     database=config["app"]["mysql_db"]
# )

# # ==============================
# # CAMERA MANAGER
# # ==============================
# camera_manager = CameraManager(CAMERA_CONFIG_PATH)
# camera_manager.start_all_cameras()

# # ==============================
# # FACE DETECTOR
# # ==============================
# face_detector = FaceDetector(config)
# face_detector.load_known_faces(config["app"]["known_faces_dir"])

# # ==============================
# # ALERT SYSTEM
# # ==============================
# alert_system = AlertSystem(config)

# # ==============================
# # SHARED FRAMES (JPEG)
# # ==============================
# latest_jpegs = {}
# frame_lock = threading.Lock()

# # ==============================
# # EVENT DATACLASS
# # ==============================
# @dataclass
# class FaceEvent:
#     timestamp: float
#     camera_id: int
#     camera_name: str
#     face_name: str
#     age: Optional[int]
#     gender: Optional[str]
#     confidence: float
#     screenshot_path: Optional[str]

# # ==============================
# # DRAW INFO
# # ==============================
# def draw_face_info(frame, face, known_face, confidence):
#     x1, y1, x2, y2 = map(int, face.bbox)

#     if known_face:
#         color = (0, 255, 0)
#         name = known_face.name
#     else:
#         color = (0, 0, 255)
#         name = "Unknown"

#     age = getattr(face, "age", "N/A")
#     gender = getattr(face, "gender", "N/A")

#     label = f"{name} | {confidence:.2f} | Age:{age} | Gender:{gender}"

#     cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
#     cv2.putText(
#         frame,
#         label,
#         (x1, y1 - 10),
#         cv2.FONT_HERSHEY_SIMPLEX,
#         0.55,
#         color,
#         2
#     )

#     return frame

# # ==============================
# # SINGLE BACKGROUND WORKER
# # ==============================
# def camera_worker():
#     print("[INFO] Single camera worker started")

#     screenshot_dir = Path(config["app"]["screenshot_dir"])
#     screenshot_dir.mkdir(parents=True, exist_ok=True)

#     while True:
#         for cam_id, cam in camera_manager.cameras.items():
#             if not cam.enabled:
#                 continue

#             frame = camera_manager.get_frame(cam_id)
#             if frame is None:
#                 continue

#             faces = face_detector.detect_faces(frame)
#             results = face_detector.recognize_faces(faces)
#             timestamp = time.time()

#             for face, known_face, confidence in results:
#                 frame = draw_face_info(frame, face, known_face, confidence)

#                 if known_face:
#                     filename = f"{int(timestamp)}_cam{cam_id}_{known_face.name}.jpg"
#                     filepath = screenshot_dir / filename
#                     cv2.imwrite(str(filepath), frame)

#                     event = FaceEvent(
#                         timestamp=timestamp,
#                         camera_id=cam_id,
#                         camera_name=cam.name,
#                         face_name=known_face.name,
#                         age=getattr(face, "age", None),
#                         gender=getattr(face, "gender", None),
#                         confidence=float(confidence),
#                         screenshot_path=str(filepath)
#                     )

#                     db.log_face_event(event)

#                     # ✅ حماية Alert System
#                     try:
#                         alert_system.trigger_alert(
#                             cam_id,
#                             cam.name,
#                             known_face.name,
#                             face,
#                             confidence,
#                             frame
#                         )
#                     except Exception as e:
#                         print(f"[WARN] Alert failed for cam {cam_id}: {e}")

#             # Encode once
#             ret, jpg = cv2.imencode(".jpg", frame)
#             if ret:
#                 with frame_lock:
#                     latest_jpegs[cam_id] = jpg.tobytes()

#         time.sleep(0.01)  # يمنع 100% CPU

# # ==============================
# # START SINGLE THREAD
# # ==============================
# threading.Thread(
#     target=camera_worker,
#     daemon=True
# ).start()

# # ==============================
# # FLASK APP (DISPLAY ONLY)
# # ==============================
# app = Flask(__name__)

# HTML_PAGE = """
# <!DOCTYPE html>
# <html>
# <head>
# <title>Multi-Cam Face Tracker</title>
# <style>
# body { background:#111; color:#eee; font-family:Arial; text-align:center; }
# .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(480px,1fr)); gap:10px; padding:10px; }
# .cam { border:1px solid #333; padding:6px; background:#222; }
# img { width:100%; }
# </style>
# </head>
# <body>
# <h2>📷 Multi-Camera Face Tracker</h2>
# <div class="grid">
# {% for cam in cams %}
# <div class="cam">
# <p>{{ cam.name }}</p>
# <img src="/video/{{ cam.id }}">
# </div>
# {% endfor %}
# </div>
# </body>
# </html>
# """

# @app.route("/")
# def index():
#     cams = [
#         {"id": cam.id, "name": cam.name}
#         for cam in camera_manager.cameras.values()
#         if cam.enabled
#     ]
#     return render_template_string(HTML_PAGE, cams=cams)

# def generate_frames(cam_id):
#     while True:
#         with frame_lock:
#             jpg = latest_jpegs.get(cam_id)

#         if jpg is None:
#             time.sleep(0.05)
#             continue

#         yield (
#             b"--frame\r\n"
#             b"Content-Type: image/jpeg\r\n\r\n" +
#             jpg +
#             b"\r\n"
#         )

# @app.route("/video/<int:cam_id>")
# def video(cam_id):
#     return Response(
#         generate_frames(cam_id),
#         mimetype="multipart/x-mixed-replace; boundary=frame"
#     )

# # ==============================
# # MAIN
# # ==============================
# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=8000, threaded=True)
# import time
# import yaml
# import cv2
# import threading
# from flask import Flask, Response, render_template_string
# from pathlib import Path
# from dataclasses import dataclass
# from typing import Optional, Dict

# from core.camera_manager import CameraManager
# from core.face_detection import FaceDetector, KnownFace
# from core.database import FaceDatabaseMySQL
# from core.alert_system import AlertSystem

# # ==============================
# # CONFIG
# # ==============================
# CONFIG_PATH = "config/config.yaml"
# CAMERA_CONFIG_PATH = "config/camera_config.yaml"

# with open(CONFIG_PATH, "r", encoding="utf-8") as f:
#     config = yaml.safe_load(f)

# # ==============================
# # DATABASE
# # ==============================
# db = FaceDatabaseMySQL(
#     host=config["app"]["mysql_host"],
#     user=config["app"]["mysql_user"],
#     password=config["app"]["mysql_password"],
#     database=config["app"]["mysql_db"]
# )

# # ==============================
# # CAMERA MANAGER
# # ==============================
# camera_manager = CameraManager(CAMERA_CONFIG_PATH)
# camera_manager.start_all_cameras()

# # ==============================
# # FACE DETECTOR
# # ==============================
# face_detector = FaceDetector(config)
# face_detector.load_known_faces(config["app"]["known_faces_dir"], db=db)

# # ==============================
# # ALERT SYSTEM
# # ==============================
# alert_system = AlertSystem(config)

# # ==============================
# # SHARED FRAMES (JPEG)
# # ==============================
# latest_jpegs: Dict[int, bytes] = {}
# frame_lock = threading.Lock()

# # ==============================
# # TRACKING KNOWN FACES IN FRAMES
# # ==============================
# # person_id -> last seen camera_id
# currently_logged_faces: Dict[int, int] = {}

# # ==============================
# # EVENT DATACLASS
# # ==============================
# @dataclass
# class FaceEvent:
#     timestamp: float
#     camera_id: int
#     camera_name: str
#     face_name: str
#     age: Optional[int]
#     gender: Optional[str]
#     confidence: float
#     screenshot_path: Optional[str]
#     person_id: Optional[int] = None

# # ==============================
# # DRAW INFO
# # ==============================
# def draw_face_info(frame, face, known_face, confidence):
#     x1, y1, x2, y2 = map(int, face.bbox)
#     color = (0, 255, 0) if known_face else (0, 0, 255)
#     name = known_face.name if known_face else "Unknown"

#     age = getattr(face, "age", "N/A")
#     gender = getattr(face, "gender", "N/A")
#     label = f"{name} | {confidence:.2f} | Age:{age} | Gender:{gender}"

#     cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
#     cv2.putText(frame, label, (x1, y1 - 10),
#                 cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
#     return frame

# # ==============================
# # SINGLE BACKGROUND WORKER
# # ==============================
# def camera_worker():
#     print("[INFO] Single camera worker started")
#     screenshot_dir = Path(config["app"]["screenshot_dir"])
#     screenshot_dir.mkdir(parents=True, exist_ok=True)

#     while True:
#         for cam_id, cam in camera_manager.cameras.items():
#             if not cam.enabled:
#                 continue

#             frame = camera_manager.get_frame(cam_id)
#             if frame is None:
#                 continue

#             faces = face_detector.detect_faces(frame)
#             results = face_detector.recognize_faces(faces)
#             timestamp = time.time()

#             for face, known_face, confidence in results:
#                 frame = draw_face_info(frame, face, known_face, confidence)

#                 if known_face is not None:
#                     person_id = getattr(known_face, "person_id", None)

#                     # ✅ تحقق إذا تم تسجيل هذا الشخص مسبقًا في نفس الكاميرا
#                     if currently_logged_faces.get(person_id) == cam_id:
#                         continue  # تخطى التسجيل
#                     currently_logged_faces[person_id] = cam_id

#                     # حفظ لقطة الشاشة
#                     filename = f"{int(timestamp)}_cam{cam_id}_{known_face.name}.jpg"
#                     filepath = screenshot_dir / filename
#                     cv2.imwrite(str(filepath),
#                                 face.face_img if face.face_img is not None else frame)

#                     # سجل الحدث بالداتا بيز
#                     event = FaceEvent(
#                         timestamp=timestamp,
#                         camera_id=cam_id,
#                         camera_name=cam.name,
#                         face_name=known_face.name,
#                         age=getattr(face, "age", None),
#                         gender=getattr(face, "gender", None),
#                         confidence=float(confidence),
#                         screenshot_path=str(filepath),
#                         person_id=person_id
#                     )
#                     db.log_face_event(event)

#                     # Alert فقط للـ Known Faces
#                     try:
#                         alert_system.trigger_alert(
#                             cam_id,
#                             cam.name,
#                             known_face.name,
#                             face,
#                             confidence,
#                             frame
#                         )
#                     except Exception as e:
#                         print(f"[WARN] Alert failed: {e}")

#             # Encode مرة واحدة
#             ret, jpg = cv2.imencode(".jpg", frame)
#             if ret:
#                 with frame_lock:
#                     latest_jpegs[cam_id] = jpg.tobytes()

#         time.sleep(0.01)

# # ==============================
# # START SINGLE THREAD
# # ==============================
# threading.Thread(
#     target=camera_worker,
#     daemon=True
# ).start()

# # ==============================
# # FLASK APP (DISPLAY ONLY)
# # ==============================
# app = Flask(__name__)

# HTML_PAGE = """
# <!DOCTYPE html>
# <html>
# <head>
# <title>Multi-Cam Face Tracker</title>
# <style>
# body { background:#111; color:#eee; font-family:Arial; text-align:center; }
# .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(480px,1fr)); gap:10px; padding:10px; }
# .cam { border:1px solid #333; padding:6px; background:#222; }
# img { width:100%; }
# </style>
# </head>
# <body>
# <h2>📷 Multi-Camera Face Tracker</h2>
# <div class="grid">
# {% for cam in cams %}
# <div class="cam">
# <p>{{ cam.name }}</p>
# <img src="/video/{{ cam.id }}">
# </div>
# {% endfor %}
# </div>
# </body>
# </html>
# """

# @app.route("/")
# def index():
#     cams = [
#         {"id": cam.id, "name": cam.name}
#         for cam in camera_manager.cameras.values()
#         if cam.enabled
#     ]
#     return render_template_string(HTML_PAGE, cams=cams)

# def generate_frames(cam_id):
#     while True:
#         with frame_lock:
#             jpg = latest_jpegs.get(cam_id)
#         if jpg is None:
#             time.sleep(0.05)
#             continue
#         yield (
#             b"--frame\r\n"
#             b"Content-Type: image/jpeg\r\n\r\n" +
#             jpg +
#             b"\r\n"
#         )

# @app.route("/video/<int:cam_id>")
# def video(cam_id):
#     return Response(generate_frames(cam_id),
#                     mimetype="multipart/x-mixed-replace; boundary=frame")

# # ==============================
# # MAIN
# # ==============================
# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=8000, threaded=True)

import time
import yaml
import cv2
import threading
from flask import Flask, Response, render_template_string
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Dict, Tuple

from core.camera_manager import CameraManager
from core.face_detection import FaceDetector
from core.database import FaceDatabaseMySQL
from core.alert_system import AlertSystem

# ==============================
# CONFIG
# ==============================
CONFIG_PATH = "config/config.yaml"
CAMERA_CONFIG_PATH = "config/camera_config.yaml"
ROI_CONFIG_PATH = "config/roi_config.yaml"

REENTRY_GRACE_SECONDS = 10  # ✅ السماح بفقدان التعرف بدون إعادة تسجيل

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

# ==============================
# DATABASE
# ==============================
db = FaceDatabaseMySQL(
    host=config["app"]["mysql_host"],
    user=config["app"]["mysql_user"],
    password=config["app"]["mysql_password"],
    database=config["app"]["mysql_db"]
)

# ==============================
# CAMERA MANAGER
# ==============================
camera_manager = CameraManager(CAMERA_CONFIG_PATH)
camera_manager.start_all_cameras()

# ==============================
# FACE DETECTOR
# ==============================
face_detector = FaceDetector(config)
face_detector.load_known_faces(config["app"]["known_faces_dir"], db=db)

alert_system = AlertSystem(config)

# ==============================
# GLOBAL STATES
# ==============================
latest_jpegs: Dict[int, bytes] = {}
frame_lock = threading.Lock()

CAMERA_ROIS: Dict[int, Tuple[int, int, int, int]] = {}

faces_inside_roi: Dict[int, set] = {}
faces_logged: Dict[int, set] = {}
last_seen_time: Dict[int, Dict[int, float]] = {}  # cam_id -> {person_id: timestamp}

# ==============================
# EVENT
# ==============================
@dataclass
class FaceEvent:
    timestamp: float
    camera_id: int
    camera_name: str
    face_name: str
    age: Optional[int]
    gender: Optional[str]
    confidence: float
    screenshot_path: Optional[str]
    person_id: Optional[int]

# ==============================
# UTILS
# ==============================
def face_center(face):
    x1, y1, x2, y2 = map(int, face.bbox)
    return ((x1 + x2) // 2, (y1 + y2) // 2)

def inside_roi(point, roi):
    x, y = point
    x1, y1, x2, y2 = roi
    return x1 <= x <= x2 and y1 <= y <= y2

def draw_roi(frame, roi):
    x1, y1, x2, y2 = roi
    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 255), 2)
    cv2.putText(frame, "ROI", (x1, y1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)

def draw_face_info(frame, face, known_face, confidence):
    x1, y1, x2, y2 = map(int, face.bbox)

    age = getattr(face, "age", None)
    gender = getattr(face, "gender", None)
    person_id = known_face.person_id

    label = f"ID:{person_id} | {known_face.name}"
    if age is not None:
        label += f" | Age:{age}"
    if gender:
        label += f" | {gender}"
    label += f" | {confidence:.2f}"

    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

    (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
    cv2.rectangle(frame, (x1, y1 - h - 8), (x1 + w + 6, y1), (0, 255, 0), -1)

    cv2.putText(frame, label, (x1 + 3, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 2)

# ==============================
# ROI LOAD
# ==============================
def load_rois():
    global CAMERA_ROIS
    try:
        with open(ROI_CONFIG_PATH, "r") as f:
            data = yaml.safe_load(f)
            CAMERA_ROIS = {int(k): tuple(v) for k, v in data.get("camera_rois", {}).items()}
            print(f"[INFO] Loaded ROI: {CAMERA_ROIS}")
    except FileNotFoundError:
        CAMERA_ROIS = {}

# ==============================
# CAMERA WORKER
# ==============================
def camera_worker():
    screenshot_dir = Path(config["app"]["screenshot_dir"])
    screenshot_dir.mkdir(parents=True, exist_ok=True)

    for cam_id in camera_manager.cameras:
        faces_inside_roi[cam_id] = set()
        faces_logged[cam_id] = set()
        last_seen_time[cam_id] = {}

    while True:
        now = time.time()

        for cam_id, cam in camera_manager.cameras.items():
            if not cam.enabled:
                continue

            frame = camera_manager.get_frame(cam_id)
            if frame is None:
                continue

            roi = CAMERA_ROIS.get(cam_id)
            if roi:
                draw_roi(frame, roi)

            current_inside = set()

            faces = face_detector.detect_faces(frame)
            results = face_detector.recognize_faces(faces)

            for face, known_face, confidence in results:
                if not known_face:
                    continue

                center = face_center(face)
                if roi and not inside_roi(center, roi):
                    continue

                person_id = known_face.person_id
                current_inside.add(person_id)

                draw_face_info(frame, face, known_face, confidence)

                last_seen = last_seen_time[cam_id].get(person_id, 0)
                last_seen_time[cam_id][person_id] = now

                # 🟢 تسجيل مشروط بزمن الغياب
                if person_id not in faces_logged[cam_id]:
                    if (now - last_seen) > REENTRY_GRACE_SECONDS:
                        filename = f"{int(now)}_cam{cam_id}_id{person_id}.jpg"
                        filepath = screenshot_dir / filename

                        cv2.imwrite(str(filepath), frame.copy())

                        event = FaceEvent(
                            timestamp=now,
                            camera_id=cam_id,
                            camera_name=cam.name,
                            face_name=known_face.name,
                            age=getattr(face, "age", None),
                            gender=getattr(face, "gender", None),
                            confidence=float(confidence),
                            screenshot_path=str(filepath),
                            person_id=person_id
                        )

                        db.log_face_event(event)
                        faces_logged[cam_id].add(person_id)

            # 🔴 خروج من الـ ROI
            exited = faces_inside_roi[cam_id] - current_inside
            for pid in exited:
                faces_logged[cam_id].discard(pid)

            faces_inside_roi[cam_id] = current_inside

            ret, jpg = cv2.imencode(".jpg", frame)
            if ret:
                with frame_lock:
                    latest_jpegs[cam_id] = jpg.tobytes()

        time.sleep(0.01)

# ==============================
# FLASK
# ==============================
app = Flask(__name__)

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Multi-Cam Face Tracker</title>
<style>
body { background:#111; color:#eee; font-family:Arial; text-align:center; }
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(480px,1fr)); gap:10px; padding:10px; }
.cam { border:1px solid #333; padding:6px; background:#222; }
img { width:100%; }
</style>
</head>
<body>
<h2>📷 Multi-Camera Face Tracker</h2>
<div class="grid">
{% for cam in cams %}
<div class="cam">
<p>{{ cam.name }}</p>
<img src="/video/{{ cam.id }}">
</div>
{% endfor %}
</div>
</body>
</html>
"""

@app.route("/")
def index():
    cams = [{"id": cam.id, "name": cam.name}
            for cam in camera_manager.cameras.values() if cam.enabled]
    return render_template_string(HTML_PAGE, cams=cams)

@app.route("/video/<int:cam_id>")
def video(cam_id):
    def gen():
        while True:
            with frame_lock:
                jpg = latest_jpegs.get(cam_id)
            if jpg:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
            else:
                time.sleep(0.05)
    return Response(gen(), mimetype="multipart/x-mixed-replace; boundary=frame")

# ==============================
# MAIN
# ==============================
if __name__ == "__main__":
    load_rois()
    threading.Thread(target=camera_worker, daemon=True).start()
    app.run(host="0.0.0.0", port=8000, threaded=True)



