"""Image insertion helpers (pure Python, no GUI).

Images are COPIED into an `images/` folder next to the database and notes refer
to them with a relative path:  ![caption](images/<file>)
so the live preview and both exporters can always find them.
"""
import os
import re
import shutil

# Formats supported by the live preview AND by DOCX export.
ALLOWED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".bmp")
IMAGES_DIRNAME = "images"
IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.gif *.bmp)"


def is_image_file(path):
    return os.path.splitext(path)[1].lower() in ALLOWED_EXTENSIONS


def _safe_name(filename):
    """ASCII-only file name without spaces/brackets, safe inside a Markdown link."""
    stem, ext = os.path.splitext(os.path.basename(filename))
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._") or "image"
    return stem, ext.lower()


def import_image(src_path, base_dir):
    """Copy `src_path` into <base_dir>/images/ and return 'images/<file>'.

    Raises ValueError for unsupported types and FileNotFoundError for missing files.
    A different file with the same name is never overwritten (name_1, name_2, ...).
    """
    if not os.path.isfile(src_path):
        raise FileNotFoundError(f"Image not found: {src_path}")
    stem, ext = _safe_name(src_path)
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported image type. Use: " + ", ".join(ALLOWED_EXTENSIONS))

    images_dir = os.path.join(base_dir, IMAGES_DIRNAME)
    os.makedirs(images_dir, exist_ok=True)

    candidate, counter = f"{stem}{ext}", 0
    while os.path.exists(os.path.join(images_dir, candidate)):
        existing = os.path.join(images_dir, candidate)
        if os.path.getsize(existing) == os.path.getsize(src_path) and _same_bytes(existing, src_path):
            return f"{IMAGES_DIRNAME}/{candidate}"          # identical file already imported
        counter += 1
        candidate = f"{stem}_{counter}{ext}"

    shutil.copy2(src_path, os.path.join(images_dir, candidate))
    return f"{IMAGES_DIRNAME}/{candidate}"


def _same_bytes(a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return fa.read() == fb.read()


def markdown_for_image(rel_path, alt=""):
    """'![alt](images/x.png)'. Alt text defaults to the file name (without extension)."""
    if not alt:
        alt = os.path.splitext(os.path.basename(rel_path))[0].replace("_", " ")
    alt = alt.replace("[", "(").replace("]", ")")
    return f"![{alt}]({rel_path})"


def resolve_image_path(rel_path, base_dir):
    """Absolute path of an image referenced from a note (used by the exporters)."""
    return os.path.normpath(os.path.join(base_dir, rel_path.replace("/", os.sep)))
