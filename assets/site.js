/* LAND-MASTER: header on scroll, mobile menu, lead forms (Netlify Forms). No dependencies. */
(function () {
  var T = window.LM || {};
  var header = document.querySelector('header');

  // Scroll handlers read window.scrollY only inside requestAnimationFrame, before any DOM writes,
  // so reading it never forces a synchronous layout (Lighthouse "forced reflow").
  var scrollFns = [], queued = false;
  var runScroll = function () {
    queued = false;
    var y = window.scrollY; // one read for all handlers, then only writes
    for (var i = 0; i < scrollFns.length; i++) scrollFns[i](y);
  };
  var schedule = function () { if (!queued) { queued = true; requestAnimationFrame(runScroll); } };
  var onFrame = function (fn) { scrollFns.push(fn); schedule(); };
  window.addEventListener('scroll', schedule, { passive: true });

  // Header: transparent over the hero, solid once the page scrolls
  if (header) {
    onFrame(function (y) {
      var s = y > 24;
      header.classList.toggle('bg-background/0', !s);
      header.classList.toggle('border-transparent', !s);
      header.classList.toggle('bg-background/90', s);
      header.classList.toggle('border-border/60', s);
    });
  }

  // Floating WhatsApp / call buttons appear after the first screen
  var fab = document.querySelector('div.fixed.bottom-3.pointer-events-none');
  if (fab) {
    onFrame(function (y) {
      var s = y > 500;
      fab.style.opacity = s ? '1' : '';
      fab.style.transform = s ? 'none' : '';
      fab.style.pointerEvents = s ? 'auto' : '';
    });
  }

  // Mobile menu built from the desktop navigation
  var btn = document.querySelector('[aria-controls="mobile-nav"]');
  var nav = header && header.querySelector('nav');
  if (btn && nav) {
    var css = document.createElement('style');
    css.textContent =
      '#mobile-nav{position:fixed;inset:64px 0 0 0;z-index:49;background:hsl(var(--background));padding:16px 20px 32px;overflow-y:auto;display:none}' +
      '#mobile-nav.open{display:block}' +
      '#mobile-nav a{display:flex;align-items:center;min-height:52px;font-size:18px;font-weight:600;border-bottom:1px solid hsl(var(--border));color:hsl(var(--foreground))}' +
      '#mobile-nav .mn-cta{justify-content:center;margin-top:24px;border:0;border-radius:999px;background:hsl(var(--primary));color:hsl(var(--primary-foreground))}' +
      '@media(min-width:768px){#mobile-nav{display:none!important}}';
    document.head.appendChild(css);
    var panel = document.createElement('div');
    panel.id = 'mobile-nav';
    nav.querySelectorAll('a').forEach(function (a) {
      var l = document.createElement('a');
      l.href = a.getAttribute('href'); l.textContent = a.textContent;
      panel.appendChild(l);
    });
    var tel = document.querySelector('a[href^="tel:"]');
    if (tel) {
      var c = document.createElement('a');
      c.href = tel.getAttribute('href'); c.className = 'mn-cta';
      c.textContent = tel.getAttribute('href').replace('tel:', '').replace(/^(\+373)(\d{2})(\d{3})(\d{3})$/, '$1 $2 $3 $4');
      panel.appendChild(c);
    }
    document.body.appendChild(panel);
    var setOpen = function (open) {
      panel.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      btn.setAttribute('aria-label', open ? (T.close || 'Close') : (T.menu || 'Menu'));
      document.documentElement.style.overflow = open ? 'hidden' : '';
      if (open && header) { header.classList.add('bg-background/90'); header.classList.remove('bg-background/0'); }
    };
    btn.addEventListener('click', function () { setOpen(btn.getAttribute('aria-expanded') !== 'true'); });
    panel.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
  }


  // Analytics: clicks on phone / messengers / Instagram
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || !window.gtag) return;
    var h = a.getAttribute('href'), ev = null;
    if (/^tel:/.test(h)) ev = 'click_call';
    else if (/wa\.me/.test(h)) ev = 'click_whatsapp';
    else if (/t\.me\//.test(h)) ev = 'click_telegram';
    else if (/^viber:/.test(h)) ev = 'click_viber';
    else if (/instagram\.com/.test(h)) ev = 'click_instagram';
    if (ev) window.gtag('event', ev, { link_url: h, page_path: location.pathname });
  });

  // Lead forms: send to Netlify in the background, show a message instead of leaving the page
  document.querySelectorAll('form[data-lead-form]').forEach(function (form) {
    var msg = document.createElement('p');
    msg.setAttribute('role', 'status');
    msg.style.cssText = 'margin-top:12px;font-size:14px;line-height:1.5';
    form.appendChild(msg);
    form.noValidate = true; // JS shows its own message; without JS the browser validates
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var phone = form.querySelector('[name="phone"]');
      var bad = form.querySelector(':invalid');
      if (!bad && phone && phone.value.replace(/\D/g, '').length < 8) bad = phone;
      if (!bad) { var nm = form.querySelector('[name="name"]'); if (nm && !nm.value.trim()) bad = nm; }
      if (bad) {
        msg.style.color = 'hsl(0 80% 70%)'; msg.textContent = T.need || '';
        bad.focus();
        return;
      }
      var submit = form.querySelector('[type="submit"]');
      var label = submit ? submit.innerHTML : '';
      if (submit) { submit.disabled = true; submit.textContent = T.sending || '…'; }
      fetch('/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams(new FormData(form)).toString()
      }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        form.reset();
        msg.style.color = 'hsl(var(--primary))'; msg.textContent = T.ok || 'OK';
        if (window.gtag) window.gtag('event', 'generate_lead', { form_name: form.getAttribute('name') });
      }).catch(function () {
        msg.style.color = 'hsl(0 80% 70%)'; msg.textContent = T.err || 'Error';
      }).then(function () {
        if (submit) { submit.disabled = false; submit.innerHTML = label; }
      });
    });
  });
})();
