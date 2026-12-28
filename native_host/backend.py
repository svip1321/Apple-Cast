"""Apple Cast native host backend. No UI library or private profile is bundled.
The host supplies trusted native file paths; the browser never calls internal methods.
"""
import concurrent.futures
import json
import os
from pathlib import Path
import sys
import threading

if not getattr(sys,'frozen',False):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from apple_cast.receiver import Receiver
from apple_cast.feed_guard import reference_files

API = frozenset((
    'status', 'refresh_devices', 'open_airdrop_setup', 'set_airdrop',
    'airdrop_panel', 'look_airdrop', 'refresh_airdrop', 'forget_airdrop',
    'remember_airdrop', 'answer_airdrop', 'cancel_airdrop_send',
    'discard_airdrop_files', 'send_airdrop', 'open_airdrop_folder',
    'save_settings', 'start', 'stop', 'set_window_corners',
    'play_next_session_notice', 'copy_logs', 'copy_author_email',
    'feed_markup', 'repair_feed', 'feed_codes',
))
HOST_ONLY = frozenset(('native_choose_folder','native_stage_files',
                       'native_window_height','close_backend'))

def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
    data = Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path(os.environ['LOCALAPPDATA'])/'Apple Cast'/'data'
    data.mkdir(parents=True, exist_ok=True)
    reference_files()
    receiver = Receiver(root, data)
    output_lock = threading.Lock()
    clipboard = threading.local()
    receiver._copy_text = lambda text: setattr(clipboard, 'value', text)
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8',line_buffering=True)
    def send(value):
        with output_lock:
            print(json.dumps(value,ensure_ascii=True,separators=(',',':')), flush=True)
    def handle(msg, revision=None):
        ident = msg.get('id')
        method = msg.get('method')
        args = msg.get('args',[])
        clipboard.value = None
        try:
            if not isinstance(ident,str) or not isinstance(args,list):
                raise ValueError('Invalid request')
            if method in API:
                result = getattr(receiver,method)(*args)
            elif method == 'native_choose_folder':
                result = receiver._choose_drop_folder(Path(args[0]))
            elif method == 'native_stage_files':
                result = dict(revision=revision,batch=receiver._stage_files(args[0],revision))
            elif method == 'native_window_height':
                value=int(args[0])
                if 200 <= value <= 16384: receiver._initial_window_height=value
                result=True
            else:
                raise ValueError('Unsupported method')
            reply={'id':ident,'ok':True,'result':result}
            if clipboard.value is not None: reply['clipboard']=clipboard.value
            send(reply)
        except Exception as exc:
            send({'id':ident,'ok':False,'error':str(exc)[:1024]})
    send({'ready':True})
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix='apple-cast-native') as pool:
            for raw in sys.stdin:
                try: msg=json.loads(raw)
                except (ValueError,TypeError): continue
                if not isinstance(msg,dict): continue
                if msg.get('method')=='close_backend':
                    pool.shutdown(wait=True,cancel_futures=False)
                    receiver._close()
                    send({'id':msg.get('id'),'ok':True,'result':True})
                    return
                if msg.get('method') in API|HOST_ONLY:
                    revision=receiver._begin_drop_selection() if msg.get('method')=='native_stage_files' else None
                    pool.submit(handle,msg,revision)
                else:
                    send({'id':msg.get('id'),'ok':False,'error':'Unsupported method'})
    finally:
        if not receiver._closed: receiver._close()

if __name__=='__main__':
    main()
