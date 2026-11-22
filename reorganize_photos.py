"""
Fill The Frame - Reorganize Photos Pipeline
Re-classifies all 1,204 photos into expanded categories, taxonomy, and biomes:
  - wildlife/birds
  - wildlife/mammals
  - wildlife/insects
  - wildlife/reptiles
  - landscapes/arctic
  - landscapes/forest
  - landscapes/desert
  - landscapes/coastal
  - landscapes/mountains
  - automobiles
  - portraits
  - architecture
  - oil_slicks
  - flowers
  - misc (uncertain / low-margin)
  - featured (empty hero directory)

Moves each photo and its pre-generated WebP files into the new structure,
then runs sync_photos to update photos.json with the new categories and URL paths.
"""

import os
import sys
import shutil
import time
import functools

print = functools.partial(print, flush=True)

import torch
from PIL import Image
import open_clip

# Disable decompression bomb limits
Image.MAX_IMAGE_PIXELS = None

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
PUBLIC_PHOTOS_DIR = os.path.join(WORKSPACE_ROOT, "public", "photos")

CATEGORIES = {
    "wildlife/birds": [
        "a wildlife photo of a bird, songbird, waterfowl, duck, goose, eagle, hawk, owl, heron, avian wildlife",
        "a bird perched on a tree branch, flying bird, raptor or waterfowl in nature",
        "ornithology, wild bird photography"
    ],
    "wildlife/mammals": [
        "a wildlife photo of a mammal, deer, elk, bear, fox, wolf, coyote, squirrel, chipmunk, moose, mammal",
        "wild mammals in nature, wildlife photography of four-legged animals",
        "a wild mammal in its natural habitat"
    ],
    "wildlife/insects": [
        "a macro photo of an insect, bug, butterfly, bee, dragonfly, spider, beetle, caterpillar, moth",
        "insect macro photography in nature",
        "close-up of an insect or arachnid on a leaf or flower"
    ],
    "wildlife/reptiles": [
        "a photo of a reptile or amphibian, snake, turtle, tortoise, lizard, gecko, alligator, frog, toad",
        "reptile and amphibian wildlife photography"
    ],
    "automobiles": [
        "a photo of a car, automobile, truck, sports car, vintage car, race car, vehicle",
        "automotive photography, cars on the street or road",
        "a motor vehicle, automobile detail, sports car or classic automobile"
    ],
    "portraits": [
        "a portrait photograph of a person, human face, headshot, close up face",
        "portrait photography of a person, model posing, man, woman, or child",
        "a personal portrait of an individual human"
    ],
    "landscapes/arctic": [
        "a landscape photo of snow, ice, winter frost, frozen lake, glacier, snowy mountains, arctic tundra",
        "snowy winter landscape photography, icy cold winter scenery",
        "frozen arctic landscape covered in white snow and ice"
    ],
    "landscapes/forest": [
        "a landscape photo of a forest, woodlands, lush green trees, pine forest, grove, rainforest",
        "woodland landscape photography, forest scenery with dense trees",
        "a scenic view inside a forest or woods with tall trees"
    ],
    "landscapes/desert": [
        "a landscape photo of a desert, sand dunes, arid sandstone canyons, dry rock formations, badlands",
        "desert landscape photography, arid barren canyon or dunes",
        "red rock desert landscape, dry arid wilderness"
    ],
    "landscapes/coastal": [
        "a landscape photo of an ocean, sea, beach, rocky coastline, waves, lake, river, waterfall",
        "coastal waterscape photography, scenic ocean shore or river landscape",
        "seashore, coastal cliffs, lake or river natural landscape"
    ],
    "landscapes/mountains": [
        "a landscape photo of alpine mountains, mountain range, rocky mountain peaks, high altitude summit",
        "mountain landscape photography, majestic mountain vista",
        "dramatic mountain peaks and rocky valleys"
    ],
    "architecture": [
        "a photo of architecture, building exterior, modern skyscraper, historic church, house, bridge",
        "architectural photography, buildings, city structures, interior or exterior architecture",
        "urban architecture, bridge or structural building design"
    ],
    "oil_slicks": [
        "a photo of an oil slick, colorful rainbow iridescent film on water, petrol sheen reflection",
        "iridescent oil slick on water puddle or wet asphalt, colorful chromatic oil pattern",
        "rainbow colored oil sheen floating on water surface, interference colors"
    ],
    "flowers": [
        "a close-up photo of a flower, blossoms, flower petals, floral bloom, botanical flower",
        "floral photography, close up of a flower, rose, lily, daisy, orchid, or wildflower blossom",
        "blooming flower in nature or garden"
    ]
}

TARGET_KEYS = list(CATEGORIES.keys())


def setup_target_directories():
    """Ensure all target folders exist."""
    print("Setting up target directory structure...")
    for cat in TARGET_KEYS:
        target_path = os.path.join(PUBLIC_PHOTOS_DIR, cat.replace("/", os.sep))
        os.makedirs(target_path, exist_ok=True)

    os.makedirs(os.path.join(PUBLIC_PHOTOS_DIR, "misc"), exist_ok=True)
    os.makedirs(os.path.join(PUBLIC_PHOTOS_DIR, "featured"), exist_ok=True)


def collect_all_photos():
    """Collect all original source images currently in public/photos."""
    photos = []
    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR):
        for f in files:
            if not f.endswith("_thumb.webp") and not f.endswith("_full.webp") and f.lower().endswith((".jpg", ".jpeg", ".png")):
                photos.append(os.path.join(root, f))
    return sorted(photos)


