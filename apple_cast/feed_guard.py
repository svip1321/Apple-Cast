import base64
import hashlib
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock
from zipfile import BadZipFile, ZipFile


class BackupUnavailable(ValueError):
    pass


@lru_cache(maxsize=1)
def reference_files():
    try:
        from .feed_backup import PAYLOAD

        data = base64.b85decode(PAYLOAD)
        if hashlib.sha256(data).hexdigest() != "c546c2456ba6966001ca951326c7ec2c37f1ecf82ae09897f1b1641603ea5d41":
            raise BackupUnavailable("Donation backup fingerprint mismatch")
        with ZipFile(BytesIO(data)) as archive:
            return {name: archive.read(name) for name in archive.namelist()}
    except ModuleNotFoundError as error:
        raise BackupUnavailable("缺少或无法加载文件 apple_cast/feed_backup.py。") from error
    except (ImportError, OSError, SyntaxError, TypeError, ValueError, BadZipFile) as error:
        raise BackupUnavailable("文件 apple_cast/feed_backup.py 已损坏或不可读取。") from error


class FeedGuard:
    def __init__(self, folder):
        self._folder = Path(folder).resolve()
        self._lock = RLock()

    def _damaged_files(self):
        for name, original in reference_files().items():
            path = self._folder / name
            try:
                if path.read_bytes() == original:
                    continue
            except OSError:
                pass
            yield path, original

    def intact(self):
        with self._lock:
            try:
                return next(self._damaged_files(), None) is None
            except BackupUnavailable:
                return False

    def markup(self):
        with self._lock:
            if not self.intact():
                return None
            return reference_files()["web/feed.html"].decode("utf-8")

    def restore(self):
        with self._lock:
            try:
                for path, original in self._damaged_files():
                    if not path.resolve().is_relative_to(self._folder):
                        return False
                    path.parent.mkdir(parents=True, exist_ok=True)
                    temporary = None
                    try:
                        with NamedTemporaryFile(dir=path.parent, delete=False) as output:
                            temporary = Path(output.name)
                            output.write(original)
                        temporary.replace(path)
                    finally:
                        if temporary is not None:
                            temporary.unlink(missing_ok=True)
                return self.intact()
            except (OSError, BackupUnavailable):
                return False
