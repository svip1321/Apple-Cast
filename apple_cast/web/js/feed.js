(() => {
  const opener = document.getElementById('feed-open');
  const dialog = document.getElementById('feed-dialog');
  const toast = document.getElementById('feed-toast');
  let toastTimer;
  let closing = false;

  function hideToast() {
    clearTimeout(toastTimer);
    toast.hidden = true;
    window.edgePop.stop(toast);
  }

  function showToast(confirmed) {
    toast.textContent = confirmed
      ? '收到投喂啦！鹿包开心得转圈圈，谢谢你～ (*≧▽≦)ノ♥'
      : '呜呜…那鹿包下次再来讨饭饭～ (｡•́︿•̀｡)';
    toast.toggleAttribute('data-confirmed', confirmed);
    toast.hidden = false;
    window.edgePop.in(toast, 'bottom');
    toastTimer = setTimeout(() => window.edgePop.out(toast, 'bottom', hideToast), 2600);
  }

  function loadCodes(codes) {
    for (const [key, name] of [['wx', '微信'], ['zfb', '支付宝']]) {
      const image = document.getElementById('feed-' + key);
      const note = document.getElementById('feed-' + key + '-note');
      const uri = codes?.[key];
      if (uri) image.src = uri;
      image.hidden = !uri;
      note.hidden = Boolean(uri);
      if (!uri) note.textContent = name + '收款码不可用，请重新下载完整的软件。';
    }
  }

  opener.addEventListener('click', async () => {
    if (dialog.open) return;
    opener.disabled = true;
    try {
      const codes = await window.pywebview.api.feed_codes();
      if (!codes) {
        window.showAppleCastNotice('feed-repair');
        return;
      }
      loadCodes(codes);
      hideToast();
      dialog.showModal();
      window.edgePop.in(dialog, 'bottom');
    } catch {
      window.showAppleCastNotice('feed-repair');
    } finally {
      opener.disabled = false;
    }
  });

  function closeFeed(confirmed) {
    if (!dialog.open || closing) return;
    closing = true;
    dialog.setAttribute('data-closing', '');
    window.edgePop.out(dialog, 'bottom', () => {
      dialog.close();
      window.edgePop.stop(dialog);
      dialog.removeAttribute('data-closing');
      closing = false;
      opener.focus({preventScroll: true});
      showToast(confirmed);
    });
  }

  document.getElementById('feed-decline').addEventListener('click', () => closeFeed(false));
  document.getElementById('feed-confirm').addEventListener('click', () => closeFeed(true));
  dialog.addEventListener('cancel', (event) => {
    event.preventDefault();
    closeFeed(false);
  });
})();
