'use client';

import { useMemo, useState, useRef } from 'react';
import { ArrowRight, ArrowLeft, Folder, FolderOpen, X, ChevronRight, ChevronLeft, Layers } from 'lucide-react';
import { getSafeImageUrl, formatCategoryName, formatSubcategoryName, formatMasterFolderName } from '../utils/format';
import ProtectedImage, { preventMediaAction } from './ProtectedImage';

/**
 * Albums Section Component
 * ------------------------
 * 1. Displays ONLY top-level master album folders as album tiles on the main grid
 *    (e.g., Zoo Animals, Landscapes, Architecture, Events—excluding featured).
 * 2. Every album tile (both master album tiles and subcategory tiles) is styled with a
 *    warm light sandy brown / dried clay caption bar (#d9c8b4) and deep dark soil/espresso typography (#231a15).
 * 3. Does NOT list subcategory folders directly on the main Albums grid.
 * 4. Master folders reflect their exact sort order in the master folder structure under ./public/photos/ and photos.json.
 * 5. When a viewer clicks a master album tile with subcategories (like Events or Zoo Animals),
 *    opens a clean subcategory view displaying its subcategory albums (e.g. Corporate, Weddings).
 * 6. Clicking a subcategory (or a standalone master folder) opens its expansive gallery view.
 * 7. Master category tabs above provide rapid filtering and jump controls with unclipped rounded-lg tabs.
 */
