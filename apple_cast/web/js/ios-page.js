/* 关键词：iOS 页面展开 图标展开 转场 弹簧动画 response damping 上拖关闭 可打断（未在 鹿包.html 里引用，备用；用法见下方说明） */
/*!
 * ios-page.js  v1.2  —— iOS 风格「从图标丝滑展开打开页面」转场
 * --------------------------------------------------------------
 * 零依赖，单文件，自带样式。复制到项目里，在 HTML 末尾用 script 标签引入：src="ios-page.js" 即可。
 *
 * 【最简用法】
 *   1. 写一个页面（默认隐藏，打开时全屏）：
 *        <section class="ios-page" id="p-files"> ...页面内容... </section>
 *   2. 写一个按钮，data-ios-open 指向页面：
 *        <button data-ios-open="#p-files">
 *          <span class="icon" data-ios-icon>📁</span>   ← 可选：从这个小方块展开（不写就从整个按钮展开）
 *          文件
 *        </button>
 *   3. 页面里的返回按钮加 data-ios-close：
 *        <button data-ios-close>‹ 返回</button>
 *
 *   关闭方式：data-ios-close 按钮 / 按 Esc / 按住页面底部小横条往上拖（像 iPhone 回到主屏幕）
 *
 * 【可选】
 *   - 主屏幕最外层容器加 data-ios-root，打开时它会跟着轻微缩小，更有纵深感
 *   - 页面加 data-ios-homebar="off" 就不显示底部小横条
 *
 * 【JS 接口】
 *   IOSPage.open(按钮元素, '#页面选择器' 或 页面元素, {可选参数})
 *   IOSPage.close()
 *   IOSPage.defaults.xxx = ...        // 全局改默认参数（见下方 DEFAULTS）
 *   页面上会触发事件：ios:open  ios:opened  ios:close  ios:closed
 *     例：document.querySelector('#p-files').addEventListener('ios:opened', ...)
 */
