"""Start only the chat stack. No dependency on the lab, Transformers or torch."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from services import Services,ROOT,WIN,CHAT,check,browser,locate

def ensure(manager,name,timeout=180):
    state=check(name)
    if state=='ready':
        print(name+' is already open. Reusing it.',flush=True)
        return
    if state=='absent':
        print('Starting '+name+' ...',flush=True)
        status=manager.start(name)
        if status!='Starting' and WIN:
            print(status+'. Please choose your existing installation.',flush=True)
            if locate(name.lower()):
                status=manager.start(name)
        if status!='Starting':
            raise RuntimeError(status+'. Check your installation and try again.')
    else:
        print('Waiting for the existing service to finish starting.',flush=True)
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        if check(name)=='ready':
            print(name+' is ready.',flush=True)
            return
        owner=manager.owned.get(name)
        if owner and owner.poll() is not None:
            raise RuntimeError(name+' exited. Check '+str(ROOT/'logs'/(name+'.log')))
        time.sleep(1)
    raise RuntimeError(name+' did not become ready. Check the port and log. Existing services were left open.')

def main():
    (ROOT/'logs').mkdir(exist_ok=True)
    manager=Services()
    print('LipiArc Chat  |  '+CHAT,flush=True)
    try:
        ensure(manager,'Ollama',90)
        ensure(manager,'WebUI')
        browser(CHAT)
        if manager.owned:
            print('Keep this window open while chatting. Closing the lab will not affect chat.')
            input('Press Enter to stop only the services this window started. ')
        return 0
    except (KeyboardInterrupt,EOFError):
        return 0
    except Exception as exc:
        print('LipiArc Chat:',exc)
        return 1
    finally:
        manager.disable()
if __name__=='__main__':raise SystemExit(main())
