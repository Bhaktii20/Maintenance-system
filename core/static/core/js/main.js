/**
 * Smart College Maintenance Management System
 * Main JavaScript — UI interactions, AI priority preview, Chart setup
 */

// ─── Sidebar Toggle (Mobile) ──────────────────────────────────
const sidebarToggle = document.getElementById('sidebarToggle');
const sidebar       = document.getElementById('sidebar');
const overlay       = document.getElementById('overlay');

if (sidebarToggle) {
  sidebarToggle.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    overlay.classList.toggle('active');
  });
}

if (overlay) {
  overlay.addEventListener('click', () => {
    sidebar.classList.remove('open');
    overlay.classList.remove('active');
  });
}

// ─── Active Nav Highlight ─────────────────────────────────────
document.querySelectorAll('.nav-link').forEach(link => {
  if (link.href === window.location.href) {
    link.classList.add('active');
  }
});

// ─── Auto-dismiss messages ────────────────────────────────────
setTimeout(() => {
  document.querySelectorAll('.alert').forEach(el => {
    el.style.transition = 'opacity .5s ease, max-height .5s ease';
    el.style.opacity = '0';
    el.style.maxHeight = '0';
    el.style.overflow = 'hidden';
    setTimeout(() => el.remove(), 500);
  });
}, 4000);

// ─── AI Priority Preview ──────────────────────────────────────
const descField  = document.getElementById('id_description');
const typeField  = document.getElementById('id_complaint_type');
const aiBox      = document.getElementById('ai-preview-box');
const aiPriority = document.getElementById('ai-priority-label');
const aiReason   = document.getElementById('ai-reason-text');
const aiConf     = document.getElementById('ai-confidence');

const priorityColors = {
  high: '#ef4444', medium: '#f59e0b', low: '#10b981'
};

function debounce(fn, delay) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), delay); };
}

function fetchAIPriority() {
  const desc = descField ? descField.value.trim() : '';
  const type = typeField ? typeField.value : '';
  if (desc.length < 10) { if (aiBox) aiBox.classList.remove('visible'); return; }

  fetch(`/api/ai-priority/?description=${encodeURIComponent(desc)}&type=${encodeURIComponent(type)}`)
    .then(r => r.json())
    .then(data => {
      if (!aiBox) return;
      aiPriority.textContent = data.priority.toUpperCase();
      aiPriority.style.color = priorityColors[data.priority] || '#4f46e5';
      aiReason.textContent   = data.reason;
      if (aiConf) aiConf.textContent = `${data.confidence}% confidence`;
      aiBox.classList.add('visible');
    })
    .catch(() => {});
}

if (descField) {
  descField.addEventListener('input', debounce(fetchAIPriority, 600));
}

if (typeField) {
  typeField.addEventListener('change', debounce(fetchAIPriority, 300));
}

// ─── Star Rating ──────────────────────────────────────────────
const stars      = document.querySelectorAll('.star-rating i');
const ratingInput = document.getElementById('rating-input');

stars.forEach((star, index) => {
  star.addEventListener('mouseenter', () => {
    stars.forEach((s, i) => s.classList.toggle('active', i <= index));
  });

  star.addEventListener('mouseleave', () => {
    const current = parseInt(ratingInput?.value || '0');
    stars.forEach((s, i) => s.classList.toggle('active', i < current));
  });

  star.addEventListener('click', () => {
    const val = index + 1;
    if (ratingInput) ratingInput.value = val;
    stars.forEach((s, i) => s.classList.toggle('active', i < val));
  });
});

// ─── Live Notification Count ──────────────────────────────────
function refreshNotifCount() {
  fetch('/api/unread-count/')
    .then(r => r.json())
    .then(data => {
      const badge = document.getElementById('notif-count-badge');
      const dot   = document.getElementById('notif-dot');
      if (badge) {
        if (data.count > 0) {
          badge.textContent = data.count;
          badge.style.display = 'inline';
        } else {
          badge.style.display = 'none';
        }
      }
      if (dot) {
        dot.style.display = data.count > 0 ? 'block' : 'none';
      }
    })
    .catch(() => {});
}

// Poll every 30 seconds
setInterval(refreshNotifCount, 30000);

// ─── Image Preview ────────────────────────────────────────────
const imageInput   = document.getElementById('id_image');
const imagePreview = document.getElementById('image-preview');

if (imageInput) {
  imageInput.addEventListener('change', function() {
    const file = this.files[0];
    if (file && imagePreview) {
      const reader = new FileReader();
      reader.onload = e => {
        imagePreview.src = e.target.result;
        imagePreview.style.display = 'block';
      };
      reader.readAsDataURL(file);
    }
  });
}

// ─── Confirm Dialogs ──────────────────────────────────────────
document.querySelectorAll('[data-confirm]').forEach(btn => {
  btn.addEventListener('click', e => {
    if (!confirm(btn.dataset.confirm)) {
      e.preventDefault();
    }
  });
});

// ─── Table Search Highlight ───────────────────────────────────
const searchParam = new URLSearchParams(window.location.search).get('q');
if (searchParam) {
  document.querySelectorAll('tbody td').forEach(td => {
    const text = td.textContent;
    if (text.toLowerCase().includes(searchParam.toLowerCase())) {
      td.innerHTML = text.replace(
        new RegExp(searchParam, 'gi'),
        m => `<mark style="background:#fef08a;padding:0 2px;border-radius:3px">${m}</mark>`
      );
    }
  });
}
