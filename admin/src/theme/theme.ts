/** The theme choice is stored in localStorage; "system" follows the OS setting. */
export type ThemeChoice = "system" | "light" | "dark";
export const THEME_KEY = "recraft-admin-theme";

/**
 * Runs before first paint (inlined in <head>) so the page never flashes the wrong theme.
 * Kept as a string because it executes outside React.
 */
export const themeBootScript = `(function(){try{var c=localStorage.getItem('${THEME_KEY}')||'system';var d=c==='dark'||(c==='system'&&matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.dataset.theme=d?'dark':'light';}catch(e){}})();`;
