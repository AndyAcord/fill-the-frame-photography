'use client';

/**
 * Shared handler to suppress browser context menus and drag operations on protected photos.
 */
export function preventMediaAction(e) {
  e.preventDefault();
}

/**
 * Transparent protective overlay shield placed inside a relative image wrapper
 * so right-clicks, taps, and mobile long-presses hit this empty layer instead of
 * the underlying WebP asset.
 */
export function ProtectionShield({ className = 'z-[5]' }) {
  return (
    <div
      aria-hidden="true"
      onContextMenu={preventMediaAction}
      onDragStart={preventMediaAction}
      className={`protected-media absolute inset-0 pointer-events-auto bg-transparent select-none ${className}`}
    />
  );
}

/**
 * Renders an image with drag, selection, context-menu, and long-press save deterrence,
 * paired with an optional transparent overlay shield inside the parent relative wrapper.
 */
export default function ProtectedImage({
  src,
  alt,
  className = '',
  withShield = true,
  shieldClassName = 'z-[5]',
  ...props
}) {
  return (
    <>
      <img
        src={src}
        alt={alt}
        draggable={false}
        onDragStart={preventMediaAction}
        onContextMenu={preventMediaAction}
        className={`protected-media select-none pointer-events-none ${className}`}
        {...props}
      />
      {withShield && <ProtectionShield className={shieldClassName} />}
    </>
  );
}
