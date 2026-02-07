import mysql.connector
from dataclasses import dataclass
from typing import List, Optional
from loguru import logger
import time


# =========================
# DATA CLASS
# =========================
@dataclass
class FaceLogEntry:
    id: int
    timestamp: str
    camera_id: int
    camera_name: str
    face_name: str
    age: Optional[int]
    gender: Optional[str]
    confidence: float
    screenshot_path: Optional[str]
    person_id: Optional[int] = None  # أضفنا person_id


# =========================
# DATABASE CLASS
# =========================
class FaceDatabaseMySQL:
    def __init__(self, host, user, password, database):
        self.conn_params = {
            "host": host,
            "user": user,
            "password": password,
            "database": database
        }
        self._init_db()

    def _get_conn(self):
        return mysql.connector.connect(**self.conn_params)

    # =========================
    # INIT DB
    # =========================
    def _init_db(self):
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            # جدول known_face
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS known_face (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    person_id INT NOT NULL UNIQUE,  -- ID ثابت لكل شخص
                    name VARCHAR(255) NOT NULL UNIQUE,
                    embedding BLOB NOT NULL,
                    image_path VARCHAR(512) NOT NULL,
                    created_at DATETIME NOT NULL
                )
            """)

            # جدول face_logs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS face_logs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    person_id INT,  -- الربط بالـ known_face
                    timestamp DATETIME NOT NULL,
                    camera_id INT NOT NULL,
                    camera_name VARCHAR(255) NOT NULL,
                    face_name VARCHAR(255) NOT NULL,
                    age INT,
                    gender VARCHAR(10),
                    confidence DOUBLE NOT NULL,
                    screenshot_path VARCHAR(512),
                    CONSTRAINT fk_person FOREIGN KEY (person_id)
                        REFERENCES known_face(person_id)
                        ON DELETE SET NULL
                        ON UPDATE CASCADE
                )
            """)

            conn.commit()
            cursor.close()
            conn.close()
            logger.success("MySQL Database initialized successfully")

        except Exception as e:
            logger.error(f"DB init error: {e}")
            raise

    # =========================
    # LOG FACE EVENT
    # =========================
    def log_face_event(self, event: FaceLogEntry) -> int:
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            sql = """
                INSERT INTO face_logs
                (person_id, timestamp, camera_id, camera_name, face_name, age, gender, confidence, screenshot_path)
                VALUES (%s, FROM_UNIXTIME(%s), %s, %s, %s, %s, %s, %s, %s)
            """

            cursor.execute(sql, (
                event.person_id,
                float(event.timestamp),
                int(event.camera_id),
                event.camera_name,
                event.face_name,
                event.age,
                event.gender,
                float(event.confidence),
                event.screenshot_path
            ))

            conn.commit()
            last_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return last_id

        except Exception as e:
            logger.error(f"Error logging face event: {e}")
            raise

    # =========================
    # GET FACE LOGS
    # =========================
    def get_face_logs(self, limit: int = 100) -> List[FaceLogEntry]:
        try:
            conn = self._get_conn()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT *
                FROM face_logs
                ORDER BY timestamp DESC
                LIMIT %s
            """, (limit,))

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            return [
                FaceLogEntry(
                    id=row['id'],
                    timestamp=row['timestamp'].strftime("%Y-%m-%d %H:%M:%S") if row['timestamp'] else None,
                    camera_id=row['camera_id'],
                    camera_name=row['camera_name'],
                    face_name=row['face_name'],
                    age=row['age'],
                    gender=row['gender'],
                    confidence=row['confidence'],
                    screenshot_path=row['screenshot_path'],
                    person_id=row['person_id']
                )
                for row in rows
            ]

        except Exception as e:
            logger.error(f"Error retrieving face logs: {e}")
            return []

    # =========================
    # KNOWN FACES
    # =========================
    def add_known_face(self, name: str, embedding: bytes, image_path: str) -> bool:
        try:
            conn = self._get_conn()
            cursor = conn.cursor()

            # تحقق إذا الاسم موجود بالفعل
            cursor.execute("SELECT person_id FROM known_face WHERE name=%s", (name,))
            row = cursor.fetchone()
            if row:
                person_id = row[0]  # نستخدم نفس الـ person_id
            else:
                # لو جديد → generate جديد
                cursor.execute("SELECT COALESCE(MAX(person_id), 0) + 1 FROM known_face")
                person_id = cursor.fetchone()[0]

            cursor.execute("""
                INSERT INTO known_face (person_id, name, embedding, image_path, created_at)
                VALUES (%s, %s, %s, %s, FROM_UNIXTIME(%s))
                ON DUPLICATE KEY UPDATE embedding=VALUES(embedding), image_path=VALUES(image_path)
            """, (person_id, name, embedding, image_path, time.time()))

            conn.commit()
            cursor.close()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error adding known face: {e}")
            return False

    def get_known_face(self) -> List[dict]:
        try:
            conn = self._get_conn()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT id, person_id, name, embedding, image_path, created_at
                FROM known_face
                ORDER BY created_at DESC
            """)

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            return [
                {
                    "id": r["id"],
                    "person_id": r["person_id"],
                    "name": r["name"],
                    "embedding": r["embedding"],
                    "image_path": r["image_path"],
                    "created_at": r["created_at"].strftime("%Y-%m-%d %H:%M:%S")
                }
                for r in rows
            ]

        except Exception as e:
            logger.error(f"Error retrieving known faces: {e}")
            return []

    def delete_known_face(self, name: str) -> bool:
        try:
            conn = self._get_conn()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM known_face WHERE name=%s", (name,))
            conn.commit()
            deleted = cursor.rowcount > 0
            cursor.close()
            conn.close()
            return deleted

        except Exception as e:
            logger.error(f"Error deleting known face: {e}")
            return False

    def check_known_face(self, name: str) -> bool:
        try:
            conn = self._get_conn()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS cnt FROM known_face WHERE name=%s", (name,))
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            return result["cnt"] > 0

        except Exception as e:
            logger.error(f"Error checking known face: {e}")
            return False

    # =========================
    # دالة جديدة للحصول على بيانات الوجه بالاسم
    # =========================
    def get_known_face_by_name(self, name: str) -> Optional[dict]:
        try:
            conn = self._get_conn()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM known_face WHERE name=%s", (name,))
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            return row
        except Exception as e:
            logger.error(f"Error retrieving known face by name: {e}")
            return None
