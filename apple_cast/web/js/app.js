const byId = (id) => document.getElementById(id);
const form = byId('controls');
document.addEventListener('click', (event) => {
  const expanded = form.querySelector('details[name="receiver-settings"][open]');
  if (expanded && !event.composedPath().includes(expanded)) expanded.open = false;
}, { capture: true });

const settingsArea = form.querySelector('.control-settings');
const settingsMotion = matchMedia('(prefers-reduced-motion: reduce)');
let settingsReveal = 0;

function revealSettings(details, focusTarget, following = false) {
  const gap = 6;
  const innerScroll = /^(auto|scroll)$/.test(getComputedStyle(settingsArea).overflowY);
  const viewport = settingsArea.getBoundingClientRect();
  const heading = form.querySelector('.control-heading');
  const actions = form.querySelector('.actions');
  const stickyHeading = heading && getComputedStyle(heading).position === 'sticky';
  const fixedActions = actions && getComputedStyle(actions).position === 'fixed';
  const top = innerScroll ? viewport.top :
    stickyHeading ? heading.getBoundingClientRect().height : 0;
  const bottom = innerScroll ? viewport.top + settingsArea.clientHeight :
    fixedActions ? actions.getBoundingClientRect().top : window.innerHeight;

  const bounds = details.getBoundingClientRect();
  const visibleHeight = Math.max(0, bottom - top - 2 * gap);
  const first = focusTarget.getBoundingClientRect();
  let adjustment = 0;
  if (bounds.height > visibleHeight) {
    // Start at the heading unless that would obscure the first usable control.
    adjustment = Math.max(bounds.top - top - gap, first.bottom - bottom + gap);
  } else if (bounds.top < top + gap) {
    adjustment = bounds.top - top - gap;
  } else if (bounds.bottom > bottom - gap) {
    adjustment = bounds.bottom - bottom + gap;
  }
  if (following) adjustment = Math.max(0, adjustment);
  if (Math.abs(adjustment) < 1) return;
  // The last section already animates its height. Track its moving edge once,
  // without a second frame-rate-dependent easing pass or a final correction.
  if (innerScroll && following && details.querySelector('.drop-settings')) {
    settingsArea.scrollTop += Math.ceil(adjustment);
    return;
  }
  const scroller = innerScroll ? settingsArea : window;
  scroller.scrollBy({
    top: following ? Math.ceil(adjustment * .45) : adjustment,
    behavior: following || settingsMotion.matches ? 'instant' : 'smooth',
  });
}

for (const details of settingsArea.querySelectorAll('details[name="receiver-settings"]')) {
  details.addEventListener('toggle', () => {
    if (!details.open) return;
    const request = ++settingsReveal;
    const summary = details.querySelector('summary');
    const first = details.querySelector('.drop-settings .check, select:enabled, input:enabled, button:enabled');
    const focusTarget = first || summary;
    const focusControl = first?.matches('label') ? first.querySelector('input:enabled') : first;
    (focusControl || summary).focus({ preventScroll: true });

    const started = performance.now();
    function followExpansion(now) {
      if (!details.open || request !== settingsReveal) return;
      // Track layout as the details panel grows, including space released by a sibling.
      const following = !settingsMotion.matches && now - started < 320;
      revealSettings(details, focusTarget, following);
      if (following) requestAnimationFrame(followExpansion);
    }
    requestAnimationFrame(followExpansion);
  });
}

const nameInput = byId('name');
const playback = ['quality', 'decoder', 'audio'].map(byId);
const audioCompat = byId('audio-compat');
const lossless = byId('lossless');
const mirror = byId('mirror');
const adaptive = byId('adaptive');
const modes = [mirror, adaptive, lossless];
let preferredMode = modes.find((mode) => mode.checked).id;
let sessionMode = null;
let runningSettings = null;
const start = byId('start');
const stop = byId('stop');
const logs = byId('logs');
const logLines = byId('log-lines');
const hardwareLog = byId('hardware-log');
const copyLogs = byId('copy-logs');
const status = byId('status');
let api;
let busy = false;
let pendingStatus = null;
let receiverState = 'idle';
let stopNoticePending = false;
let stopNoticeVisible = false;
const statusSources = new WeakMap();

