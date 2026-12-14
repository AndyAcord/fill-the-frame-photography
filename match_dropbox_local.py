"""
Fill The Frame Photography - Local Dropbox Photo Matcher & Album Stager
=======================================================================
Scans DROPBOX_SOURCE_DIR (read-only), safely skips any unavailable online-only
Dropbox placeholders, compares readable photos against already-published website
photos in ./src/data/photos.json and ./public/photos/ using:
  1. Normalized filenames
  2. EXIF capture timestamps & camera metadata
  3. Perceptual hashing (dHash + pHash) and CLIP visual embeddings

Already-published photos (and redundant duplicates within Dropbox) are skipped.
Unmatched new photos are evaluated against existing website albums (excluding
'featured') using visual similarity to published album photos, CLIP zero-shot
album & outlier prompts, and shoot-date/IPTC metadata cues:
  - Clear matches are copied (never overwritten) into ./dropbox_staging/<album>/
  - Outliers or ambiguous subjects are copied into ./dropbox_staging/miscellaneous/
  - Source files in DROPBOX_SOURCE_DIR are NEVER modified, moved, or deleted.
  - Published files in ./public/photos/ and ./src/data/photos.json are NEVER modified
    until reviewed and promoted via Update_Website.bat (--promote-staging).
"""

import os
import re
import sys
import json
import time
import shutil
import argparse
import functools
import ctypes
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageOps, ExifTags, IptcImagePlugin

print = functools.partial(print, flush=True)
Image.MAX_IMAGE_PIXELS = None

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DROPBOX_SOURCE_DIR = r"C:\Users\asirn\Dropbox\Lightroom general upload"

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
PUBLIC_PHOTOS_DIR = os.path.join(WORKSPACE_ROOT, "public", "photos")
PHOTOS_JSON_PATH = os.path.join(WORKSPACE_ROOT, "src", "data", "photos.json")
STAGING_ROOT_DIR = os.path.join(WORKSPACE_ROOT, "dropbox_staging")
CACHE_DIR = os.path.join(WORKSPACE_ROOT, ".dropbox_match_cache")
REPORT_JSON_PATH = os.path.join(WORKSPACE_ROOT, "dropbox_match_report.json")
REPORT_MD_PATH = os.path.join(WORKSPACE_ROOT, "dropbox_match_report.md")

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
EXCLUDED_ALBUMS = {"featured", "miscellaneous"}
MISC_FOLDER_NAME = "miscellaneous"

# Windows file attribute flags for Cloud Files / Dropbox Smart Sync placeholders
FILE_ATTRIBUTE_OFFLINE = 0x1000
FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS = 0x400000

# Text prompt ensembles for each existing website album
ALBUM_TEXT_PROMPTS = {
    "architecture": [
        "architectural photography of a building exterior, skyscraper, bridge, historic church, monument, or urban structure",
        "interior or exterior architectural details, geometric facade, arches, columns, or city skyline",
    ],
    "automobiles": [
        "automotive photography of a car, sports car, classic vintage car, race car, truck, jeep, or motorcycle",
        "close up of automobile headlights, grille, emblem, dashboard gauges, wheels, or car parked outdoors",
    ],
    "birds of a feather": [
        "macro close-up photograph of bird feathers, plumage texture, iridescent feather pattern, peacock feather",
        "abstract detailed view of overlapping feathers filling the frame without the whole bird head",
    ],
    "boats": [
        "photography of a boat, sailboat, yacht, ship, kayak, or fishing vessel on water or docked at a harbor",
    ],
    "events/corporate": [
        "corporate event photography, business conference, keynote speaker on stage, awards banquet, auction paddle, networking event",
        "formal gala dinner or holiday corporate party backdrop portrait of people in suits and evening dresses",
    ],
    "events/weddings": [
        "wedding photography, bride and groom, wedding ceremony, white wedding dress, bridal party, or wedding reception",
        "romantic couple at a wedding ceremony, bridal veil, wedding bouquet, or wedding altar",
    ],
    "flowers": [
        "macro or close-up botanical photograph of a flower, blossoms, blooming petals, rose, sunflower, or wildflower",
    ],
    "landscapes/arctic": [
        "winter landscape photography of snow, ice, frost, frozen lake, glacier, or snow-covered scenery",
    ],
    "landscapes/coastal": [
        "coastal landscape photography of ocean waves, sandy beach, sea cliffs, lighthouse, shoreline, or seaside sunset",
        "scenic coastline, bay, tide pools, or crashing ocean surf",
    ],
    "landscapes/desert": [
        "desert landscape photography of sand dunes, red rock canyon, arid mesas, cactus, or dry desert vista",
    ],
    "landscapes/forest": [
        "forest landscape photography of dense woodland, tall trees, autumn foliage, mossy forest path, or sunlight through woods",
    ],
    "landscapes/mountains": [
        "mountain landscape photography of alpine peaks, mountain range, rugged summit, valley vista, or mountain lake",
    ],
    "landscapes/plains": [
        "landscape photography of wide open plains, prairie, golden grass field, rolling farmland, meadow, or rural horizon",
    ],
    "neon": [
        "night photography of glowing neon signs, neon lights, colorful cyberpunk reflections, or illuminated fluorescent art",
    ],
    "oil_slicks": [
        "macro abstract photograph of iridescent rainbow oil slick or soap film on water, swirling petrol sheen colors",
    ],
    "portraits": [
        "portrait photography of a person, individual studio headshot, posed artistic portrait, musician or model looking at camera",
    ],
    "wildlife/birds": [
        "wild bird photography in natural habitat, songbird, eagle, hawk, owl, heron, duck, or bird perched or in flight outdoors",
    ],
    "wildlife/insects": [
        "macro wildlife photography of an insect, butterfly, bee, caterpillar, wasp, moth, dragonfly, beetle, spider, or bug",
    ],
    "wildlife/mammals": [
        "wild mammal photography in nature, deer, elk, bear, fox, squirrel, rabbit, coyote, or bison in the wild",
    ],
    "wildlife/reptiles & fish": [
        "wildlife photography of a wild reptile, amphibian, snake, lizard, turtle, frog, alligator, or fish in nature",
    ],
    "zoo animals/avians": [
        "captive zoo bird photograph, parrot, flamingo, macaw, penguin, toucan, or exotic bird in an enclosure or aviary",
    ],
    "zoo animals/mammalian": [
        "zoo mammal photograph, lion, tiger, giraffe, elephant, zebra, monkey, gorilla, bear, or panda in a zoo habitat",
    ],
    "zoo textures": [
        "macro close-up texture photograph of animal skin, scales, zebra stripes, elephant hide, giraffe spots, or reptile pattern",
    ],
}

