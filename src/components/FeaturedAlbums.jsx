'use client';

import { useState, useEffect, useMemo } from 'react';
import { Sparkles, ChevronLeft, ChevronRight, ArrowRight } from 'lucide-react';
import { getSafeImageUrl } from '../utils/format';

/**
 * Featured Albums Section
 * -----------------------
 * Displays 3 featured albums at a time, cycling automatically every 4 hours
 * based on a deterministic 4-hour time slot (UTC epoch).
 * Includes subtle manual next/previous controls so visitors can also browse manually.
 * Clicking any featured album opens that album's expansive view.
 * Caption bar styled with warm dried-clay (#d9c8b4) and deep soil/espresso typography (#231a15).
 */
export default function FeaturedAlbums({ albums = [], onOpenAlbum }) {
  const [manualOffset, setManualOffset] = useState(0);
  const [currentTimeSlot, setCurrentTimeSlot] = useState(0);

  // Compute 4-hour deterministic time slot
  useEffect(() => {
    const FOUR_HOURS_MS = 4 * 60 * 60 * 1000;
    const calculateSlot = () => Math.floor(Date.now() / FOUR_HOURS_MS);

    setCurrentTimeSlot(calculateSlot());

    // Check periodically in case 4 hours roll over during a visit
    const timer = setInterval(() => {
      setCurrentTimeSlot(calculateSlot());
    }, 60000);

    return () => clearInterval(timer);
  }, []);

  // Compute the 3 featured albums for the current 4-hour window + manual offset
  const featuredTriplets = useMemo(() => {
    if (!albums || albums.length === 0) return [];

    const total = albums.length;
    // Base index from the 4-hour deterministic slot
    const baseIndex = (currentTimeSlot * 3) % total;
    // Effective start index accounting for user's manual stepping
    const startIndex = ((baseIndex + manualOffset * 3) % total + total) % total;

    const selected = [];
    for (let i = 0; i < Math.min(3, total); i++) {
      const idx = (startIndex + i) % total;
      selected.push(albums[idx]);
    }
    return selected;
  }, [albums, currentTimeSlot, manualOffset]);

  const handlePrev = () => {
    setManualOffset((prev) => prev - 1);
  };

  const handleNext = () => {
    setManualOffset((prev) => prev + 1);
  };

  if (!albums || albums.length === 0) {
    return null;
  }

  return (
    <section id="featured" className="py-16 sm:py-20 bg-clay-bg dark:bg-espresso-bg border-b border-clay-border/70 dark:border-espresso-border/70 transition-colors duration-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header with Title (No "Cycles Every 4 Hours" text or tag) */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between mb-10 sm:mb-12 gap-5">
          <div>
            <div className="inline-flex items-center gap-2 text-clay-accent dark:text-espresso-accent text-xs tracking-widest uppercase font-semibold mb-2">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Featured Spotlight</span>
            </div>
            <h2 className="font-display text-3xl sm:text-4xl md:text-5xl font-bold tracking-tight text-clay-text dark:text-espresso-text">
              Featured Collections
            </h2>
          </div>

          {/* Manual Previous / Next Stepper Controls */}
          <div className="flex items-center gap-2">
            <button
              onClick={handlePrev}
              aria-label="Previous featured albums"
              className="p-2 sm:p-2.5 rounded-full border border-clay-border dark:border-espresso-border text-clay-muted dark:text-espresso-muted hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-accent dark:hover:border-espresso-accent bg-clay-card dark:bg-espresso-surface transition-all active:scale-95 shadow-2xs"
              title="Previous 3 albums"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-xs text-clay-muted dark:text-espresso-muted font-medium px-1">
              Step Collections
            </span>
            <button
              onClick={handleNext}
              aria-label="Next featured albums"
              className="p-2 sm:p-2.5 rounded-full border border-clay-border dark:border-espresso-border text-clay-muted dark:text-espresso-muted hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-accent dark:hover:border-espresso-accent bg-clay-card dark:bg-espresso-surface transition-all active:scale-95 shadow-2xs"
              title="Next 3 albums"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* 3 Featured Album Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 sm:gap-8">
          {featuredTriplets.map((album) => {
            const coverUrl = getSafeImageUrl(album.cover?.thumbnail || album.cover?.full);

            return (
              <div
                key={album.category}
                onClick={() => onOpenAlbum(album)}
                className="group cursor-pointer rounded-2xl bg-clay-card dark:bg-espresso-surface border border-clay-border dark:border-espresso-border shadow-xs hover:shadow-md transition-all duration-300 overflow-hidden flex flex-col"
              >
                {/* 16:10 Cover Frame */}
                <div className="relative aspect-[16/10] w-full overflow-hidden bg-clay-surface dark:bg-espresso-bg">
                  <img
                    src={coverUrl}
                    alt={album.title}
                    loading="lazy"
                    className="w-full h-full object-cover object-center transition-transform duration-700 ease-out group-hover:scale-105"
                  />
                  <div className="absolute inset-0 bg-black/10 group-hover:bg-black/0 transition-colors" />

                  {/* Photo Count Badge */}
                  <div className="absolute top-3.5 right-3.5 z-10">
                    <span className="px-3 py-1 rounded-full text-[10px] font-semibold tracking-wider uppercase bg-clay-bg/90 dark:bg-espresso-bg/90 backdrop-blur-xs text-clay-text dark:text-espresso-text border border-clay-border/80 dark:border-espresso-border/80 shadow-2xs">
                      {album.count} Photos
                    </span>
                  </div>
                </div>

                {/* Warm Light Sandy Brown / Dried Clay (#d9c8b4) Caption Bar with Deep Soil/Espresso Typography (#231a15) */}
                <div className="p-5 bg-[#d9c8b4] flex items-center justify-between border-t border-[#c8b7a2]">
                  <div className="min-w-0 pr-3">
                    <h3 className="font-display text-lg sm:text-xl font-bold text-[#231a15] group-hover:text-[#82442a] transition-colors truncate">
                      {album.title}
                    </h3>
                    <p className="text-xs text-[#5e4b3e] font-medium tracking-wide mt-0.5">
                      Explore Collection
                    </p>
                  </div>

                  <div className="w-8 h-8 rounded-full bg-[#231a15]/10 border border-[#231a15]/20 flex items-center justify-center text-[#231a15] group-hover:bg-[#231a15] group-hover:text-[#f5efe8] transition-all shrink-0">
                    <ArrowRight className="w-4 h-4 transition-transform group-hover:translate-x-0.5" />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