// Compare untranslated values so a poll preserves translated and selected text nodes.
function setStatusText(element, source) {
  if (statusSources.get(element) === source) return;
  statusSources.set(element, source);
  element.textContent = source;
}
let initialized = false;
let displayedLogs = [];

const reduceHardwareMotion = matchMedia('(prefers-reduced-motion: reduce)');
let hardwareText;
let hardwareAnimation;

function updateHardwareLog({ text, state }) {
  if (hardwareText === text && hardwareLog.dataset.acceleration === state) return;
  const animate = typeof hardwareLog.animate === 'function' && !reduceHardwareMotion.matches;
  const before = animate ? hardwareLog.getBoundingClientRect().height : 0;
  hardwareAnimation?.cancel();
  hardwareAnimation = undefined;
  hardwareLog.classList.remove('is-resizing');
  hardwareText = text;
  hardwareLog.dataset.acceleration = state;
  hardwareLog.textContent = text;
  window.translateAppleCastContent?.(hardwareLog);
  if (!animate) return;

  const after = hardwareLog.getBoundingClientRect().height;
  hardwareLog.classList.add('is-resizing');
  const animation = hardwareLog.animate(
    [{ height: before + 'px', opacity: .75 }, { height: after + 'px', opacity: 1 }],
    { duration: 340, easing: 'cubic-bezier(.22, 1, .36, 1)' }
  );
  hardwareAnimation = animation;
  animation.onfinish = () => {
    if (hardwareAnimation !== animation) return;
    hardwareAnimation = undefined;
    hardwareLog.classList.remove('is-resizing');
  };
}

function updateLogs(lines) {
  if (lines.length === displayedLogs.length && lines.every((line, index) => line === displayedLogs[index])) return;

  const follow = logs.scrollHeight - logs.scrollTop - logs.clientHeight < 12;
  let retained = Math.min(displayedLogs.length, lines.length);
  while (retained && !lines.slice(0, retained).every((line, index) =>
    line === displayedLogs[displayedLogs.length - retained + index])) {
    retained--;
  }

  if (!retained) {
    logLines.replaceChildren();
  } else {
    for (let removed = displayedLogs.length - retained; removed > 0; removed--) {
      logLines.firstChild.remove();
    }
  }

  if (!lines.length) {
    logLines.textContent = '';
  } else {
    const rows = document.createDocumentFragment();
    for (const line of lines.slice(retained)) {
      const row = document.createElement('span');
      const message = line.replace(/^\[[^\]]+\]\s*|^\*+\s*/g, '');
      const abnormal = /^(?:WARNING\b|ERROR\b|GStreamer error\b|CRITICAL\b|Traceback\b|[\w.]*(?:Error|Exception):|异常[：:]|失败[：:])/i.test(message);
      row.className = abnormal ? 'log-line error' : 'log-line';
      row.textContent = line;
      rows.append(row);
    }
    logLines.append(rows);
  }
  displayedLogs = lines;
  if (follow) logs.scrollTop = logs.scrollHeight;
}
let active = false;
let scanningDevices = false;
const refreshDeviceButtons = document.querySelectorAll('.device-refresh[data-scan]');

for (const input of document.querySelectorAll('input:not([type]), input[type="text"]')) {
  input.addEventListener('select', () => {
    if (input.selectionStart !== input.selectionEnd) {
      const caret = input.selectionDirection === 'backward' ? input.selectionStart : input.selectionEnd;
      input.setSelectionRange(caret, caret);
    }
  });
  input.addEventListener('copy', (event) => event.preventDefault());
  input.addEventListener('cut', (event) => event.preventDefault());
}

