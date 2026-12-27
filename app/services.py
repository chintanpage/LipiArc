"""Local applications. Track process ownership so existing services are not terminated."""
from pathlib import Path
import sys,os,shutil,subprocess as sp,urllib.request as web,json,time,socket,threading,webbrowser
WIN=os.name=='nt'
ROOT=Path(__file__).resolve().parents[1]
URL='http://127.0.0.1:3004'
CHAT='http://127.0.0.1:3001'
WEB=Path(r'D:\OpenWebUI')
paths=ROOT/'app'/'paths.json'
config=json.loads(paths.read_text(encoding='utf-8-sig')) if paths.exists() else dict(ollama='',librewolf='',webui='')
if config['webui']:WEB=Path(config['webui'])
def local_get(url,delay=1):
    class NoRedirect(web.HTTPRedirectHandler):
        def redirect_request(self,*a,**kw):return None
    with web.build_opener(web.ProxyHandler({}),NoRedirect).open(url,timeout=delay) as res:
        return json.loads(res.read(16384))

def check(name):
    port=11434 if name=='Ollama' else 3001
    try:
        with socket.create_connection(('127.0.0.1',port),timeout=.35):pass
    except OSError:return 'absent'
    try:
        x=local_get('http://127.0.0.1:11434/api/version' if port==11434 else CHAT+'/health',1.5)
        if (port==11434 and x.get('version')) or (port==3001 and x.get('status') is True):return 'ready'
    except Exception:pass
    return 'occupied'

def discover(exe):
    fixed=config.get(exe)
    choices=[fixed, shutil.which(exe+'.exe')]
    for base in [os.environ.get('ProgramFiles'),os.environ.get('ProgramW6432'),os.environ.get('ProgramFiles(x86)'),os.environ.get('LOCALAPPDATA'),r'D:\Program Files','D:/']:
        if not base:continue
        for part in ['','Programs']:
            choices.append(Path(base)/part/exe/(exe+'.exe'))
    if WIN:
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive,r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths'+'\\'+exe+'.exe') as key:
                    choices.append(winreg.QueryValueEx(key,'')[0].strip('"'))
            except OSError:pass
    return next((str(Path(x).resolve()) for x in choices if x and Path(x).is_file()),None)

def browser(url):
    if os.getenv('LAB_NO_BROWSER')=='1':return
    try:
        path=discover('librewolf')
        if path:sp.Popen([path,'-new-tab',url]);return
    except OSError:pass
    webbrowser.open_new_tab(url)

def startprocess(args,where,log,env=None):
    with open(log,'ab') as output:
        return sp.Popen(args,stdin=sp.DEVNULL,stdout=output,stderr=sp.STDOUT,cwd=where,env=env,
            creationflags=sp.CREATE_NEW_PROCESS_GROUP if WIN else 0,start_new_session=not WIN)

def endprocess(p):
    if p is None or p.poll() is not None:return
    try:
        if WIN:
            import signal
            p.send_signal(signal.CTRL_BREAK_EVENT)
        else:p.terminate()
        p.wait(timeout=6)
    except (OSError,sp.TimeoutExpired):pass
    if p.poll() is None:
        if WIN:sp.run([str(Path(os.environ['SystemRoot'])/'System32/taskkill.exe'),'/PID',str(p.pid),'/T','/F'],capture_output=True,timeout=12)
        else:p.kill()

class Services:
    def __init__(self):
        self.owned={}
        self.status={'Ollama':'Checking','WebUI':'Checking'}
        self.up=False
        self.guard=threading.RLock()
    def enable(self):
        with self.guard:
            self.up=True
            self.status=dict.fromkeys(self.status,'Checking')
    def disable(self):
        with self.guard:
            self.up=False
            for key in ('WebUI','Ollama'):
                if key in self.owned:
                    endprocess(self.owned.pop(key))
                    self.status[key]='Off'
                elif self.status[key]!='Already open':self.status[key]='Off'
    def start(self,name):
        env=os.environ.copy()
        env.update(OLLAMA_HOST='127.0.0.1:11434',OLLAMA_NO_CLOUD='1',HF_HUB_OFFLINE='1',OFFLINE_MODE='true',DO_NOT_TRACK='true',ANONYMIZED_TELEMETRY='false')
        if name=='Ollama':
            path=discover('ollama')
            if not path:return 'Ollama not found'
            args=[path,'serve'];cwd=Path(path).parent
        else:
            # Do not create an empty account database when the previous path is missing.
            base=WEB/'data-local-chat'
            if not (WEB/'venv/Scripts/open-webui.exe').is_file():return 'WebUI not found'
            if not (base/'webui.db').is_file():return 'Chat database not found'
            env.update(DATA_DIR=str(base),CORS_ALLOW_ORIGIN=CHAT,OLLAMA_BASE_URL='http://127.0.0.1:11434',
                       OLLAMA_BASE_URLS='http://127.0.0.1:11434',ENABLE_OPENAI_API='false',ENABLE_WEB_SEARCH='false')
            args=[str(WEB/'venv/Scripts/open-webui.exe'),'serve','--host','127.0.0.1','--port','3001']
            cwd=WEB
        self.owned[name]=startprocess(args,cwd,ROOT/'logs'/(name+'.log'),env)
        return 'Starting'
def locate(name):
    # Only accept a file the user selects in a native dialog. Never take executable paths from HTTP.
    if not WIN or name not in ('ollama','webui','librewolf'):
        raise ValueError('Use this option on the Windows installation.')
    import tkinter as tk
    from tkinter import filedialog
    root=tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    global WEB
    try:
        if name=='webui':
            chosen=filedialog.askdirectory(parent=root,title='Choose the OpenWebUI folder containing data-local-chat and venv')
            if not chosen:return False
            folder=Path(chosen)
            if not (folder/'data-local-chat/webui.db').is_file() or not (folder/'venv/Scripts/open-webui.exe').is_file():
                raise ValueError('Choose the OpenWebUI root containing both venv and data-local-chat.')
            WEB=folder
        else:
            exe=name+'.exe'
            chosen=filedialog.askopenfilename(parent=root,title='Choose your installed '+exe,filetypes=[(exe,exe)])
            if not chosen:return False
            if Path(chosen).name.lower()!=exe:raise ValueError('Select '+exe)
        config[name]=str(Path(chosen).resolve())
        paths.write_text(json.dumps(config,indent=2),encoding='utf8')
        return True
    finally:
        root.destroy()
