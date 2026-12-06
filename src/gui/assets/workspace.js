<script>
// Omar Mashal - 260680 | Resizable Streamlit panels
(() => {
  const root = document.querySelector('.st-key-split_workspace');
  if (!root) return;
  const row = [...root.querySelectorAll('[data-testid="stHorizontalBlock"]')]
    .find(el => [...el.children].filter(c => c.dataset.testid === 'stColumn').length === 2);
  if (!row || row.querySelector('.graph-divider')) return;
  const controls = root.querySelector('.st-key-controls_panel');
  if (controls) {
    controls.style.setProperty('height', 'calc(100dvh - 76px)', 'important');
    controls.style.setProperty('max-height', 'calc(100dvh - 76px)', 'important');
    controls.style.setProperty('overflow-y', 'auto', 'important');
  }
  const panels = [...row.children].filter(el => el.dataset.testid === 'stColumn');
  let ratio = 0.45;
  try {
    const saved = Number(sessionStorage.getItem('graph-workspace-ratio'));
    if (saved >= 0.25 && saved <= 0.7) ratio = saved;
  } catch (_) { /* Storage can be disabled; dragging still works. */ }
  const divider = document.createElement('div');
  divider.className = 'graph-divider';
  divider.tabIndex = 0;
  divider.setAttribute('role', 'separator');
  divider.setAttribute('aria-label', 'Resize controls and graph');
  divider.setAttribute('aria-orientation', 'vertical');
  divider.setAttribute('aria-valuemin', '25');
  divider.setAttribute('aria-valuemax', '70');
  divider.title = 'Drag to resize. Arrow keys adjust width. Double-click or Home resets 45/55.';
  row.appendChild(divider);
  function apply(value, persist = false) {
    ratio = Math.max(0.25, Math.min(0.7, value));
    row.style.display = 'grid';
    row.style.height = '100%';
    row.style.minHeight = '0';
    row.style.gap = '0';
    row.style.gridTemplateColumns = `minmax(0, ${ratio}fr) 12px minmax(0, ${1-ratio}fr)`;
    panels.forEach((panel, i) => {
      panel.style.gridColumn = i ? '3' : '1';
      panel.style.width = '100%';
      panel.style.height = '100%';
      panel.style.minHeight = '0';
      panel.style.minWidth = '0';
      panel.style.maxWidth = 'none';
    });
    root.style.setProperty('--grid-left', `${panels[1].getBoundingClientRect().left}px`);
    divider.style.left = `calc((100% - 12px) * ${ratio})`;
    divider.setAttribute('aria-valuenow', String(Math.round(ratio * 100)));
    if (persist) {
      try { sessionStorage.setItem('graph-workspace-ratio', String(ratio)); } catch (_) {}
    }
  }
  divider.addEventListener('pointerdown', event => {
    if (event.button !== 0) return;
    event.preventDefault();
    divider.focus();
    divider.setPointerCapture(event.pointerId);
    const move = e => {
      const box = row.getBoundingClientRect();
      apply((e.clientX - box.left - 6) / Math.max(1, box.width - 12), true);
    };
    const stop = () => {
      divider.removeEventListener('pointermove', move);
      divider.removeEventListener('pointerup', stop);
      divider.removeEventListener('pointercancel', stop);
      divider.removeEventListener('lostpointercapture', stop);
    };
    divider.addEventListener('pointermove', move);
    divider.addEventListener('pointerup', stop);
    divider.addEventListener('pointercancel', stop);
    divider.addEventListener('lostpointercapture', stop);
  });
  divider.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight', 'Home'].includes(event.key)) return;
    event.preventDefault();
    apply(event.key === 'Home' ? 0.45 : ratio + (event.key === 'ArrowLeft' ? -0.02 : 0.02), true);
  });
  divider.addEventListener('dblclick', () => apply(0.45, true));
  window.addEventListener('resize', () => apply(ratio));
  apply(ratio);
})();
</script>