function replaceDeviceOptions(select, entries, saved) {
  for (const option of select.querySelectorAll('[data-device]')) option.remove();
  for (const entry of entries) {
    const option = document.createElement('option');
    option.value = entry.id;
    option.textContent = entry.name;
    option.dataset.device = '';
    select.append(option);
  }
  if (saved && !Array.from(select.options).some((option) => option.value === saved)) {
    const missing = document.createElement('option');
    missing.value = saved;
    missing.textContent = '上次选择的设备当前不可用';
    missing.dataset.device = '';
    missing.dataset.unavailable = '';
    select.append(missing);
  }
  if (saved) select.value = saved;
}

async function refreshDevices() {
  if (scanningDevices || active || busy) return;
  scanningDevices = true;
  updateControls();
  const notice = byId('device-scan');
  notice.hidden = false;
  notice.textContent = '正在读取设备…';
  try {
    const result = await api.refresh_devices("");
    const decoder = playback[1];
    decoder.querySelector('option[value="cpu"]').textContent = 'CPU 多线程 · ' + result.cpu;
    replaceDeviceOptions(decoder, result.gpus, decoder.value);
    replaceDeviceOptions(playback[2], result.audio, playback[2].value);
    notice.replaceChildren(...result.errors.map((error, index) =>
      document.createTextNode((index ? ' ' : '') + error)));
    notice.hidden = !result.errors.length;
  } catch {
    notice.textContent = '设备列表读取失败，请重试。';
  } finally {
    scanningDevices = false;
    updateControls();
    void refresh();
  }
}

const dropLink = byId('drop-link');
let dropSaving = false;
const dropMessages = {
  checking: '等待 AWDL 网络接口',
  wifi: '请断开电脑的 Wi-Fi 连接，保持无线网卡启用。',
  service: '隔空投送网卡服务未就绪，投屏继续运行。',
  blocked: '请使用有线网络投屏，并保持兼容的无线网卡空闲。',
  missing: '缺少隔空投送引擎，投屏继续运行。',
  waiting: '等待 AWDL 网络接口',
  listening: '正在监听隔空投送',
  folder: '接收目录不可用，请在隔空投送面板中重新设定文件夹。',
  failed: '隔空投送启动失败',
};
const dropSetup = byId('drop-setup');
let openingSetup = false;
dropSetup.addEventListener('click', async () => {
  if (!initialized || active || busy || openingSetup) return;
  openingSetup = true;
  updateControls();
  try {
    if (!await api.open_airdrop_setup()) throw new Error();
  } catch {
    showFooterToast(window.appleCastTranslate('无法打开隔空投送配置工具'), 'device-unavailable');
  } finally {
    openingSetup = false;
    updateControls();
  }
});
let lastReceiptToken = null;
function presentReceipt(receipt) {
  if (!receipt?.filename || lastReceiptToken === receipt.token) return;
  lastReceiptToken = receipt.token;
  const extra = receipt.count > 1 ? '  +' + (receipt.count - 1) : '';
  const label = receipt.filename + extra;
  byId('drop-saved-name').textContent = label;
  byId('drop-recent').hidden = false;
  const chars = Array.from(receipt.filename);
  const short = chars.length > 50
    ? chars.slice(0, 28).join('') + '…' + chars.slice(-18).join('')
    : receipt.filename;
  showFooterToast(window.appleCastTranslate('文件已保存') + ' · ' + short + extra, 'setting-changed');
}

dropLink.addEventListener('change', async () => {
  const enabled = dropLink.checked;
  dropSaving = true;
  updateControls();
  try {
    dropLink.checked = await api.set_airdrop(enabled);
    if (dropLink.checked === enabled) showSettingConfirmation('隔空投送', enabled ? '已开启' : '已关闭');
  } catch (e) {
    dropLink.checked = !enabled;
    showError(String(e));
  } finally {
    dropSaving = false;
    updateControls();
  }
});

