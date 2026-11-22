"""
Fill The Frame - Photo Sync Utility
Standalone script to synchronize photos in ./public/photos/ with web-optimized WebP files
and ./src/data/photos.json metadata. Supports nested category/taxonomy/biome structures.
"""

import os
import sys
import json
import io
import math
import functools

# Auto-flush all prints
print = functools.partial(print, flush=True)

from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageOps, ImageCms, ExifTags, IptcImagePlugin

# Disable decompression bomb limits for ultra-high-resolution files
Image.MAX_IMAGE_PIXELS = None

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
PUBLIC_PHOTOS_DIR = os.path.join(WORKSPACE_ROOT, "public", "photos")
DATA_DIR = os.path.join(WORKSPACE_ROOT, "src", "data")
PHOTOS_JSON_PATH = os.path.join(DATA_DIR, "photos.json")

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
FEATURED_DIR_NAME = "featured"


def convert_to_srgb(image):
    """Ensure image is in sRGB color space and RGB mode."""
    icc = image.info.get("icc_profile")
    if icc:
        try:
            in_profile = ImageCms.getOpenProfile(io.BytesIO(icc))
            profile_name = ImageCms.getProfileName(in_profile)
            if "sRGB" not in profile_name:
                srgb_profile = ImageCms.createProfile("sRGB")
                image = ImageCms.profileToProfile(image, in_profile, srgb_profile, outputMode="RGB")
        except Exception:
            pass

    if image.mode != "RGB":
        image = image.convert("RGB")
    return image


def dms_to_decimal(dms, ref):
    """Convert EXIF GPS rational tuples to signed decimal degrees."""
    try:
        def to_float(val):
            if hasattr(val, "numerator") and hasattr(val, "denominator"):
                return val.numerator / val.denominator if val.denominator != 0 else 0.0
            if isinstance(val, (tuple, list)) and len(val) == 2:
                return float(val[0]) / float(val[1]) if float(val[1]) != 0 else 0.0
            return float(val)

        deg = to_float(dms[0])
        minute = to_float(dms[1])
        sec = to_float(dms[2])

        decimal = deg + (minute / 60.0) + (sec / 3600.0)
        if ref in ["S", "W"]:
            decimal = -decimal
        return round(decimal, 6)
    except Exception:
        return None


