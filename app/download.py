"""Download only the fixed public, text-only Qwen3-1.7B release. No user credentials."""
from pathlib import Path
import hashlib,json,shutil,time,urllib.request,os
ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/'models'/'Qwen3-1.7B'
manifest=json.loads(Path(__file__).with_name('checkpoint.json').read_text())
def valid(f,item):
    if f.stat().st_size!=item['size']:return False
    expected=item['hash']
    checksum=hashlib.sha256() if len(expected)==64 else hashlib.sha1(('blob %s\0'%item['size']).encode())
    with f.open('rb') as fi:
        for block in iter(lambda:fi.read(2**21),b''): checksum.update(block)
    return checksum.hexdigest()==expected

def ready(path=None):
    if path is None:path=MODEL
    try:
        return (path/'.complete').read_text().strip()==manifest['revision'] and all((path/k).stat().st_size==v['size'] for k,v in manifest['files'].items())
    except OSError:return False

# Reuse a complete sibling install without moving the old model or copying 4 GB.
previous=ROOT.parent/'LocalAI'/'models'/'Qwen3-1.7B'
if not ready(MODEL) and ready(previous):
    MODEL=previous

def download(report,check,path=MODEL):
    path.mkdir(parents=True,exist_ok=True)
    (path/'.complete').unlink(missing_ok=True)
    files=manifest['files']
    total=sum(x['size'] for x in files.values())
    done=0
    for name,meta in sorted(files.items(),key=lambda kv:kv[1]['size']):
        check()
        out=path/name
        if out.exists():
            report('Verifying '+name)
            if not valid(out,meta):raise ValueError('Unexpected file in model folder. Move it aside before retrying: '+name)
        else:
            part=path/(name+'.partial')
            size=meta['size']
            if shutil.disk_usage(path).free<size+2**28:raise ValueError('Free at least 5 GB on the lab drive.')
            for attempt in range(3):
                check()
                start=part.stat().st_size if part.exists() else 0
                if start==size and valid(part,meta):break
                if start>=size:start=0
                url='https://huggingface.co/Qwen/Qwen3-1.7B/resolve/'+manifest['revision']+'/'+name
                req=urllib.request.Request(url,headers={'Range':'bytes=%d-'%start} if start else {})
                report('Getting '+name)
                try:
                    with urllib.request.urlopen(req,timeout=55) as r:
                        if not r.url.startswith('https://'):raise ValueError('Expected HTTPS.')
                        if r.status==200:start=0
                        elif not (r.status==206 and r.headers.get('Content-Range','').startswith(f'bytes {start}-')):raise ValueError('Unexpected range')
                        with part.open('ab' if start else 'wb') as f:
                            last=0
                            while True:
                                check()
                                b=r.read(1024*1024)
                                if not b:break
                                f.write(b)
                                if f.tell()>size:raise ValueError('Unexpected file size.')
                                if time.monotonic()-last>.45:
                                    report(f'Downloading Qwen3-1.7B · {100*(done+f.tell())/total:.1f}%')
                                    last=time.monotonic()
                    check()
                    report('Verifying '+name)
                    if valid(part,meta):break
                    if part.stat().st_size==size:raise ValueError('File checksum mismatch: '+name)
                    raise OSError('Partial model download')
                except (OSError,TimeoutError) as exc:
                    if attempt==2:raise RuntimeError(f'Download interrupted. Check your connection and retry. {exc}') from exc
                    time.sleep(2)
            part.replace(out)
        done+=meta['size']
    (path/'.complete').write_text(manifest['revision'],encoding='ascii')
if __name__=='__main__':
    import sys
    download(lambda msg:print(msg,flush=True),lambda:None,Path(sys.argv[1]) if len(sys.argv)>1 else MODEL)
