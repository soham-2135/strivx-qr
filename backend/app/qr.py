import io
import math

import qrcode
import qrcode.image.svg

from app.config import settings
from app.models import Business


def payload(business: Business) -> str:
    return f"{settings().public_base_url.rstrip('/')}/r/{business.public_slug}"


def generate(business: Business, svg: bool = False) -> bytes:
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=4, box_size=1)
    qr.add_data(payload(business))
    qr.make(fit=True)
    qr.box_size = math.ceil(1024 / (qr.modules_count + 8))
    output = io.BytesIO()
    if svg:
        qr.make_image(image_factory=qrcode.image.svg.SvgPathImage).save(output)
    else:
        qr.make_image(fill_color="black", back_color="white").save(output)
    return output.getvalue()