function updateControls() {
  const locked = active || busy;
  dropLink.disabled = !initialized || locked || dropSaving;
  dropSetup.disabled = !initialized || locked || openingSetup;

  const liveMode = runningSettings && (runningSettings.adaptive ? 'adaptive' :
    sessionMode || (runningSettings.lossless ? 'lossless' : 'mirror'));
  const displayMode = liveMode || preferredMode;
  for (const mode of modes) mode.checked = mode.id === preferredMode;
  byId('mirror-help').hidden = displayMode !== 'mirror';
  byId('lossless-help').hidden = displayMode !== 'lossless';
  byId('adaptive-help').hidden = displayMode !== 'adaptive';
  for (const mode of modes) mode.disabled = !initialized || locked;
  for (const field of [nameInput, playback[2]]) {
    field.disabled = !initialized || busy;
  }
  for (const field of [playback[0], playback[1], audioCompat]) {
    field.disabled = !initialized || busy || preferredMode === "lossless";
  }
  for (const button of refreshDeviceButtons) button.disabled = !initialized || locked || scanningDevices;
  start.disabled = !initialized || locked || scanningDevices || dropSaving;
  stop.disabled = !active || receiverState === 'stopping' || busy || stopNoticeVisible;
  stop.classList.toggle('receiving', active || stopNoticeVisible);
}

function showError(message = '') {
  const element = byId('error');
  element.textContent = message;
  element.hidden = !message;
}

function refresh() {
  if (!pendingStatus) {
    pendingStatus = readStatus().finally(() => { pendingStatus = null; });
  }
  return pendingStatus;
}

async function readStatus() {
  try {
    const data = await api.status();
    if (stopNoticePending && ['idle', 'error'].includes(data.state)) {
      stopNoticePending = false;
      if (data.state === 'idle') {
        stopNoticeVisible = true;
        showFooterToast('投屏服务已停止', 'stopped');
      }
    }
    receiverState = data.state;
    window.airDropUI?.sync(data);
    presentReceipt(data.drop_receipt);
    const dropText = dropMessages[data.drop_status] || '';
    byId('drop-status').hidden = !dropText;
    setStatusText(byId('drop-status'), dropText);
    active = ['starting', 'running', 'stopping'].includes(data.state);
    sessionMode = data.session_mode;
    runningSettings = data.running_settings;
    if (!initialized) {
      dropLink.checked = Boolean(data.settings.native_airdrop);
      const corners = byId('window-corners');
      corners.value = ['default', 'iphone', 'auto'].includes(data.settings.window_corners) ? data.settings.window_corners : 'default';
      corners.dispatchEvent(new Event('change')); 
      corners.disabled = false;
      nameInput.value = data.settings.name;
      playback[0].value = data.settings.quality;
      for (const field of playback.slice(1)) {
        replaceDeviceOptions(field, [], data.settings[field.id]);
      }
      audioCompat.checked = data.settings.audio_compat;
      preferredMode = data.settings.adaptive ? 'adaptive' : data.settings.lossless ? 'lossless' : 'mirror';
      initialized = true;
      showError();
      void refreshDevices();
    }
    status.dataset.state = data.state;
    const stateText = {
      idle: '未启动', starting: '正在启动', running: '接收服务已启动',
      stopping: '正在停止', error: '引擎异常退出'
    }[data.state];
    updateDeviceName();
    updateControls();
    const format = data.audio_codec;
    const formatLabel = byId('audio-format');
    const formatText = data.state === 'running' && format ? '本次接收编码 ' + format : '';
    setStatusText(formatLabel, formatText);
    const dimensions = data.video_size;
    const videoLabel = byId('video-format');
    const paused = data.state === 'running' && data.video_paused;
    setStatusText(status, paused ? '画面暂停 · 等待手机恢复' : stateText);
    const videoText = data.state === 'running' && sessionMode === 'mirror' && dimensions ? '实际收到 ' + dimensions[0] + ' × ' + dimensions[1] : '';
    setStatusText(videoLabel, videoText);
    copyLogs.disabled = !data.logs.length;
    updateHardwareLog(data.hardware);
    updateLogs(data.logs);
  } catch (error) {
    showError(String(error));
  }
}