def extract_metadata(image_path, rel_category, filename):
    """Extract EXIF and IPTC metadata from an image."""
    meta = {
        "id": os.path.splitext(filename)[0],
        "filename": filename,
        "category": rel_category,
        "copyright": "© Fill The Frame Photography"
    }

    # Detect if filename explicitly marks this as a cover or keystone image
    fname_lower = filename.lower()
    if "cover" in fname_lower or "keystone" in fname_lower:
        meta["isCover"] = True
        meta["isKeystone"] = True

    # Add theme and subcategory fields for taxonomy/biome categories
    if "/" in rel_category:
        parts = rel_category.split("/", 1)
        meta["theme"] = parts[0]
        meta["subcategory"] = parts[1]
    else:
        meta["theme"] = rel_category

    try:
        with Image.open(image_path) as im:
            w, h = im.size
            exif = im.getexif()

            # Check orientation tag to report true displayed dimensions
            orientation = exif.get(ExifTags.Base.Orientation, 1) if exif else 1
            if orientation in [5, 6, 7, 8]:
                w, h = h, w

            meta["width"] = w
            meta["height"] = h
            if h > 0:
                meta["aspectRatio"] = round(w / h, 3)

            if not exif:
                return meta

            exif_ifd = exif.get_ifd(ExifTags.IFD.Exif) if hasattr(exif, "get_ifd") else {}
            gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo) if hasattr(exif, "get_ifd") else {}

            # Camera make and model
            make = exif.get(ExifTags.Base.Make)
            model = exif.get(ExifTags.Base.Model)
            make_str = str(make).strip() if make else ""
            model_str = str(model).strip() if model else ""

            if model_str:
                brand = make_str.split()[0] if make_str else ""
                if brand and brand.lower() in model_str.lower():
                    meta["camera"] = model_str
                elif make_str and model_str:
                    meta["camera"] = f"{make_str} {model_str}"
                else:
                    meta["camera"] = model_str
            elif make_str:
                meta["camera"] = make_str

            # Lens model
            lens = exif_ifd.get(ExifTags.Base.LensModel) or exif_ifd.get(42036)
            if lens:
                lens_str = str(lens).strip().replace("\x00", "")
                if lens_str:
                    meta["lens"] = lens_str

            # Focal length
            focal = exif_ifd.get(ExifTags.Base.FocalLength)
            if focal is not None:
                try:
                    f_val = float(focal)
                    if f_val > 0:
                        meta["focalLength"] = f"{f_val:g}mm"
                except Exception:
                    pass

            # Focal length in 35mm film
            focal_35 = exif_ifd.get(ExifTags.Base.FocalLengthIn35mmFilm)
            if focal_35 is not None:
                try:
                    f35_val = int(focal_35)
                    if f35_val > 0:
                        meta["focalLengthIn35mm"] = f"{f35_val}mm"
                except Exception:
                    pass

            # Aperture / F-Number
            fnum = exif_ifd.get(ExifTags.Base.FNumber)
            if fnum is not None:
                try:
                    fn_val = float(fnum)
                    if fn_val > 0:
                        meta["aperture"] = f"f/{round(fn_val, 1):g}"
                except Exception:
                    pass

            # Shutter speed / Exposure time
            exp_time = exif_ifd.get(ExifTags.Base.ExposureTime)
            if exp_time is not None:
                try:
                    et_val = float(exp_time)
                    if et_val > 0:
                        if et_val < 1.0:
                            denom = round(1.0 / et_val)
                            meta["shutterSpeed"] = f"1/{denom}s"
                        else:
                            meta["shutterSpeed"] = f"{et_val:g}s"
                except Exception:
                    pass

            # ISO speed
            iso = exif_ifd.get(ExifTags.Base.ISOSpeedRatings) or exif_ifd.get(ExifTags.Base.PhotographicSensitivity)
            if iso is not None:
                try:
                    meta["iso"] = int(iso)
                except Exception:
                    meta["iso"] = str(iso).strip()

            # Date Original
            dto = (exif_ifd.get(ExifTags.Base.DateTimeOriginal) or
                   exif_ifd.get(ExifTags.Base.DateTimeDigitized) or
                   exif.get(ExifTags.Base.DateTime))
            if dto:
                dto_str = str(dto).strip().replace("\x00", "")
                if len(dto_str) >= 10 and dto_str[4] == ":" and dto_str[7] == ":":
                    dto_str = dto_str[:4] + "-" + dto_str[5:7] + "-" + dto_str[8:]
                if dto_str:
                    meta["date"] = dto_str

            # GPS coordinates
            if gps_ifd:
                lat = gps_ifd.get(ExifTags.GPS.GPSLatitude)
                lat_ref = gps_ifd.get(ExifTags.GPS.GPSLatitudeRef)
                lon = gps_ifd.get(ExifTags.GPS.GPSLongitude)
                lon_ref = gps_ifd.get(ExifTags.GPS.GPSLongitudeRef)
                alt = gps_ifd.get(ExifTags.GPS.GPSAltitude)

                if lat and lat_ref and lon and lon_ref:
                    dec_lat = dms_to_decimal(lat, lat_ref)
                    dec_lon = dms_to_decimal(lon, lon_ref)
                    if dec_lat is not None and dec_lon is not None:
                        gps_dict = {"latitude": dec_lat, "longitude": dec_lon}
                        if alt is not None:
                            try:
                                gps_dict["altitude"] = round(float(alt), 1)
                            except Exception:
                                pass
                        meta["gps"] = gps_dict

            # IPTC metadata
            try:
                iptc = IptcImagePlugin.getiptcinfo(im)
                if iptc:
                    if (2, 5) in iptc and iptc[(2, 5)]:
                        title_val = iptc[(2, 5)].decode("utf-8", errors="ignore").strip()
                        if title_val:
                            meta["title"] = title_val
                            if "cover" in title_val.lower() or "keystone" in title_val.lower():
                                meta["isCover"] = True
                                meta["isKeystone"] = True
                    if (2, 120) in iptc and iptc[(2, 120)]:
                        cap_val = iptc[(2, 120)].decode("utf-8", errors="ignore").strip()
                        if cap_val:
                            meta["caption"] = cap_val
                    if (2, 80) in iptc and iptc[(2, 80)]:
                        creator_val = iptc[(2, 80)].decode("utf-8", errors="ignore").strip()
                        if creator_val:
                            meta["creator"] = creator_val
                    if (2, 25) in iptc and iptc[(2, 25)]:
                        kw = iptc[(2, 25)]
                        if isinstance(kw, list):
                            keywords = [k.decode("utf-8", errors="ignore").strip() for k in kw if k]
                            if keywords:
                                meta["keywords"] = keywords
                                if any("cover" in k.lower() or "keystone" in k.lower() for k in keywords):
                                    meta["isCover"] = True
                                    meta["isKeystone"] = True
                        elif isinstance(kw, bytes):
                            kw_str = kw.decode("utf-8", errors="ignore").strip()
                            if kw_str:
                                meta["keywords"] = [kw_str]
                                if "cover" in kw_str.lower() or "keystone" in kw_str.lower():
                                    meta["isCover"] = True
                                    meta["isKeystone"] = True
            except Exception:
                pass

    except Exception as e:
        print(f"Warning: could not read metadata from {image_path}: {e}", file=sys.stderr)

    return meta


