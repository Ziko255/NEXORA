/* ============================================================
   BTS STUDENT ATTENDANCE MANAGEMENT — Shared JS Utilities
   ============================================================ */

const API = 'http://localhost:8000';

/* ---- Auth helpers (admin) ---- */
function isLoggedIn() {
  return !!sessionStorage.getItem('user');
}

function requireAuth() {
  if (!isLoggedIn()) {
    window.location.href = 'login.html';
  }
}

function logout() {
  sessionStorage.removeItem('user');
  sessionStorage.removeItem('admin_token');
  window.location.href = 'login.html';
}

/* ---- Auth helpers (student) ---- */
function isStudentLoggedIn() {
  return !!sessionStorage.getItem('student_id');
}

function requireStudentAuth() {
  if (!isStudentLoggedIn()) {
    window.location.href = 'student-login.html';
  }
}

function studentLogout() {
  ['student_id','student_name','student_email','student_category',
   'student_token','student_class_id']
    .forEach(k => sessionStorage.removeItem(k));
  window.location.href = 'student-login.html';
}

/* ---- Auth helpers (professor) ---- */
function isProfessorLoggedIn() {
  return !!sessionStorage.getItem('professor_id');
}

function requireProfessorAuth() {
  if (!isProfessorLoggedIn()) {
    window.location.href = 'professor-login.html';
  }
}

function professorLogout() {
  ['professor_token','professor_id','professor_name',
   'professor_email','professor_department','professor_specialty']
    .forEach(k => sessionStorage.removeItem(k));
  window.location.href = 'professor-login.html';
}

/* ---- Sidebar toggle (mobile) ---- */
function initSidebar() {
  const toggle   = document.getElementById('sidebarToggle');
  const sidebar  = document.querySelector('.sidebar');
  const backdrop = document.getElementById('sidebarBackdrop');

  if (!toggle || !sidebar) return;

  toggle.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    if (backdrop) backdrop.classList.toggle('show');
  });

  if (backdrop) {
    backdrop.addEventListener('click', () => {
      sidebar.classList.remove('open');
      backdrop.classList.remove('show');
    });
  }
}

/* ---- Active nav link ---- */
function setActiveNav() {
  const page = window.location.pathname.split('/').pop() || 'dashboard.html';
  document.querySelectorAll('.sidebar-nav .nav-link').forEach(link => {
    const href = link.getAttribute('href');
    if (href && href === page) {
      link.classList.add('active');
    }
  });
}

