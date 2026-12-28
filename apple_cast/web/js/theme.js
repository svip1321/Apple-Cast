(() => {
  const picker = document.getElementById('interface-theme');
  const systemTheme = matchMedia('(prefers-color-scheme: dark)');
  const key = 'apple-cast-theme';
  const themes = ['auto', 'dark', 'light'];
  try {
    const saved = localStorage.getItem(key);
    if (themes.includes(saved)) picker.value = saved;
  } catch {}

  function applyTheme() {
    const dark = picker.value === 'dark' || (picker.value === 'auto' && systemTheme.matches);
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    window.pywebview?.api?.set_interface_theme?.(dark).catch(console.error);
  }

  picker.addEventListener('change', () => {
    try { localStorage.setItem(key, picker.value); } catch {}
    applyTheme();
  });
  systemTheme.addEventListener('change', applyTheme);
  window.addEventListener('pywebviewready', applyTheme);
  applyTheme();
})();
