'use client';

import { useState, useEffect } from 'react';
import { Sun, Moon, Instagram, Menu, X, ArrowUpRight } from 'lucide-react';

export default function Navbar({ activeTab, onTabSelect }) {
  const [theme, setTheme] = useState('dark');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    try {
      const stored = localStorage.getItem('theme');
      if (stored === 'light') {
        setTheme('light');
        document.documentElement.classList.remove('dark');
        document.documentElement.classList.add('light');
      } else {
        setTheme('dark');
        document.documentElement.classList.add('dark');
        document.documentElement.classList.remove('light');
      }
    } catch (_) {}
  }, []);

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    try {
      localStorage.setItem('theme', next);
      if (next === 'light') {
        document.documentElement.classList.remove('dark');
        document.documentElement.classList.add('light');
      } else {
        document.documentElement.classList.add('dark');
        document.documentElement.classList.remove('light');
      }
    } catch (_) {}
  };

  const handleLinkClick = (tabId) => {
    if (onTabSelect) {
      onTabSelect(tabId);
    }
    setMobileMenuOpen(false);
  };

  return (
    <header
      className="sticky top-0 z-40 bg-clay-bg/95 dark:bg-espresso-bg/95 backdrop-blur-md border-b border-clay-border dark:border-espresso-border pb-3.5 sm:pb-4 transition-colors duration-300"
      style={{
        paddingTop: 'calc(0.875rem + env(safe-area-inset-top, 0px))',
        paddingLeft: 'env(safe-area-inset-left, 0px)',
        paddingRight: 'env(safe-area-inset-right, 0px)',
      }}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 flex items-center justify-between">
        {/* Left Side: Stacked Brand Lockup */}
        <button
          onClick={() => handleLinkClick('home')}
          className="group flex flex-col items-start text-left transition-transform active:scale-98"
        >
          <span className="font-display font-bold text-base sm:text-lg tracking-[0.18em] uppercase text-clay-text dark:text-espresso-text group-hover:text-clay-accent dark:group-hover:text-espresso-accent transition-colors leading-none mb-1">
            Fill The Frame
          </span>
          <span className="text-[9px] sm:text-[10px] font-semibold tracking-[0.32em] uppercase text-clay-accent dark:text-espresso-accent leading-none">
            Photography
          </span>
        </button>

        {/* Right Side: Clean Navigation Tabs (Featured, Albums, Contact & Links), Instagram & Theme Toggle */}
        <div className="flex items-center gap-6 sm:gap-8">
          {/* Desktop Navigation Links in Order: Featured, Albums, Contact & Links */}
          <nav className="hidden md:flex items-center gap-7 text-xs uppercase tracking-[0.18em] font-medium">
            <button
              onClick={() => handleLinkClick('featured')}
              className={`transition-colors py-1 border-b-2 ${
                activeTab === 'featured'
                  ? 'text-clay-text dark:text-espresso-text border-clay-accent dark:border-espresso-accent font-semibold'
                  : 'text-clay-muted dark:text-espresso-muted border-transparent hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-border'
              }`}
            >
              Featured
            </button>
            <button
              onClick={() => handleLinkClick('albums')}
              className={`transition-colors py-1 border-b-2 ${
                activeTab === 'albums'
                  ? 'text-clay-text dark:text-espresso-text border-clay-accent dark:border-espresso-accent font-semibold'
                  : 'text-clay-muted dark:text-espresso-muted border-transparent hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-border'
              }`}
            >
              Albums
            </button>
            <button
              onClick={() => handleLinkClick('contact')}
              className={`transition-colors py-1 border-b-2 ${
                activeTab === 'contact'
                  ? 'text-clay-text dark:text-espresso-text border-clay-accent dark:border-espresso-accent font-semibold'
                  : 'text-clay-muted dark:text-espresso-muted border-transparent hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-border'
              }`}
            >
              Contact & Links
            </button>
          </nav>

          <div className="flex items-center gap-2.5 sm:gap-3">
            {/* Instagram Icon Link */}
            <a
              href="https://instagram.com/acordandrew"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Instagram @acordandrew"
              className="p-2 rounded-full border border-clay-border dark:border-espresso-border text-clay-muted dark:text-espresso-muted hover:text-clay-accent dark:hover:text-espresso-accent hover:border-clay-accent/40 bg-clay-surface/80 dark:bg-espresso-surface/80 transition-all active:scale-95"
              title="@acordandrew on Instagram"
            >
              <Instagram className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
            </a>

            {/* Compact Light / Dark Theme Toggle */}
            <button
              onClick={toggleTheme}
              aria-label="Toggle dark/light theme"
              className="p-2 rounded-full border border-clay-border dark:border-espresso-border text-clay-muted dark:text-espresso-muted hover:text-clay-accent dark:hover:text-espresso-accent hover:border-clay-accent/40 bg-clay-surface/80 dark:bg-espresso-surface/80 transition-all active:scale-95"
              title={theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Espresso Mode'}
            >
              {theme === 'dark' ? (
                <Sun className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-espresso-accent" />
              ) : (
                <Moon className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-clay-accent" />
              )}
            </button>

            {/* Mobile Menu Button */}
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              aria-label="Open navigation menu"
              className="md:hidden p-2 rounded-full border border-clay-border dark:border-espresso-border text-clay-text dark:text-espresso-text bg-clay-surface/80 dark:bg-espresso-surface/80"
            >
              {mobileMenuOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Menu Dropdown */}
      {mobileMenuOpen && (
        <div className="md:hidden bg-clay-bg/98 dark:bg-espresso-bg/98 backdrop-blur-xl border-b border-clay-border dark:border-espresso-border px-6 py-4 mt-2 flex flex-col gap-2.5 shadow-sm animate-in fade-in slide-in-from-top-2 duration-200">
          <button
            onClick={() => handleLinkClick('featured')}
            className={`text-left text-xs uppercase tracking-widest font-semibold py-2 px-3 rounded-md transition-colors ${
              activeTab === 'featured'
                ? 'bg-clay-accent text-white dark:bg-espresso-accent dark:text-espresso-bg'
                : 'text-clay-text dark:text-espresso-text hover:bg-clay-surface'
            }`}
          >
            Featured
          </button>
          <button
            onClick={() => handleLinkClick('albums')}
            className={`text-left text-xs uppercase tracking-widest font-semibold py-2 px-3 rounded-md transition-colors ${
              activeTab === 'albums'
                ? 'bg-clay-accent text-white dark:bg-espresso-accent dark:text-espresso-bg'
                : 'text-clay-text dark:text-espresso-text hover:bg-clay-surface'
            }`}
          >
            Albums
          </button>
          <button
            onClick={() => handleLinkClick('contact')}
            className={`text-left text-xs uppercase tracking-widest font-semibold py-2 px-3 rounded-md transition-colors ${
              activeTab === 'contact'
                ? 'bg-clay-accent text-white dark:bg-espresso-accent dark:text-espresso-bg'
                : 'text-clay-text dark:text-espresso-text hover:bg-clay-surface'
            }`}
          >
            Contact & Links
          </button>
          <div className="pt-2 border-t border-clay-border dark:border-espresso-border flex items-center justify-between">
            <a
              href="https://instagram.com/acordandrew"
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1.5 text-xs text-clay-muted dark:text-espresso-muted hover:text-clay-accent"
            >
              <Instagram className="w-3.5 h-3.5" />
              <span>@acordandrew</span>
              <ArrowUpRight className="w-3 h-3" />
            </a>
            <span className="text-[10px] uppercase tracking-wider text-clay-muted/70">
              © 2026 Fill The Frame
            </span>
          </div>
        </div>
      )}
    </header>
  );
}
