'use client';

import { useState, useEffect, useMemo } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { getSafeImageUrl } from '../utils/format';
import ProtectedImage, { ProtectionShield, preventMediaAction } from './ProtectedImage';

/**
 * Calm & Open Landscape Hero Banner
 * ---------------------------------
 * - Automatically cycles through all photos currently in ./public/photos/featured/
 *   using their _full.webp renditions (w-full h-auto max-h-[540px] and object-center,
 *   filtering to landscape orientation naturalWidth > naturalHeight).
 * - Automatic slide interval: 4 minutes (240000 ms) with smooth crossfade transition.
 * - Subtle manual slide indicators/controls available (< X / 25 >) for manual stepping.
 * - Light, targeted overlay (subtle bg-black/20 wash with soft text shadow behind the centered
 *   editorial serif typography) so highlights and midtones are never blown out or crushed dark.
 */
export default function Hero({ photos = [] }) {
  const [currentIndex, setCurrentIndex] = useState(0);

  // Pull all photos from the featured folder/album (filtering to landscape orientation)
  const landscapeSlides = useMemo(() => {
    // 1. Featured photos filtering to landscape orientation (naturalWidth > naturalHeight)
    const featuredLandscapes = photos.filter(
      (p) =>
        p.category === 'featured' &&
        (p.width && p.height ? p.width > p.height : (p.aspectRatio ? p.aspectRatio > 1.0 : true)) &&
        p.full
    );

    if (featuredLandscapes.length > 0) {
      return featuredLandscapes;
    }

    // 2. Fallback to top mountain & coastal landscapes if featured is empty
    const mountainLandscapes = photos.filter(
      (p) =>
        (p.category === 'landscapes/mountains' || p.category === 'landscapes/coastal') &&
        p.width &&
        p.height &&
        p.width > p.height &&
        p.full
    );

    if (mountainLandscapes.length > 0) {
      return mountainLandscapes;
    }

    // 3. Fallback to any horizontal landscape photo
    return photos.filter((p) => p.width && p.height && p.width > p.height && p.full);
  }, [photos]);

  // Automatic rotation every 4 minutes (240,000 ms)
  useEffect(() => {
    if (landscapeSlides.length <= 1) return;

    const FOUR_MINUTES_MS = 240000;
    const timer = setInterval(() => {
      setCurrentIndex((prev) => (prev + 1) % landscapeSlides.length);
    }, FOUR_MINUTES_MS);

    return () => clearInterval(timer);
  }, [landscapeSlides.length]);

  if (landscapeSlides.length === 0) {
    return null;
  }

  const prevSlide = () => {
    setCurrentIndex((prev) => (prev - 1 + landscapeSlides.length) % landscapeSlides.length);
  };

  const nextSlide = () => {
    setCurrentIndex((prev) => (prev + 1) % landscapeSlides.length);
  };

  return (
    <section
      aria-label="Hero Landscape Banner"
      className="relative w-full overflow-hidden flex items-center justify-center bg-clay-surface/30 dark:bg-espresso-bg"
    >
      {/* Background Slides with Natural Aspect Ratio & Height (w-full h-auto max-h-[540px]) */}
      <div
        onContextMenu={preventMediaAction}
        className="protected-media relative w-full flex items-center justify-center select-none"
      >
        {landscapeSlides.map((slide, index) => {
          const isActive = index === currentIndex;
          const fullUrl = getSafeImageUrl(slide.full);

          return (
            <div
              key={slide.id ? `${slide.id}-${index}` : index}
              className={`w-full flex items-center justify-center transition-opacity duration-1000 ease-in-out ${
                isActive ? 'opacity-100 relative' : 'opacity-0 absolute inset-0 pointer-events-none'
              }`}
            >
              <ProtectedImage
                src={fullUrl}
                alt="Fill The Frame Photography Landscape"
                withShield={false}
                className="w-full h-auto max-h-[540px] object-cover object-center"
                style={{ maxHeight: '540px', objectFit: 'cover', objectPosition: 'center' }}
                loading={index === 0 ? 'eager' : 'lazy'}
              />
            </div>
          );
        })}

        {/* Light, Targeted Overlay Wash (subtle bg-black/20 wash so highlights/midtones are never crushed dark or blown out) */}
        <div className="absolute inset-0 bg-black/20 pointer-events-none" />

        {/* Transparent Protective Overlay Shield (beneath centered typography and stepper controls) */}
        <ProtectionShield className="z-10" />

        {/* Centered Editorial Serif Typography with Soft Text Shadow */}
        <div className="absolute inset-0 z-20 flex flex-col items-center justify-center text-center px-4 sm:px-6 pointer-events-none">
          <div className="max-w-4xl mx-auto flex flex-col items-center py-4 sm:py-6 px-4">
            <h1
              className="font-display text-3xl sm:text-4xl md:text-5xl lg:text-6xl font-bold tracking-[0.14em] uppercase text-white mb-3 sm:mb-4 drop-shadow-md text-balance"
              style={{
                textShadow: '0 2px 10px rgba(0, 0, 0, 0.75), 0 1px 3px rgba(0, 0, 0, 0.9)',
              }}
            >
              Fill The Frame Photography
            </h1>

            <p
              className="font-display italic text-base sm:text-lg md:text-xl text-stone-100 max-w-2xl font-normal leading-relaxed tracking-wide text-balance"
              style={{
                textShadow: '0 2px 8px rgba(0, 0, 0, 0.75), 0 1px 3px rgba(0, 0, 0, 0.9)',
              }}
            >
              Photographing Anything and Everything. Anywhere and Everywhere.
            </p>
          </div>
        </div>

        {/* Subtle Slide Stepper Controls (< X / 25 >) */}
        {landscapeSlides.length > 1 && (
          <div className="absolute bottom-3.5 z-30 flex items-center gap-2 pointer-events-auto">
            <button
              onClick={prevSlide}
              aria-label="Previous hero slide"
              className="p-1 rounded-full bg-black/35 hover:bg-black/60 text-white/80 hover:text-white transition-all active:scale-95 shadow-2xs"
              title="Previous slide"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <div className="text-[10px] font-mono font-medium text-white/90 px-2.5 py-0.5 rounded-full bg-black/35 backdrop-blur-xs shadow-2xs">
              {currentIndex + 1} / {landscapeSlides.length}
            </div>
            <button
              onClick={nextSlide}
              aria-label="Next hero slide"
              className="p-1 rounded-full bg-black/35 hover:bg-black/60 text-white/80 hover:text-white transition-all active:scale-95 shadow-2xs"
              title="Next slide"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
