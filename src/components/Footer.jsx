'use client';

import { Instagram, ArrowUp } from 'lucide-react';

export default function Footer() {
  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <footer
      className="pt-12 pb-12 border-t border-clay-border/70 dark:border-espresso-border/70 bg-clay-bg dark:bg-espresso-bg text-clay-muted dark:text-espresso-muted text-xs transition-colors"
      style={{
        paddingBottom: 'calc(3rem + env(safe-area-inset-bottom, 0px))',
        paddingLeft: 'env(safe-area-inset-left, 0px)',
        paddingRight: 'env(safe-area-inset-right, 0px)',
      }}
    >
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-6">
        {/* Left: Minimal Copyright */}
        <p className="text-clay-text/90 dark:text-espresso-text/90 font-medium tracking-wide text-center sm:text-left">
          © 2026 Fill The Frame Photography. All rights reserved.
        </p>

        {/* Center: Instagram Link */}
        <div className="flex items-center gap-4">
          <a
            href="https://instagram.com/acordandrew"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1.5 text-clay-muted dark:text-espresso-muted hover:text-clay-accent dark:hover:text-espresso-accent transition-colors font-medium"
          >
            <Instagram className="w-4 h-4" />
            <span>@acordandrew</span>
          </a>
        </div>

        {/* Right: Minimal Back to Top Button */}
        <button
          onClick={scrollToTop}
          aria-label="Back to top"
          className="flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-clay-border dark:border-espresso-border text-clay-muted dark:text-espresso-muted hover:text-clay-text dark:hover:text-espresso-text hover:border-clay-accent/40 transition-all text-[11px] tracking-wider uppercase active:scale-95 bg-clay-card/60 dark:bg-espresso-surface/60"
        >
          <span>Back to Top</span>
          <ArrowUp className="w-3.5 h-3.5" />
        </button>
      </div>
    </footer>
  );
}
