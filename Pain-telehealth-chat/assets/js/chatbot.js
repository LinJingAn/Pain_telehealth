(function(){
  if (typeof window === 'undefined') return;
  if (!window.PTC_CONFIG) return;

  const C = window.PTC_CONFIG;
  const fabMount = document.getElementById('ptc-fab');
  const container = document.getElementById('ptc-container');
  if (!fabMount || !container) return;

  container.style.zIndex = String(C.zIndex);

  const btn = document.createElement('button');
  btn.id = 'ptc-btn';
  btn.type = 'button';
  btn.innerHTML = '<span class="ptc-icon-robot"></span>';
  btn.setAttribute('aria-expanded', 'false');
  fabMount.appendChild(btn);

  const iframe = document.createElement('iframe');
  iframe.id = 'ptc-iframe';
  iframe.src = C.iframeSrc;
  iframe.width = C.width;
  iframe.height = C.height;
  iframe.style.display = 'none';
  iframe.loading = 'lazy';
  iframe.referrerPolicy = 'no-referrer-when-downgrade';
  container.appendChild(iframe);

  document.documentElement.classList.add(C.position === 'left' ? 'ptc-left' : 'ptc-right');
  document.documentElement.style.setProperty('--ptc-theme', C.themeColor || '#0a6cff');

  function toggle(open) {
    const isOpen = (typeof open === 'boolean') ? open : (iframe.style.display === 'none');
    iframe.style.display = isOpen ? 'block' : 'none';
    btn.setAttribute('aria-expanded', String(isOpen));
    if (isOpen) iframe.focus();
    try {
      localStorage.setItem('ptc_open', isOpen ? '1' : '0');
    } catch(e){}
  }

  btn.addEventListener('click', () => toggle());

  const saved = (()=>{
    try { return localStorage.getItem('ptc_open'); } catch(e){ return null; }
  })();
  if (C.openOnLoad || saved === '1') toggle(true);

  iframe.addEventListener('load', () => {
    try {
      iframe.contentWindow.postMessage({
        type: 'PTC_INIT',
        payload: {
          language: C.language,
          siteName: C.siteName,
          showMotivation: C.showMotivation,
          apiBaseUrl: C.apiBaseUrl || null
        }
      }, '*');
    } catch(e){}
  });

  window.addEventListener('message', (ev) => {
    if (!ev || !ev.data || typeof ev.data !== 'object') return;
    if (ev.data.type === 'PTC_CLOSE') toggle(false);
    if (ev.data.type === 'PTC_OPEN') toggle(true);
    if (ev.data.type === 'PTC_RESIZE') {
      const { width, height } = ev.data.payload || {};
      if (Number.isFinite(width))  iframe.width  = Math.max(300, width);
      if (Number.isFinite(height)) iframe.height = Math.max(420, height);
    }
  });
})();
