(function(){
  'use strict';
  
  // Guard against multiple initializations
  if (typeof window === 'undefined') return;
  if (window.PTC_INITIALIZED) return;
  if (!window.PTC_CONFIG) return;

  const C = window.PTC_CONFIG;
  const fabMount = document.getElementById('ptc-fab');
  const container = document.getElementById('ptc-container');
  if (!fabMount || !container) return;

  // Mark as initialized
  window.PTC_INITIALIZED = true;

  container.style.zIndex = String(C.zIndex || 999997);

  const btn = document.createElement('button');
  btn.id = 'ptc-btn';
  btn.type = 'button';
  btn.className = 'ptc-chat-button';
  
  const botImg = document.createElement('img');
  botImg.src = C.botIconUrl || (C.pluginUrl + 'assets/images/chat-img.svg');
  botImg.alt = 'Chatbot';
  botImg.className = 'ptc-bot-icon';
  botImg.draggable = false;
  btn.appendChild(botImg);
  
  const chatIconUrl = C.botIconUrl || (C.pluginUrl + 'assets/images/chat-img.svg');
  const closeIconUrl = C.closeIconUrl || (C.pluginUrl + 'assets/images/cancel-img.svg');
  
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-label', 'Open chatbot');
  btn.setAttribute('role', 'button');

  const iframe = document.createElement('iframe');
  iframe.id = 'ptc-iframe';
  iframe.src = C.iframeSrc;
  iframe.width = C.width;
  iframe.height = C.height;
  iframe.style.display = 'none';
  iframe.loading = 'lazy';
  iframe.referrerPolicy = 'no-referrer-when-downgrade';
  iframe.setAttribute('title', 'Pain Telehealth Chatbot');
  iframe.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox');
  container.appendChild(iframe);
  container.appendChild(btn);

  document.documentElement.classList.add(C.position === 'left' ? 'ptc-left' : 'ptc-right');
  document.documentElement.style.setProperty('--ptc-theme', C.themeColor || '#0a6cff');

  function toggle(open) {
    const isOpen = (typeof open === 'boolean') ? open : (iframe.style.display === 'none');
    
    iframe.style.display = isOpen ? 'block' : 'none';
    
    btn.setAttribute('aria-expanded', String(isOpen));
    
    botImg.classList.add('switching');
    
    // Prevent body scroll on mobile when chat is open
    if (window.innerWidth <= 480) {
      if (isOpen) {
        document.body.style.overflow = 'hidden';
        document.body.style.position = 'fixed';
        document.body.style.width = '100%';
        document.body.style.height = '100%';
      } else {
        document.body.style.overflow = '';
        document.body.style.position = '';
        document.body.style.width = '';
        document.body.style.height = '';
      }
    }
    
    setTimeout(() => {
      if (isOpen) {
        botImg.src = closeIconUrl;
        botImg.alt = 'Close chatbot';
        btn.setAttribute('aria-label', 'Close chatbot');
        // Set focus to iframe after a short delay to ensure it's ready
        setTimeout(() => {
          try { iframe.focus(); } catch(e){}
        }, 100);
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

  // Use capture phase and stopPropagation to prevent conflicts
  btn.addEventListener('click', function(e) {
    e.preventDefault();
    e.stopPropagation();
    e.stopImmediatePropagation();
    toggle();
  }, { capture: true });
  
  // Prevent drag events on button
  btn.addEventListener('dragstart', function(e) {
    e.preventDefault();
  });
  
  // Click backdrop to close on mobile
  if (window.innerWidth <= 480) {
    container.addEventListener('click', function(e) {
      if (e.target === container && iframe.style.display === 'block') {
        e.preventDefault();
        e.stopPropagation();
        toggle(false);
      }
    });
  }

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
    } catch(e){
      console.warn('PTC: Failed to send init message to iframe', e);
    }
  });

  // Handle messages from iframe with origin validation
  window.addEventListener('message', (ev) => {
    if (!ev || !ev.data || typeof ev.data !== 'object') return;
    
    // Basic origin check - only allow messages from our iframe or specific domains
    try {
      const iframeSrc = new URL(C.iframeSrc);
      const eventOrigin = new URL(ev.origin);
      if (eventOrigin.origin !== iframeSrc.origin) {
        // Allow only if it's from our expected iframe domain
        return;
      }
    } catch(e) {
      // If URL parsing fails, allow it (for backwards compatibility)
    }
    
    if (ev.data.type === 'PTC_CLOSE') {
      toggle(false);
    } else if (ev.data.type === 'PTC_OPEN') {
      toggle(true);
    } else if (ev.data.type === 'PTC_RESIZE') {
      const { width, height } = ev.data.payload || {};
      if (Number.isFinite(width))  iframe.width  = Math.max(300, width);
      if (Number.isFinite(height)) iframe.height = Math.max(420, height);
    }
  }, false);

  let resizeTimeout;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimeout);
    resizeTimeout = setTimeout(() => {
      adjustIframeWidth();
      
      // Update body scroll lock on orientation change
      if (iframe.style.display === 'block' && window.innerWidth <= 480) {
        document.body.style.overflow = 'hidden';
        document.body.style.position = 'fixed';
        document.body.style.width = '100%';
      }
    }, 150);
  });

  function adjustIframeWidth() {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    
    // Mobile
    if (vw <= 480) {
      iframe.style.width = '100vw';
      iframe.style.height = '100vh';
      iframe.style.maxWidth = '100vw';
      iframe.style.maxHeight = '100vh';
      iframe.style.borderRadius = '0';
      iframe.removeAttribute('width');
      iframe.removeAttribute('height');
    } 
    // Tablet
    else if (vw <= 768 || (vw <= 1024 && vh <= 768)) {
      iframe.style.width = '380px';
      iframe.style.height = '580px';
      iframe.style.maxWidth = 'calc(100vw - 40px)';
      iframe.style.maxHeight = 'calc(100vh - 40px)';
      iframe.style.borderRadius = '14px';
      iframe.removeAttribute('width');
      iframe.removeAttribute('height');
    } 
    // Desktop
    else {
      iframe.style.width = C.width + 'px';
      iframe.style.height = C.height + 'px';
      iframe.style.maxWidth = 'none';
      iframe.style.maxHeight = 'none';
      iframe.style.borderRadius = '14px';
      iframe.removeAttribute('width');
      iframe.removeAttribute('height');
    }
  }

  adjustIframeWidth();
  
  // Cleanup on page unload
  window.addEventListener('beforeunload', () => {
    try {
      document.body.style.overflow = '';
      document.body.style.position = '';
      document.body.style.width = '';
      document.body.style.height = '';
    } catch(e){}
  });
})();
