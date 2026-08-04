// MediSense AI — Frontend JS
// Smooth page load animations & micro-interactions

document.addEventListener('DOMContentLoaded', () => {

  // ── Animate elements in view ──────────────────────────────────
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll(
    '.disease-card, .gap-card, .pipeline-step, .bench-section, .shap-section'
  ).forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
    observer.observe(el);
  });

  // ── Smooth counter for metric values ─────────────────────────
  document.querySelectorAll('.metric-val').forEach(el => {
    const target = parseFloat(el.textContent);
    if (isNaN(target) || target > 1.5) return;
    let start = 0;
    const duration = 900;
    const step = (timestamp) => {
      if (!start) start = timestamp;
      const progress = Math.min((timestamp - start) / duration, 1);
      el.textContent = (target * progress).toFixed(3);
      if (progress < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });

  // ── Active link highlight ─────────────────────────────────────
  const path = window.location.pathname;
  document.querySelectorAll('.nav-links a').forEach(link => {
    if (link.getAttribute('href') === path) link.classList.add('active');
  });
});
