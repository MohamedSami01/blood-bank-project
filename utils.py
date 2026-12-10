import math
import os
from datetime import date, datetime

from flask import flash, redirect, url_for
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.utils import secure_filename


BASE_DIR = os.path.dirname(__file__)
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'webp', 'gif'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def parse_date_field(value, label, errors, required=False):
    value = (value or '').strip()
    if not value:
        if required:
            errors.append(f"{label} مطلوب.")
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        errors.append(f"{label} غير صالح.")
        return None


def parse_number_field(value, label, errors, minimum, maximum):
    value = (value or '').strip()
    if not value:
        return None
    try:
        number = float(value)
    except ValueError:
        errors.append(f"{label} يجب أن يكون رقمًا.")
        return None
    if not math.isfinite(number) or not minimum <= number <= maximum:
        errors.append(f"{label} يجب أن يكون بين {minimum} و{maximum}.")
        return None
    return number


def redirect_with_validation_errors(errors, endpoint, **values):
    for error in errors:
        flash(error, 'danger')
    return redirect(url_for(endpoint, **values))


def save_optimized_photo(photo):
    image = ImageOps.exif_transpose(Image.open(photo.stream))
    if image.mode not in {'RGB', 'RGBA'}:
        image = image.convert('RGBA' if 'transparency' in image.info else 'RGB')
    image.thumbnail((800, 800), Image.Resampling.LANCZOS)
    stem = os.path.splitext(secure_filename(photo.filename))[0]
    filename = f"{int(datetime.utcnow().timestamp())}_{stem}.webp"
    image.save(os.path.join(UPLOAD_FOLDER, filename), 'WEBP', quality=82, method=6)
    return filename


def optimized_photo_filename(filename):
    webp_filename = f"{os.path.splitext(filename)[0]}.webp"
    if os.path.exists(os.path.join(UPLOAD_FOLDER, webp_filename)):
        return webp_filename
    return filename
