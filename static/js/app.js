/* ============================================================
   AGENDAPRO - JavaScript Principal
   ============================================================ */

// ============================================================
// MODO OSCURO
// ============================================================
function toggleTheme() {
  const html = document.documentElement;
  const current = html.getAttribute('data-theme');
  const next = current === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  const btn = document.querySelector('.theme-toggle');
  if (btn) btn.textContent = next === 'dark' ? '☀️' : '🌙';
}

function loadTheme() {
  const saved = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
  const btn = document.querySelector('.theme-toggle');
  if (btn) btn.textContent = saved === 'dark' ? '☀️' : '🌙';
}

// ============================================================
// MENÚ MÓVIL
// ============================================================
function toggleMobileMenu() {
  const menu = document.querySelector('.nav-menu');
  if (menu) menu.classList.toggle('mobile-open');
}

// ============================================================
// DROPDOWNS (clic)
// ============================================================
function initDropdowns() {
  document.querySelectorAll('.dropdown-toggle').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const dropdown = btn.closest('.dropdown');
      const isOpen = dropdown.classList.contains('open');
      // Cerrar todos los dropdowns abiertos
      document.querySelectorAll('.dropdown.open').forEach(d => d.classList.remove('open'));
      // Abrir el clickeado si estaba cerrado
      if (!isOpen) dropdown.classList.add('open');
    });
  });
}

// Cerrar dropdowns y menú móvil al hacer click fuera
document.addEventListener('click', (e) => {
  // Cerrar dropdowns
  if (!e.target.closest('.dropdown')) {
    document.querySelectorAll('.dropdown.open').forEach(d => d.classList.remove('open'));
  }
  // Cerrar menú móvil
  const menu = document.querySelector('.nav-menu');
  const hamburger = document.querySelector('.hamburger');
  if (menu && !menu.contains(e.target) && !hamburger?.contains(e.target)) {
    menu.classList.remove('mobile-open');
  }
});

// ============================================================
// AUTO-CERRAR FLASH MESSAGES
// ============================================================
function autoCloseFlash() {
  setTimeout(() => {
    document.querySelectorAll('.flash').forEach(el => {
      el.style.transition = 'opacity .5s';
      el.style.opacity = '0';
      setTimeout(() => el.remove(), 500);
    });
  }, 5000);
}

// ============================================================
// CONFIRMACIONES CON SWAL
// ============================================================
document.addEventListener('submit', (e) => {
  const form = e.target;
  const msg = form.dataset.confirm;
  if (!msg) return;
  e.preventDefault();
  const isDanger = form.dataset.confirmDanger !== undefined;
  const title    = form.dataset.confirmTitle || (isDanger ? '¿Eliminar?' : '¿Estás seguro?');
  const btnText  = form.dataset.confirmBtn   || (isDanger ? '🗑️ Sí, eliminar' : '✔ Sí, continuar');
  Swal.fire({
    title,
    text: msg,
    icon: isDanger ? 'warning' : 'question',
    showCancelButton: true,
    confirmButtonColor: isDanger ? '#c92a2a' : '#3b5bdb',
    cancelButtonColor:  '#6b7280',
    confirmButtonText:  btnText,
    cancelButtonText:   'Cancelar',
    reverseButtons: true,
    focusCancel: isDanger,
  }).then(r => { if (r.isConfirmed) form.submit(); });
});

// ============================================================
// CONTADORES ANIMADOS (Dashboard stats)
// ============================================================
function animateCounter(el, target, duration = 1400) {
  let startTime = null;
  const easeOutCubic = t => 1 - Math.pow(1 - t, 3);
  const step = (timestamp) => {
    if (!startTime) startTime = timestamp;
    const progress = Math.min((timestamp - startTime) / duration, 1);
    el.textContent = Math.floor(easeOutCubic(progress) * target);
    if (progress < 1) requestAnimationFrame(step);
    else el.textContent = target;
  };
  requestAnimationFrame(step);
}

function initCounters() {
  document.querySelectorAll('[data-count]').forEach(el => {
    const target = parseInt(el.dataset.count, 10);
    el.textContent = '0';
    // Observar cuando entra en pantalla
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          animateCounter(el, target);
          observer.disconnect();
        }
      });
    }, { threshold: 0.3 });
    observer.observe(el);
  });
}

// ============================================================
// BARRAS DE CATEGORÍAS ANIMADAS
// ============================================================
function initCatBars() {
  document.querySelectorAll('.cat-bar-fill').forEach(bar => {
    const w = bar.style.width;
    bar.style.setProperty('--bar-w', w);
    bar.style.width = '0';
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          setTimeout(() => bar.classList.add('animated'), 100);
          observer.disconnect();
        }
      });
    }, { threshold: 0.5 });
    observer.observe(bar);
  });
}

// ============================================================
// RIPPLE EN BOTONES
// ============================================================
function initRipple() {
  document.querySelectorAll('.btn').forEach(btn => {
    btn.addEventListener('click', function(e) {
      const rect = this.getBoundingClientRect();
      const ripple = document.createElement('span');
      const size = Math.max(rect.width, rect.height) * 2;
      const x = e.clientX - rect.left - size / 2;
      const y = e.clientY - rect.top  - size / 2;
      ripple.style.cssText = `
        position:absolute; border-radius:50%; pointer-events:none;
        width:${size}px; height:${size}px; left:${x}px; top:${y}px;
        background:rgba(255,255,255,.3);
        transform:scale(0); animation:rippleAnim .55s ease-out forwards;
      `;
      this.appendChild(ripple);
      setTimeout(() => ripple.remove(), 600);
    });
  });
}

// ============================================================
// SCROLL REVEAL (data-reveal elements)
// ============================================================
function initReveal() {
  const els = document.querySelectorAll('[data-reveal]');
  if (!els.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const el = entry.target;
        const delay = el.dataset.delay || 0;
        setTimeout(() => el.classList.add('revealed'), Number(delay));
        observer.unobserve(el);
      }
    });
  }, { threshold: 0.12 });
  els.forEach(el => observer.observe(el));
}

// ============================================================
// INIT
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
  loadTheme();
  autoCloseFlash();
  initDropdowns();
  initCounters();
  initCatBars();
  initRipple();
  initReveal();
});
