'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  X,
  ChevronLeft,
  ChevronRight,
  ZoomIn,
  ZoomOut,
  Info,
  Camera,
  MapPin,
  ExternalLink,
  ShieldCheck,
} from 'lucide-react';
import { getSafeImageUrl, getCleanTitle, formatCategoryName } from '../utils/format';
import ProtectedImage, { preventMediaAction } from './ProtectedImage';

export default function Lightbox({ photo, currentIndex, totalPhotos, onClose, onPrev, onNext }) {
  const [isZoomed, setIsZoomed] = useState(false);
  const [showDetails, setShowDetails] = useState(true);

  // Keyboard navigation
  const handleKeyDown = useCallback(
    (e) => {
      if (e.key === 'Escape') {
        onClose();
      } else if (e.key === 'ArrowLeft') {
        setIsZoomed(false);
        onPrev();
      } else if (e.key === 'ArrowRight') {
        setIsZoomed(false);
        onNext();
      } else if (e.key === 'z' || e.key === 'Z') {
        setIsZoomed((prev) => !prev);
      } else if (e.key === 'i' || e.key === 'I') {
        setShowDetails((prev) => !prev);
      }
    },
    [onClose, onPrev, onNext]
  );

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    document.body.style.overflow = 'hidden';

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = '';
    };
  }, [handleKeyDown]);

  if (!photo) return null;

  const safeFullUrl = getSafeImageUrl(photo.full || photo.thumbnail);
  const cleanTitle = getCleanTitle(photo);
  const categoryTitle = formatCategoryName(photo.category);

  const hasExif =
    photo.camera ||
    photo.lens ||
    photo.focalLength ||
    photo.aperture ||
    photo.shutterSpeed ||
    photo.iso ||
    photo.date ||
    photo.gps;

  return (
    <div
      onContextMenu={preventMediaAction}
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#140e0b]/96 backdrop-blur-xl animate-in fade-in duration-200"
    >
      {/* Top Header Bar */}
      <div
        className="absolute top-0 inset-x-0 z-30 flex items-center justify-between px-4 sm:px-6 pb-4 sm:pb-6 bg-gradient-to-b from-[#140e0b]/90 via-[#140e0b]/40 to-transparent pointer-events-none"
        style={{
          paddingTop: 'calc(1rem + env(safe-area-inset-top, 0px))',
          paddingLeft: 'calc(1rem + env(safe-area-inset-left, 0px))',
          paddingRight: 'calc(1rem + env(safe-area-inset-right, 0px))',
        }}
      >
        {/* Left: Clean Title & Counter (NO raw DSC tags!) */}
        <div className="pointer-events-auto flex items-center gap-3">
          <span className="font-display text-sm sm:text-base font-semibold text-espresso-text drop-shadow-xs">
            {cleanTitle || categoryTitle}
          </span>
          {typeof currentIndex === 'number' && typeof totalPhotos === 'number' && (
            <span className="px-2.5 py-0.5 rounded-full text-[10px] tracking-wider uppercase font-medium bg-espresso-surface/90 text-espresso-muted border border-espresso-border backdrop-blur-xs">
              {currentIndex + 1} / {totalPhotos}
            </span>
          )}
          {photo.subcategory && (
            <span className="hidden sm:inline-block px-2.5 py-0.5 rounded-full text-[10px] tracking-wider uppercase font-medium bg-espresso-accent/20 text-espresso-accent border border-espresso-accent/30">
              {photo.subcategory}
            </span>
          )}
        </div>

        {/* Right: Controls (Zoom, Details Toggle, Close) */}
        <div className="pointer-events-auto flex items-center gap-2">
          {/* Zoom Toggle */}
          <button
            onClick={() => setIsZoomed(!isZoomed)}
            aria-label="Toggle zoom"
            className="p-2.5 rounded-full bg-espresso-surface/80 hover:bg-espresso-card text-espresso-text border border-espresso-border backdrop-blur-xs transition-colors"
            title="Toggle Zoom (Z)"
          >
            {isZoomed ? <ZoomOut className="w-4 h-4 text-espresso-accent" /> : <ZoomIn className="w-4 h-4" />}
          </button>

          {/* Details Panel Toggle */}
          <button
            onClick={() => setShowDetails(!showDetails)}
            aria-label="Toggle EXIF details"
            className={`p-2.5 rounded-full border backdrop-blur-xs transition-colors ${
              showDetails
                ? 'bg-espresso-accent/25 text-espresso-accent border-espresso-accent/40'
                : 'bg-espresso-surface/80 hover:bg-espresso-card text-espresso-text border-espresso-border'
            }`}
            title="Toggle EXIF Details (I)"
          >
            <Info className="w-4 h-4" />
          </button>

          {/* Close */}
          <button
            onClick={onClose}
            aria-label="Close lightbox"
            className="p-2.5 rounded-full bg-espresso-surface/80 hover:bg-rose-950/40 hover:text-rose-300 text-espresso-text border border-espresso-border backdrop-blur-xs transition-colors"
            title="Close (Esc)"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Main Image Stage */}
      <div
        className="protected-media relative w-full h-full flex items-center justify-center p-4 sm:p-8 select-none overflow-auto"
        onContextMenu={preventMediaAction}
        onClick={(e) => {
          if (e.target === e.currentTarget) {
            onClose();
          }
        }}
      >
        <div
          className={`protected-media relative z-10 inline-flex items-center justify-center max-w-full max-h-[88vh] select-none transition-transform duration-300 ${
            isZoomed ? 'scale-150 sm:scale-175 cursor-zoom-out' : 'scale-100 cursor-zoom-in'
          }`}
          onContextMenu={preventMediaAction}
          onDragStart={preventMediaAction}
          onClick={(e) => {
            e.stopPropagation();
            setIsZoomed((prev) => !prev);
          }}
        >
          <ProtectedImage
            src={safeFullUrl}
            alt={cleanTitle || categoryTitle}
            shieldClassName="z-10"
            className="w-auto h-auto max-w-full max-h-[88vh] object-contain rounded-xs shadow-2xl"
          />
        </div>

        {/* Minimal Copyright Watermark */}
        <div
          className="absolute bottom-5 left-6 pointer-events-none z-20 hidden sm:flex items-center gap-2 text-[11px] text-espresso-muted/70 drop-shadow-xs"
          style={{
            bottom: 'calc(1.25rem + env(safe-area-inset-bottom, 0px))',
            left: 'calc(1.5rem + env(safe-area-inset-left, 0px))',
          }}
        >
          <ShieldCheck className="w-3.5 h-3.5 text-espresso-accent/70" />
          <span>{photo.copyright || '© Fill The Frame Photography'}</span>
        </div>
      </div>

      {/* Navigation Arrows */}
      <button
        onClick={(e) => {
          e.stopPropagation();
          setIsZoomed(false);
          onPrev();
        }}
        aria-label="Previous photo"
        className="absolute left-3 sm:left-6 top-1/2 -translate-y-1/2 z-30 p-3 sm:p-4 rounded-full bg-espresso-surface/80 hover:bg-espresso-card text-espresso-text border border-espresso-border backdrop-blur-xs shadow-xl transition-transform hover:scale-110 active:scale-95"
        style={{
          left: 'calc(0.75rem + env(safe-area-inset-left, 0px))',
        }}
      >
        <ChevronLeft className="w-5 h-5 sm:w-6 sm:h-6" />
      </button>

      <button
        onClick={(e) => {
          e.stopPropagation();
          setIsZoomed(false);
          onNext();
        }}
        aria-label="Next photo"
        className="absolute right-3 sm:right-6 top-1/2 -translate-y-1/2 z-30 p-3 sm:p-4 rounded-full bg-espresso-surface/80 hover:bg-espresso-card text-espresso-text border border-espresso-border backdrop-blur-xs shadow-xl transition-transform hover:scale-110 active:scale-95"
        style={{
          right: 'calc(0.75rem + env(safe-area-inset-right, 0px))',
        }}
      >
        <ChevronRight className="w-5 h-5 sm:w-6 sm:h-6" />
      </button>

      {/* Floating EXIF / Metadata Details Panel (Only shown when present!) */}
      {showDetails && hasExif && (
        <div
          className="absolute bottom-5 right-4 sm:right-8 z-30 w-80 max-w-[calc(100vw-2rem)] p-4 rounded-2xl bg-espresso-surface/95 backdrop-blur-xl border border-espresso-border text-espresso-text text-xs shadow-2xl animate-in fade-in slide-in-from-bottom-2 duration-200"
          style={{
            bottom: 'calc(1.25rem + env(safe-area-inset-bottom, 0px))',
            right: 'calc(1rem + env(safe-area-inset-right, 0px))',
          }}
        >
          <div className="flex items-center justify-between pb-3 mb-3 border-b border-espresso-border">
            <span className="font-display font-semibold text-espresso-text tracking-wider text-xs uppercase flex items-center gap-1.5">
              <Camera className="w-3.5 h-3.5 text-espresso-accent" />
              <span>Capture Metadata</span>
            </span>
            <span className="text-[10px] text-espresso-accent uppercase tracking-widest">
              {categoryTitle}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-y-2 gap-x-3 text-[11px]">
            {photo.camera && (
              <div className="col-span-2 flex items-center justify-between">
                <span className="text-espresso-muted">Camera</span>
                <span className="font-medium text-espresso-text text-right">{photo.camera}</span>
              </div>
            )}

            {photo.lens && (
              <div className="col-span-2 flex items-center justify-between">
                <span className="text-espresso-muted">Lens</span>
                <span className="font-medium text-espresso-text text-right truncate max-w-[170px]" title={photo.lens}>
                  {photo.lens}
                </span>
              </div>
            )}

            {photo.focalLength && (
              <div className="flex items-center justify-between">
                <span className="text-espresso-muted">Focal</span>
                <span className="font-mono text-espresso-text">{photo.focalLength}</span>
              </div>
            )}

            {photo.aperture && (
              <div className="flex items-center justify-between">
                <span className="text-espresso-muted">Aperture</span>
                <span className="font-mono text-espresso-text">{photo.aperture}</span>
              </div>
            )}

            {photo.shutterSpeed && (
              <div className="flex items-center justify-between">
                <span className="text-espresso-muted">Shutter</span>
                <span className="font-mono text-espresso-text">{photo.shutterSpeed}</span>
              </div>
            )}

            {photo.iso && (
              <div className="flex items-center justify-between">
                <span className="text-espresso-muted">ISO</span>
                <span className="font-mono text-espresso-text">{photo.iso}</span>
              </div>
            )}

            {photo.date && (
              <div className="col-span-2 flex items-center justify-between border-t border-espresso-border/60 pt-2">
                <span className="text-espresso-muted">Date</span>
                <span className="text-espresso-text font-mono text-[10px]">{photo.date}</span>
              </div>
            )}

            {photo.gps && (
              <div className="col-span-2 flex items-center justify-between border-t border-espresso-border/60 pt-2">
                <span className="text-espresso-muted flex items-center gap-1">
                  <MapPin className="w-3 h-3 text-espresso-accent" />
                  <span>GPS</span>
                </span>
                <a
                  href={`https://www.google.com/maps?q=${photo.gps.latitude},${photo.gps.longitude}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-espresso-accent hover:underline flex items-center gap-1 text-[10px] font-mono"
                >
                  <span>{photo.gps.latitude.toFixed(4)}, {photo.gps.longitude.toFixed(4)}</span>
                  <ExternalLink className="w-2.5 h-2.5" />
                </a>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