(function (root) {
  'use strict';
  if (root.IOSPage) return;

  // ===================== 默认参数（都可以改） =====================
  var DEFAULTS = {
    openSpring:  { response: 0.48, damping: 0.86 }, // 打开弹簧：response 越小越快；damping < 1 会有一点回弹
    closeSpring: { response: 0.36, damping: 0.90 }, // 关闭弹簧
    cornerRadius: 44,      // 动画过程中页面卡片的圆角（px），≈ iPhone 屏幕圆角
    pageRadius: 0,         // 完全打开后的圆角
    iconRadius: null,      // 图标圆角，null = 自动读取图标的 border-radius
    ghostFade: 0.3,        // 图标「残影」在展开进度到多少时完全淡出（0~1）
    backdrop: true,        // 背后的模糊变暗层
    rootScale: 0.94,       // data-ios-root 元素在页面打开时缩到多大（1 = 不缩）
    hideTrigger: true,     // 打开期间把原图标藏起来（像 iOS 一样「图标飞走了」）
    lockScroll: false,     // 改 html 的 overflow 来锁滚动（会引起整页重排、iOS 上整屏跳一下，默认关；
                           //  页面本身已用 overscroll-behavior 挡住了滚动穿透，一般不需要开）
    homeBar: true,         // 页面底部的小横条（上拖关闭）
    dragCloseDistance: 0.16, // 上拖超过屏幕高度的这个比例就关闭
    dragCloseVelocity: 700   // 或者上滑速度超过这个值（px/s）就关闭
  };

  var CSS = [
    '.ios-page{position:fixed;inset:0;z-index:9999;overflow:auto;overscroll-behavior:contain;',
    '  -webkit-overflow-scrolling:touch;background:#fff;outline:none}',
    '.ios-page:not(.ios-active){display:none}',
    '.ios-page::before{content:"";position:absolute;left:0;top:0;width:1px;height:calc(100% + 1px);pointer-events:none}',
    '.ios-backdrop{position:fixed;inset:0;z-index:9998;pointer-events:none;opacity:0;',
    '  background:rgba(12,12,20,.22);-webkit-backdrop-filter:blur(18px) saturate(1.3);backdrop-filter:blur(18px) saturate(1.3)}',
    '.ios-ghost{z-index:10000!important;pointer-events:none!important}',
    '.ios-homebar{position:fixed;left:0;right:0;bottom:0;height:34px;z-index:50;display:flex;',
    '  align-items:flex-end;justify-content:center;padding-bottom:max(8px,env(safe-area-inset-bottom));',
    '  touch-action:none;cursor:grab;-webkit-user-select:none;user-select:none;color:inherit}',
    '.ios-homebar:active{cursor:grabbing}',
    '.ios-homebar i{display:block;width:134px;height:5px;border-radius:3px;background:currentColor;opacity:.32}',
    '[data-ios-root]{transform-origin:50% 50%}'
  ].join('\n');

  var KEYS = ['cx', 'cy', 'w', 'h'];
  var cur = null;          // 当前打开的页面状态
  var savedOverflow = '';
  var sharedBackdrop = null; // 模糊层只建一次反复用，避免每次增删引起重绘
  var lastKeyboard = false;  // 只有键盘操作时才把焦点还给按钮（触屏不需要，还会多一次重绘）

  // ===================== 小工具 =====================
  function clamp(x, a, b) { return x < (a || 0) ? (a || 0) : x > (b == null ? 1 : b) ? (b == null ? 1 : b) : x; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smooth(e0, e1, x) { var t = clamp((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t); }
  function assign(t) { for (var i = 1; i < arguments.length; i++) { var s = arguments[i]; if (s) for (var k in s) t[k] = s[k]; } return t; }
  function vp() { return { w: root.innerWidth, h: root.innerHeight }; }
  function emit(el, name, detail) {
    try { el.dispatchEvent(new CustomEvent(name, { detail: detail, bubbles: true })); } catch (e) {}
  }
  function reducedMotion() {
    return !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }
  function injectCSS() {
    if (document.getElementById('ios-page-style')) return;
    var s = document.createElement('style');
    s.id = 'ios-page-style';
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }
  function springOf(cfg) { var w = 2 * Math.PI / cfg.response; return { k: w * w, c: 2 * cfg.damping * w }; }

  // ===================== 几何 =====================
  function fullBox() { var v = vp(); return { cx: v.w / 2, cy: v.h / 2, w: v.w, h: v.h }; }

  function originOf(trigger) {
    if (!trigger) return null;
    return trigger.querySelector('[data-ios-icon]') || trigger;
  }

  function radiusOf(el, o, rect) {
    if (o.iconRadius != null) return o.iconRadius;
    var raw = getComputedStyle(el).borderTopLeftRadius || '0';
    var n = parseFloat(raw) || 0;
    if (raw.indexOf('%') > -1) n = n / 100 * Math.min(rect.width, rect.height);
    return n;
  }

  function iconBox(st) {
    var el = st.origin, v = vp();
    if (el && el.isConnected) {
      var r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < v.h && r.right > 0 && r.left < v.w) {
        return { cx: r.left + r.width / 2, cy: r.top + r.height / 2, w: r.width, h: r.height, r: radiusOf(el, st.o, r) };
      }
    }
    // 找不到图标（或已经滚出屏幕）：缩到屏幕中间并淡出
    return { cx: v.w / 2, cy: v.h / 2, w: v.w * 0.3, h: v.h * 0.3, r: st.o.cornerRadius, fallback: true };
  }

  // 测量图标「最终」的位置：主屏幕此时可能正缩在 0.94 倍，量到的是缩小后的位置；
  // 页面要飞回的是主屏幕恢复原大后图标所在的地方，否则最后一帧会「跳」回原位
  function landingBox(st) {
    var re = st.rootEl, prev;
    if (re) { prev = re.style.transform; re.style.transform = 'none'; }
    var b = iconBox(st);
    if (re) re.style.transform = prev;
    return b;
  }

  // ===================== 图标残影（克隆图标，开始时盖在页面上再淡出） =====================
  function copyStyles(a, b) {
    var cs = getComputedStyle(a);
    for (var i = 0; i < cs.length; i++) {
      var p = cs[i];
      b.style.setProperty(p, cs.getPropertyValue(p));
    }
    b.style.setProperty('transition', 'none', 'important');
    b.style.setProperty('animation', 'none', 'important');
    for (var j = 0; j < a.children.length && j < b.children.length; j++) copyStyles(a.children[j], b.children[j]);
  }

  function makeGhost(src) {
    var r = src.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    var g = src.cloneNode(true);
    copyStyles(src, g);
    [g].concat([].slice.call(g.querySelectorAll('*'))).forEach(function (n) {
      n.removeAttribute('id');
      n.removeAttribute('data-ios-open');
      n.removeAttribute('data-ios-icon');
    });
    g.classList.add('ios-ghost');
    g.setAttribute('aria-hidden', 'true');
    var imp = function (k, v) { g.style.setProperty(k, v, 'important'); };
    imp('position', 'fixed'); imp('left', '0'); imp('top', '0'); imp('right', 'auto'); imp('bottom', 'auto');
    imp('margin', '0'); imp('width', r.width + 'px'); imp('height', r.height + 'px');
    imp('box-sizing', 'border-box'); imp('transform-origin', '0 0'); imp('visibility', 'visible');
    imp('will-change', 'transform, opacity');
    document.body.appendChild(g);
    return { el: g, w: r.width, h: r.height };
  }

  // ===================== 渲染：把「盒子」映射成 transform + clip-path =====================
  // 页面始终是全屏元素：等比缩放后，再用 clip-path 裁成目标盒子的形状（内容不会被拉伸变形）
  function render(st) {
    var v = vp(), S = st.s, o = st.o;
    var w = Math.max(S.w.x, 1), h = Math.max(S.h.x, 1), cx = S.cx.x, cy = S.cy.x;
    var s = Math.max(w / v.w, h / v.h);
    var ix = (v.w - w / s) / 2, iy = (v.h - h / s) / 2;
    var tx = cx - s * v.w / 2, ty = cy - s * v.h / 2;

    // 展开进度 p：0 = 图标大小，1 = 全屏
    var p = clamp((w - st.icon.w) / Math.max(1, v.w - st.icon.w), 0, 1.2);
    var pc = clamp(p);
    var rad = lerp(st.icon.r, o.cornerRadius, clamp(pc * 3));
    rad = lerp(rad, o.pageRadius, smooth(0.965, 1, p));
    if (st.dragRadius != null) rad = st.dragRadius;

    var P = st.page.style;
    P.transform = 'translate3d(' + tx + 'px,' + ty + 'px,0) scale(' + s + ')';
    var clip = 'inset(' + iy + 'px ' + ix + 'px round ' + (Math.max(0, rad) / s) + 'px)';
    P.clipPath = clip;
    P.webkitClipPath = clip;
    if (st.icon.fallback) P.opacity = clamp(pc * 1.6);

    if (st.backdrop) st.backdrop.style.opacity = pc;
    if (st.rootEl && o.rootScale !== 1) {
      st.rootEl.style.transform = 'scale(' + lerp(1, o.rootScale, pc) + ')';
    }
    if (st.ghost) {
      var G = st.ghost;
      G.el.style.setProperty('transform',
        'translate3d(' + (cx - w / 2) + 'px,' + (cy - h / 2) + 'px,0) scale(' + (w / G.w) + ',' + (h / G.h) + ')', 'important');
      G.el.style.setProperty('opacity', String(1 - clamp(pc / o.ghostFade)), 'important');
    }
  }

  function beginAnim(st) {
    var P = st.page.style;
    P.transformOrigin = '0 0';
    P.willChange = 'transform, clip-path';
  }
  function clearAnim(st) {
    var P = st.page.style;
    P.transform = P.clipPath = P.webkitClipPath = P.transformOrigin = P.willChange = P.opacity = '';
  }

  // ===================== 弹簧物理（可随时打断、保留速度） =====================
  function setValues(st, box) { KEYS.forEach(function (k) { st.s[k].x = box[k]; }); }
  function setTargets(st, box) { KEYS.forEach(function (k) { st.s[k].t = box[k]; }); }

  function run(st, cfg, done) {
    if (st.raf) cancelAnimationFrame(st.raf);
    var sp = springOf(cfg), last = performance.now(), elapsed = 0;
    function frame(now) {
      var dt = Math.min((now - last) / 1000, 1 / 30);
      last = now; elapsed += dt;
      var n = Math.max(1, Math.ceil(dt * 240)), h = dt / n;
      for (var i = 0; i < n; i++) {
        for (var j = 0; j < KEYS.length; j++) {
          var c = st.s[KEYS[j]];
          c.v += (-sp.k * (c.x - c.t) - sp.c * c.v) * h;
          c.x += c.v * h;
        }
      }
      var settled = KEYS.every(function (k) { var c = st.s[k]; return Math.abs(c.x - c.t) < 1 && Math.abs(c.v) < 60; }); // 肉眼看不出还在动就收尾，不再「磨」亚像素尾巴
      if (settled || elapsed > 3) {
        KEYS.forEach(function (k) { st.s[k].x = st.s[k].t; st.s[k].v = 0; });
        render(st);
        st.raf = 0;
        done();
        return;
      }
      render(st);
      st.raf = requestAnimationFrame(frame);
    }
    st.raf = requestAnimationFrame(frame);
  }

  // ===================== 打开 =====================
  function open(trigger, page, options) {
    injectCSS();
    if (typeof page === 'string') page = document.querySelector(page);
    if (!page) return;
    initPage(page);

    if (cur) {
      if (cur.page === page && cur.phase === 'closing') return reopen(cur);   // 关到一半又点开：直接掉头
      if (cur.phase === 'closing') finishClose(cur);                          // 另一个页面正在关：立刻收尾
      else return;                                                            // 已经有页面开着
    }

    var o = assign({}, DEFAULTS, options);
    var st = { page: page, trigger: trigger || null, origin: originOf(trigger), o: o, phase: 'opening', s: {}, raf: 0 };
    st.rootEl = document.querySelector('[data-ios-root]');
    if (st.rootEl && page.contains(st.rootEl)) st.rootEl = null;
    st.icon = landingBox(st);
    st.ghost = st.origin ? makeGhost(st.origin) : null;

    if (o.backdrop) {
      if (!sharedBackdrop || !sharedBackdrop.isConnected) {
        sharedBackdrop = document.createElement('div');
        sharedBackdrop.className = 'ios-backdrop';
        document.body.appendChild(sharedBackdrop);
      }
      st.backdrop = sharedBackdrop;
      st.backdrop.style.opacity = '0';
      st.backdrop.style.visibility = 'visible';
    }
    if (o.hideTrigger && st.origin) {
      st.prevVis = st.origin.style.visibility;
      st.origin.style.visibility = 'hidden';
    }
    if (o.lockScroll) {
      if (document.documentElement.style.overflow !== 'hidden') savedOverflow = document.documentElement.style.overflow;
      document.documentElement.style.overflow = 'hidden';
    }
    if (o.homeBar && page.getAttribute('data-ios-homebar') !== 'off') ensureHomeBar(page);

    KEYS.forEach(function (k) { st.s[k] = { x: st.icon[k], v: 0, t: st.icon[k] }; });
    setTargets(st, fullBox());
    cur = st;

    page.classList.add('ios-active');
    page.setAttribute('aria-hidden', 'false');
    emit(page, 'ios:open', { trigger: trigger });

    if (reducedMotion()) {
      setValues(st, fullBox());
      finishOpen(st);
      if (page.animate) page.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: 'ease-out' });
      return;
    }
    beginAnim(st);
    render(st);
    run(st, o.openSpring, function () { finishOpen(st); });
  }

  function reopen(st) {
    st.phase = 'opening';
    st.dragRadius = null;
    setTargets(st, fullBox());
    st.icon = landingBox(st);
    run(st, st.o.openSpring, function () { finishOpen(st); });
  }

  function finishOpen(st) {
    st.phase = 'open';
    st.dragRadius = null;
    clearAnim(st);
    if (st.backdrop) st.backdrop.style.opacity = '1';
    if (st.ghost) st.ghost.el.style.setProperty('opacity', '0', 'important');
    if (st.rootEl) st.rootEl.style.transform = 'scale(' + st.o.rootScale + ')';
    st.page.classList.add('ios-open');
    if (lastKeyboard) { try { st.page.focus({ preventScroll: true }); } catch (e) {} }
    emit(st.page, 'ios:opened');
  }

  // ===================== 关闭 =====================
  function close() {
    var st = cur;
    if (!st || st.phase === 'closing') return;
    if (st.phase === 'open') { setValues(st, fullBox()); KEYS.forEach(function (k) { st.s[k].v = 0; }); }
    st.phase = 'closing';
    st.page.classList.remove('ios-open');
    st.icon = landingBox(st);
    emit(st.page, 'ios:close');

    if (reducedMotion()) {
      var a = st.page.animate && st.page.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 160, easing: 'ease-in' });
      if (a) a.onfinish = function () { finishClose(st); }; else finishClose(st);
      return;
    }
    beginAnim(st);
    render(st);
    st.dragRadius = null;
    setTargets(st, st.icon);
    run(st, st.o.closeSpring, function () { finishClose(st); });
  }

  function finishClose(st) {
    if (st.raf) cancelAnimationFrame(st.raf);
    st.raf = 0;
    st.phase = 'closed';
    clearAnim(st);
    st.page.classList.remove('ios-active', 'ios-open');
    st.page.setAttribute('aria-hidden', 'true');
    // 这一帧只做最便宜的事：真图标顶替残影（两者重叠、看不出切换）
    if (st.origin && st.o.hideTrigger) st.origin.style.visibility = st.prevVis || '';
    if (st.backdrop) { st.backdrop.style.opacity = '0'; st.backdrop.style.visibility = 'hidden'; }
    if (st.rootEl) st.rootEl.style.transform = '';
    if (cur === st) cur = null;
    // 比较重的收尾（删节点、恢复滚动会引起重排）挪到后面两帧，不和最后一帧动画挤在一起
    var ghost = st.ghost, o = st.o, trigger = st.trigger, page = st.page;
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        if (ghost) ghost.el.remove();
        if (o.lockScroll && !cur) document.documentElement.style.overflow = savedOverflow;
        if (lastKeyboard && trigger && trigger.focus) { try { trigger.focus({ preventScroll: true }); } catch (e) {} }
        emit(page, 'ios:closed');
      });
    });
  }

  // ===================== 底部小横条：按住往上拖回主屏幕 =====================
  function ensureHomeBar(page) {
    if (page.querySelector(':scope > .ios-homebar')) return;
    var bar = document.createElement('div');
    bar.className = 'ios-homebar';
    bar.setAttribute('aria-hidden', 'true');
    bar.innerHTML = '<i></i>';
    bar.addEventListener('pointerdown', onBarDown);
    page.appendChild(bar);
  }

  function dragBox(dx, dy) {
    var v = vp();
    dy = Math.max(0, dy);
    var p = 1 - 1 / (1 + dy / (v.h * 0.45));   // 橡皮筋：越拖越难缩
    var k = 1 - 0.75 * p;
    var w = v.w * k, h = v.h * k;
    return { cx: v.w / 2 + dx * 0.75, cy: v.h - dy * 0.7 - h / 2, w: w, h: h, p: p };
  }

  function onBarDown(e) {
    var st = cur;
    if (!st || st.phase !== 'open' || (e.button && e.button !== 0)) return;
    e.preventDefault();
    var bar = e.currentTarget;
    try { bar.setPointerCapture(e.pointerId); } catch (err) {}
    st.phase = 'dragging';
    st.icon = landingBox(st);
    st.page.classList.remove('ios-open');
    beginAnim(st);
    setValues(st, fullBox());
    var sx = e.clientX, sy = e.clientY, hist = [];

    function move(ev) {
      var b = dragBox(ev.clientX - sx, sy - ev.clientY);
      st.dragRadius = lerp(st.o.pageRadius, st.o.cornerRadius, clamp(b.p * 5));
      setValues(st, b);
      render(st);
      hist.push({ t: ev.timeStamp || performance.now(), b: b });
      if (hist.length > 8) hist.shift();
    }
    function up(ev) {
      bar.removeEventListener('pointermove', move);
      bar.removeEventListener('pointerup', up);
      bar.removeEventListener('pointercancel', up);
      // 计算松手瞬间的速度，交给弹簧，动画才会「接得上手」
      KEYS.forEach(function (k) { st.s[k].v = 0; });
      if (hist.length > 1) {
        var z = hist[hist.length - 1], a = hist[0];
        for (var i = hist.length - 1; i >= 0; i--) { if (z.t - hist[i].t <= 100) a = hist[i]; else break; }
        var dt = (z.t - a.t) / 1000;
        if (dt > 0.008) KEYS.forEach(function (k) {
          st.s[k].v = clamp((z.b[k] - a.b[k]) / dt, -6000, 6000);
        });
      }
      var dy = sy - ev.clientY, vyUp = -st.s.cy.v;
      var shouldClose = (dy > vp().h * st.o.dragCloseDistance && vyUp > -150) || vyUp > st.o.dragCloseVelocity;
      if (shouldClose) {
        close();
      } else {
        st.phase = 'opening';
        st.dragRadius = null;
        setTargets(st, fullBox());
        run(st, st.o.openSpring, function () { finishOpen(st); });
      }
    }
    bar.addEventListener('pointermove', move);
    bar.addEventListener('pointerup', up);
    bar.addEventListener('pointercancel', up);
  }

  // ===================== 自动绑定 =====================
  function initPage(page) {
    if (page.__iosInit) return;
    page.__iosInit = true;
    if (!page.hasAttribute('role')) page.setAttribute('role', 'dialog');
    page.setAttribute('aria-modal', 'true');
    if (!page.classList.contains('ios-active')) page.setAttribute('aria-hidden', 'true');
    if (!page.hasAttribute('tabindex')) page.setAttribute('tabindex', '-1');
  }

  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest && e.target.closest('[data-ios-open],[data-ios-close]');
    if (!t) return;
    if (t.hasAttribute('data-ios-close')) { e.preventDefault(); close(); return; }
    var page = document.querySelector(t.getAttribute('data-ios-open'));
    if (page) { e.preventDefault(); open(t, page); }
  });

  document.addEventListener('pointerdown', function () { lastKeyboard = false; }, true);
  document.addEventListener('keydown', function (e) {
    lastKeyboard = true;
    if (e.key === 'Escape' && cur && cur.phase !== 'closing') close();
  });

  root.addEventListener('resize', function () {
    if (cur && cur.phase === 'opening') setTargets(cur, fullBox());
  });

  function boot() {
    injectCSS();
    [].forEach.call(document.querySelectorAll('.ios-page'), initPage);
    // 主屏幕提前放到独立图层上，并且一直保持：开/关时不用临时建层、拆层（那正是首尾帧卡顿的来源）
    var r = document.querySelector('[data-ios-root]');
    if (r) r.style.willChange = 'transform';
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();

  root.IOSPage = {
    open: open,
    close: close,
    defaults: DEFAULTS,
    get current() { return cur ? cur.page : null; },
    version: '1.2'
  };
})(window);
