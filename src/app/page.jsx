'use client';

import { useState, useMemo, useEffect } from 'react';
import Navbar from '../components/Navbar';
import Hero from '../components/Hero';
import FeaturedAlbums from '../components/FeaturedAlbums';
import AlbumsSection from '../components/AlbumsSection';
import AlbumView from '../components/AlbumView';
import Lightbox from '../components/Lightbox';
import Contact from '../components/Contact';
import Footer from '../components/Footer';
import { formatCategoryName } from '../utils/format';

// Static import of photo dataset
import photosData from '../data/photos.json';

export default function HomePage() {
  const [activeTab, setActiveTab] = useState('featured');
  const [activeAlbum, setActiveAlbum] = useState(null);
  const [selectedPhoto, setSelectedPhoto] = useState(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [currentList, setCurrentList] = useState(photosData);

  // Prevent Ctrl+S / Cmd+S page/image saving shortcuts while browsing the galleries
  useEffect(() => {
    const handleSaveShortcut = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
      }
    };

    window.addEventListener('keydown', handleSaveShortcut);
    return () => window.removeEventListener('keydown', handleSaveShortcut);
  }, []);

  // Group all photos into albums with cover photos and exact counts (excluding featured),
  // preserving the exact master folder and subcategory order from photos.json
  const allAlbums = useMemo(() => {
    const map = {};
    const albumOrder = [];

    photosData
      .filter((photo) => photo.category && photo.category.toLowerCase() !== 'featured')
      .forEach((photo) => {
        const catKey = photo.category || 'misc';
        if (!map[catKey]) {
          albumOrder.push(catKey);
          map[catKey] = {
            category: catKey,
            title: formatCategoryName(catKey),
            photos: [],
          };
        }
        map[catKey].photos.push(photo);
      });

    return albumOrder.map((catKey) => {
      const album = map[catKey];
      const cover =
        album.photos.find((p) => {
          const fname = (p.filename || '').toLowerCase();
          return p.isCover || p.isKeystone || fname.includes('cover') || fname.includes('keystone');
        }) ||
        album.photos.find((p) => p.aspectRatio && p.aspectRatio >= 1.3 && p.aspectRatio <= 1.7) ||
        album.photos[0];

      return {
        ...album,
        count: album.photos.length,
        cover,
      };
    });
  }, []);

  // Tab Selection Navigation
  const handleTabSelect = (tabId) => {
    setActiveTab(tabId);
    if (activeAlbum) {
      setActiveAlbum(null);
    }

    if (tabId === 'home') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }

    setTimeout(() => {
      const el = document.getElementById(tabId);
      if (el) {
        el.scrollIntoView({ behavior: 'smooth' });
      } else {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    }, 50);
  };

  // Handlers for Albums
  const handleOpenAlbum = (album) => {
    setActiveAlbum(album);
    setActiveTab('albums');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleBackToAlbums = () => {
    setActiveAlbum(null);
    setTimeout(() => {
      const el = document.getElementById('albums');
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }, 50);
  };

  // Lightbox Handlers
  const handleSelectPhoto = (photo, index = 0, list = photosData) => {
    setSelectedPhoto(photo);
    setCurrentIndex(index);
    setCurrentList(list);
  };

  const handleCloseLightbox = () => {
    setSelectedPhoto(null);
  };

  const handlePrevPhoto = () => {
    if (!currentList || currentList.length === 0) return;
    const nextIdx = (currentIndex - 1 + currentList.length) % currentList.length;
    setCurrentIndex(nextIdx);
    setSelectedPhoto(currentList[nextIdx]);
  };

  const handleNextPhoto = () => {
    if (!currentList || currentList.length === 0) return;
    const nextIdx = (currentIndex + 1) % currentList.length;
    setCurrentIndex(nextIdx);
    setSelectedPhoto(currentList[nextIdx]);
  };

  return (
    <main className="min-h-screen bg-espresso-bg text-espresso-text dark:bg-espresso-bg dark:text-espresso-text transition-colors duration-300">
      {/* Top Navigation Bar with Links: Featured, Albums, Contact & Links */}
      <Navbar activeTab={activeTab} onTabSelect={handleTabSelect} />

      {/* Main Content Area */}
      {activeAlbum ? (
        /* Expansive Album View */
        <AlbumView
          album={activeAlbum}
          onBack={handleBackToAlbums}
          onSelectPhoto={(photo, index, albumPhotos) => {
            handleSelectPhoto(photo, index, albumPhotos);
          }}
        />
      ) : (
        /* Main Showcase View */
        <>
          {/* Calm & Steady Landscape Hero Banner */}
          <Hero photos={photosData} />

          {/* Featured Section Cycling 3 Albums Every 4 Hours */}
          <FeaturedAlbums
            albums={allAlbums}
            onOpenAlbum={handleOpenAlbum}
          />

          {/* Explore Albums: Master Folder Category Tabs, Subcategory Window & All Album Tiles */}
          <AlbumsSection
            photos={photosData}
            onOpenAlbum={handleOpenAlbum}
          />
        </>
      )}

      {/* Dedicated Contact & Links Section */}
      <Contact />

      {/* Clean Minimal Footer */}
      <Footer />

      {/* Full-Screen Lightbox Modal */}
      {selectedPhoto && (
        <Lightbox
          photo={selectedPhoto}
          currentIndex={currentIndex}
          totalPhotos={currentList.length}
          onClose={handleCloseLightbox}
          onPrev={handlePrevPhoto}
          onNext={handleNextPhoto}
        />
      )}
    </main>
  );
}