async function run(action) {
  if (busy) return;
  busy = true;
  updateControls();
  showError();
  try {
    const result = await action();
    if (result.device_unavailable) {
      const translate = window.appleCastTranslate;
      const route = translate('请在「{menu}」中更换设备。').replace('{menu}', () => translate(result.device_unavailable));
      showFooterToast(translate(result.error) + ' ' + route, 'device-unavailable');
    } else {
      showError(result.error);
    }
  } catch (error) {
    showError(String(error));
  } finally {
    // A request begun before the action may still carry the previous state.
    if (pendingStatus) await pendingStatus;
    await refresh();
    busy = false;
    updateControls();
  }
}

let settingsSave = Promise.resolve();
function saveCurrentSettings(showNextSessionNotice = false, confirmation) {
  if (!api || !initialized || busy) return;
  if (showNextSessionNotice && active) void api.play_next_session_notice?.().catch(console.error);
  const values = [
    nameInput.value, ...playback.map(field => field.value), audioCompat.checked,
    preferredMode === 'lossless', preferredMode === 'adaptive',
  ];
  settingsSave = settingsSave.then(async () => {
    const result = await api.save_settings(...values);
    if (result.error) showError(result.error);
    else if (result.saved && showNextSessionNotice && active) {
      showFooterToast('修改已保存，将在下次开始接收时生效。', 'setting-changed');
    }
    else if (result.saved && confirmation) confirmation();
  }).catch(error => showError(String(error)));
}

for (const field of [...playback, audioCompat]) {
  field.addEventListener('change', () => {
    const label = field === audioCompat
      ? (field.checked ? '已开启' : '已关闭')
      : field.selectedOptions[0]?.textContent.trim();
    const name = {
      quality: '投屏画质', decoder: '硬件加速', audio: '声音输出', 'audio-compat': '声音兼容模式',
    }[field.id];
    saveCurrentSettings(true,
      active || !label ? undefined : () => showSettingConfirmation(name, label));
  });
}
for (const button of refreshDeviceButtons) button.addEventListener('click', () => refreshDevices());
for (const mode of modes) {
  mode.addEventListener('change', () => {
    preferredMode = mode.id;
    updateControls();
    saveCurrentSettings();
  });
}
function updateDeviceName() {
  const name = runningSettings?.name || nameInput.value.trim() || 'Apple Cast';
  setStatusText(byId('device'), name);
  setStatusText(byId('audio-device'), name);
}
nameInput.addEventListener('input', () => {
  updateDeviceName();
  saveCurrentSettings();
});
nameInput.addEventListener('change', () => {
  if (!active) return;
  const name = nameInput.value.trim();
  if (!name || new TextEncoder().encode(name).length > 50 ||
      name.startsWith('-') || name.endsWith(String.fromCharCode(92)) || name.includes('"') ||
      /[\p{C}]/u.test(name)) return;
  saveCurrentSettings(true);
});
form.addEventListener('submit', (event) => {
  event.preventDefault();
  if (!api || start.disabled) return;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  run(async () => {
    await settingsSave;
    return api.start(nameInput.value, "",
    ...playback.map((field) => field.value), audioCompat.checked,
    preferredMode === 'lossless', reduceMotion, preferredMode === 'adaptive');
  });
});
stop.addEventListener('click', () => run(async () => {
  const result = await api.stop(true);
  stopNoticePending = result.requested === true;
  return result;
}));
copyLogs.addEventListener('click', async () => {
  const result = byId('copy-result');
  try {
    const response = await api.copy_logs();
    result.textContent = response.error || '日志已复制';
  } catch {
    result.textContent = '复制失败，可以选中日志后按 Ctrl+C。';
  }
});
window.addEventListener('pywebviewready', async () => {
  api = window.pywebview.api;
  await refresh();
  setInterval(refresh, 750);
});