def process_single_photo(task):
    """
    Worker function to process one image:
    Generates _thumb.webp and _full.webp if missing, and extracts metadata.
    """
    image_path, rel_category, filename = task
    stem = os.path.splitext(filename)[0]
    folder = os.path.dirname(image_path)

    thumb_filename = f"{stem}_thumb.webp"
    full_filename = f"{stem}_full.webp"
    thumb_path = os.path.join(folder, thumb_filename)
    full_path = os.path.join(folder, full_filename)

    generated_thumb = False
    generated_full = False

    # Check if webp files need to be generated
    needs_thumb = not os.path.exists(thumb_path)
    needs_full = not os.path.exists(full_path)

    if needs_thumb or needs_full:
        try:
            with Image.open(image_path) as orig_im:
                im = ImageOps.exif_transpose(orig_im)
                im = convert_to_srgb(im)

                # Lightbox Full version (~2048px wide)
                if needs_full:
                    w_full = min(2048, im.width)
                    h_full = int(im.height * (w_full / im.width))
                    full_img = im.resize((w_full, h_full), Image.Resampling.LANCZOS)
                    full_img.save(full_path, "WEBP", quality=85, method=4)
                    generated_full = True
                else:
                    full_img = Image.open(full_path)

                # Scrolling Grid Thumbnail (~600px wide)
                if needs_thumb:
                    w_thumb = min(600, full_img.width)
                    h_thumb = int(full_img.height * (w_thumb / full_img.width))
                    thumb_img = full_img.resize((w_thumb, h_thumb), Image.Resampling.LANCZOS)
                    thumb_img.save(thumb_path, "WEBP", quality=80, method=4)
                    generated_thumb = True

        except Exception as e:
            print(f"Error generating WebP for {image_path}: {e}", file=sys.stderr)

    # Extract metadata
    meta = extract_metadata(image_path, rel_category, filename)

    # Web URL paths (served from /public)
    meta["thumbnail"] = f"/photos/{rel_category}/{thumb_filename}".replace("\\", "/")
    meta["full"] = f"/photos/{rel_category}/{full_filename}".replace("\\", "/")

    return meta, generated_thumb, generated_full


