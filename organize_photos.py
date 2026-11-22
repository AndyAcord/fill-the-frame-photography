"""
Fill The Frame - Photo Import & Classification Pipeline
Classifies exported photos from ./incoming-export into theme folders:
  - ./public/photos/landscapes
  - ./public/photos/wildlife
  - ./public/photos/portraits
  - ./public/photos/misc (for uncertain shots or manual curation)
  - ./public/photos/featured (empty directory ready for hero shots)

Generates web-optimized WebP files (_thumb.webp and _full.webp)
and extracts EXIF/IPTC metadata into ./src/data/photos.json.
"""

import os
import sys
import shutil
import time
import functools

# Auto-flush all prints
print = functools.partial(print, flush=True)

import torch
from PIL import Image
import open_clip

# Disable decompression bomb checks for large panorama / super-resolution images
Image.MAX_IMAGE_PIXELS = None

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
INCOMING_DIR = os.path.join(WORKSPACE_ROOT, "incoming-export")
PUBLIC_PHOTOS_DIR = os.path.join(WORKSPACE_ROOT, "public", "photos")
DATA_DIR = os.path.join(WORKSPACE_ROOT, "src", "data")
PHOTOS_JSON_PATH = os.path.join(DATA_DIR, "photos.json")

THEMES = ["landscapes", "wildlife", "portraits", "misc"]
TARGET_THEMES = ["landscapes", "wildlife", "portraits"]

# Detailed ensembled prompts for zero-shot vision-language classification
PROMPTS = {
    "landscapes": [
        "a landscape photograph of mountains, valley, lake, river, ocean, beach, forest, or waterfall",
        "landscape photography of scenic outdoor nature vista, sunrise, sunset, or cloudy sky",
        "panoramic scenic landscape scenery with no prominent people or wild animals",
        "scenic nature view, open countryside, landscape vista",
        "outdoor scenery of trees, mountains, fields, desert, or coast"
    ],
    "wildlife": [
        "wildlife photography of an animal, mammal, bird, reptile, amphibian, or insect in the wild",
        "a photo of a wild animal, deer, elk, bear, fox, wolf, coyote, squirrel, or mammal in nature",
        "a photo of a bird, songbird, waterfowl, duck, goose, eagle, hawk, owl, heron, or raptor",
        "wildlife fauna, animals in nature, wild creatures, close up animal portrait",
        "an avian bird perched on a branch or flying in nature"
    ],
    "portraits": [
        "a portrait photograph of a person, human face, headshot, close up face",
        "a photo of an individual person, man, woman, child, model posing for a portrait",
        "portrait photography, human subject looking at the camera, personal portrait",
        "close-up photo of a human face or facial expression"
    ]
}


