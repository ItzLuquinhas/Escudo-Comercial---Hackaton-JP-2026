"""Validação e tratamento das fotos enviadas. Sem dependência do Django (fácil de testar).

Toda foto é reaberta e regravada como JPEG: isso descarta metadados (EXIF), arquivos disfarçados
e payloads escondidos, e limita o tamanho guardado.
"""
import hashlib
import io

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 2400
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


def process_image(raw):
    """Devolve (jpeg_bytes, largura, altura, sha256). Levanta ValueError com mensagem em português."""
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("A foto passa de 8 MB. Tire outra com menos qualidade ou reduza o tamanho.")
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format not in ALLOWED_FORMATS:
            raise ValueError("Envie uma foto nos formatos JPEG, PNG ou WebP.")
        if img.width * img.height > MAX_PIXELS:
            raise ValueError("A imagem é grande demais. Use uma foto de até 40 megapixels.")
        img.load()
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError("Não foi possível ler este arquivo como imagem.")

    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[-1])
        img = background
    else:
        img = img.convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))

    out = io.BytesIO()
    img.save(out, format="JPEG", quality=85, optimize=True)
    data = out.getvalue()
    return data, img.width, img.height, hashlib.sha256(data).hexdigest()


def make_thumb(jpeg_bytes, side=320, quality=75):
    """Miniatura em JPEG. Devolve (bytes, largura, altura)."""
    img = Image.open(io.BytesIO(jpeg_bytes)).convert("RGB")
    img.thumbnail((side, side))
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=quality, optimize=True)
    return out.getvalue(), img.width, img.height