/* ---- Format date DD/MM/YYYY ---- */
function formatDate(dateStr) {
  if (!dateStr) return '-';
  const parts = dateStr.slice(0, 10).split('-');
  if (parts.length !== 3) return dateStr;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

/* ---- Format time HH:MM ---- */
function formatTime(timeStr) {
  if (!timeStr) return '-';
  return timeStr.slice(0, 5);
}

/* ---- Status badge (attendance) ---- */
function statusBadge(status) {
  const _t = (key, fb) => (typeof window.t === 'function' ? window.t(key) : fb);
  const s = (status || '').toLowerCase();
  if (s === 'present')                return `<span class="badge-present">${_t('status.present','Présent')}</span>`;
  if (s === 'absent')                 return `<span class="badge-absent">${_t('status.absent','Absent')}</span>`;
  if (s === 'retard' || s === 'late') return `<span class="badge-retard">${_t('status.late','En retard')}</span>`;
  if (s === 'justified')              return `<span class="badge-justified">${_t('status.justified','Justifié')}</span>`;
  if (s === 'not scanned')            return `<span class="badge-not-scanned">${_t('status.not_scanned','Non scanné')}</span>`;
  return `<span class="badge bg-secondary">${status || '-'}</span>`;
}

/* ---- Session status badge ---- */
function sessionStatusBadge(status) {
  const _t = (key, fb) => (typeof window.t === 'function' ? window.t(key) : fb);
  const s = (status || '').toLowerCase();
  if (s === 'active')                     return `<span class="badge-session-active">${_t('session_status.active','En cours')}</span>`;
  if (s === 'upcoming' || s === 'scheduled') return `<span class="badge-session-upcoming">${_t('session_status.upcoming','À venir')}</span>`;
  if (s === 'ended')                      return `<span class="badge-session-ended">${_t('session_status.ended','Terminée')}</span>`;
  if (s === 'closed')                     return `<span class="badge-session-closed">${_t('session_status.closed','Fermée')}</span>`;
  if (s === 'cancelled')                  return `<span class="badge" style="background:#ffe4e6;color:#9f1239;font-weight:700;font-size:.72rem;padding:.25rem .6rem;border-radius:999px;">${_t('session_status.cancelled','Annulée')}</span>`;
  return `<span class="badge bg-secondary">${status || '-'}</span>`;
}

/* ---- Category badge (DAI / PME) ---- */
function categoryBadge(category) {
  if (!category) return '<span class="badge bg-secondary">—</span>';
  const cls = category.toUpperCase() === 'DAI' ? 'badge-dai' : 'badge-pme';
  return `<span class="${cls}">${category.toUpperCase()}</span>`;
}

/* ---- Student initials ---- */
function getInitials(name) {
  if (!name) return '?';
  return name.trim().split(' ').map(w => w[0]).slice(0, 2).join('').toUpperCase();
}

/* ---- API fetch wrapper ---- */
async function apiFetch(path, options = {}) {
  try {
    // Auto-inject JWT from whichever role is logged in
    const token = sessionStorage.getItem('admin_token')
                || sessionStorage.getItem('professor_token')
                || sessionStorage.getItem('student_token');
    if (token && !options.headers?.['Authorization']) {
      options = {
        ...options,
        headers: { ...options.headers, 'Authorization': `Bearer ${token}` },
      };
    }
    const res = await fetch(API + path, options);
    return await res.json();
  } catch (err) {
    console.error('API error:', err);
    return null;
  }
}

/* ---- Theme toggle ---- */
function initTheme() {
  const saved = localStorage.getItem('nexora_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  _updateThemeIcons(saved);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'dark';
  const next = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('nexora_theme', next);
  _updateThemeIcons(next);
}

function _updateThemeIcons(theme) {
  document.querySelectorAll('.theme-toggle-btn').forEach(btn => {
    const icon = btn.querySelector('i');
    if (icon) {
      icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
    }
    btn.title = theme === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre';
  });
}

/* ---- Init on load ---- */
document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  initSidebar();
  setActiveNav();
  initTilt();
});

/* ---- 3D tilt on stat & session cards (desktop only) ---- */
function initTilt() {
  if (!window.matchMedia('(hover: hover)').matches) return;

  function applyTilt(el) {
    el.addEventListener('mousemove', e => {
      const r  = el.getBoundingClientRect();
      const cx = r.left + r.width / 2;
      const cy = r.top  + r.height / 2;
      const dx = (e.clientX - cx) / (r.width / 2);
      const dy = (e.clientY - cy) / (r.height / 2);
      el.style.transition = 'transform 0.06s ease';
      el.style.transform  =
        `perspective(700px) rotateX(${-dy * 7}deg) rotateY(${dx * 7}deg) translateY(-4px) scale(1.015)`;
    });
    el.addEventListener('mouseleave', () => {
      el.style.transition = 'transform 0.55s cubic-bezier(0.23,1,0.32,1)';
      el.style.transform  = '';
    });
  }

  document.querySelectorAll('.stat-card, .session-card').forEach(applyTilt);

  /* Re-run after dynamic renders (professor/student pages load cards later) */
  const obs = new MutationObserver(() => {
    document.querySelectorAll('.stat-card:not([data-tilt]), .session-card:not([data-tilt])').forEach(el => {
      el.dataset.tilt = '1';
      applyTilt(el);
    });
  });
  obs.observe(document.body, { childList: true, subtree: true });
}