# Distractor / outlier prompts that represent subjects NOT matching existing website albums
OUTLIER_PROMPTS = [
    "bicycle riders, cyclists wearing helmets on a road, charity bike ride, marathon or sports race",
    "food, plated meal, restaurant dish, dessert, drink, or coffee cup",
    "domestic pet dog or house cat indoors at home",
    "green plant leaves, fern sprout, moss, grass, or foliage without flowers or insects",
    "screenshot, document, text slide, poster, receipt, or meme",
    "everyday indoor room, furniture, crowd at a sports game, or casual family snapshot",
]


# ---------------------------------------------------------------------------
# Helpers: Filenames, Windows Cloud Attributes, Hashing, EXIF
# ---------------------------------------------------------------------------
_COPY_SUFFIX_RE = re.compile(
    r"(?:\s*\(\d+\)|[-_ ](?:copy|edit|edited|enhanced-nr|hdr|pano|jpg|jpeg|\d+))+$",
    re.IGNORECASE,
)


def normalize_filename_stem(filename):
    """Normalize a filename stem for duplicate comparison."""
    stem = os.path.splitext(os.path.basename(filename))[0].strip().lower()
    prev = None
    while prev != stem:
        prev = stem
        stem = _COPY_SUFFIX_RE.sub("", stem).strip()
    return stem


def is_cloud_unhydrated(filepath):
    """Return True if a Windows file has Offline / RecallOnDataAccess placeholder flags."""
    if os.name != "nt":
        return False
    try:
        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(filepath))
        if attrs == 0xFFFFFFFF:
            return False
        return bool(attrs & (FILE_ATTRIBUTE_OFFLINE | FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS))
    except Exception:
        return False


def compute_dhash(img, hash_size=8):
    """Compute 64-bit difference hash (dHash) on an already-oriented RGB/L image."""
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    arr = np.asarray(gray, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = diff.flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(b)
    return int(val)


def _dct_1d_matrix(n):
    """Orthonormal DCT-II matrix of size n x n."""
    k = np.arange(n)[:, None]
    i = np.arange(n)[None, :]
    mat = np.cos(np.pi * (2 * i + 1) * k / (2.0 * n))
    mat[0, :] *= np.sqrt(1.0 / n)
    mat[1:, :] *= np.sqrt(2.0 / n)
    return mat


_DCT32 = _dct_1d_matrix(32)


def compute_phash(img, hash_size=8, highfreq_factor=4):
    """Compute 64-bit perceptual hash (pHash) via 32x32 2D DCT-II."""
    size = hash_size * highfreq_factor  # 32
    gray = img.convert("L").resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(gray, dtype=np.float64)
    dct_2d = _DCT32 @ arr @ _DCT32.T
    low_freq = dct_2d[:hash_size, :hash_size]
    flat = low_freq.flatten()
    med = np.median(flat[1:])
    bits = flat > med
    val = 0
    for b in bits:
        val = (val << 1) | int(b)
    return int(val)


def hamming_distance(h1, h2):
    return (int(h1) ^ int(h2)).bit_count()


def parse_exif_date(dto_raw):
    """Normalize EXIF date string to 'YYYY-MM-DD HH:MM:SS'."""
    if not dto_raw:
        return ""
    s = str(dto_raw).strip().replace("\x00", "")
    if len(s) >= 10 and s[4] == ":" and s[7] == ":":
        s = s[:4] + "-" + s[5:7] + "-" + s[8:]
    return s[:19]


def date_to_epoch(date_str):
    if not date_str or len(date_str) < 19:
        return None
    try:
        return time.mktime(time.strptime(date_str[:19], "%Y-%m-%d %H:%M:%S"))
    except Exception:
        return None


def extract_quick_exif_and_hashes(image_path):
    """
    Open an image once, extract EXIF/IPTC metadata, dimensions, dHash, and pHash.
    Safely catches unavailable online-only Dropbox placeholder errors.
    Returns (dict, PIL.Image_thumbnail_rgb_or_None).
    """
    info = {
        "path": image_path,
        "filename": os.path.basename(image_path),
        "norm_stem": normalize_filename_stem(image_path),
        "file_size": 0,
        "mtime": 0.0,
        "camera": "",
        "lens": "",
        "date": "",
        "width": 0,
        "height": 0,
        "aspectRatio": 0.0,
        "keywords": [],
        "title": "",
        "caption": "",
        "dhash": 0,
        "phash": 0,
        "online_placeholder": False,
        "error": None,
    }

    try:
        info["file_size"] = os.path.getsize(image_path)
        info["mtime"] = os.path.getmtime(image_path)
    except OSError as e:
        info["online_placeholder"] = is_cloud_unhydrated(image_path)
        info["error"] = repr(e)
        return info, None

    try:
        with open(image_path, "rb") as fp:
            header = fp.read(16)
        if not header:
            info["online_placeholder"] = is_cloud_unhydrated(image_path)
            info["error"] = "Empty file or unhydrated placeholder"
            return info, None

        with Image.open(image_path) as raw_im:
            exif = raw_im.getexif()
            if exif:
                make = str(exif.get(ExifTags.Base.Make, "") or "").strip()
                model = str(exif.get(ExifTags.Base.Model, "") or "").strip()
                if model:
                    brand = make.split()[0] if make else ""
                    if brand and brand.lower() in model.lower():
                        info["camera"] = model
                    elif make:
                        info["camera"] = f"{make} {model}"
                    else:
                        info["camera"] = model
                elif make:
                    info["camera"] = make

                exif_ifd = exif.get_ifd(ExifTags.IFD.Exif) if hasattr(exif, "get_ifd") else {}
                lens = exif_ifd.get(ExifTags.Base.LensModel) or exif_ifd.get(42036)
                if lens:
                    info["lens"] = str(lens).strip().replace("\x00", "")

                dto = (
                    exif_ifd.get(ExifTags.Base.DateTimeOriginal)
                    or exif_ifd.get(ExifTags.Base.DateTimeDigitized)
                    or exif.get(ExifTags.Base.DateTime)
                )
                info["date"] = parse_exif_date(dto)

            try:
                iptc = IptcImagePlugin.getiptcinfo(raw_im)
                if iptc:
                    if (2, 5) in iptc and iptc[(2, 5)]:
                        info["title"] = iptc[(2, 5)].decode("utf-8", errors="ignore").strip()
                    if (2, 120) in iptc and iptc[(2, 120)]:
                        info["caption"] = iptc[(2, 120)].decode("utf-8", errors="ignore").strip()
                    if (2, 25) in iptc and iptc[(2, 25)]:
                        kw = iptc[(2, 25)]
                        if isinstance(kw, list):
                            info["keywords"] = [k.decode("utf-8", errors="ignore").strip() for k in kw if k]
                        elif isinstance(kw, bytes):
                            s = kw.decode("utf-8", errors="ignore").strip()
                            if s:
                                info["keywords"] = [s]
            except Exception:
                pass

            im = ImageOps.exif_transpose(raw_im)
            if im.mode != "RGB":
                im = im.convert("RGB")
            info["width"], info["height"] = im.size
            if im.height > 0:
                info["aspectRatio"] = round(im.width / im.height, 3)

            info["dhash"] = compute_dhash(im)
            info["phash"] = compute_phash(im)

            thumb = im.copy()
            thumb.thumbnail((256, 256), Image.Resampling.BILINEAR)
            return info, thumb

    except OSError as e:
        info["online_placeholder"] = is_cloud_unhydrated(image_path) or getattr(e, "errno", None) == 22
        info["error"] = repr(e)
        return info, None
    except Exception as e:
        info["error"] = repr(e)
        return info, None


# ---------------------------------------------------------------------------
# Site Album & Published Photo Indexing
# ---------------------------------------------------------------------------
def discover_existing_albums():
    """Return sorted list of existing album relative paths under ./public/photos/ (excluding 'featured' & 'miscellaneous')."""
    albums = []
    if not os.path.exists(PUBLIC_PHOTOS_DIR):
        return albums

    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR):
        dirs.sort()
        rel = os.path.relpath(root, PUBLIC_PHOTOS_DIR).replace("\\", "/")
        if rel == ".":
            continue
        master = rel.split("/")[0].lower()
        if master in EXCLUDED_ALBUMS:
            continue
        has_subdirs = any(os.path.isdir(os.path.join(root, d)) for d in dirs)
        has_photos = any(
            os.path.splitext(f)[1].lower() in SUPPORTED_EXTENSIONS for f in files
        )
        if has_photos or not has_subdirs:
            albums.append(rel)
    return sorted(set(albums))


