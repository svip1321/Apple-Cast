(() => {
  'use strict';
  const el = byId, panel = el('air-panel'), icon = el('air-open'), incoming = el('drop-dialog');
  const tr = text => window.appleCastTranslate(text);
  const set = (node, text) => { if (node.textContent !== text) node.textContent = text; };
  const persons = new Map();
  const discoveryHints = {
    waiting: '电脑的蓝牙广播正在排队，系统会自动重试。',
    radio_unavailable: 'Windows 蓝牙广播暂不可用，仍在通过无线直连查找。请在 iPhone 上打开“分享 → 隔空投送”。',
    unavailable: '蓝牙广播未启动，仍在查找附近的接收设备。',
    unwilling: '附近有设备未允许此电脑投送。请确认对方已开启“所有人（10 分钟）”。',
    unconfirmed: '未收到查找状态，请刷新设备。收件仍在监听。',
    empty: '未发现可接收的设备。请解锁 iPhone，打开“隔空投送”。'
  };
  const sendOutcomes = {
    unconfirmed: '未收到完成回执，请先在对方设备上检查文件。',
    gone: '设备已离线，请重新选择接收设备。',
    receiver_changed: '设备已更换，请重新选择接收设备。',
    no_answer: '对方没有响应，请确认已允许隔空投送。',
    unreachable: '无法连接对方，请重新查找设备。',
    stalled: '发送进度长时间未更新，请重新选择设备。'
  };
  const outgoingLabels = {
    connecting: '正在连接设备', waiting: '等待设备回应', asking: '等待对方接受',
    sending: '正在发送', finishing: '等待接收回执', cancelling: '正在取消发送'
  };
  let refreshing = false, cancelling = false, picking = false;
  let selectionRevision = 0;
  let offerToken, answered, batch, submitting = false;
  let status = '', snapshot = {}, running = false, timer, polling = false;
  let seenResult, lastDone, resultAt = 0, iconFinishAt = -Infinity;
  function clearResult() {
    lastDone = null;
    resultAt = 0;
  }
  function alertText(text = '') {
    el('air-error').hidden = !text;
    set(el('air-error'), text ? tr(text) : '');
  }
  function show(dialog) {
    dialog.removeAttribute('data-closing');
    if (dialog === panel) dialog.setAttribute('data-entering', '');
    if (!dialog.open) {
      dialog.showModal();
      api.focus_airdrop?.().catch(() => {});
    }
    window.edgePop.in(dialog, 'bottom', () => dialog.removeAttribute('data-entering'));
  }
  function hide(dialog) {
    if (!dialog.open || dialog.hasAttribute('data-closing')) return;
    dialog.removeAttribute('data-entering');
    dialog.setAttribute('data-closing', '');
    window.edgePop.out(dialog, 'bottom', () => {
      dialog.close();
      window.edgePop.stop(dialog);
      dialog.removeAttribute('data-closing');
      if (dialog === panel) {
        clearBatch();
        poll();
      }
    });
  }
  function dismiss(dialog, fn) {
    dialog.addEventListener('cancel', e => { e.preventDefault(); fn(); });
    dialog.addEventListener('click', e => {
      if (e.target !== dialog) return;
      const b = dialog.getBoundingClientRect();
      if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) fn();
    });
  }
  function openPanel() {
    alertText();
    draw();
    if (!panel.open || panel.hasAttribute('data-closing')) show(panel);
    poll();
  }
  icon.onclick = openPanel;
  el('air-close').onclick = () => hide(panel);
  dismiss(panel, () => hide(panel));

  function presentOffer(offer) {
    if (!offer || offer.token === answered) {
      offerToken = null;
      hide(incoming);
      return;
    }
    if (offerToken === offer.token || document.querySelector('dialog[open]:not(#air-panel):not(#drop-dialog)')) return;
    offerToken = offer.token;
    set(el('drop-sender'), offer.sender);
    set(el('drop-count'), tr('项目数量') + ' · ' + offer.count);
    set(el('drop-filename'), offer.filename || '');
    el('drop-filename').hidden = !offer.filename;
    el('air-trust-group').hidden = !offer.rememberable;
    el('air-trust').checked = false;
    el('drop-no').disabled = el('drop-yes').disabled = false;
    show(incoming);
    el('drop-no').focus({preventScroll: true});
  }
  async function answer(accept) {
    if (!offerToken || el('drop-no').disabled) return;
    const token = offerToken;
    answered = token;
    el('drop-no').disabled = el('drop-yes').disabled = true;
    const remember = accept && !el('air-trust-group').hidden && el('air-trust').checked;
    hide(incoming);
    try {
      const queued = remember ? await api.remember_airdrop(token) : await api.answer_airdrop(token, accept);
      if (!queued && answered === token) {
        answered = null;
        if (offerToken === token) offerToken = null;
      }
    } catch {
      if (answered === token) answered = null;
      if (offerToken === token) offerToken = null;
    } finally { poll(); }
  }
  dismiss(incoming, () => answer(false));
  el('drop-no').onclick = () => answer(false);
  el('drop-yes').onclick = () => answer(true);

  function ring(button, progress) {
    const svg = button.querySelector('.air-ring');
    const offset = String(100 - progress);
    if (svg.style.strokeDashoffset === offset) return;
    button.toggleAttribute('data-progress', progress > 0);
    svg.style.strokeDashoffset = offset;
  }
  function person(target) {
    const item = document.createElement('div');
    item.className = 'air-person';
    const button = document.createElement('button');
    button.className = 'air-orbit feed-secondary';
    button.type = 'button';
    button.translate = false;
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 32 32');
    svg.setAttribute('aria-hidden', 'true');
    svg.classList.add('air-device');
    const glyph = document.createElementNS(svg.namespaceURI, 'path');
    svg.append(glyph);
    const track = icon.querySelector('.air-ring').cloneNode(true);
    track.style.strokeDashoffset = '100';
    button.append(svg, track);
    const label = document.createElement('bdi');
    label.translate = false;
    button.onclick = () => batch ? send(target) : selectFiles();
    item.append(button, label);
    el('air-peers').append(item);
    const entry = { item, label, glyph, button };
    persons.set(target, entry);
    return entry;
  }
  function resultText(task) {
    if (task.state === 'sent') return '发送完成';
    if (task.state === 'stored') return '文件已保存';
    if (task.state === 'declined' || task.state === 'refused') return '对方已拒绝';
    if (task.state === 'cancelled') return '发送已取消';
    return sendOutcomes[task.reason] || '传输未完成';
  }
  function draw() {
    const tasks = snapshot.tasks || [];
    const peers = new Map((snapshot.peers || []).map(p => [p.target, p]));
    const outgoing = tasks.find(t => t.out);
    // The backend keeps the last result for polling. Never present it as live activity.
    const age = performance.now() - resultAt;
    if (lastDone && (age >= 2600 || tasks.length ||
        (lastDone.state === 'sent' && !peers.has(lastDone.target)))) clearResult();
    const current = [...tasks];
    if (lastDone?.progress === 100 && age < 650) current.push(lastDone);
    for (const t of current) {
      // An outgoing request alone does not prove a receiver is still reachable.
      if (t === lastDone || (t.out && !['sending', 'finishing'].includes(t.state))) continue;
      if (t.target && !peers.has(t.target)) peers.set(t.target, t);
    }
    ring(icon, tasks[0]?.progress ?? (performance.now() - iconFinishAt < 650 ? 100 : 0));
    for (const [target, {item}] of persons) {
      if (!peers.has(target)) {
        item.remove();
        persons.delete(target);
      }
    }
    for (const [target, p] of peers) {
      const {button, label, glyph} = persons.get(target) || person(target);
      set(label, p.name);
      label.title = p.name;
      const shape = /mac/i.test(p.model) ? 'M4 22V7H28V22ZM2 25H30' :
        /ipad/i.test(p.model) ? 'M6 4H26V28H6ZM13 25H19' :
        'M12 3H20Q24 3 24 7V25Q24 29 20 29H12Q8 29 8 25V7Q8 3 12 3ZM14 6H18M14 26H18';
      if (glyph.getAttribute('d') !== shape) glyph.setAttribute('d', shape);
      button.setAttribute('aria-label', p.name);
      button.title = [p.name, p.model].filter(Boolean).join(' · ');
      button.disabled = picking || submitting || !!outgoing || p.state !== undefined;
      ring(button, current.find(t => t.target === target)?.progress || 0);
    }
    set(el('air-path'), snapshot.folder || '');
    set(el('air-receive-path'), snapshot.folder || '');
    el('air-known').hidden = !snapshot.trusted;
    set(el('air-known').querySelector('bdi'), snapshot.trusted || '');
    const t = outgoing || tasks[0];
    const action = outgoing ? outgoingLabels[t.state] || '正在发送' : '正在接收';
    const percent = t && (!outgoing || t.state === 'sending') ? t.progress + '%' : '';
    set(el('air-task'), t ? [tr(action), t.name, percent].filter(Boolean).join(' · ') :
      lastDone ? [tr(resultText(lastDone)), lastDone.name].filter(Boolean).join(' · ') : '');
    const online = status === 'listening';
    const hint = !online ? dropMessages[status] || '请先启用隔空投送并开始接收。' :
      outgoing ? '' : !peers.size && snapshot.inboundContact && snapshot.discovery !== 'unwilling'
        ? '已收到连接，正在查找可回传的设备。' :
      !peers.size ? discoveryHints[snapshot.discovery] || '正在查找附近的设备…' :
      batch && snapshot.peers?.length ? '点击设备发送所选文件' : '';
    el('air-refresh').hidden = !online || !!outgoing;
    el('air-cancel').hidden = !online || !outgoing;
    el('air-cancel').disabled = cancelling || !outgoing || outgoing.state === 'cancelling';
    el('air-refresh').disabled = refreshing || submitting || !snapshot.canRefresh;
    el('air-hint').toggleAttribute('data-warning', online && !peers.size &&
      ['unavailable', 'radio_unavailable', 'unconfirmed'].includes(snapshot.discovery));
    const code = online && !peers.size && ['radio_unavailable', 'unavailable'].includes(snapshot.discovery)
      && Number.isInteger(snapshot.radioError) ? ' · BluetoothError(' + snapshot.radioError + ')' : '';
    set(el('air-hint'), hint ? tr(hint) + code : '');
    el('air-browse').disabled = !!tasks.length || changingFolder;
    el('air-select').disabled = picking || submitting || !!outgoing;
  }
  el('air-cancel').onclick = async () => {
    const task = snapshot.tasks?.find(t => t.out);
    if (cancelling || !task || task.state === 'cancelling') return;
    cancelling = true;
    alertText();
    draw();
    try {
      const accepted = await api.cancel_airdrop_send(task.id);
      if (!accepted && snapshot.tasks?.some(t => t.id === task.id)) alertText('请稍后重试取消发送。');
    } catch { alertText('隔空投送暂不可用'); }
    finally { cancelling = false; poll(); }
  };
  el('air-refresh').onclick = async () => {
    if (refreshing || !snapshot.canRefresh) return;
    refreshing = true;
    el('air-refresh').disabled = true;
    alertText();
    try {
      await api.refresh_airdrop();
    } catch { alertText('隔空投送暂不可用'); }
    finally { refreshing = false; poll(); }
  };
  async function poll() {
    if (!api || polling) return;
    clearTimeout(timer);
    polling = true;
    try {
      snapshot = await api.airdrop_panel();
      if (running && Object.hasOwn(snapshot, 'offer')) presentOffer(snapshot.offer);
      const done = snapshot.completed;
      if (!done) {
        seenResult = null;
        iconFinishAt = -Infinity;
        clearResult();
      } else if (done.id !== seenResult) {
        seenResult = done.id;
        iconFinishAt = done.progress === 100 ? performance.now() : -Infinity;
        if (panel.open && !panel.hasAttribute('data-closing') && !batch) {
          lastDone = done;
          resultAt = performance.now();
        } else if (!panel.open && (done.out || done.state !== 'stored')) {
          showFooterToast(tr(resultText(done)), done.progress === 100 ? 'setting-changed' : 'device-unavailable');
        }
      }
      draw();
      const look = panel.open;
      if (status === 'listening' && look !== !!snapshot.panelOpen) await api.look_airdrop(look);
    } catch {
      if (panel.open) alertText('隔空投送暂不可用');
    } finally {
      polling = false;
      if (status === 'listening') {
        const active = panel.open || snapshot.tasks?.length || snapshot.panelOpen || submitting || incoming.open;
        timer = setTimeout(poll, active ? 80 : 150);
      }
    }
  }
  window.airDropUI = {
    sync(data) {
      const previous = running;
      status = data.drop_status || '';
      running = status === 'listening';
      if (!running || !previous) presentOffer(data.drop_offer);
      if (running || previous || panel.open || incoming.open) poll();
    }
  };

  let changingFolder = false;
  el('air-browse').onclick = async () => {
    changingFolder = true;
    alertText();
    draw();
    try {
      if ((await api.pick_airdrop_folder()) === false) throw new Error();
    } catch { alertText('无法更改接收目录'); }
    finally { changingFolder = false; poll(); }
  };
  el('air-folder').onclick = async () => {
    try {
      if (!await api.open_airdrop_folder()) throw new Error();
    } catch { alertText('无法打开接收文件夹'); }
  };
  el('air-forget').onclick = async () => {
    try { await api.forget_airdrop(); poll(); }
    catch { alertText('隔空投送暂不可用'); }
  };

  function avatar(url) {
    if (!url?.startsWith('data:image/jpeg;base64,')) return;
    const img = el('air-avatar').querySelector('img');
    img.src = url;
    img.hidden = false;
    el('air-avatar').querySelector('span').hidden = true;
  }
  try { avatar(localStorage.getItem('air-avatar')); } catch {}
  el('air-avatar').setAttribute('aria-labelledby', 'air-change');
  el('air-avatar').onclick = el('air-change').onclick = () => el('air-image').click();
  el('air-image').onchange = async event => {
    const file = event.target.files[0];
    if (!file) return;
    event.target.value = '';
    alertText();
    try {
      if (!['image/jpeg','image/png','image/webp'].includes(file.type) || file.size > 12 * 1024 * 1024) throw new Error();
      const source = await createImageBitmap(file);
      const side = Math.min(source.width, source.height);
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 192;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#fff';
      ctx.fillRect(0, 0, 192, 192);
      ctx.drawImage(source, (source.width-side)/2, (source.height-side)/2, side, side, 0, 0, 192, 192);
      source.close();
      const url = canvas.toDataURL('image/jpeg', .92);
      localStorage.setItem('air-avatar', url);
      avatar(url);
    } catch { alertText('请选择不超过 12 MB 的 JPG、PNG 或 WebP 图片。'); }
  };

  function displayBatch(files) {
    if (files) clearResult();
    batch = files;
    el('air-batch').hidden = el('air-clear').hidden = !batch;
    el('air-drag').hidden = !!batch;
    el('air-batch').replaceChildren(...(batch?.names ?? []).map((name, i, names) => {
      const row = document.createElement('span');
      row.className = 'log-line';
      row.title = name;
      if (names.length > 1) {
        const index = document.createElement('span');
        index.className = 'air-file-index';
        index.textContent = (i + 1) + '/' + names.length;
        row.append(index, ' ');
      }
      row.append(name);
      return row;
    }));
    el('air-batch').scrollTop = 0;
    draw();
  }
  function clearBatch() {
    clearResult();
    if (batch) api.discard_airdrop_files(batch.token).catch(() => {});
    displayBatch(null);
    alertText();
  }
  window.appleDropFiles = ({revision, batch: files}) => {
    if (revision <= selectionRevision) return;
    selectionRevision = revision;
    if (!panel.open || panel.hasAttribute('data-closing')) {
      if (files) api.discard_airdrop_files(files.token).catch(() => {});
      return;
    }
    if (files) displayBatch(files);
    else clearBatch();
    alertText(files ? '' : '请选择 1 到 100 个本地文件');
  };
  async function selectFiles() {
    if (picking || submitting) return;
    picking = true;
    draw();
    try {
      const selected = await api.pick_airdrop_files();
      if (selected) window.appleDropFiles(selected);
    } catch {
      clearBatch();
      alertText('请选择 1 到 100 个本地文件');
    } finally { picking = false; draw(); }
  }
  async function send(target) {
    if (submitting || !batch) return;
    submitting = true;
    clearResult();
    const selection = batch;
    alertText();
    draw();
    try {
      if (!await api.send_airdrop(target, selection.token)) throw new Error();
      if (selection === batch) displayBatch(null);
    } catch { alertText('无法发送，请重新选择设备或文件。'); }
    finally { submitting = false; poll(); }
  }
  el('air-select').onclick = selectFiles;
  el('air-clear').onclick = clearBatch;

  // Only the host can resolve the native handles attached to a real drop.
  for (const type of ['dragover', 'drop']) {
    document.addEventListener(type, event => {
      if (!event.dataTransfer?.types.includes('Files')) return;
      event.preventDefault();
      const target = event.target.closest?.('#air-open, #air-panel .feed-card');
      const zone = target && (target === icon ? icon : panel);
      const allowed = Boolean(zone && !picking && !submitting && !incoming.open && !zone.hasAttribute('data-closing'));
      for (const elem of [icon, panel]) elem.toggleAttribute('data-hover', allowed && type === 'dragover' && zone === elem);
      event.dataTransfer.dropEffect = allowed ? 'copy' : 'none';
      if (!allowed || type !== 'drop' || !event.isTrusted) return;
      clearBatch();
      if (!panel.open || panel.hasAttribute('data-closing')) openPanel();
      try {
        window.chrome.webview.postMessageWithAdditionalObjects('FilesDropped', Array.from(event.dataTransfer.files));
      } catch { openPanel(); alertText('请点击“选择文件”添加文件。'); }
    });
  }
  for (const zone of [icon, panel]) {
    zone.addEventListener('dragleave', event => {
      if (!zone.contains(event.relatedTarget)) zone.removeAttribute('data-hover');
    });
  }
})();

