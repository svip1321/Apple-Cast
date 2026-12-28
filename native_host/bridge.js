/* Interface compatibility shim: the original web resources remain unchanged. */
(() => {
  'use strict';
  if (location.origin !== 'https://applecast.local') return;
  const names = [
    'status','refresh_devices','open_airdrop_setup','set_airdrop','airdrop_panel',
    'look_airdrop','refresh_airdrop','forget_airdrop','remember_airdrop','answer_airdrop',
    'cancel_airdrop_send','discard_airdrop_files','send_airdrop','open_airdrop_folder',
    'save_settings','start','stop','set_window_corners','play_next_session_notice',
    'copy_logs','copy_author_email','feed_markup','repair_feed','feed_codes',
    'focus_airdrop','confirm_app_exit','dismiss_duplicate_notice',
    'set_interface_title','set_interface_theme','pick_airdrop_folder','pick_airdrop_files'
  ];
  const pending = new Map();
  let seq = 0;
  const api = Object.create(null);
  for (const method of names) {
    Object.defineProperty(api,method,{value:(...args)=>new Promise((resolve,reject)=>{
      const id=String(++seq);
      const timer=setTimeout(()=>{pending.delete(id);reject(new Error('Request timed out'));},60000);
      pending.set(id,{resolve,reject,timer});
      try { window.chrome.webview.postMessage({type:'call',id,method,args}); }
      catch(err) { clearTimeout(timer);pending.delete(id);reject(err); }
    }),enumerable:true});
  }
  Object.freeze(api);
  Object.defineProperty(window,'pywebview',{value:Object.freeze({api}),configurable:false});
  window.chrome.webview.addEventListener('message', e=>{
    const m=e.data;
    if (!m || !m.id) return;
    const call=pending.get(m.id);
    if(!call)return;
    clearTimeout(call.timer);pending.delete(m.id);
    if(m.ok)call.resolve(m.result);else call.reject(new Error(m.error||'Native request failed'));
  });
  window.addEventListener('DOMContentLoaded',()=>{
    window.dispatchEvent(new Event('pywebviewready'));
  },{once:true});
})();
