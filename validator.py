"""
image_validator.py
Validación de imágenes por magic bytes usando Pillow.
Importa validate_image(file_storage) donde necesites verificar uploads.
"""

from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def allowed_extension(filename: str) -> bool:
    """Comprueba que la extensión del archivo esté en la lista permitida."""
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def is_real_image(file_storage) -> bool:
    """
    Verifica que el contenido del archivo sea realmente una imagen
    comprobando sus magic bytes con Pillow, independientemente del
    nombre o extensión del archivo.
    """
    try:
        file_storage.seek(0)
        img = Image.open(file_storage)
        img.verify()           # lee los magic bytes y valida la cabecera
        file_storage.seek(0)   # resetea el cursor para poder guardarlo después
        return True
    except (UnidentifiedImageError, Exception):
        file_storage.seek(0)
        return False


def validate_image(file_storage) -> tuple[bool, str]:
    """
    Valida extensión y contenido real del archivo.

    Devuelve:
        (True,  '')               → imagen válida
        (False, mensaje_de_error) → inválida, con motivo
    """
    if not file_storage or not file_storage.filename:
        return False, 'No se recibió ningún archivo.'

    if not allowed_extension(file_storage.filename):
        ext = file_storage.filename.rsplit('.', 1)[-1] if '.' in file_storage.filename else 'desconocida'
        return False, f'Extensión ".{ext}" no permitida. Usa: {", ".join(ALLOWED_EXTENSIONS)}.'

    if not is_real_image(file_storage):
        return False, f'"{file_storage.filename}" no es una imagen válida (cabecera incorrecta).'

    return True, ''