def load_site_photos_records():
    """
    Combine ./src/data/photos.json and ./public/photos/ scan to map every
    published site photo to its source file or _full.webp file for hashing.
    """
    records = []
    seen_paths = set()

    json_by_cat_fname = {}
    if os.path.exists(PHOTOS_JSON_PATH):
        with open(PHOTOS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        for p in data:
            cat = (p.get("category") or "").replace("\\", "/")
            fname = p.get("filename") or ""
            json_by_cat_fname[(cat, fname)] = p

    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR):
        dirs.sort()
        rel_cat = os.path.relpath(root, PUBLIC_PHOTOS_DIR).replace("\\", "/")
        if rel_cat == ".":
            continue

        stems = defaultdict(dict)
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue
            if f.endswith("_thumb.webp"):
                stems[f[:-11]]["thumb"] = os.path.join(root, f)
            elif f.endswith("_full.webp"):
                stems[f[:-10]]["full"] = os.path.join(root, f)
            else:
                stems[os.path.splitext(f)[0]]["source"] = os.path.join(root, f)

        for stem, paths in sorted(stems.items()):
            img_path = paths.get("source") or paths.get("full") or paths.get("thumb")
            if not img_path or img_path in seen_paths:
                continue
            seen_paths.add(img_path)

            fname = os.path.basename(paths.get("source") or img_path)
            jmeta = json_by_cat_fname.get((rel_cat, fname), {})
            records.append({
                "category": rel_cat,
                "filename": fname,
                "norm_stem": normalize_filename_stem(fname),
                "hash_source_path": paths.get("full") or img_path,
                "source_path": img_path,
                "json_meta": jmeta,
            })

    return records


def load_clip_model():
    """Load OpenCLIP ViT-B-32 onto CUDA if available, else CPU."""
    import torch
    import open_clip

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _, preprocess = open_clip.create_model_and_transforms(
        "ViT-B-32", pretrained="laion2b_s34b_b79k"
    )
    model = model.to(device).eval()
    tokenizer = open_clip.get_tokenizer("ViT-B-32")
    return model, preprocess, tokenizer, device


