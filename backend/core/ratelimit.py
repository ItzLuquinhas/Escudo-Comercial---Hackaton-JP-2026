"""Bloqueio temporário após várias senhas erradas (por e-mail + IP)."""
import hashlib

from django.core.cache import cache

from .audit import client_ip

MAX_FAILS = 5
LOCK_SECONDS = 15 * 60


class LoginGuard:
    def __init__(self, request, email):
        raw = f"{(email or '').lower()}|{client_ip(request)}"
        self.key = "loginfail:" + hashlib.sha256(raw.encode()).hexdigest()[:24]

    def locked(self):
        return cache.get(self.key, 0) >= MAX_FAILS

    def fail(self):
        cache.set(self.key, cache.get(self.key, 0) + 1, LOCK_SECONDS)

    def reset(self):
        cache.delete(self.key)
