"""Local-only Windows desktop companion. All actions are fixed, no arbitrary commands."""
import sys,time,json,secrets,threading,subprocess,traceback,os,importlib.util,shutil,webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parent))
from services import locate, ROOT,WIN,URL,local_get,browser,startprocess,endprocess
from download import ready
APP=ROOT/'app'
EXAMPLES=ROOT/'data'/'examples.json'
runtime=ROOT/'runtime'/('Scripts/python.exe' if WIN else 'bin/python')
nonce=secrets.token_urlsafe(32)
def validate(items):
    if not isinstance(items,list) or not 3<=len(items)<=40:raise ValueError('Use 3 to 40 pairs.')
    seen=set()
    for x in items:
        if not isinstance(x,dict) or set(x)!={'question','answer','split'} or x['split'] not in ('train','validate'):raise ValueError('Invalid pair.')
        for f in ['question','answer']:
            if not isinstance(x[f],str) or not 1<=len(x[f].strip())<=350:raise ValueError('Fill both fields. Each can be up to 350 characters.')
            x[f]=x[f].strip()
        key=' '.join(x['question'].casefold().split())
        if key in seen:raise ValueError('Each question must be unique across both groups.')
        seen.add(key)
    n=sum(i['split']=='validate' for i in items)
    if not 1<=n<=min(8,len(items)-2):raise ValueError('Keep at least 2 training pairs and 1 to 8 validation pairs.')
    return items