const mailToast = document.getElementById('credit-mail-toast');
let mailToastTimer;
let mailRequest = 0;

document.getElementById('credit-mail').addEventListener('click', async () => {
  const request = ++mailRequest;
  let copied = false;
  try { copied = await window.pywebview.api.copy_author_email(); } catch {}
  if (request !== mailRequest) return;
  showFooterToast(copied
    ? '꒰˶• ༝ •˶꒱ 主人，鹿包的邮箱已经复制好啦！快去给鹿包发邮件～'
    : '没能复制邮箱，请手动复制 svip1321@gmail.com。', copied ? 'confirmed' : 'copy-error');
});

function showSettingConfirmation(name, value) {
  const translate = window.appleCastTranslate;
  const message = translate('{setting}已设置为{value}')
    .replace(/\{(setting|value)\}/g, (_, key) => translate(key === 'setting' ? name : value));
  showFooterToast(message, 'setting-changed');
}

for (const [id, name] of [['interface-language', '界面语言'], ['interface-theme', '主题颜色']]) {
  const picker = byId(id);
  picker.addEventListener('change', () => {
    const value = picker.selectedOptions[0]?.textContent.trim();
    if (value) showSettingConfirmation(name, value);
  });
}

let toastGeneration = 0;
function showFooterToast(message, kind) {
  if (stopNoticeVisible && kind !== 'stopped') return;
  const generation = ++toastGeneration;
  clearTimeout(mailToastTimer);
  window.edgePop?.stop(mailToast);
  const serviceNotice = kind === 'stopped' || kind === 'device-unavailable' || kind === 'setting-changed';
  mailToast.toggleAttribute('data-confirmed', kind === 'confirmed' || serviceNotice);
  mailToast.toggleAttribute('data-stopped', serviceNotice);
  mailToast.toggleAttribute('data-device-warning', kind === 'device-unavailable');
  mailToast.textContent = message;
  window.translateAppleCastContent?.(mailToast);
  window.edgePop?.in(mailToast, 'bottom');
  mailToastTimer = setTimeout(() => {
    const hideToast = () => {
      if (generation !== toastGeneration) return;
      mailToast.textContent = '';
      window.edgePop?.stop(mailToast);
      if (kind === 'stopped') {
        // Paint the withdrawn toast before the button starts its fade.
        requestAnimationFrame(() => requestAnimationFrame(() => {
          stopNoticeVisible = false;
          updateControls();
        }));
      }
    };
    if (window.edgePop) window.edgePop.out(mailToast, 'bottom', hideToast);
    else hideToast();
  }, 2600);
}

const windowCorners = byId('window-corners');
let savedWindowCorners = 'default';
let cornerChanges = Promise.resolve();
windowCorners.addEventListener('change', () => {
  const style = windowCorners.value;
  const label = windowCorners.selectedOptions[0]?.textContent.trim();
  if (windowCorners.disabled) {
    savedWindowCorners = style;
    return;
  }
  cornerChanges = cornerChanges.then(async () => {
    try {
      const result = await api.set_window_corners(style);
      if (result.error) throw new Error(result.error);
      savedWindowCorners = style;
      if (windowCorners.value === style && label) showSettingConfirmation('投屏画面窗口圆角', label);
    } catch (error) {
      showError(String(error));
      if (windowCorners.value === style) {
        windowCorners.value = savedWindowCorners;
        windowCorners.querySelector('selectedcontent').textContent = windowCorners.selectedOptions[0].textContent;
      }
    }
  });
});
