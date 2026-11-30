import base64
import hmac
import os
from contextlib import contextmanager

from network_layer import FileBusyError


def make_login_check(private_key_file="private_key.pem", lookup_password=None):
    """Builds the check_login function for Storage.

    The client encrypts the password with the server's public key and sends it
    as base64. This decrypts it with the private key and compares it with the
    stored password. lookup_password(username) gives the stored password, or
    None if there is no such user. By default it asks the MariaDB database.
    """
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    with open(private_key_file, "rb") as f:
        private_key = serialization.load_pem_private_key(f.read(), password=None)
    lookup = lookup_password or lookup_in_mariadb

    def check_login(username, password):
        try:
            sent = private_key.decrypt(base64.b64decode(password, validate=True), padding.PKCS1v15())
            sent = sent.decode("utf-8")
        except Exception:
            return False  # not something our key can decrypt
        stored = lookup(username)
        return stored is not None and hmac.compare_digest(stored.encode(), sent.encode())

    return check_login


def lookup_in_mariadb(username):
    import mariadb

    with mariadb.connect(user="auth", password="authPassword", host="localhost",
                         port=3306, database="main") as conn:
        with conn.cursor() as cursor:
            cursor.execute("select PASSWORD from USERS where USERNAME = ? limit 1", (username,))
            row = cursor.fetchone()
    return None if row is None else row[0]


class Storage:
    def __init__(self, root, lock_manager, check_login):
        self.root = os.path.realpath(root)
        self.lm = lock_manager
        self.check_login = check_login

    def real(self, path):
        full = os.path.realpath(os.path.join(self.root, path))
        if full != self.root and not full.startswith(self.root + os.sep):
            raise PermissionError(path)
        return full

    def exists(self, path):
        return os.path.exists(self.real(path))

    def list_dir(self, path):
        d = self.real(path)
        if not os.path.isdir(d):
            raise FileNotFoundError(path)
        out = []
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            isdir = os.path.isdir(p)
            out.append({"name": name, "type": "dir" if isdir else "file",
                        "size": 0 if isdir else os.path.getsize(p)})
        return out

    def delete(self, path):
        real = self.real(path)
        if not os.path.exists(real):
            raise FileNotFoundError(path)
        if os.path.isdir(real):
            raise IsADirectoryError(path)
        lock = self.lm.buildOrAcquireLock(real)
        # try, don't wait: if anyone is reading or writing the file, say it is busy
        if not lock.sectionLock.acquire(blocking=False):
            raise FileBusyError()
        if not lock.writerLock.acquire(blocking=False):
            lock.sectionLock.release()
            raise FileBusyError()
        try:
            os.remove(real)
            self.lm.deleteLock(real)  # marks the lock retired, we still hold both locks
        finally:
            lock.release_write()

    def create_dir(self, path):
        os.mkdir(self.real(path))

    def delete_dir(self, path):
        os.rmdir(self.real(path))

    @contextmanager
    def download(self, path):
        real = self.real(path)
        if os.path.isdir(real):
            raise IsADirectoryError(path)
        if not os.path.exists(real):
            raise FileNotFoundError(path)
        lock = self.lm.buildOrAcquireLock(real)
        if not lock.acquire_read():
            raise FileNotFoundError(path)
        try:
            with open(real, "rb") as f:
                yield f, os.path.getsize(real)
        finally:
            lock.release_read()

    @contextmanager
    def upload(self, path):
        real = self.real(path)
        if os.path.isdir(real):
            raise IsADirectoryError(path)
        lock = self.lm.buildOrAcquireLock(real)
        if not lock.acquire_write():
            raise FileBusyError()
        temp = real + ".part"
        try:
            try:
                with open(temp, "wb") as f:
                    yield f
                os.replace(temp, real)
            except BaseException:
                if os.path.exists(temp):
                    os.remove(temp)
                raise
        finally:
            lock.release_write()
