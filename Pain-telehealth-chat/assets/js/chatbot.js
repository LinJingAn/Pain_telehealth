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
  
  const botImg = document.createElement('img');
  botImg.src = C.botIconUrl || (C.pluginUrl + 'assets/images/chat-img.svg');
  botImg.alt = 'Chatbot';
  botImg.className = 'ptc-bot-icon';
  btn.appendChild(botImg);
  
  const chatIconUrl = C.botIconUrl || (C.pluginUrl + 'assets/images/chat-img.svg');
  const closeIconUrl = C.closeIconUrl || (C.pluginUrl + 'assets/images/cancel-img.svg');
  
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-label', 'Open chatbot');

  const iframe = document.createElement('iframe');
  iframe.id = 'ptc-iframe';
  iframe.src = C.iframeSrc;
  iframe.width = C.width;
  iframe.height = C.height;
  iframe.style.display = 'none';
  iframe.loading = 'lazy';
  iframe.referrerPolicy = 'no-referrer-when-downgrade';
  container.appendChild(iframe);
  container.appendChild(btn)

  document.documentElement.classList.add(C.position === 'left' ? 'ptc-left' : 'ptc-right');
  document.documentElement.style.setProperty('--ptc-theme', C.themeColor || '#0a6cff');

  function toggle(open) {
    const isOpen = (typeof open === 'boolean') ? open : (iframe.style.display === 'none');
    
    iframe.style.display = isOpen ? 'block' : 'none';
    
    btn.setAttribute('aria-expanded', String(isOpen));
    
    botImg.classList.add('switching');
    
    setTimeout(() => {
      if (isOpen) {
        botImg.src = closeIconUrl;
        botImg.alt = 'Close chatbot';
        btn.setAttribute('aria-label', 'Close chatbot');
        iframe.focus();
      } else {
        botImg.src = chatIconUrl;
        botImg.alt = 'Open chatbot';
        btn.setAttribute('aria-label', 'Open chatbot');
      }
      
      setTimeout(() => {
        botImg.classList.remove('switching');
      }, 50);
    }, 100);
    
    try {
      sessionStorage.setItem('ptc_open', isOpen ? '1' : '0');
    } catch(e){}
  }

  btn.addEventListener('click', () => toggle());

  const saved = (()=>{
    try { return sessionStorage.getItem('ptc_open'); } catch(e){ return null; }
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

  let resizeTimeout;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimeout);
    resizeTimeout = setTimeout(() => {
      adjustIframeWidth();
    }, 150);
  });

  function adjustIframeWidth() {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    
    if (vw <= 768 || (vw <= 1024 && vh <= 768)) {
      iframe.style.height = '80vh';
      iframe.setAttribute('height', vh);
    } else 
      if (vw <= 1024 && vh > 480) {
      iframe.style.width = '420px';
      iframe.style.height = C.height + 'px';
      iframe.style.maxWidth = 'none';
      iframe.style.maxHeight = 'none';
      iframe.style.borderRadius = '14px';
      iframe.removeAttribute('height');
    } else {
      iframe.style.width = C.width + 'px';
      iframe.style.height = C.height + 'px';
      iframe.style.maxWidth = 'none';
      iframe.style.maxHeight = 'none';
      iframe.style.borderRadius = '14px';
      iframe.removeAttribute('height');
    }
  }

  adjustIframeWidth();
})();