def classify_all_photos(photo_paths):
    """Run GPU-accelerated CLIP zero-shot classification."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"\nLoading CLIP model onto {device}...")
    t0 = time.time()
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    model = model.to(device).eval()
    tokenizer = open_clip.get_tokenizer("ViT-B-32")
    print(f"Model loaded in {time.time() - t0:.2f}s.")

    # Encode prompt ensembles
    text_embeds = {}
    with torch.no_grad():
        for cat in TARGET_KEYS:
            p_list = CATEGORIES[cat]
            toks = tokenizer(p_list).to(device)
            feats = model.encode_text(toks)
            feats /= feats.norm(dim=-1, keepdim=True)
            mean_feat = feats.mean(dim=0, keepdim=True)
            mean_feat /= mean_feat.norm(dim=-1, keepdim=True)
            text_embeds[cat] = mean_feat

    logit_scale = model.logit_scale.exp().item()

    classifications = {}
    batch_size = 32
    total = len(photo_paths)
    print(f"\nClassifying {total} photos in batches of {batch_size}...")
    classify_start = time.time()

    for i in range(0, total, batch_size):
        batch = photo_paths[i:i + batch_size]
        tensors = []
        valid_paths = []

        for p in batch:
            try:
                with Image.open(p) as im:
                    im.draft("RGB", (384, 384))
                    im = im.convert("RGB")
                    tensors.append(preprocess(im))
                    valid_paths.append(p)
            except Exception as e:
                print(f"Warning: could not process {p}: {e}")
                classifications[p] = "misc"

        if tensors:
            batch_t = torch.stack(tensors).to(device)
            with torch.no_grad():
                ifeats = model.encode_image(batch_t)
                ifeats /= ifeats.norm(dim=-1, keepdim=True)

                for idx, p in enumerate(valid_paths):
                    feat = ifeats[idx:idx + 1]
                    sims = {c: (feat @ text_embeds[c].T).item() for c in TARGET_KEYS}
                    logits = torch.tensor([sims[c] for c in TARGET_KEYS]) * logit_scale
                    probs = torch.softmax(logits, dim=0).tolist()
                    prob_dict = {c: probs[k] for k, c in enumerate(TARGET_KEYS)}

                    sorted_probs = sorted(prob_dict.items(), key=lambda x: x[1], reverse=True)
                    top1_cat, top1_prob = sorted_probs[0]
                    top2_cat, top2_prob = sorted_probs[1]

                    # Confidence & margin check for uncertainty
                    if top1_prob < 0.40 or (top1_prob - top2_prob) < 0.10:
                        final_cat = "misc"
                    else:
                        final_cat = top1_cat

                    classifications[p] = final_cat

        done = min(i + batch_size, total)
        if done % 160 == 0 or done == total:
            rate = done / (time.time() - classify_start)
            print(f"  Classification: {done}/{total} photos ({rate:.1f} photos/sec)")

    print(f"Classification completed in {time.time() - classify_start:.2f}s.")
    return classifications


def move_files_to_new_categories(classifications):
    """Move each photo and its associated WebP files to the new category folder."""
    print("\nMoving files to new taxonomy and biome category folders...")
    moved_counts = {}

    for src_path, target_cat in classifications.items():
        src_dir = os.path.dirname(src_path)
        fname = os.path.basename(src_path)
        stem = os.path.splitext(fname)[0]

        target_dir = os.path.join(PUBLIC_PHOTOS_DIR, target_cat.replace("/", os.sep))
        os.makedirs(target_dir, exist_ok=True)

        target_path = os.path.join(target_dir, fname)

        # Only move if not already in target directory
        if os.path.abspath(src_path) != os.path.abspath(target_path):
            shutil.move(src_path, target_path)

        # Also move matching WebP files if present
        for suffix in ["_thumb.webp", "_full.webp"]:
            webp_name = f"{stem}{suffix}"
            src_webp = os.path.join(src_dir, webp_name)
            target_webp = os.path.join(target_dir, webp_name)
            if os.path.exists(src_webp) and os.path.abspath(src_webp) != os.path.abspath(target_webp):
                shutil.move(src_webp, target_webp)

        moved_counts[target_cat] = moved_counts.get(target_cat, 0) + 1

    print("\nReorganization breakdown:")
    for cat in sorted(moved_counts.keys()):
        print(f"  - {cat}: {moved_counts[cat]} photos")

    # Clean up empty old directories (if any)
    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR, topdown=False):
        # Don't delete featured
        if os.path.basename(root) == "featured":
            continue
        if not os.listdir(root):
            try:
                os.rmdir(root)
            except Exception:
                pass


def main():
    start_time = time.time()
    print("=" * 60)
    print("FILL THE FRAME - COMPREHENSIVE PHOTO REORGANIZATION")
    print("=" * 60)

    # Step 1: Set up directories
    setup_target_directories()

    # Step 2: Collect all photos
    photos = collect_all_photos()
    print(f"Found {len(photos)} photos to reorganize.")
    if not photos:
        print("No photos found.")
        return

    # Step 3: Classify
    classifications = classify_all_photos(photos)

    # Step 4: Move files (original + webps)
    move_files_to_new_categories(classifications)

    # Step 5: Run sync_photos to update photos.json
    print("\n" + "=" * 60)
    print("UPDATING PHOTOS.JSON & VERIFYING WEBPS")
    print("=" * 60)
    from sync_photos import sync_all_photos
    sync_all_photos(verbose=True)

    elapsed = time.time() - start_time
    print("\n" + "=" * 60)
    print(f"REORGANIZATION FINISHED IN {elapsed:.1f}s ({elapsed/60:.2f} minutes)!")
    print("=" * 60)


if __name__ == "__main__":
    main()
