"""
ATTENDR — Face Engine (Streamlit-compatible)
Works with browser camera snapshots from st.camera_input()
"""
import numpy as np
import face_recognition
import cv2
import time
from typing import Optional

TOLERANCE = 0.5
MIN_DETECTIONS = 2   # times face must appear across captures to mark present


def generate_encoding_from_bytes(img_bytes: bytes) -> Optional[list]:
    try:
        nparr = np.frombuffer(img_bytes, np.uint8)
        img   = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        rgb   = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        encs  = face_recognition.face_encodings(rgb)
        return encs[0].tolist() if encs else None
    except Exception as e:
        print(f"[face_engine] encode error: {e}")
        return None


def identify_faces_in_frame(img_bytes: bytes, known_encodings: list) -> list:
    """
    Given a single frame (bytes from st.camera_input),
    returns list of dicts: [{roll, name, confidence, box}]
    known_encodings: [(roll, name, encoding_list), ...]
    """
    try:
        nparr = np.frombuffer(img_bytes, np.uint8)
        img   = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        rgb   = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        # Resize for speed
        small = cv2.resize(rgb, (0,0), fx=0.5, fy=0.5)
        locs  = face_recognition.face_locations(small, model='hog')
        encs  = face_recognition.face_encodings(small, locs)

        known_encs  = [np.array(e[2]) for e in known_encodings]
        known_rolls = [e[0] for e in known_encodings]
        known_names = [e[1] for e in known_encodings]

        results = []
        for enc, loc in zip(encs, locs):
            if not known_encs:
                results.append({'roll': None, 'name': 'Unknown', 'confidence': 0, 'loc': loc})
                continue

            distances = face_recognition.face_distance(known_encs, enc)
            best_idx  = int(np.argmin(distances))
            best_dist = distances[best_idx]

            if best_dist < TOLERANCE:
                results.append({
                    'roll':       known_rolls[best_idx],
                    'name':       known_names[best_idx],
                    'confidence': round((1 - best_dist) * 100, 1),
                    'loc':        loc
                })
            else:
                results.append({'roll': None, 'name': 'Unknown', 'confidence': 0, 'loc': loc})

        return results

    except Exception as e:
        print(f"[face_engine] identify error: {e}")
        return []


# ----------------------------------------------------------------------------
# LIVE VIDEO ATTENDANCE CAPTURE
# ----------------------------------------------------------------------------
def run_live_attendance_session(encodings_list, duration_seconds=20):
    """
    Opens a native OpenCV window capturing live video from the default camera.
    Runs detection continuously. Press 'Q' or wait duration_seconds to finish.
    Returns: a dict mapping roll_number -> detection_count
    """
    if not encodings_list:
        return {}

    known_encodings = [item[2] for item in encodings_list]
    known_rolls     = [item[0] for item in encodings_list]
    known_names     = [item[1] for item in encodings_list]

    detection_counts = {}

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera.")
        return {}

    start_time = time.time()
    
    print(f"Starting live attendance for {duration_seconds} seconds. Press 'Q' to stop early.")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Resize for faster processing
        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb_small_frame, model="hog")
        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=0.5)
            roll = None
            name = "Unknown"

            if True in matches:
                first_match_index = matches.index(True)
                roll = known_rolls[first_match_index]
                name = known_names[first_match_index]
                
                # Accumulate detection
                detection_counts[roll] = detection_counts.get(roll, 0) + 1

            # Scale back up for display
            top *= 4; right *= 4; bottom *= 4; left *= 4

            color = (0, 255, 0) if roll else (0, 0, 255)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
            
            display_text = f"{name} ({roll})" if roll else name
            cv2.putText(frame, display_text, (left + 6, bottom - 6),
                        cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)

        # Show time remaining
        elapsed = time.time() - start_time
        remaining = max(0, int(duration_seconds - elapsed))
        cv2.putText(frame, f"Time left: {remaining}s | Press 'Q' to Stop", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        cv2.imshow('Live Attendance Tracking', frame)

        if cv2.waitKey(1) & 0xFF == ord('q') or elapsed >= duration_seconds:
            break

    cap.release()
    cv2.destroyAllWindows()
    # On MacOS sometimes the window hangs, forcefully wait
    cv2.waitKey(1)

    return detection_counts


def draw_boxes_on_frame(img_bytes: bytes, detections: list) -> bytes:
    """Draw recognition boxes and return annotated image bytes."""
    try:
        nparr = np.frombuffer(img_bytes, np.uint8)
        img   = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        for d in detections:
            top, right, bottom, left = [v*2 for v in d['loc']]  # scale back
            if d['roll']:
                color = (0, 220, 100)   # green — recognised
                label = f"{d['roll']}  {d['confidence']}%"
            else:
                color = (50, 50, 255)   # red — unknown
                label = "Unknown"

            cv2.rectangle(img, (left, top), (right, bottom), color, 2)
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
            cv2.rectangle(img, (left, top-th-10), (left+tw+8, top), color, -1)
            cv2.putText(img, label, (left+4, top-4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,0,0), 1)

        _, buf = cv2.imencode('.jpg', img)
        return buf.tobytes()
    except Exception as e:
        print(f"[face_engine] draw error: {e}")
        return img_bytes