def build_or_load_site_index(site_records, model, preprocess, device):
    """
    Compute (or load from cache) dHash, pHash, EXIF metadata, and CLIP embeddings
    for all already-published website photos.
    """
    import torch

    os.makedirs(CACHE_DIR, exist_ok=True)
    meta_cache_path = os.path.join(CACHE_DIR, "site_index_meta.json")
    emb_cache_path = os.path.join(CACHE_DIR, "site_index_clip.npy")

    cached_meta = {}
    if os.path.exists(meta_cache_path) and os.path.exists(emb_cache_path):
        try:
            with open(meta_cache_path, "r", encoding="utf-8") as f:
                raw_list = json.load(f)
            cached_embs = np.load(emb_cache_path)
            if len(raw_list) == len(cached_embs):
                for idx, item in enumerate(raw_list):
                    cached_meta[item["cache_key"]] = (item, cached_embs[idx])
        except Exception:
            cached_meta = {}

    final_items = []
    final_embs = []
    to_process = []

    for rec in site_records:
        hpath = rec["hash_source_path"]
        stat_sig = f"{rec['category']}|{rec['filename']}|{os.path.getsize(hpath)}|{int(os.path.getmtime(hpath))}"
        if stat_sig in cached_meta:
            c_item, c_emb = cached_meta[stat_sig]
            final_items.append(c_item)
            final_embs.append(c_emb)
        else:
            to_process.append((rec, stat_sig))

    if to_process:
        print(f"Indexing {len(to_process)} website photos (cached: {len(final_items)})...")
        batch_imgs = []
        batch_items = []

        def _worker(item):
            rec, sig = item
            info, thumb = extract_quick_exif_and_hashes(rec["hash_source_path"])
            jmeta = rec["json_meta"]
            entry = {
                "cache_key": sig,
                "category": rec["category"],
                "filename": rec["filename"],
                "norm_stem": rec["norm_stem"],
                "date": jmeta.get("date") or info["date"],
                "camera": jmeta.get("camera") or info["camera"],
                "width": jmeta.get("width") or info["width"],
                "height": jmeta.get("height") or info["height"],
                "aspectRatio": jmeta.get("aspectRatio") or info["aspectRatio"],
                "dhash": info["dhash"],
                "phash": info["phash"],
            }
            return entry, thumb

        with ThreadPoolExecutor(max_workers=min(os.cpu_count() or 4, 12)) as ex:
            for idx, (entry, thumb) in enumerate(ex.map(_worker, to_process), 1):
                if thumb is not None:
                    batch_imgs.append(preprocess(thumb))
                    batch_items.append(entry)
                if len(batch_imgs) >= 64 or (idx == len(to_process) and batch_imgs):
                    with torch.no_grad():
                        inp = torch.stack(batch_imgs).to(device)
                        feats = model.encode_image(inp)
                        feats = feats / feats.norm(dim=-1, keepdim=True)
                        feats_np = feats.cpu().numpy().astype(np.float32)
                    for it, emb in zip(batch_items, feats_np):
                        final_items.append(it)
                        final_embs.append(emb)
                    batch_imgs.clear()
                    batch_items.clear()

        embs_arr = np.vstack(final_embs).astype(np.float32)
        with open(meta_cache_path, "w", encoding="utf-8") as f:
            json.dump(final_items, f)
        np.save(emb_cache_path, embs_arr)
    else:
        print(f"Loaded {len(final_items)} website photos from index cache.")
        embs_arr = np.vstack(final_embs).astype(np.float32)

    return final_items, embs_arr


# ---------------------------------------------------------------------------
# Duplicate Detection Against Website & Within Dropbox
# ---------------------------------------------------------------------------
def build_site_lookup(site_items, site_embs):
    by_stem = defaultdict(list)
    by_day = defaultdict(list)
    for idx, it in enumerate(site_items):
        by_stem[it["norm_stem"]].append(idx)
        day = (it.get("date") or "")[:10]
        if day:
            by_day[day].append(idx)
    return {"by_stem": by_stem, "by_day": by_day, "items": site_items, "embs": site_embs}


def find_site_duplicate(dbx_info, dbx_emb, site_lookup):
    """
    Compare one Dropbox photo against all website photos using:
      - Perceptual hashes (dHash + pHash)
      - Normalized filename stem
      - EXIF timestamp & camera
      - CLIP cosine similarity
    Returns (matched_site_item, reason) or (None, None).
    """
    site_items = site_lookup["items"]
    site_embs = site_lookup["embs"]

    sims = site_embs @ dbx_emb
    top_indices = np.argsort(sims)[::-1][:15]

    cand_indices = set(top_indices.tolist())
    for idx in site_lookup["by_stem"].get(dbx_info["norm_stem"], []):
        cand_indices.add(idx)
    dbx_day = (dbx_info.get("date") or "")[:10]
    if dbx_day:
        for idx in site_lookup["by_day"].get(dbx_day, []):
            cand_indices.add(idx)

    dbx_epoch = date_to_epoch(dbx_info.get("date"))
    dbx_cam = (dbx_info.get("camera") or "").lower().strip()

    best_match = None
    best_reason = None

    for idx in cand_indices:
        sit = site_items[idx]
        d_dist = hamming_distance(dbx_info["dhash"], sit["dhash"])
        p_dist = hamming_distance(dbx_info["phash"], sit["phash"])
        c_sim = float(sims[idx])

        same_stem = dbx_info["norm_stem"] == sit["norm_stem"]
        sit_epoch = date_to_epoch(sit.get("date"))
        same_time = (
            dbx_epoch is not None
            and sit_epoch is not None
            and abs(dbx_epoch - sit_epoch) <= 2.0
        )
        sit_cam = (sit.get("camera") or "").lower().strip()
        same_cam = bool(dbx_cam and sit_cam and (dbx_cam == sit_cam or dbx_cam in sit_cam or sit_cam in dbx_cam))

        ar_diff = abs((dbx_info.get("aspectRatio") or 0) - (sit.get("aspectRatio") or 0))

        # 1. Strong perceptual hash match (handles renames, UUIDs, resizes, recompressions)
        if (d_dist <= 6 and p_dist <= 8) or (d_dist <= 4 and ar_diff <= 0.08) or (p_dist <= 4 and ar_diff <= 0.08):
            return sit, f"perceptual_hash (dhash={d_dist}, phash={p_dist}, clip={c_sim:.3f})"

        # 2. Same capture timestamp + camera + visual confirmation
        if same_time and (same_cam or not dbx_cam or not sit_cam):
            if same_stem:
                return sit, f"exif_timestamp+filename (date={sit['date']}, dhash={d_dist}, phash={p_dist})"
            if d_dist <= 14 or p_dist <= 14 or c_sim >= 0.91:
                return sit, f"exif_timestamp+visual (date={sit['date']}, dhash={d_dist}, phash={p_dist}, clip={c_sim:.3f})"

        # 3. Same normalized filename + strong visual confirmation
        if same_stem and ((d_dist <= 12 and p_dist <= 14) or c_sim >= 0.94):
            return sit, f"filename+visual (dhash={d_dist}, phash={p_dist}, clip={c_sim:.3f})"

        # 4. Very high CLIP similarity + moderate hash or same day (catches cropped/re-edited versions)
        if c_sim >= 0.975 and (d_dist <= 16 or p_dist <= 16 or (dbx_day and dbx_day == (sit.get("date") or "")[:10])):
            best_match = sit
            best_reason = f"clip+context (clip={c_sim:.3f}, dhash={d_dist}, phash={p_dist})"

    return best_match, best_reason


