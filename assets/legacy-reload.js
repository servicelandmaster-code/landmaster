/* A browser that still has the previous (React) version of the site cached asks for its old script
   files. They no longer exist, so this file answers instead and reloads the page once: the fresh
   page is the current static site. */
try {
  if (!sessionStorage.getItem('lm-legacy-reload')) {
    sessionStorage.setItem('lm-legacy-reload', '1');
    location.reload();
  }
} catch (e) { location.reload(); }
