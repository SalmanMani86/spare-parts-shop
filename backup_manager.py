import os
import shutil
import threading
import time
from datetime import datetime


class BackupManager:
    def __init__(self, db_path, backup_dir, interval_hours=4):
        self.db_path = db_path
        self.backup_dir = backup_dir
        self.interval_hours = interval_hours
        self._thread = None
        self._stop = False
        os.makedirs(backup_dir, exist_ok=True)

    def create_backup(self, backup_type='manual'):
        if not os.path.exists(self.db_path):
            return None
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        filename = f'shop_{timestamp}.db'
        dest = os.path.join(self.backup_dir, filename)
        shutil.copy2(self.db_path, dest)
        file_size = os.path.getsize(dest)
        self._cleanup_old_backups()
        return {'filename': filename, 'file_size': file_size, 'backup_type': backup_type}

    def _cleanup_old_backups(self, keep=30):
        files = sorted(
            [f for f in os.listdir(self.backup_dir) if f.endswith('.db')],
            reverse=True,
        )
        for f in files[keep:]:
            os.remove(os.path.join(self.backup_dir, f))

    def restore_backup(self, filename):
        src = os.path.join(self.backup_dir, filename)
        if not os.path.exists(src):
            return False
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        pre_restore = os.path.join(self.backup_dir, f'pre_restore_{timestamp}.db')
        if os.path.exists(self.db_path):
            shutil.copy2(self.db_path, pre_restore)
        shutil.copy2(src, self.db_path)
        return True

    def list_backups(self):
        if not os.path.exists(self.backup_dir):
            return []
        files = []
        for f in sorted(os.listdir(self.backup_dir), reverse=True):
            if f.endswith('.db'):
                path = os.path.join(self.backup_dir, f)
                files.append({
                    'filename': f,
                    'size': os.path.getsize(path),
                    'date': datetime.fromtimestamp(os.path.getmtime(path)),
                })
        return files

    def start_auto_backup(self):
        self._stop = False
        self._thread = threading.Thread(target=self._auto_backup_loop, daemon=True)
        self._thread.start()

    def stop_auto_backup(self):
        self._stop = True

    def _auto_backup_loop(self):
        while not self._stop:
            time.sleep(self.interval_hours * 3600)
            if self._stop:
                break
            self.create_backup(backup_type='auto')
