/**
 * Photography asset & metadata formatting utilities
 */

/**
 * Ensures file URLs with spaces or special characters (e.g. 'birds of a feather'
 * or 'reptiles & fish') are safely encoded for browsers.
 */
export function getSafeImageUrl(path) {
  if (!path) return '';
  return encodeURI(path);
}

/**
 * Returns a human-readable title if present, or null if it matches a raw camera tag (e.g. DSC_xxxx).
 * Never displays raw DSC or IMG camera tags to the viewer.
 */
export function getCleanTitle(photo) {
  if (!photo) return null;

  if (photo.title && typeof photo.title === 'string') {
    const trimmed = photo.title.trim();
    const upper = trimmed.toUpperCase();
    if (!upper.startsWith('DSC_') && !upper.startsWith('IMG_') && !upper.startsWith('DSCN')) {
      return trimmed;
    }
  }

  return null;
}

/**
 * Helper to capitalize words cleanly without altering or appending invented terms
 */
function capitalizeWords(text) {
  if (!text) return '';
  return text
    .replace(/_/g, ' ')
    .split(' ')
    .map((word, i) => {
      const lower = word.toLowerCase();
      if (i > 0 && (lower === 'of' || lower === 'a' || lower === 'and' || lower === '&')) {
        return lower;
      }
      return word.charAt(0).toUpperCase() + word.slice(1);
    })
    .join(' ');
}

/**
 * Format category path into clean capitalization without altering, combining,
 * or adding any invented words or terms.
 * Example: 'architecture' -> 'Architecture', 'landscapes/mountains' -> 'Landscapes / Mountains'
 */
export function formatCategoryName(category) {
  if (!category) return 'Album';
  if (category.includes('/')) {
    return category.split('/').map(capitalizeWords).join(' / ');
  }
  return capitalizeWords(category);
}

/**
 * Formats just the subcategory portion
 * Example: 'mountains' -> 'Mountains', 'reptiles & fish' -> 'Reptiles & Fish'
 */
export function formatSubcategoryName(subcategory) {
  return capitalizeWords(subcategory);
}

/**
 * Formats top-level master folder name
 * Example: 'landscapes' -> 'Landscapes', 'zoo animals' -> 'Zoo Animals'
 */
export function formatMasterFolderName(folder) {
  return capitalizeWords(folder);
}
