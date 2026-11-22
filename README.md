# Fill The Frame Photography

A sleek, editorial single-page scrolling photography portfolio for **Fill The Frame Photography** by Andrew Acord. Built with **Next.js 14**, **Tailwind CSS**, and **Lucide Icons**, configured for static export to **Cloudflare Pages**.

---

## Features

- **Dark Mode Gallery Aesthetic**: Deep obsidian palette (`#0a0a0b` background with subtle `#141416` cards) designed for high-contrast photography, with an interactive **Dark / Light mode toggle** in the sticky header.
- **Editorial Typography**: Pairing serif editorial headings (*Cinzel* & *Playfair Display*) with crisp sans-serif body (*Inter*).
- **Atmospheric Hero Banner**: Full-bleed hero banner utilizing curated shots from `public/photos/featured` (falling back dynamically to high-impact landscape frames), with a subtle scroll prompt and camera EXIF badge.
- **Curated Featured Works Strip**: Highlighted showcase cards spanning across diverse photographic disciplines.
- **Dynamic Archive Gallery**:
  - Automatically reads every category and subcategory from `src/data/photos.json`.
  - Filter pills with real-time count badges.
  - Live search input (by lens, focal length, camera body, ID, or title).
  - Responsive image grid with lazy-loading thumbnails (`_thumb.webp`).
  - Smooth pagination ("Load More") to maintain 60fps performance across 1,100+ frames.
- **Full-Screen Lightbox**:
  - Crisp high-clarity viewing (`_full.webp`, ~2048px).
  - Left / Right arrow navigation (keyboard & floating controls).
  - Zoom toggle (1x / 2x zoom mode).
  - Floating EXIF / Metadata panel displaying Camera, Lens, Focal Length, Aperture, Shutter Speed, ISO, Date, and clickable GPS / Google Maps coordinates.
  - Visible copyright imprint (`© Fill The Frame Photography`).
- **Contact & Inquiries Section**:
  - `aeacord@gmail.com` with one-click copy and feedback toast.
  - Instagram link (`@acordandrew`).
  - Inquiry form wired for Web3Forms / Formspree with inquiry dropdown and confirmation feedback.
- **Custom Domain & Cloudflare Pages Static Export**: Pre-compiled static output in `./out/`, served on `https://filltheframephotography.org`.

---

## Directory Structure

```text
├── incoming-export/             # Ingest folder for raw camera exports
├── public/
│   └── photos/                  # Theme & taxonomy folders
│       ├── architecture/
│       ├── automobiles/
│       ├── birds of a feather/
│       ├── featured/            # Drop hero/showcase shots here
│       ├── flowers/
│       ├── landscapes/          # Subcategorized by biome
│       │   ├── arctic/
│       │   ├── coastal/
│       │   ├── desert/
│       │   ├── forest/
│       │   └── mountains/
│       ├── misc/
│       ├── oil_slicks/
│       ├── portraits/
│       ├── wildlife/            # Subcategorized by taxonomy
│       │   ├── birds/
│       │   ├── insects/
│       │   ├── mammals/
│       │   └── reptiles/
│       └── zoo textures/
├── src/
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.jsx
│   │   └── page.jsx
│   ├── components/
│   │   ├── Contact.jsx
│   │   ├── FeaturedStrip.jsx
│   │   ├── Footer.jsx
│   │   ├── Gallery.jsx
│   │   ├── Hero.jsx
│   │   ├── Lightbox.jsx
│   │   └── Navbar.jsx
│   └── data/
│       └── photos.json          # Master photo index with EXIF/IPTC metadata
├── next.config.mjs
├── package.json
├── sync_photos.py               # Standalone photo sync & WebP generator
└── tailwind.config.js
```

---

## Local Development & Build

### 1. Run Development Server
```powershell
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) to view the live site.

### 2. Build for Static Export (Cloudflare Pages)
```powershell
npm run build
```
This generates the standalone static distribution in `./out/`.

---

## Deploying to Cloudflare Pages

1. In the **Cloudflare Dashboard**, navigate to **Workers & Pages** > **Create application** > **Pages** > **Connect to Git**.
2. Select your repository.
3. Configure build settings:
   - **Framework preset**: `Next.js (Static HTML Export)`
   - **Build command**: `npm run build`
   - **Build output directory**: `out`
4. (Optional) Set environment variable `NEXT_PUBLIC_FORM_ENDPOINT` to your Web3Forms or Formspree form submission URL.
5. Click **Save and Deploy**.

---

## Adding New Photos Anytime

Whenever you drop new `.jpg` or `.png` photos into any category folder inside `public/photos/`, simply run:

```powershell
python sync_photos.py
```

`sync_photos.py` will:
1. Scan all folders in `public/photos/`.
2. Generate any missing `_thumb.webp` (~600px) and `_full.webp` (~2048px) files preserving sRGB color.
3. Extract camera EXIF, lens, exposure, date, and GPS metadata.
4. Refresh `src/data/photos.json` automatically.