export default function AlbumsSection({ photos = [], onOpenAlbum }) {
  const [selectedMasterId, setSelectedMasterId] = useState(null); // id of active master folder if viewing its subcategories
  const tabScrollRef = useRef(null);

  const scrollTabs = (direction) => {
    if (tabScrollRef.current) {
      const scrollAmount = direction === 'left' ? -280 : 280;
      tabScrollRef.current.scrollBy({ left: scrollAmount, behavior: 'smooth' });
    }
  };

  // Filter out 'featured' folder/album so it never appears in albums or master tabs
  const validPhotos = useMemo(() => {
    return photos.filter((p) => p.category && p.category.toLowerCase() !== 'featured');
  }, [photos]);

  // Aggregate master folders and their nested subcategories preserving exact master folder structure order
  const masterFolders = useMemo(() => {
    const foldersMap = {};
    const masterOrder = [];

    validPhotos.forEach((photo) => {
      const cat = photo.category || 'misc';
      const isSub = cat.includes('/');
      const master = isSub ? cat.split('/')[0] : cat;

      if (!foldersMap[master]) {
        masterOrder.push(master);
        foldersMap[master] = {
          id: master,
          title: formatMasterFolderName(master),
          hasSubfolders: isSub,
          category: !isSub ? cat : undefined,
          subcategoriesMap: {},
          photos: [],
          totalPhotos: 0,
        };
      }

      if (isSub) {
        foldersMap[master].hasSubfolders = true;
        const [, sub] = cat.split('/');
        if (!foldersMap[master].subcategoriesMap[sub]) {
          foldersMap[master].subcategoriesMap[sub] = {
            category: cat,
            subKey: sub,
            title: formatSubcategoryName(sub),
            photos: [],
          };
        }
        foldersMap[master].subcategoriesMap[sub].photos.push(photo);
      }

      foldersMap[master].photos.push(photo);
      foldersMap[master].totalPhotos += 1;
    });

    // Finalize master folders array preserving the exact master folder structure order
    return masterOrder.map((masterId) => {
      const folder = foldersMap[masterId];

      // Determine master album display cover image
      let cover = null;
      if (masterId === 'events') {
        // Events master album tile pulls its cover specifically from the wedding subfolder
        const weddingPhotos = folder.photos.filter((p) => {
          const cat = (p.category || '').toLowerCase();
          return cat.includes('wedding');
        });

        // 1. Prefer explicit cover / keystone photo in wedding if present
        cover =
          weddingPhotos.find((p) => {
            const fname = (p.filename || '').toLowerCase();
            return p.isCover || p.isKeystone || fname.includes('cover') || fname.includes('keystone');
          }) ||
          // 2. Clean landscape _thumb.webp from wedding (aspectRatio 1.3 - 1.7)
          weddingPhotos.find((p) => p.aspectRatio && p.aspectRatio >= 1.3 && p.aspectRatio <= 1.7) ||
          // 3. Any horizontal landscape photo from wedding
          weddingPhotos.find((p) => (p.width && p.height ? p.width > p.height : (p.aspectRatio ? p.aspectRatio > 1.0 : false))) ||
          // 4. Fallback to any photo from wedding
          weddingPhotos[0];
      }

      // Default cover selection for other master folders
      if (!cover) {
        cover =
          folder.photos.find((p) => {
            const fname = (p.filename || '').toLowerCase();
            return p.isCover || p.isKeystone || fname.includes('cover') || fname.includes('keystone');
          }) ||
          folder.photos.find((p) => p.aspectRatio && p.aspectRatio >= 1.3 && p.aspectRatio <= 1.7) ||
          folder.photos[0];
      }

      let subcategories = [];
      if (folder.hasSubfolders && folder.subcategoriesMap) {
        subcategories = Object.values(folder.subcategoriesMap).map((sub) => {
          const subCover =
            sub.photos.find((p) => {
              const fname = (p.filename || '').toLowerCase();
              return p.isCover || p.isKeystone || fname.includes('cover') || fname.includes('keystone');
            }) ||
            sub.photos.find((p) => p.aspectRatio && p.aspectRatio >= 1.3 && p.aspectRatio <= 1.7) ||
            sub.photos[0];
          return {
            ...sub,
            count: sub.photos.length,
            cover: subCover,
          };
        });
      }

      return {
        ...folder,
        count: folder.totalPhotos,
        cover,
        subcategories,
      };
    });
  }, [validPhotos]);

  // Active master folder if selected
  const activeMasterFolder = useMemo(() => {
    if (!selectedMasterId) return null;
    return masterFolders.find((f) => f.id === selectedMasterId) || null;
  }, [selectedMasterId, masterFolders]);

  // Handle clicking a Master Album Tile or Tab
  const handleMasterClick = (folder) => {
    if (folder.hasSubfolders) {
      // Open clean subcategory view for this master folder
      setSelectedMasterId(folder.id);
      setTimeout(() => {
        const el = document.getElementById('albums');
        if (el) el.scrollIntoView({ behavior: 'smooth' });
      }, 50);
    } else {
      // Standalone master folder: open its expansive gallery view directly
      setSelectedMasterId(null);
      onOpenAlbum({
        category: folder.category,
        title: folder.title,
        photos: folder.photos,
        count: folder.count,
        cover: folder.cover,
      });
    }
  };

  return (
    <section
      id="albums"
      className="py-20 sm:py-24 bg-clay-surface/40 dark:bg-espresso-bg border-t border-clay-border/70 dark:border-espresso-border/70 transition-colors duration-300"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center flex flex-col items-center mb-10 sm:mb-12">
          <div className="text-clay-accent dark:text-espresso-accent mb-3">
            <svg
              width="36"
              height="36"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="mx-auto"
            >
              <path d="M12 22V8" />
              <path d="M12 8C12 4.5 14.5 2 18 2C18 5.5 15.5 8 12 8Z" />
              <path d="M12 12C12 9.5 9.5 7.5 6 8C6 11 8.5 12 12 12Z" />
              <path d="M12 16C12 13.5 14.5 12 17.5 12.5C17.5 15 15 16 12 16Z" />
            </svg>
          </div>

          <h2 className="font-display text-2xl sm:text-3xl md:text-4xl font-bold tracking-[0.22em] uppercase text-clay-text dark:text-espresso-text">
            Explore Albums
          </h2>
          <p className="mt-2 text-xs sm:text-sm text-clay-muted dark:text-espresso-muted font-light max-w-lg">
            Browse extensive photography collections by category
          </p>
        </div>

        {/* Master Folder Category Tabs Strip Above The Grid */}
        <div className="w-full mb-10 sm:mb-12">
          <div className="flex items-center gap-2 max-w-7xl mx-auto">
            {/* Left Scroll Button */}
            <button
              onClick={() => scrollTabs('left')}
              aria-label="Scroll tabs left"
              className="hidden sm:flex items-center justify-center p-2 rounded-lg border border-clay-border dark:border-espresso-border bg-clay-card dark:bg-espresso-surface text-clay-muted dark:text-espresso-muted hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-accent/50 shadow-2xs transition-all shrink-0 active:scale-95"
              title="Scroll master categories left"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>

            {/* Scrollable Tab Strip Container with Generous Horizontal Padding */}
            <div
              ref={tabScrollRef}
              className="w-full overflow-x-auto no-scrollbar py-2 px-4 sm:px-6 scroll-smooth"
            >
              <div className="flex items-center gap-2.5 sm:gap-3 w-max min-w-full justify-start 2xl:justify-center">
                {masterFolders.map((folder) => {
                  const isSelected = selectedMasterId === folder.id;

                  return (
                    <button
                      key={folder.id}
                      onClick={() => handleMasterClick(folder)}
                      className={`whitespace-nowrap px-4 py-2.5 rounded-lg text-xs font-semibold tracking-wider uppercase transition-all duration-200 flex items-center gap-2 shrink-0 border shadow-2xs ${
                        isSelected
                          ? 'bg-clay-accent text-white dark:bg-espresso-accent dark:text-espresso-bg border-clay-accent dark:border-espresso-accent shadow-xs scale-[1.02]'
                          : 'bg-clay-card dark:bg-espresso-surface text-clay-text dark:text-espresso-text hover:bg-clay-surface dark:hover:bg-espresso-card hover:border-clay-accent/50 border-clay-border dark:border-espresso-border active:scale-98'
                      }`}
                    >
                      {folder.hasSubfolders ? (
                        isSelected ? <FolderOpen className="w-3.5 h-3.5" /> : <Folder className="w-3.5 h-3.5" />
                      ) : (
                        <Layers className="w-3.5 h-3.5" />
                      )}
                      <span>{folder.title}</span>
                      <span
                        className={`text-[10px] px-1.5 py-0.5 rounded-md font-mono ${
                          isSelected
                            ? 'bg-white/25 text-white dark:bg-espresso-bg/30 dark:text-espresso-bg'
                            : 'bg-clay-surface text-clay-muted dark:bg-espresso-border dark:text-espresso-muted'
                        }`}
                      >
                        {folder.count}
                      </span>
                      {folder.hasSubfolders && (
                        <span className="text-[10px] opacity-70">
                          {isSelected ? '▲' : '▼'}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Right Scroll Button */}
            <button
              onClick={() => scrollTabs('right')}
              aria-label="Scroll tabs right"
              className="hidden sm:flex items-center justify-center p-2 rounded-lg border border-clay-border dark:border-espresso-border bg-clay-card dark:bg-espresso-surface text-clay-muted dark:text-espresso-muted hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-accent/50 shadow-2xs transition-all shrink-0 active:scale-95"
              title="Scroll master categories right"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* CONDITION A: Subcategory View (when viewer clicks a master folder that has subcategories) */}
        {activeMasterFolder && activeMasterFolder.hasSubfolders ? (
          <div className="mb-14 p-6 sm:p-10 rounded-3xl bg-clay-card dark:bg-espresso-surface border-2 border-clay-accent/40 dark:border-espresso-accent/40 shadow-md animate-in fade-in slide-in-from-top-2 duration-300">
            {/* Header: Back Button + Master Title & Stats */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-6 mb-8 border-b border-clay-border/70 dark:border-espresso-border/70 gap-4">
              <div>
                <button
                  onClick={() => setSelectedMasterId(null)}
                  className="inline-flex items-center gap-2 px-3.5 py-1.5 mb-3 rounded-full bg-clay-bg dark:bg-espresso-bg text-clay-text dark:text-espresso-text hover:text-clay-accent dark:hover:text-espresso-accent border border-clay-border dark:border-espresso-border text-xs font-semibold uppercase tracking-wider transition-all active:scale-95"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  <span>Return to All Master Albums</span>
                </button>

                <div className="flex items-center gap-3">
                  <FolderOpen className="w-6 h-6 text-clay-accent dark:text-espresso-accent shrink-0" />
                  <div>
                    <h3 className="font-display text-2xl sm:text-3xl md:text-4xl font-bold text-clay-text dark:text-espresso-text">
                      {activeMasterFolder.title}
                    </h3>
                    <p className="text-xs sm:text-sm text-clay-muted dark:text-espresso-muted font-light mt-0.5">
                      Explore {activeMasterFolder.subcategories.length} subcategory collections ({activeMasterFolder.count} photographs)
                    </p>
                  </div>
                </div>
              </div>

              <button
                onClick={() => setSelectedMasterId(null)}
                aria-label="Close subcategories view"
                className="self-start sm:self-center p-2.5 rounded-full bg-clay-bg dark:bg-espresso-bg hover:bg-clay-border dark:hover:bg-espresso-border text-clay-muted dark:text-espresso-muted hover:text-clay-text dark:hover:text-espresso-text transition-all"
                title="Return to Master Albums grid"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Subcategory Album Tiles Grid with Warm Dried-Clay (#d9c8b4) Caption Bar and Soil Typography (#231a15) */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 sm:gap-8">
              {activeMasterFolder.subcategories.map((sub) => {
                const coverUrl = getSafeImageUrl(sub.cover?.thumbnail || sub.cover?.full);

                return (
                  <div
                    key={sub.category}
                    onClick={() => onOpenAlbum(sub)}
                    className="group cursor-pointer rounded-2xl bg-clay-bg dark:bg-espresso-bg border border-clay-border dark:border-espresso-border shadow-xs hover:shadow-md transition-all duration-300 overflow-hidden flex flex-col hover:border-clay-accent/60 dark:hover:border-espresso-accent/60"
                  >
                    <div
                      onContextMenu={preventMediaAction}
                      className="protected-media relative aspect-[16/10] w-full overflow-hidden bg-clay-surface dark:bg-espresso-surface"
                    >
                      <ProtectedImage
                        src={coverUrl}
                        alt={sub.title}
                        loading="lazy"
                        className="w-full h-full object-cover object-center transition-transform duration-500 ease-out group-hover:scale-105"
                      />
                      <div className="absolute top-3.5 right-3.5 z-10">
                        <span className="px-3 py-1 rounded-full text-[10px] font-semibold tracking-wider uppercase bg-clay-card/90 dark:bg-espresso-surface/90 backdrop-blur-xs text-clay-text dark:text-espresso-text border border-clay-border dark:border-espresso-border shadow-2xs">
                          {sub.count} Photos
                        </span>
                      </div>
                    </div>

                    {/* Warm Light Sandy Brown / Dried Clay (#d9c8b4) Caption Bar with Deep Soil/Espresso Typography (#231a15) */}
                    <div className="p-5 bg-[#d9c8b4] flex items-center justify-between border-t border-[#c8b7a2]">
                      <div className="min-w-0 pr-3">
                        <h4 className="font-display text-lg sm:text-xl font-bold text-[#231a15] group-hover:text-[#82442a] transition-colors truncate">
                          {sub.title}
                        </h4>
                        <p className="text-xs text-[#5e4b3e] font-medium tracking-wide mt-0.5">
                          {sub.count} Photographs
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
        ) : (
          /* CONDITION B: Main Grid of Master Album Folders ONLY (No subcategories on the main grid) */
          /* Every Album Tile has Warm Dried-Clay (#d9c8b4) Caption Bar with Deep Soil Typography (#231a15) */
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 sm:gap-8">
            {masterFolders.map((folder) => {
              const coverUrl = getSafeImageUrl(folder.cover?.thumbnail || folder.cover?.full);

              return (
                <div
                  key={folder.id}
                  onClick={() => handleMasterClick(folder)}
                  className="group cursor-pointer rounded-2xl bg-clay-card dark:bg-espresso-surface border border-clay-border dark:border-espresso-border shadow-xs hover:shadow-md transition-all duration-300 overflow-hidden flex flex-col hover:border-clay-accent/50 dark:hover:border-espresso-accent/50"
                >
                  {/* Clean 16:10 Cover Photo Frame */}
                  <div
                    onContextMenu={preventMediaAction}
                    className="protected-media relative aspect-[16/10] w-full overflow-hidden bg-clay-surface dark:bg-espresso-bg"
                  >
                    <ProtectedImage
                      src={coverUrl}
                      alt={folder.title}
                      loading="lazy"
                      className="w-full h-full object-cover object-center transition-transform duration-700 ease-out group-hover:scale-105"
                    />
                    <div className="absolute inset-0 bg-black/10 group-hover:bg-black/0 transition-colors pointer-events-none" />

                    {/* Photo Count & Collection Badge on Top Right */}
                    <div className="absolute top-3.5 right-3.5 z-10">
                      <span className="px-3 py-1 rounded-full text-[11px] font-medium tracking-wider uppercase bg-clay-bg/90 dark:bg-espresso-bg/90 backdrop-blur-xs text-clay-text dark:text-espresso-text border border-clay-border/80 dark:border-espresso-border/80 shadow-2xs">
                        {folder.count} Photos
                      </span>
                    </div>

                    {/* Master Subfolder Indicator Tag on Bottom Left */}
                    {folder.hasSubfolders && (
                      <div className="absolute bottom-3.5 left-3.5 z-10">
                        <span className="px-2.5 py-0.5 rounded-md text-[10px] font-semibold tracking-wider uppercase bg-clay-accent/90 text-white backdrop-blur-xs shadow-2xs flex items-center gap-1.5">
                          <Folder className="w-3 h-3" />
                          <span>{folder.subcategories.length} Collections Inside</span>
                        </span>
                      </div>
                    )}
                  </div>

                  {/* Warm Light Sandy Brown / Dried Clay (#d9c8b4) Caption Bar with Deep Soil/Espresso Typography (#231a15) */}
                  <div className="p-5 bg-[#d9c8b4] flex items-center justify-between border-t border-[#c8b7a2]">
                    <div className="min-w-0 pr-3">
                      <h3 className="font-display text-lg sm:text-xl font-bold text-[#231a15] group-hover:text-[#82442a] transition-colors truncate">
                        {folder.title}
                      </h3>
                      <p className="text-xs text-[#5e4b3e] font-medium tracking-wide mt-0.5">
                        {folder.hasSubfolders
                          ? `${folder.subcategories.length} Subcategory Collections`
                          : `${folder.count} Photographs`}
                      </p>
                    </div>

                    {/* Action Arrow Button */}
                    <div className="w-8 h-8 rounded-full bg-[#231a15]/10 border border-[#231a15]/20 flex items-center justify-center text-[#231a15] group-hover:bg-[#231a15] group-hover:text-[#f5efe8] transition-all shrink-0">
                      <ArrowRight className="w-4 h-4 transition-transform group-hover:translate-x-0.5" />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