class Hub:
    def __init__(self):
        self.lock=threading.RLock()
        self.proc=None
        self.state='Idle';self.task='';self.message='Choose a practice run or prepare Qwen3-1.7B.'
        self.rows=[];self.best=None;self.result=''
        self.path=None;self.stop_at=None
        self.power='on';self.run_id=''
        self.deps=all(importlib.util.find_spec(k) for k in ('torch','transformers','safetensors'))
        self.exe=sys.executable
        # Show a labelled, measured reference run until the first local action.
        record=ROOT/'data'/'reference.json'
        if record.exists():
            d=json.loads(record.read_text(encoding='utf8'))
            self.rows=d['rows'];self.best=d['best'];self.limit=8
            self.state='Recorded test';self.task='qwen';self.run_id='reference'
            self.message='Showing a recorded test. Training is off.' 
    def sync(self):
        if not self.proc:return
        code=self.proc.poll()
        if self.task!='setup':
            history=self.path/'events.jsonl'
            if history.is_file():
                with history.open('rb') as f:
                    f.seek(self.pos)
                    for line in f:
                        if not line.endswith(b'\n'):break
                        event=json.loads(line)
                        self.pos+=len(line)
                        if 'row' in event:self.rows.append(event['row'])
                        for prop in ['state','message','best','result']:
                            if prop in event:setattr(self,prop,event[prop])
        if code is not None:
            if self.task=='setup' and code==0:
                self.exe=str(runtime);self.deps=True;self.state='Ready';self.message='Local Python tools are ready.'
            if self.stop_at is not None:
                self.state='Stopped';self.message='Stopped. Completed measurements and saved files remain in Runs.'
            elif code or self.state not in ('Ready','Finished','Stopped','Error'):
                if self.state!='Error':self.message='The process ended. Open Runs and check the latest run.log.'
                self.state='Error'
            self.proc=None;self.stop_at=None
        elif self.stop_at is not None:
            self.state='Stopping';self.message='Finishing the current operation…'
            if time.monotonic()-self.stop_at>12:endprocess(self.proc)
    def snapshot(self):
        with self.lock:
            self.sync()
            return dict(power=self.power,model=ready(),deps=self.deps,run=self.run_id,
               active=self.proc is not None,task=self.task,status=self.state,message=self.message,result=self.result,
               rows=self.rows,best=self.best,paused=bool(self.proc and (self.path/'pause').exists()),limit=self.limit if self.task else 0)
    def start(self,task):
        if self.proc:raise ValueError('Finish or stop the current task first.')
        if task=='qwen' and not ready():raise ValueError('Prepare the model first.')
        if task in ['demo','qwen'] and not self.deps:raise ValueError('Set up Python tools first.')
        if task=='download' and ready():raise ValueError('Model is ready.')
        if task=='setup' and self.deps:raise ValueError('Tools are already installed.')
        examples=validate(json.loads(EXAMPLES.read_text(encoding='utf8'))) if task=='qwen' else []
        rid=time.strftime('%Y%m%d-%H%M%S')+'-'+task+'-'+secrets.token_hex(2)
        path=ROOT/'runs'/rid;path.mkdir()
        if examples:(path/'examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2),encoding='utf8')
        env=os.environ.copy();env['PYTHONIOENCODING']='utf-8'
        opts=['-I','-B'] if WIN else ['-B']
        if task=='setup':cmd=[str(getattr(sys,'_base_executable',sys.executable)),*opts,str(APP/'runtime.py')]
        else:cmd=[self.exe,*opts,str(APP/'worker.py'),str(path),task]
        self.proc=startprocess(cmd,APP,path/'run.log',env)
        self.run_id=rid;self.path=path;self.pos=0;self.stop_at=None
        self.task=task;self.state='Starting';self.message='Setting up Python tools. This may take several minutes.' if task=='setup' else 'Getting ready…'
        self.limit=sum(x['split']=='train' for x in examples) if task=='qwen' else 300 if task=='demo' else 0
        self.rows=[];self.result='';self.best=None
    def stop(self):
        if self.proc and self.stop_at is None:
            (self.path/'stop').touch()
            self.stop_at=time.monotonic()
    def shutdown(self,quit=False):
        self.stop()
        self.power='stopping'
        def shutdown_lab():
            try:
                while True:
                    with self.lock:
                        self.sync()
                        if not self.proc:break
                    time.sleep(.2)
            finally:
                self.power='off'
                if quit:server.shutdown()
        threading.Thread(target=shutdown_lab,daemon=True).start()
    def act(self,cmd,d):
        if cmd=='find-librewolf':
            if self.power!='on':raise ValueError('Power on first.')
            if locate('librewolf'):browser(URL)
            return
        with self.lock:
            self.sync()
            if self.power=='stopping':raise ValueError('Powering off. Please wait.')
            if cmd=='exit':self.shutdown(True)
            elif cmd=='on' and self.power=='off':
                self.power='on'
            elif self.power!='on':raise ValueError('Press Power on first.')
            elif cmd=='off':self.shutdown()
            elif cmd in ['demo','qwen','download','setup']:self.start(cmd)
            elif cmd=='stop':self.stop()
            elif cmd in ['pause','resume'] and self.proc and self.task in ['demo','qwen']:
                pause=self.path/'pause'
                if cmd=='pause':pause.touch()
                else:pause.unlink(missing_ok=True)
            elif cmd=='save':
                if self.proc:raise ValueError('Wait until this task ends before saving edits.')
                items=validate(d['items'])
                stash=ROOT/'data'/('previous-'+str(time.time_ns())+'.json')
                shutil.copyfile(EXAMPLES,stash)
                tmp=EXAMPLES.with_suffix('.tmp');tmp.write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8');tmp.replace(EXAMPLES)
            elif cmd in ['runs','logs','folder']:
                if WIN:os.startfile(str({'runs':self.path or ROOT/'runs','logs':ROOT/'logs','folder':ROOT}[cmd]))
            else:raise ValueError('That action is unavailable.')
hub=Hub()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def allowed(self):
        return self.headers.get('Host')==URL.split('//')[1] and self.headers.get('Sec-Fetch-Site','none') in ('none','same-origin')
    def send(self,content,code=200):
        html=isinstance(content,bytes)
        body=content if html else json.dumps(content,allow_nan=False,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(body)));self.end_headers()
        try:self.wfile.write(body)
        except (ConnectionResetError,BrokenPipeError):pass
    def do_GET(self):
        if not self.allowed():return self.send_error(403)
        if self.path=='/':self.send((APP/'index.html').read_bytes().replace(b'@LOCAL_NONCE@',nonce.encode()))
        elif self.path=='/ping':self.send({'lipiarc_lab':'v1'})
        elif self.path=='/live':self.send(hub.snapshot())
        elif self.path=='/data':self.send(json.loads(EXAMPLES.read_text(encoding='utf8')))
        else:self.send_error(404)
    def do_POST(self):
        if (not self.allowed() or self.path!='/action' or self.headers.get('Origin')!=URL or self.headers.get('X-Lab')!=nonce or
            self.headers.get_content_type()!='application/json'):return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=180000:raise ValueError('Invalid content length')
            d=json.loads(self.rfile.read(n));hub.act(d['cmd'],d)
            self.send({'ok':True})
        except Exception as e:self.send({'error':str(e)[:300]},400)
if __name__=='__main__':
    for folder in ('models','runs','data','logs'):(ROOT/folder).mkdir(exist_ok=True)
    if not EXAMPLES.exists():
        with EXAMPLES.open('xb') as dest:
            dest.write((APP/'starter.json').read_bytes())
    try:server=ThreadingHTTPServer(('127.0.0.1',3004),Handler)
    except OSError:
        try:existing=local_get(URL+'/ping').get('lipiarc_lab')=='v1'
        except Exception:existing=False
        if existing:browser(URL);sys.exit(0)
        print('Port 3004 is busy. Close the earlier lab with Exit before opening LipiArc Lab. Chat can stay open.');sys.exit(1)
    print('LipiArc Lab is starting. Keep this window open. Use Exit to close the lab. Chat runs separately.')
    print(URL,flush=True)
    threading.Thread(target=browser,args=(URL,),daemon=True).start()
    def supervise():
        while True:
            time.sleep(.6)
            with hub.lock:hub.sync()
    threading.Thread(target=supervise,daemon=True).start()
    try:server.serve_forever(.2)
    except KeyboardInterrupt:pass
    finally:
        with hub.lock:hub.stop()
        if hub.proc:
            try:hub.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:endprocess(hub.proc)
        server.server_close()
