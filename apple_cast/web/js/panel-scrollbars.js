for (const scroller of document.querySelectorAll('.control-settings, #logs, #air-panel > .feed-card, #air-batch')) {
  const rail = document.createElement('div');
  rail.className = 'panel-scrollbar';
  rail.setAttribute('aria-hidden', 'true');
  rail.hidden = true;
  const thumb = document.createElement('div');
  thumb.className = 'panel-scroll-thumb';
  rail.append(thumb);
  scroller.after(rail);

  const batch = scroller.id === 'air-batch';
  const airPanel = scroller.closest('#air-panel');
  let idleTimer;
  let shown = false;
  let edgeHovered = false;
  let drag = null;
  let travel = 0;
  let range = 0;
  let motion;
  function animateThumb(open, done) {
    const current = getComputedStyle(thumb);
    const hidden = { translate: (rail.clientWidth - thumb.offsetLeft + 1) + 'px', scale: '.86 .42', opacity: 0 };
    const visible = { translate: '0px', scale: '1', opacity: 1 };
    const from = motion ? { translate: current.translate, scale: current.scale, opacity: current.opacity }
                        : open ? hidden : visible;
    motion?.cancel();
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      motion = null;
      done?.();
      return;
    }
    const target = open ? visible : hidden;
    const frames = open ? iosSpring(0, 1, 0, { response: .40, damping: 1 }, .6, 1 / 60)
      .map(({ x }, i, frames) => {
        const t = i === frames.length - 1 ? 1 : x;
        function mix(a, b) { return a + (b - a) * t; }
        const scales = from.scale.split(' ').map(Number);
        return {
          translate: mix(parseFloat(from.translate) || 0, 0) + 'px',
          scale: mix(scales[0] || 1, 1) + ' ' + mix(scales[1] || scales[0] || 1, 1),
          opacity: mix(Number(from.opacity), 1),
        };
      }) : [from, target];
    const animation = thumb.animate(frames, { duration: open ? 600 : 210, easing: open ? 'linear' : 'cubic-bezier(.55, .05, .85, .45)', fill: 'both' });
    motion = animation;
    animation.onfinish = () => {
      if (motion !== animation) return;
      animation.cancel();
      motion = null;
      done?.();
    };
  }

  function syncThumb() {
    const height = scroller.clientHeight;
    range = scroller.scrollHeight - height;
    const scrollable = height > 12 && range > 1 && /auto|scroll/.test(getComputedStyle(scroller).overflowY);
    if (!scrollable) {
      edgeHovered = false;
      clearTimeout(idleTimer);
      motion?.cancel();
      motion = null;
      rail.hidden = true;
      shown = false;
      return false;
    }
    const track = height - 8;
    // Match the visible length of the original CSS thumb.
    const size = batch ? Math.min(16, track / 2) : airPanel ? Math.min(track / 2, 52) : Math.min(track, 72);
    travel = track - size;
    rail.style.top = (scroller.offsetTop + scroller.clientTop + 4) + 'px';
    rail.style.height = track + 'px';
    thumb.style.height = size + 'px';
    thumb.style.top = (scroller.scrollTop / range * travel) + 'px';
    return true;
  }

  function scheduleHide(delay = 1250) {
    clearTimeout(idleTimer);
    if (!shown || drag || edgeHovered || thumb.matches(':hover')) return;
    idleTimer = setTimeout(() => {
      shown = false;
      animateThumb(false, () => { rail.hidden = true; });
    }, delay);
  }

  function inTransition() {
    return airPanel && (!airPanel.open || airPanel.matches('[data-entering], [data-closing]'));
  }
  function show() {
    if (inTransition()) return;
    if (!syncThumb()) return;
    if (!shown) {
      shown = true;
      rail.hidden = false;
      animateThumb(true);
    }
    scheduleHide();
  }

  const panel = scroller.parentElement;
  function updateEdgeHover(event) {
    if (inTransition()) return;
    const panelBounds = panel.getBoundingClientRect();
    const scrollBounds = scroller.getBoundingClientRect();
    const overRightEdge = event.pointerType !== 'touch' &&
      event.clientX >= (batch ? scrollBounds.right : panelBounds.right) - 12 && event.clientX <= panelBounds.right &&
      event.clientY >= scrollBounds.top && event.clientY < scrollBounds.bottom;
    if (edgeHovered === overRightEdge) return;
    edgeHovered = overRightEdge;
    if (edgeHovered) show();
    else scheduleHide(0);
  }

  panel.addEventListener('pointerenter', updateEdgeHover);
  panel.addEventListener('pointermove', updateEdgeHover);
  panel.addEventListener('pointerleave', () => {
    if (!edgeHovered) return;
    edgeHovered = false;
    scheduleHide(0);
  });
  scroller.addEventListener('wheel', event => {
    if (airPanel) {
      for (let node = event.target; node && node !== scroller; node = node.parentElement) {
        if (node.scrollHeight > node.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(node).overflowY)) return;
      }
    }
    show();
  }, { passive: true });
  airPanel?.addEventListener('close', () => {
    clearTimeout(idleTimer);
    motion?.cancel();
    motion = drag = null;
    shown = edgeHovered = false;
    rail.hidden = true;
  });
  scroller.addEventListener('keydown', event => {
    if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(event.key)) show();
  });
  scroller.addEventListener('scroll', () => { if (!rail.hidden) syncThumb(); }, { passive: true });
  thumb.addEventListener('wheel', event => {
    if (event.ctrlKey) return;
    if (batch) event.stopPropagation();
    event.preventDefault();
    const unit = event.deltaMode === 1
      ? parseFloat(getComputedStyle(scroller).lineHeight) || 16
      : event.deltaMode === 2 ? scroller.clientHeight : 1;
    scroller.scrollBy({ left: event.deltaX * unit, top: event.deltaY * unit });
    show();
  }, { passive: false });
  thumb.addEventListener('pointerenter', show);
  thumb.addEventListener('pointerleave', () => scheduleHide(0));
  thumb.addEventListener('pointerdown', event => {
    if (event.button !== 0 || !travel) return;
    event.preventDefault();
    thumb.setPointerCapture(event.pointerId);
    drag = { scale: scroller.getBoundingClientRect().height / scroller.offsetHeight || 1, pointer: event.pointerId, y: event.clientY, top: scroller.scrollTop };
    show();
  });
  thumb.addEventListener('pointermove', event => {
    if (drag?.pointer === event.pointerId && travel) {
      scroller.scrollTop = drag.top + (event.clientY - drag.y) * range / travel / drag.scale;
    }
  });
  thumb.addEventListener('lostpointercapture', () => {
    drag = null;
    scheduleHide();
  });
  if (batch) {
    new MutationObserver(() => syncThumb()).observe(scroller, { attributes: true, attributeFilter: ['hidden'] });
  }
  const resize = new ResizeObserver(() => { if (!rail.hidden) syncThumb(); });
  resize.observe(scroller);
  const content = new MutationObserver(() => { if (!rail.hidden) syncThumb(); });
  content.observe(scroller, { subtree: true, childList: true, characterData: true });
}