def setup_directories():
    """Ensure all required folders exist."""
    print("Setting up directory structure...")
    for theme in THEMES:
        theme_path = os.path.join(PUBLIC_PHOTOS_DIR, theme)
        os.makedirs(theme_path, exist_ok=True)

    featured_path = os.path.join(PUBLIC_PHOTOS_DIR, "featured")
    os.makedirs(featured_path, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    print("Created theme folders:")
    print(f"  - {os.path.join('public', 'photos', 'landscapes')}")
    print(f"  - {os.path.join('public', 'photos', 'wildlife')}")
    print(f"  - {os.path.join('public', 'photos', 'portraits')}")
    print(f"  - {os.path.join('public', 'photos', 'misc')} (for uncertain shots)")
    print(f"  - {os.path.join('public', 'photos', 'featured')} (empty directory for hero shots)")
    print(f"  - {os.path.join('src', 'data')}")


def classify_photos():
    """Classify photos in incoming-export using open-clip ViT-B-32 with CUDA acceleration."""
    if not os.path.exists(INCOMING_DIR):
        print(f"Error: incoming directory {INCOMING_DIR} does not exist.")
        return {}

    image_files = [
        f for f in os.listdir(INCOMING_DIR)
        if os.path.splitext(f)[1].lower() in {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
    ]

    total_images = len(image_files)
    print(f"\nFound {total_images} photos in {INCOMING_DIR} to classify.")
    if total_images == 0:
        return {}

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading CLIP model onto {device}...")
    t0 = time.time()
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    model = model.to(device).eval()
    tokenizer = open_clip.get_tokenizer("ViT-B-32")
    print(f"Model ready in {time.time() - t0:.2f}s.")

    # Encode prompt ensembles for the target classes
    text_embeds = {}
    with torch.no_grad():
        for cat in TARGET_THEMES:
            p_list = PROMPTS[cat]
            tokens = tokenizer(p_list).to(device)
            feats = model.encode_text(tokens)
            feats /= feats.norm(dim=-1, keepdim=True)
            mean_feat = feats.mean(dim=0, keepdim=True)
            mean_feat /= mean_feat.norm(dim=-1, keepdim=True)
            text_embeds[cat] = mean_feat

    logit_scale = model.logit_scale.exp().item()

    classifications = {}
    batch_size = 32
    processed_count = 0

    print(f"\nClassifying {total_images} photos with batch size {batch_size}...")
    classify_start = time.time()

    for i in range(0, total_images, batch_size):
        batch_files = image_files[i:i + batch_size]
        tensors = []
        valid_files = []

        for fname in batch_files:
            fpath = os.path.join(INCOMING_DIR, fname)
            try:
                with Image.open(fpath) as im:
                    # Fast downscale draft for fast CLIP preprocessing
                    im.draft("RGB", (384, 384))
                    im = im.convert("RGB")
                    tensor = preprocess(im)
                    tensors.append(tensor)
                    valid_files.append(fname)
            except Exception as e:
                print(f"Warning: could not read {fname} for classification: {e}")
                classifications[fname] = "misc"

        if tensors:
            batch_tensor = torch.stack(tensors).to(device)
            with torch.no_grad():
                img_feats = model.encode_image(batch_tensor)
                img_feats /= img_feats.norm(dim=-1, keepdim=True)

                for idx, fname in enumerate(valid_files):
                    feat = img_feats[idx:idx + 1]
                    sims = {c: (feat @ text_embeds[c].T).item() for c in TARGET_THEMES}
                    logits = torch.tensor([sims[c] for c in TARGET_THEMES]) * logit_scale
                    probs = torch.softmax(logits, dim=0).tolist()
                    prob_dict = {c: probs[k] for k, c in enumerate(TARGET_THEMES)}

                    sorted_probs = sorted(prob_dict.items(), key=lambda x: x[1], reverse=True)
                    top1_cat, top1_prob = sorted_probs[0]
                    top2_cat, top2_prob = sorted_probs[1]

                    # Confidence and margin thresholds for uncertainty:
                    # If top confidence < 0.65 or difference between top 2 < 0.30, flag as misc for manual review
                    if top1_prob < 0.65 or (top1_prob - top2_prob) < 0.30:
                        chosen_cat = "misc"
                    else:
                        chosen_cat = top1_cat

                    classifications[fname] = chosen_cat

        processed_count += len(batch_files)
        if processed_count % 160 == 0 or processed_count == total_images:
            elapsed = time.time() - classify_start
            rate = processed_count / elapsed if elapsed > 0 else 0
            print(f"  Classification: {processed_count}/{total_images} photos ({rate:.1f} photos/sec)")

    print(f"Classification completed in {time.time() - classify_start:.2f}s.")

    # Breakdown summary
    counts = {t: 0 for t in THEMES}
    for cat in classifications.values():
        counts[cat] = counts.get(cat, 0) + 1

    print("\nClassification breakdown:")
    for t in THEMES:
        print(f"  - {t}: {counts.get(t, 0)} photos")

    return classifications


def move_photos_to_theme_folders(classifications):
    """Move classified photos from incoming-export to their public/photos/<category>/ folder."""
    print("\nMoving photos into theme folders...")
    moved_counts = {t: 0 for t in THEMES}

    for fname, category in classifications.items():
        src_path = os.path.join(INCOMING_DIR, fname)
        if not os.path.exists(src_path):
            continue

        dest_dir = os.path.join(PUBLIC_PHOTOS_DIR, category)
        dest_path = os.path.join(dest_dir, fname)

        # Move photo into theme directory
        shutil.move(src_path, dest_path)
        moved_counts[category] = moved_counts.get(category, 0) + 1

    print("Photos moved successfully:")
    for t in THEMES:
        print(f"  - {t}: {moved_counts.get(t, 0)} moved to {os.path.join('public', 'photos', t)}")


def main():
    start_time = time.time()
    print("=" * 60)
    print("FILL THE FRAME - PHOTO IMPORT & CLASSIFICATION PIPELINE")
    print("=" * 60)

    # Step 1: Set up folders
    setup_directories()

    # Step 2: Classify photos using CLIP
    classifications = classify_photos()
    if not classifications:
        print("No photos were classified.")
        return

    # Step 3: Move photos to theme folders
    move_photos_to_theme_folders(classifications)

    # Step 4: Run sync_photos to generate WebPs and build photos.json
    print("\n" + "=" * 60)
    print("GENERATING WEB-OPTIMIZED WEBPS & EXTRACTING EXIF/IPTC METADATA")
    print("=" * 60)

    from sync_photos import sync_all_photos
    sync_all_photos(verbose=True)

    elapsed_total = time.time() - start_time
    print("\n" + "=" * 60)
    print(f"ALL TASKS FINISHED IN {elapsed_total:.1f}s ({elapsed_total/60:.2f} minutes)!")
    print("=" * 60)


if __name__ == "__main__":
    main()
