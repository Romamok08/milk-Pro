import os
import shutil
import json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

BACKUP_DIR = os.path.join(BASE_DIR, "backups")
FULL_DIR = os.path.join(BACKUP_DIR, "full")
INC_DIR = os.path.join(BACKUP_DIR, "incremental")
DIFF_DIR = os.path.join(BACKUP_DIR, "differential")

LOG_FILE = os.path.join(BACKUP_DIR, "backup_log.json")


def ensure_dirs():
    os.makedirs(FULL_DIR, exist_ok=True)
    os.makedirs(INC_DIR, exist_ok=True)
    os.makedirs(DIFF_DIR, exist_ok=True)


def ts():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


# ---------- ЛОГ ----------

def log_backup(tp, filename, path):
    ensure_dirs()

    entry = {
        "type": tp,
        "filename": filename,
        "path": path,
        "time": datetime.now().isoformat()
    }

    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = []

    data.append(entry)

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def get_last_full_backup_time():
    if not os.path.exists(LOG_FILE):
        return None

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    full = [x for x in data if x["type"] == "full"]
    if not full:
        return None

    last = max(full, key=lambda x: x["time"])
    return datetime.fromisoformat(last["time"]).timestamp()


# ---------- FULL ----------

def full_backup():
    ensure_dirs()
    name = f"full_{ts()}.db"
    path = os.path.join(FULL_DIR, name)

    shutil.copy2(DB_PATH, path)
    log_backup("full", name, path)
    return path


# ---------- INCREMENTAL ----------

def incremental_backup():
    ensure_dirs()
    last_full = get_last_full_backup_time()

    if last_full is None:
        return full_backup()

    if os.path.getmtime(DB_PATH) <= last_full:
        return None

    name = f"incremental_{ts()}.db"
    path = os.path.join(INC_DIR, name)

    shutil.copy2(DB_PATH, path)
    log_backup("incremental", name, path)
    return path


# ---------- DIFFERENTIAL ----------

def differential_backup():
    ensure_dirs()
    last_full = get_last_full_backup_time()

    if last_full is None:
        return full_backup()

    if os.path.getmtime(DB_PATH) <= last_full:
        return None

    name = f"differential_{ts()}.db"
    path = os.path.join(DIFF_DIR, name)

    shutil.copy2(DB_PATH, path)
    log_backup("differential", name, path)
    return path


# ---------- RESTORE ----------

def restore_backup(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError("Файл бэкапа не найден")

    if os.path.exists(DB_PATH):
        new_name = os.path.join(
            BASE_DIR,
            f"database.db.bak_{ts()}"
        )
        os.rename(DB_PATH, new_name)

    shutil.copy2(file_path, DB_PATH)