import hmac
import time

import pyotp

from core.crypto import decrypt


def verify_and_consume(device, code):
    """Confere o código de 6 dígitos (com tolerância de ±30 s) e impede reutilizá-lo."""
    code = (code or "").strip().replace(" ", "")
    if not (code.isdigit() and len(code) == 6):
        return False
    totp = pyotp.TOTP(decrypt(device.secret_enc))
    now_step = int(time.time() // 30)
    for step in (now_step - 1, now_step, now_step + 1):
        if step <= device.last_step:
            continue
        if hmac.compare_digest(totp.at(step * 30), code):
            device.last_step = step
            device.save(update_fields=["last_step"])
            return True
    return False