# ---------------------------------------------------------------------------
# Album Classifier for Unmatched Photos -> Existing Albums or miscellaneous/
# ---------------------------------------------------------------------------
def build_album_classifier(albums, site_items, site_embs, model, tokenizer, device):
    """Build CLIP visual prototypes, album & outlier text embeddings, and shoot-date priors."""
    import torch

    album_photo_indices = defaultdict(list)
    day_album_counts = defaultdict(Counter)

    for idx, it in enumerate(site_items):
        cat = it["category"]
        if cat in albums:
            album_photo_indices[cat].append(idx)
            day = (it.get("date") or "")[:10]
            if day:
                day_album_counts[day][cat] += 1

    text_embeds = {}
    with torch.no_grad():
        for alb in albums:
            prompts = ALBUM_TEXT_PROMPTS.get(alb, [f"a photograph for the {alb.replace('/', ' ')} album"])
            toks = tokenizer(prompts).to(device)
            feats = model.encode_text(toks)
            feats = feats / feats.norm(dim=-1, keepdim=True)
            mean_f = feats.mean(dim=0)
            mean_f = mean_f / mean_f.norm()
            text_embeds[alb] = mean_f.cpu().numpy().astype(np.float32)

        out_toks = tokenizer(OUTLIER_PROMPTS).to(device)
        out_feats = model.encode_text(out_toks)
        out_feats = out_feats / out_feats.norm(dim=-1, keepdim=True)
        outlier_embeds = out_feats.cpu().numpy().astype(np.float32)

    return {
        "albums": albums,
        "album_photo_indices": album_photo_indices,
        "day_album_counts": day_album_counts,
        "text_embeds": text_embeds,
        "outlier_embeds": outlier_embeds,
        "site_embs": site_embs,
    }


def classify_unmatched_batch(unmatched_pool, classifier):
    """
    Evaluate all unmatched Dropbox photos in batch against existing website albums,
    incorporating outlier prompts and shoot-day coherency.
    Returns list of (inf, assigned_album_or_None, confidence_score, top3, reason).
    Outliers / ambiguous subjects return None -> routed to miscellaneous/.
    """
    if not unmatched_pool:
        return []

    albums = classifier["albums"]
    site_embs = classifier["site_embs"]
    album_indices = classifier["album_photo_indices"]
    text_embeds = classifier["text_embeds"]
    outlier_embeds = classifier["outlier_embeds"]
    day_counts = classifier["day_album_counts"]

    alb_mat = np.vstack([text_embeds[a] for a in albums])
    unm_embs = np.vstack([emb for _, emb in unmatched_pool])

    sim_site = unm_embs @ site_embs.T       # (N, M_site)
    sim_txt = unm_embs @ alb_mat.T          # (N, 23)
    sim_out = unm_embs @ outlier_embeds.T   # (N, 6)

    # First pass: compute raw per-photo candidates and detect coherent shoot-day themes
    pass1 = []
    day_votes = defaultdict(Counter)
    day_total_unm = Counter()

    for i, (inf, _) in enumerate(unmatched_pool):
        d = (inf.get("date") or "")[:10]
        if d:
            day_total_unm[d] += 1
        dh = day_counts.get(d, Counter())
        dtot = sum(dh.values())

        meta_text = " ".join(
            [inf.get("title", ""), inf.get("caption", ""), " ".join(inf.get("keywords", []))]
        ).lower().strip()

        out_max = float(sim_out[i].max())
        txt_row = sim_txt[i]

        cands = []
        for ai, alb in enumerate(albums):
            idxs = album_indices.get(alb, [])
            if idxs:
                top_k = np.sort(sim_site[i, idxs])[::-1][:min(5, len(idxs))]
                knn = float(np.mean(top_k))
                max_nn = float(top_k[0])
            else:
                knn = 0.0
                max_nn = 0.0

            txt_s = float(txt_row[ai])
            txt_scaled = float(np.clip((txt_s - 0.14) / 0.16, 0.0, 1.0))

            date_bonus = 0.0
            if dtot >= 3:
                frac = dh.get(alb, 0) / dtot
                if frac >= 0.5:
                    date_bonus = 0.045 * frac
                elif dh.get(alb, 0) >= 2:
                    date_bonus = 0.02

            kw_bonus = 0.0
            if meta_text:
                alb_words = [w for w in re.split(r"[/ _&]+", alb.lower()) if len(w) > 2]
                if any(w in meta_text for w in alb_words):
                    kw_bonus = 0.03

            score = (0.65 * knn) + (0.35 * txt_scaled) + date_bonus + kw_bonus
            cands.append({
                "album": alb,
                "score": round(score, 4),
                "knn": round(knn, 4),
                "max_nn": round(max_nn, 4),
                "txt": round(txt_s, 4),
                "txt_scaled": round(txt_scaled, 4),
                "date_bonus": round(date_bonus, 4),
            })

        cands.sort(key=lambda x: x["score"], reverse=True)
        top1 = cands[0]
        # Track strong shoot-day votes when not beaten by an outlier prompt
        if d and out_max <= top1["txt"] + 0.01 and top1["score"] >= 0.58:
            day_votes[d][top1["album"]] += 1

        pass1.append((inf, cands, out_max, d))

    # Identify coherent multi-photo shoots (e.g., corporate event day or oil_slicks session)
    coherent_day_album = {}
    for d, votes in day_votes.items():
        tot_day = day_total_unm[d]
        if tot_day >= 15 and votes:
            best_alb, best_cnt = votes.most_common(1)[0]
            # Only apply shoot-day coherence if >= 65% of the day's shots clearly vote for that album
            if best_cnt / tot_day >= 0.65 and best_alb in {"events/corporate", "oil_slicks", "portraits"}:
                coherent_day_album[d] = best_alb

    # Second pass: apply final gating & route outliers/ambiguous photos to miscellaneous/
    results = []
    for inf, cands, out_max, d in pass1:
        cohort_alb = coherent_day_album.get(d)
        if cohort_alb:
            for c in cands:
                if c["album"] == cohort_alb:
                    c["score"] = round(c["score"] + 0.04, 4)
                    c["date_bonus"] = round(c["date_bonus"] + 0.04, 4)
            cands.sort(key=lambda x: x["score"], reverse=True)

        top1 = cands[0]
        top2 = cands[1] if len(cands) > 1 else {"album": "", "score": 0.0, "txt": 0.0}
        margin = top1["score"] - top2["score"]

        # 1. Outlier prompt check (cyclists, food, indoor pets, bare foliage, screenshots, casual snapshots)
        if out_max > top1["txt"] + 0.01 and top1["max_nn"] < 0.78:
            results.append((
                inf, None, top1["score"], cands[:3],
                f"outlier_subject (out_txt={out_max:.3f} > {top1['album']}:{top1['txt']:.3f})"
            ))
            continue

        # 2. Zoo vs Wildlife distinction
        pair = {top1["album"], top2["album"]}
        zoo_wild_ambiguous = (
            ("wildlife/birds" in pair and "zoo animals/avians" in pair)
            or ("wildlife/mammals" in pair and "zoo animals/mammalian" in pair)
        )
        if zoo_wild_ambiguous and top1["date_bonus"] == 0 and margin < 0.055:
            results.append((
                inf, None, top1["score"], cands[:3],
                f"ambiguous_zoo_vs_wildlife (top1={top1['album']}:{top1['score']}, top2={top2['album']}:{top2['score']})"
            ))
            continue

        # 3. People / Event distinction unless clear margin or shoot-day coherence
        event_portrait_ambiguous = (
            len(pair & {"portraits", "events/weddings", "events/corporate"}) == 2
            and top1["date_bonus"] == 0
            and margin < 0.03
        )
        if event_portrait_ambiguous:
            results.append((
                inf, None, top1["score"], cands[:3],
                f"ambiguous_people_event (top1={top1['album']}:{top1['score']}, top2={top2['album']}:{top2['score']})"
            ))
            continue

        # 4. Studio/Headshot Portrait match (when text semantics clearly identify portraits despite different backdrop vs concert portraits)
        txt_margin = top1["txt"] - max((c["txt"] for c in cands[1:]), default=0.0)
        is_studio_portrait = (
            top1["album"] == "portraits"
            and top1["txt"] >= 0.23
            and txt_margin >= 0.03
            and out_max < top1["txt"] - 0.015
            and top1["knn"] >= 0.45
        )

        # 5. General clear album fit thresholds
        is_clear_match = (
            (top1["score"] >= 0.615 and top1["knn"] >= 0.57 and top1["txt"] >= 0.19 and margin >= 0.015)
            or (top1["max_nn"] >= 0.78 and top1["knn"] >= 0.71 and margin >= 0.012)
            or is_studio_portrait
        )

        if not is_clear_match:
            results.append((
                inf, None, top1["score"], cands[:3],
                f"outlier_or_ambiguous (top1={top1['album']}:{top1['score']}, knn={top1['knn']}, txt={top1['txt']}, margin={margin:.4f})"
            ))
            continue

        results.append((
            inf, top1["album"], top1["score"], cands[:3],
            f"matched (score={top1['score']}, knn={top1['knn']}, max_nn={top1['max_nn']}, txt={top1['txt']}, margin={margin:.4f})"
        ))

    return results


