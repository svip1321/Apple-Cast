(() => {
  const dialog = document.getElementById('notice-dialog');
  const message = document.getElementById('notice-text');
  const detail = document.getElementById('notice-detail');
  const cancel = document.getElementById('notice-cancel');
  const confirm = document.getElementById('notice-confirm');
  let noticeKind;
  let closing = false;

  const notices = {
    exit: ['确定关闭苹果投屏吗？关闭后，正在运行的接收服务也会停止。', '确定退出'],
    duplicate: ['苹果投屏已经在运行了。', '确定'],
    'feed-repair': ['呜呜呜 (｡•́︿•̀｡)，鹿包讨饭饭的代码也被坏人干掉了～', '点击修复'],
  };

  window.showAppleCastNotice = (kind) => {
    if (closing) return noticeKind === kind;
    if (dialog.open && (noticeKind === 'exit' || kind === 'duplicate')) return noticeKind === kind;
    if (noticeKind === 'duplicate' && kind !== 'duplicate') {
      void window.pywebview.api.dismiss_duplicate_notice();
    }
    noticeKind = kind;
    const [text, action] = notices[kind];
    if (kind === 'feed-repair') {
      message.replaceChildren(text, document.createElement('br'), "鹿包难过地流下一滴泪。");
    } else {
      message.textContent = text;
    }
    message.toggleAttribute('data-warning', kind !== 'exit');
    cancel.hidden = kind !== 'exit';
    cancel.textContent = '取消';
    confirm.textContent = action;
    confirm.disabled = false;
    detail.hidden = true;
    window.translateAppleCastContent?.(dialog);
    if (!dialog.open) {
      dialog.showModal();
      animateNotice('in');
    }
    (kind === 'exit' ? cancel : confirm).focus();
    return true;
  };

  function animateNotice(direction, done) {
    if (window.edgePop && window.iosSpring) {
      window.edgePop[direction](dialog, 'bottom', done);
      return;
    }
    if (!dialog.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      done?.();
      return;
    }
    const shown = { opacity: 1, transform: 'none' };
    const hidden = { opacity: 0, transform: 'translateY(24px) scale(.97)' };
    const animation = dialog.animate(direction === 'in' ? [hidden, shown] : [shown, hidden],
      { duration: 220, easing: direction === 'in' ? 'ease-out' : 'ease-in' });
    if (done) animation.onfinish = done;
  }

  function closeNotice(done) {
    if (closing || !dialog.open) return;
    closing = true;
    const wasDuplicate = noticeKind === 'duplicate';
    animateNotice('out', () => {
      noticeKind = undefined;
      dialog.close();
      window.edgePop?.stop(dialog);
      closing = false;
      if (wasDuplicate) void window.pywebview.api.dismiss_duplicate_notice();
      done?.();
    });
  }

  function loadScript(file) {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = file;
      script.onload = resolve;
      script.onerror = () => {
        script.remove();
        reject(new Error('Unable to load donation script'));
      };
      document.head.append(script);
    });
  }

  async function mountFeed() {
    const markup = await window.pywebview.api.feed_markup();
    if (!markup) return false;
    if (document.getElementById('feed-open')) return true;
    const template = document.createElement('template');
    template.innerHTML = markup;
    const parts = [...template.content.children];
    const actions = document.querySelector('#controls .actions');
    const opener = template.content.querySelector('#feed-open');
    if (!actions || !opener) return false;
    const style = document.createElement('link');
    style.rel = 'stylesheet';
    style.href = 'css/feed.css';
    const styleReady = new Promise((resolve, reject) => {
      style.onload = resolve;
      style.onerror = reject;
    });
    document.head.append(style);
    try {
      await styleReady;
      if (!window.iosSpring) await loadScript('js/ios-spring.js');
      if (!window.edgePop) await loadScript('js/edge-pop.js');
      actions.prepend(opener);
      document.body.append(template.content);
      await loadScript('js/feed.js');
      return true;
    } catch {
      style.remove();
      for (const part of parts) part.remove();
      return false;
    }
  }

  cancel.addEventListener('click', () => closeNotice());
  confirm.addEventListener('click', async () => {
    if (closing) return;
    if (noticeKind !== 'feed-repair') {
      const exit = noticeKind === 'exit';
      closeNotice(exit ? () => void window.pywebview.api.confirm_app_exit() : undefined);
      return;
    }
    confirm.disabled = true;
    detail.textContent = '正在恢复投喂功能…';
    detail.hidden = false;
    let restored = false;
    try {
      restored = await window.pywebview.api.repair_feed() && await mountFeed();
    } catch {
      // Keep the repair action available if the project directory cannot be written.
    }
    if (noticeKind !== 'feed-repair') return;
    if (restored) {
      closeNotice(() => document.getElementById('feed-open')?.focus());
    } else {
      detail.textContent = '修复未完成。请确认项目目录可写，或从完整项目恢复投喂备份后重试。';
      confirm.disabled = false;
      cancel.textContent = '关闭提示';
      cancel.hidden = false;
    }
  });

  dialog.addEventListener('cancel', (event) => {
    event.preventDefault();
    if (noticeKind !== 'feed-repair' || !cancel.hidden) closeNotice();
  });

  window.addEventListener('pywebviewready', async () => {
    try {
      if (await mountFeed()) return;
    } catch {
      // A missing feed module must not prevent the themed warning from displaying.
    }
    window.showAppleCastNotice('feed-repair');
  });
})();
