"""
Fill The Frame - Texture & Feather Photo Sorter
Moves all photos of feathers into ./public/photos/birds of a feather/
and all close up texture photos of animal patterns or skin into ./public/photos/zoo textures/
Then updates ./src/data/photos.json with the new categories and URL paths.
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
FEATHERS_DIR = os.path.join(PUBLIC_PHOTOS_DIR, "birds of a feather")
ZOO_TEXTURES_DIR = os.path.join(PUBLIC_PHOTOS_DIR, "zoo textures")

CATEGORIES = {
    "birds of a feather": [
        "a macro close-up photo of feathers, plumage texture, feather pattern, individual feather detail",
        "feathers, plumage, macro feather texture, colorful bird feathers, peacock feather pattern",
        "close-up detail of bird feathers, avian plumage"
    ],
    "zoo textures": [
        "a macro close-up texture photo of animal skin, animal pattern, animal scales, or fur texture",
        "abstract close-up pattern of animal skin, zebra stripes, leopard spots, crocodile scales, elephant skin texture",
        "close up of animal hide, reptile scales, animal skin pattern, zoo animal texture"
    ],
    "wildlife/birds": [
        "a wildlife photo of a bird, whole bird body, bird perched on branch, flying bird, duck swimming, bird in nature",
        "a bird with visible head, beak, eyes and body"
    ],
    "wildlife/mammals": [
        "a wildlife photo of a whole mammal, deer, bear, fox, wolf, tiger, coyote, squirrel, chipmunk in its natural habitat",
        "an entire wild animal standing, walking, or resting"
    ],
    "wildlife/insects": [
        "a macro photo of an insect, bug, butterfly, bee, dragonfly, spider, beetle, caterpillar"
    ],
    "wildlife/reptiles": [
        "a photo of a reptile or amphibian, whole snake, turtle, lizard, alligator, frog, toad"
    ],
    "automobiles": [
        "a photo of a car, automobile, truck, sports car, vintage car, race car, vehicle"
    ],
    "portraits": [
        "a portrait photograph of a person, human face, headshot, close up face"
    ],
    "landscapes/arctic": [
        "a landscape photo of snow, ice, winter frost, frozen lake, glacier, snowy mountains"
    ],
    "landscapes/forest": [
        "a landscape photo of a forest, woodlands, lush green trees, pine forest, grove"
    ],
    "landscapes/desert": [
        "a landscape photo of a desert, sand dunes, arid sandstone canyons, dry rock formations"
    ],
    "landscapes/coastal": [
        "a landscape photo of an ocean, sea, beach, rocky coastline, waves, lake, river, waterfall"
    ],
    "landscapes/mountains": [
        "a landscape photo of alpine mountains, mountain range, rocky mountain peaks, high altitude summit"
    ],
    "architecture": [
        "a photo of architecture, building exterior, modern skyscraper, historic church, house, bridge"
    ],
    "oil_slicks": [
        "a photo of an oil slick, colorful rainbow iridescent film on water, petrol sheen reflection"
    ],
    "flowers": [
        "a close-up photo of a flower, blossoms, flower petals, floral bloom, botanical flower"
    ]
}

CAT_KEYS = list(CATEGORIES.keys())


def main():
    print("=" * 60)
    print("SORTING FEATHERS & ZOO TEXTURES")
    print("=" * 60)

    # Ensure target folders exist
    os.makedirs(FEATHERS_DIR, exist_ok=True)
    os.makedirs(ZOO_TEXTURES_DIR, exist_ok=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading CLIP model onto {device}...")
    t0 = time.time()
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    model = model.to(device).eval()
    tokenizer = open_clip.get_tokenizer("ViT-B-32")
    print(f"Model loaded in {time.time() - t0:.2f}s.")

    # Encode prompt embeddings
    text_embeds = {}
    with torch.no_grad():
        for cat, p_list in CATEGORIES.items():
            toks = tokenizer(p_list).to(device)
            feats = model.encode_text(toks)
            feats /= feats.norm(dim=-1, keepdim=True)
            mean_feat = feats.mean(dim=0, keepdim=True)
            mean_feat /= mean_feat.norm(dim=-1, keepdim=True)
            text_embeds[cat] = mean_feat

    logit_scale = model.logit_scale.exp().item()

    # Collect photos (exclude those already in target folders)
    photos = []
    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR):
        # Skip if already in destination
        if os.path.abspath(root) in [os.path.abspath(FEATHERS_DIR), os.path.abspath(ZOO_TEXTURES_DIR)]:
            continue
        for f in files:
            if not f.endswith("_thumb.webp") and not f.endswith("_full.webp") and f.lower().endswith((".jpg", ".jpeg", ".png")):
                photos.append(os.path.join(root, f))

    total = len(photos)
    print(f"\nScanning {total} photos for feather and animal texture patterns...")

    feather_moves = []
    zoo_texture_moves = []

    batch_size = 32
    classify_start = time.time()

    for i in range(0, total, batch_size):
        batch = photos[i:i + batch_size]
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
                print(f"Warning: could not read {p}: {e}")

        if tensors:
            batch_t = torch.stack(tensors).to(device)
            with torch.no_grad():
                ifeats = model.encode_image(batch_t)
                ifeats /= ifeats.norm(dim=-1, keepdim=True)

                for idx, p in enumerate(valid_paths):
                    feat = ifeats[idx:idx + 1]
                    sims = {c: (feat @ text_embeds[c].T).item() for c in CAT_KEYS}
                    logits = torch.tensor([sims[c] for c in CAT_KEYS]) * logit_scale
                    probs = torch.softmax(logits, dim=0).tolist()
                    prob_dict = {c: probs[k] for k, c in enumerate(CAT_KEYS)}

                    sorted_probs = sorted(prob_dict.items(), key=lambda x: x[1], reverse=True)
                    top1_cat, top1_prob = sorted_probs[0]
                    top2_cat, top2_prob = sorted_probs[1]

                    # Threshold: top1 must be destination with confidence >= 0.50
                    if top1_cat == "birds of a feather" and top1_prob >= 0.50:
                        feather_moves.append((p, top1_prob, top2_cat))
                    elif top1_cat == "zoo textures" and top1_prob >= 0.50:
                        zoo_texture_moves.append((p, top1_prob, top2_cat))

        done = min(i + batch_size, total)
        if done % 160 == 0 or done == total:
            rate = done / (time.time() - classify_start)
            print(f"  Scanned: {done}/{total} photos ({rate:.1f} photos/sec)")

    print(f"\nClassification scan complete in {time.time() - classify_start:.1f}s!")
    print(f"Found {len(feather_moves)} feather photos to move to 'birds of a feather'.")
    print(f"Found {len(zoo_texture_moves)} animal texture/skin photos to move to 'zoo textures'.")

    # Move files
    def move_file_and_webps(src_path, dest_dir):
        src_dir = os.path.dirname(src_path)
        fname = os.path.basename(src_path)
        stem = os.path.splitext(fname)[0]

        target_path = os.path.join(dest_dir, fname)
        shutil.move(src_path, target_path)

        for suffix in ["_thumb.webp", "_full.webp"]:
            webp_name = f"{stem}{suffix}"
            src_webp = os.path.join(src_dir, webp_name)
            target_webp = os.path.join(dest_dir, webp_name)
            if os.path.exists(src_webp):
                shutil.move(src_webp, target_webp)

    print("\nMoving feather photos to 'birds of a feather'...")
    for p, prob, runner_up in feather_moves:
        move_file_and_webps(p, FEATHERS_DIR)

    print("Moving animal texture photos to 'zoo textures'...")
    for p, prob, runner_up in zoo_texture_moves:
        move_file_and_webps(p, ZOO_TEXTURES_DIR)

    # Clean up empty directories if any
    for root, dirs, files in os.walk(PUBLIC_PHOTOS_DIR, topdown=False):
        if os.path.basename(root) in ["featured", "birds of a feather", "zoo textures", "zoo animals", "zoo patterns"]:
            continue
        if not os.listdir(root):
            try:
                os.rmdir(root)
            except Exception:
                pass

    # Run sync_photos to update photos.json
    print("\n" + "=" * 60)
    print("UPDATING PHOTOS.JSON & SYNCING REGISTRY")
    print("=" * 60)
    from sync_photos import sync_all_photos
    sync_all_photos(verbose=True)

    print("\n" + "=" * 60)
    print("SORTING COMPLETED SUCCESSFULLY!")
    print(f"  - Moved to 'birds of a feather': {len(feather_moves)} photos")
    print(f"  - Moved to 'zoo textures': {len(zoo_texture_moves)} photos")
    print("=" * 60)


if __name__ == "__main__":
    main()