def safe_copy_no_overwrite(src_path, dest_dir):
    """Copy src_path into dest_dir without ever overwriting an existing file."""
    os.makedirs(dest_dir, exist_ok=True)
    base = os.path.basename(src_path)
    stem, ext = os.path.splitext(base)
    dest_path = os.path.join(dest_dir, base)
    counter = 1
    while os.path.exists(dest_path):
        dest_path = os.path.join(dest_dir, f"{stem}_new{counter}{ext}")
        counter += 1
    shutil.copy2(src_path, dest_path)
    return dest_path


def promote_staging_to_public(staging_dir=STAGING_ROOT_DIR):
    """
    Move reviewed photos from ./dropbox_staging/<album>/ (and miscellaneous/)
    into ./public/photos/<album>/ without overwriting any existing published files.
    """
    if not os.path.exists(staging_dir):
        print(f"No staging directory found at {staging_dir}; skipping promotion.")
        return 0

    moved = 0
    for root, dirs, files in os.walk(staging_dir):
        dirs.sort()
        rel = os.path.relpath(root, staging_dir).replace("\\", "/")
        if rel == ".":
            continue
        for f in sorted(files):
            if os.path.splitext(f)[1].lower() not in SUPPORTED_EXTENSIONS:
                continue
            src_path = os.path.join(root, f)
            dest_dir = os.path.join(PUBLIC_PHOTOS_DIR, *rel.split("/"))
            os.makedirs(dest_dir, exist_ok=True)
            stem, ext = os.path.splitext(f)
            dest_path = os.path.join(dest_dir, f)
            counter = 1
            while os.path.exists(dest_path):
                dest_path = os.path.join(dest_dir, f"{stem}_new{counter}{ext}")
                counter += 1
            shutil.move(src_path, dest_path)
            moved += 1

    for root, dirs, files in os.walk(staging_dir, topdown=False):
        if not os.listdir(root):
            try:
                os.rmdir(root)
            except OSError:
                pass

    print(f"Promoted {moved} reviewed photos from {staging_dir} into {PUBLIC_PHOTOS_DIR}.")
    return moved


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Match and stage Dropbox photos into Fill The Frame albums or miscellaneous/.")
    parser.add_argument("--source", default=DROPBOX_SOURCE_DIR, help="Dropbox source directory (read-only)")
    parser.add_argument("--staging-dir", default=STAGING_ROOT_DIR, help="Staging root for matched albums and miscellaneous/")
    parser.add_argument("--dry-run", action="store_true", help="Analyze and report without copying files")
    parser.add_argument("--limit", type=int, default=0, help="Optional max Dropbox files to process (for testing)")
    parser.add_argument("--build-site-cache", action="store_true", help="Only build/verify the website photo index cache and exit")
    parser.add_argument("--promote-staging", action="store_true", help="Move reviewed staged photos into ./public/photos/ and exit")
    args = parser.parse_args()

    if args.promote_staging:
        promote_staging_to_public(args.staging_dir)
        return

    source_dir = args.source
    staging_root = args.staging_dir
    misc_dir = os.path.join(staging_root, MISC_FOLDER_NAME)

    print("=" * 72)
    print("Fill The Frame Photography - Dropbox Photo Matcher & Staging Pipeline")
    print("=" * 72)
    print(f"Dropbox source (read-only): {source_dir}")
    print(f"Website albums root:        {PUBLIC_PHOTOS_DIR}")
    print(f"Staging folder root:        {staging_root}")
    print(f"Miscellaneous staging dir:  {misc_dir}")
    if args.dry_run:
        print("Mode:                       DRY RUN (no files will be copied)")
    print()

    albums = discover_existing_albums()
    site_records = load_site_photos_records()
    print(f"Discovered {len(albums)} existing target albums (excluding 'featured' & 'miscellaneous'):")
    for alb in albums:
        count = sum(1 for r in site_records if r["category"] == alb)
        print(f"  - {alb}: {count} published photos")
    print(f"Total published photos across all folders (incl. featured): {len(site_records)}\n")

    if args.build_site_cache:
        print("Loading CLIP ViT-B-32 model...")
        model, preprocess, tokenizer, device = load_clip_model()
        print(f"CLIP model ready on {device}.")
        site_items, site_embs = build_or_load_site_index(site_records, model, preprocess, device)
        print(f"Site cache ready: {len(site_items)} photos, embeddings shape={site_embs.shape}")
        return

    if not os.path.exists(source_dir):
        print(f"ERROR: Dropbox source directory does not exist: {source_dir}")
        sys.exit(1)

    dbx_files = []
    for root, dirs, files in os.walk(source_dir):
        dirs.sort()
        for f in sorted(files):
            if os.path.splitext(f)[1].lower() in SUPPORTED_EXTENSIONS:
                dbx_files.append(os.path.join(root, f))

    if args.limit > 0:
        dbx_files = dbx_files[: args.limit]

    total_scanned = len(dbx_files)
    print(f"Total image files found in Dropbox source: {total_scanned}")
    if total_scanned == 0:
        print("Nothing to process.")
        return

    print("\nLoading CLIP ViT-B-32 model...")
    model, preprocess, tokenizer, device = load_clip_model()
    print(f"CLIP model ready on {device}.")

    site_items, site_embs = build_or_load_site_index(site_records, model, preprocess, device)
    site_lookup = build_site_lookup(site_items, site_embs)
    classifier = build_album_classifier(albums, site_items, site_embs, model, tokenizer, device)

    print(f"\nScanning and hashing {total_scanned} Dropbox photos...")
    dbx_records = []
    online_only_skipped = []
    other_unreadable_skipped = []

    import torch

    batch_tensors = []
    batch_infos = []

    with ThreadPoolExecutor(max_workers=min(os.cpu_count() or 4, 12)) as ex:
        for idx, (info, thumb) in enumerate(ex.map(extract_quick_exif_and_hashes, dbx_files), 1):
            if info["error"] or thumb is None:
                if info["online_placeholder"]:
                    online_only_skipped.append({"path": info["path"], "error": info["error"]})
                else:
                    other_unreadable_skipped.append({"path": info["path"], "error": info["error"]})
            else:
                batch_tensors.append(preprocess(thumb))
                batch_infos.append(info)

            if len(batch_tensors) >= 64 or (idx == total_scanned and batch_tensors):
                with torch.no_grad():
                    inp = torch.stack(batch_tensors).to(device)
                    feats = model.encode_image(inp)
                    feats = feats / feats.norm(dim=-1, keepdim=True)
                    feats_np = feats.cpu().numpy().astype(np.float32)
                for inf, emb in zip(batch_infos, feats_np):
                    dbx_records.append((inf, emb))
                batch_tensors.clear()
                batch_infos.clear()

            if idx % 250 == 0 or idx == total_scanned:
                print(f"  Hashed & embedded: {idx}/{total_scanned} ({idx / total_scanned * 100:.1f}%)")

    print("\nComparing readable Dropbox photos against published website catalog...")
    skipped_site_matches = []
    skipped_internal_dups = []
    unmatched_pool = []

    accepted_embs = []
    accepted_infos = []

    for inf, emb in dbx_records:
        sit, reason = find_site_duplicate(inf, emb, site_lookup)
        if sit is not None:
            skipped_site_matches.append({
                "dropbox_file": inf["path"],
                "matched_site_category": sit["category"],
                "matched_site_file": sit["filename"],
                "reason": reason,
            })
            continue

        is_internal_dup = False
        if accepted_embs:
            acc_mat = np.vstack(accepted_embs)
            sims = acc_mat @ emb
            max_idx = int(np.argmax(sims))
            max_sim = float(sims[max_idx])
            if max_sim >= 0.96:
                ref = accepted_infos[max_idx]
                dd = hamming_distance(inf["dhash"], ref["dhash"])
                pd = hamming_distance(inf["phash"], ref["phash"])
                if (dd <= 6 and pd <= 8) or (inf["date"] and inf["date"] == ref["date"] and (dd <= 12 or max_sim >= 0.98)):
                    skipped_internal_dups.append({
                        "dropbox_file": inf["path"],
                        "duplicate_of": ref["path"],
                        "reason": f"internal_dropbox_dup (dhash={dd}, phash={pd}, clip={max_sim:.3f})",
                    })
                    is_internal_dup = True

        if not is_internal_dup:
            accepted_infos.append(inf)
            accepted_embs.append(emb)
            unmatched_pool.append((inf, emb))

    print(f"  - Online-only placeholders skipped:            {len(online_only_skipped)}")
    print(f"  - Other unreadable files skipped:              {len(other_unreadable_skipped)}")
    print(f"  - Already-published on site (skipped):         {len(skipped_site_matches)}")
    print(f"  - Redundant duplicates in Dropbox (skipped):   {len(skipped_internal_dups)}")
    print(f"  - Unique new photos to categorize:             {len(unmatched_pool)}")

    if not args.dry_run and os.path.exists(staging_root):
        shutil.rmtree(staging_root)

    print("\nCategorizing unmatched new photos into existing albums or miscellaneous/...")
    classified = classify_unmatched_batch(unmatched_pool, classifier)
    assigned_per_album = defaultdict(list)
    misc_list = []

    for inf, album, score, top3, reason in classified:
        if album is not None:
            dest_dir = os.path.join(staging_root, *album.split("/"))
            dest_path = os.path.join(dest_dir, inf["filename"])
            if not args.dry_run:
                dest_path = safe_copy_no_overwrite(inf["path"], dest_dir)
            assigned_per_album[album].append({
                "source": inf["path"],
                "destination": dest_path,
                "date": inf["date"],
                "camera": inf["camera"],
                "score": score,
                "reason": reason,
                "top3": top3,
            })
        else:
            dest_path = os.path.join(misc_dir, inf["filename"])
            if not args.dry_run:
                dest_path = safe_copy_no_overwrite(inf["path"], misc_dir)
            misc_list.append({
                "source": inf["path"],
                "destination": dest_path,
                "date": inf["date"],
                "camera": inf["camera"],
                "score": score,
                "reason": reason,
                "top3": top3,
            })

    total_assigned = sum(len(v) for v in assigned_per_album.values())

    report = {
        "source_dir": source_dir,
        "staging_root": staging_root,
        "misc_dir": misc_dir,
        "dry_run": args.dry_run,
        "summary": {
            "total_files_scanned": total_scanned,
            "online_only_placeholders_skipped": len(online_only_skipped),
            "other_unreadable_skipped": len(other_unreadable_skipped),
            "skipped_already_published": len(skipped_site_matches),
            "skipped_internal_dropbox_duplicates": len(skipped_internal_dups),
            "total_new_matched_to_existing_albums": total_assigned,
            "total_new_placed_in_miscellaneous": len(misc_list),
        },
        "assigned_per_album_counts": {alb: len(assigned_per_album[alb]) for alb in sorted(assigned_per_album)},
        "assigned_details": dict(assigned_per_album),
        "miscellaneous_details": misc_list,
        "skipped_site_matches": skipped_site_matches,
        "skipped_internal_dups": skipped_internal_dups,
        "online_only_placeholders": online_only_skipped,
        "other_unreadable_details": other_unreadable_skipped,
    }

    with open(REPORT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    md_lines = [
        "# Dropbox Photo Match & Staging Report",
        "",
        f"- **Source Folder (Read-Only):** `{source_dir}`",
        f"- **Staging Folder Root:** `{staging_root}`",
        f"- **Miscellaneous Folder:** `{misc_dir}`",
        f"- **Dry Run:** `{args.dry_run}`",
        "",
        "## Summary",
        f"- **Total files scanned:** {total_scanned}",
        f"- **Online-only placeholders skipped:** {len(online_only_skipped)}",
        f"- **Other unreadable files skipped:** {len(other_unreadable_skipped)}",
        f"- **Already-published photos skipped:** {len(skipped_site_matches)}",
        f"- **Redundant duplicates within Dropbox skipped:** {len(skipped_internal_dups)}",
        f"- **New photos placed into existing albums:** {total_assigned}",
        f"- **New photos placed into `miscellaneous/`:** {len(misc_list)}",
        "",
        "## New Photos Staged Per Existing Album",
    ]
    for alb in sorted(assigned_per_album):
        md_lines.append(f"- `{alb}`: **{len(assigned_per_album[alb])}** new photos")
    if not assigned_per_album:
        md_lines.append("- *(none)*")

    md_lines.extend(["", "## Staged Files Per Existing Album (Review Before Update_Website.bat)"])
    for alb in sorted(assigned_per_album):
        md_lines.append(f"### `{alb}` ({len(assigned_per_album[alb])})")
        for item in assigned_per_album[alb][:50]:
            md_lines.append(
                f"- `{os.path.basename(item['destination'])}` (from `{os.path.basename(item['source'])}`, date: `{item['date'] or 'n/a'}`, {item['reason']})"
            )
        if len(assigned_per_album[alb]) > 50:
            md_lines.append(f"- ... and {len(assigned_per_album[alb]) - 50} more (see `dropbox_match_report.json`)")

    md_lines.extend(["", f"## Miscellaneous (`{len(misc_list)}` files)"])
    for item in misc_list[:100]:
        t3 = ", ".join(f"{c['album']} ({c['score']})" for c in item["top3"])
        md_lines.append(
            f"- `{os.path.basename(item['destination'])}` — {item['reason']} | top candidates: {t3}"
        )
    if len(misc_list) > 100:
        md_lines.append(f"- ... and {len(misc_list) - 100} more (see `dropbox_match_report.json`)")

    with open(REPORT_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print("\n" + "=" * 72)
    print("MATCH & STAGING SUMMARY REPORT")
    print("=" * 72)
    print(f"Total files scanned in Dropbox:           {total_scanned}")
    print(f"Online-only placeholders skipped:         {len(online_only_skipped)}")
    print(f"Other unreadable files skipped:           {len(other_unreadable_skipped)}")
    print(f"Already-published photos skipped:         {len(skipped_site_matches)}")
    print(f"Duplicates within Dropbox skipped:        {len(skipped_internal_dups)}")
    print(f"New photos placed into existing albums:   {total_assigned}")
    for alb in sorted(assigned_per_album):
        print(f"  - {alb}: {len(assigned_per_album[alb])}")
    print(f"New photos placed into miscellaneous/:    {len(misc_list)}")
    print(f"\nFull reports written to:\n  - {REPORT_MD_PATH}\n  - {REPORT_JSON_PATH}")
    print("=" * 72)


if __name__ == "__main__":
    main()