def sync_all_photos(verbose=True):
    """Scan ./public/photos/ recursively, generate WebPs, and update photos.json."""
    if not os.path.exists(PUBLIC_PHOTOS_DIR):
        print(f"Directory not found: {PUBLIC_PHOTOS_DIR}")
        return []

    # Ensure featured folder exists
    featured_dir = os.path.join(PUBLIC_PHOTOS_DIR, FEATURED_DIR_NAME)
    os.makedirs(featured_dir, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    # Master folders in exact directory order from public/photos
    master_dirs = sorted([
        d for d in os.listdir(PUBLIC_PHOTOS_DIR)
        if os.path.isdir(os.path.join(PUBLIC_PHOTOS_DIR, d))
    ])
    master_order_map = {name: i for i, name in enumerate(master_dirs)}

    # Check for and clean up orphaned WebP renditions (if source photos were removed)
    orphans_removed = 0
    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR):
        dirs.sort()
        source_stems = {
            os.path.splitext(f)[0] for f in files
            if not f.endswith("_thumb.webp") and not f.endswith("_full.webp")
            and os.path.splitext(f)[1].lower() in SUPPORTED_EXTENSIONS
        }
        for f in files:
            if f.endswith("_thumb.webp") or f.endswith("_full.webp"):
                stem = f[:-11] if f.endswith("_thumb.webp") else f[:-10]
                if stem not in source_stems:
                    orphan_path = os.path.join(root, f)
                    try:
                        os.remove(orphan_path)
                        orphans_removed += 1
                    except Exception as e:
                        print(f"Warning: could not remove orphaned rendition {orphan_path}: {e}", file=sys.stderr)

    if orphans_removed > 0 and verbose:
        print(f"Cleaned up {orphans_removed} orphaned WebP files from deleted source photos.")

    # Recursively find all source photos in any subfolder under public/photos
    tasks = []
    category_counts = {}

    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR):
        # Sort subdirectories in-place for consistent and deterministic traversal
        dirs.sort()
        source_images = sorted([
            f for f in files
            if not f.endswith("_thumb.webp") and not f.endswith("_full.webp")
            and os.path.splitext(f)[1].lower() in SUPPORTED_EXTENSIONS
        ])
        if not source_images:
            continue

        rel_category = os.path.relpath(root, PUBLIC_PHOTOS_DIR).replace("\\", "/")
        category_counts[rel_category] = len(source_images)
        for fname in source_images:
            image_path = os.path.join(root, fname)
            tasks.append((image_path, rel_category, fname))

    if verbose:
        print(f"Found {len(tasks)} total photos across {len(category_counts)} categories/subcategories:")
        for cat in sorted(category_counts.keys()):
            print(f"  - {cat}: {category_counts[cat]} photos")

    if not tasks:
        with open(PHOTOS_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2, ensure_ascii=False)
        print("No source photos found. Created empty photos.json.")
        return []

    num_workers = min(os.cpu_count() or 4, 12)
    print(f"\nVerifying WebP files and metadata using {num_workers} workers...")

    results = []
    thumbs_created = 0
    fulls_created = 0

    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        future_to_task = {executor.submit(process_single_photo, task): task for task in tasks}
        total = len(future_to_task)
        completed = 0

        for future in as_completed(future_to_task):
            completed += 1
            meta, gen_thumb, gen_full = future.result()
            results.append(meta)
            if gen_thumb:
                thumbs_created += 1
            if gen_full:
                fulls_created += 1

            if verbose and (completed % 100 == 0 or completed == total):
                print(f"  Progress: {completed}/{total} photos verified ({(completed/total)*100:.1f}%)")

    # Sort results strictly matching the master folder structure of public/photos,
    # then subcategory, then filename
    def photo_sort_key(p):
        cat = p.get("category", "")
        master = cat.split("/")[0] if cat else ""
        master_idx = master_order_map.get(master, 9999)
        sub = cat.split("/")[1] if "/" in cat else ""
        return (master_idx, sub, p.get("filename", ""))

    results.sort(key=photo_sort_key)

    # Save to ./src/data/photos.json
    with open(PHOTOS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nSync complete!")
    print(f"  - Total photos registered: {len(results)}")
    if orphans_removed > 0:
        print(f"  - Orphaned WebP files removed: {orphans_removed}")
    print(f"  - New thumbnails generated: {thumbs_created}")
    print(f"  - New lightbox fulls generated: {fulls_created}")
    print(f"  - Metadata saved to: {PHOTOS_JSON_PATH}")

    return results


if __name__ == "__main__":
    sync_all_photos(verbose=True)
