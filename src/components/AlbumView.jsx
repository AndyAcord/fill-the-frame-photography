'use client';

import { useState, useMemo } from 'react';
import { ArrowLeft, Maximize2, Layers, ChevronDown } from 'lucide-react';
import { getSafeImageUrl, formatCategoryName, getCleanTitle } from '../utils/format';
import ProtectedImage, { preventMediaAction } from './ProtectedImage';

export default function AlbumView({ album, onBack, onSelectPhoto }) {
  const [displayCount, setDisplayCount] = useState(24);

  const photos = useMemo(() => {
    return album?.photos || [];
  }, [album]);

  const visiblePhotos = useMemo(() => {
    return photos.slice(0, displayCount);
  }, [photos, displayCount]);

  const hasMore = displayCount < photos.length;

  const handleLoadMore = () => {
    setDisplayCount((prev) => Math.min(prev + 24, photos.length));
  };

  if (!album) return null;

  const title = album.title || formatCategoryName(album.category);

  return (
    <div className="min-h-screen py-10 sm:py-16 bg-clay-bg dark:bg-espresso-bg transition-colors duration-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Top Navigation Header */}
        <div className="mb-10 sm:mb-12 flex flex-col gap-5">
          {/* Clear "← Back to Albums" Action */}
          <button
            onClick={onBack}
            className="self-start inline-flex items-center gap-2 px-4 py-2 rounded-full bg-clay-card dark:bg-espresso-surface text-clay-text dark:text-espresso-text border border-clay-border dark:border-espresso-border text-xs font-semibold uppercase tracking-widest hover:border-clay-accent dark:hover:border-espresso-accent hover:text-clay-accent dark:hover:text-espresso-accent transition-all active:scale-95 shadow-2xs"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Albums</span>
          </button>

          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pt-1 border-b border-clay-border/60 dark:border-espresso-border/60 pb-6">
            <div>
              <div className="inline-flex items-center gap-2 text-clay-accent dark:text-espresso-accent text-xs tracking-widest uppercase font-semibold mb-1.5">
                <Layers className="w-3.5 h-3.5" />
                <span>Album Portfolio</span>
              </div>
              <h1 className="font-display text-4xl sm:text-5xl md:text-6xl font-bold tracking-tight text-clay-text dark:text-espresso-text">
                {title}
              </h1>
            </div>

            <p className="text-xs sm:text-sm text-clay-muted dark:text-espresso-muted font-medium">
              {photos.length} Photographs in collection
            </p>
          </div>
        </div>

        {/* Spacious Photo Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-5 sm:gap-6">
          {visiblePhotos.map((photo, index) => {
            const thumbUrl = getSafeImageUrl(photo.thumbnail || photo.full);
            const cleanTitle = getCleanTitle(photo);

            return (
              <div
                key={photo.id || index}
                onClick={() => onSelectPhoto(photo, index, photos)}
                className="group relative cursor-pointer overflow-hidden rounded-xl bg-clay-card dark:bg-espresso-surface border border-clay-border dark:border-espresso-border shadow-2xs transition-all duration-300 hover:border-clay-accent/60 dark:hover:border-espresso-accent/60 hover:shadow-md hover:scale-[1.015]"
              >
                {/* 4:3 Aspect Ratio Container */}
                <div
                  onContextMenu={preventMediaAction}
                  className="protected-media relative aspect-[4/3] w-full overflow-hidden bg-clay-surface dark:bg-espresso-bg"
                >
                  <ProtectedImage
                    src={thumbUrl}
                    alt={cleanTitle || title}
                    loading="lazy"
                    className="w-full h-full object-cover object-center transition-transform duration-700 ease-out group-hover:scale-106"
                  />

                  {/* Gradient Scrim on Hover */}
                  <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none" />

                  {/* Zoom Overlay Icon on Hover */}
                  <div className="absolute top-3 right-3 z-10 w-8 h-8 rounded-full bg-clay-bg/90 dark:bg-espresso-bg/90 backdrop-blur-xs border border-clay-border dark:border-espresso-border flex items-center justify-center text-clay-text dark:text-espresso-text opacity-0 group-hover:opacity-100 transition-opacity duration-200 shadow-2xs pointer-events-none">
                    <Maximize2 className="w-3.5 h-3.5" />
                  </div>

                  {/* Technical Info on Hover (No raw DSC tags!) */}
                  <div className="absolute bottom-0 inset-x-0 p-3.5 z-10 flex flex-col gap-1 opacity-0 group-hover:opacity-100 transition-all duration-300 translate-y-1 group-hover:translate-y-0 pointer-events-none">
                    <span className="font-display text-sm font-semibold text-white drop-shadow-xs truncate">
                      {cleanTitle || title}
                    </span>

                    <div className="flex flex-wrap items-center gap-1.5 text-[10px] text-white/80 font-mono">
                      {photo.camera && (
                        <span className="font-sans font-medium">{photo.camera}</span>
                      )}
                      {photo.focalLength && (
                        <>
                          <span>•</span>
                          <span>{photo.focalLength}</span>
                        </>
                      )}
                      {photo.aperture && (
                        <>
                          <span>•</span>
                          <span>{photo.aperture}</span>
                        </>
                      )}
                      {photo.shutterSpeed && (
                        <>
                          <span>•</span>
                          <span>{photo.shutterSpeed}</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Load More Pagination */}
        {hasMore && (
          <div className="mt-14 sm:mt-16 text-center">
            <button
              onClick={handleLoadMore}
              className="px-8 py-3.5 rounded-full bg-clay-card dark:bg-espresso-surface hover:bg-clay-accent dark:hover:bg-espresso-accent text-clay-text dark:text-espresso-text hover:text-white dark:hover:text-espresso-bg font-semibold text-xs uppercase tracking-widest border border-clay-border dark:border-espresso-border hover:border-clay-accent dark:hover:border-espresso-accent transition-all shadow-2xs active:scale-95 inline-flex items-center gap-2"
            >
              <span>Load More Photos ({photos.length - displayCount} remaining)</span>
              <ChevronDown className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Bottom Back Button & Count */}
        <div className="mt-16 pt-8 border-t border-clay-border dark:border-espresso-border flex items-center justify-between">
          <button
            onClick={onBack}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-clay-card dark:bg-espresso-surface text-clay-text dark:text-espresso-text border border-clay-border dark:border-espresso-border text-xs font-semibold uppercase tracking-widest hover:border-clay-accent dark:hover:border-espresso-accent hover:text-clay-accent dark:hover:text-espresso-accent transition-all active:scale-95 shadow-2xs"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Return to All Albums</span>
          </button>

          <span className="text-xs text-clay-muted dark:text-espresso-muted font-light">
            Displaying {visiblePhotos.length} of {photos.length} photos
          </span>
        </div>
      </div>
    </div>
  );
}
