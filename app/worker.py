import sys,os,time,traceback,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from download import download,MODEL
from learn import train_demo,train_qwen

class Stopped(Exception):pass
class Run:
    def __init__(self,path):
        self.path=path
        self.start=time.monotonic()
        self.best=None
        self.result=''
    def event(self,**values):
        with (self.path/'events.jsonl').open('a',encoding='utf8') as f:
            f.write(json.dumps(values,allow_nan=False,ensure_ascii=False)+'\n')
    def report(self,msg):
        self.event(message=msg)
    def check(self):
        if (self.path/'stop').exists():raise Stopped()
        if (self.path/'pause').exists():
            self.event(state='Paused')
            while (self.path/'pause').exists():
                if (self.path/'stop').exists():raise Stopped()
                time.sleep(.2)
            self.event(state='Running')
    def row(self,i,tl,vl,units,g,delta,ta,va):
        val=float(vl)
        if self.best is None or val<self.best[1]:self.best=[i,val]
        self.event(row=dict(step=int(i),seconds=round(time.monotonic()-self.start,1),
                       val=val,train=float(tl),ta=float(ta),va=float(va),
                       units=[round(v,7) for v in units.detach().cpu().tolist()],
                       grad=float(g.square().mean().sqrt()) if g is not None else None,
                       delta=float(delta.square().mean().sqrt()) if i else None),best=self.best)

def main(folder,task):
    run=Run(folder)
    try:
        run.event(state='Running',message='Starting locally…')
        if task=='download':
            download(run.report,run.check)
            run.event(state='Ready',message='Model verified. Review the practice examples and press Start training.')
            return
        if task=='demo':train_demo(run)
        elif task=='qwen':train_qwen(run,json.loads((folder/'examples.json').read_text(encoding='utf8')))
        else:raise ValueError('Unknown task')
        run.event(state='Finished',message=('Practice complete. Compare validation loss with training loss.' if task=='demo' else 'Adapter saved and verified. Sample below uses the last update, up to 28 tokens.'),result=run.result)
    except Stopped:
        run.event(state='Stopped',message='Stopped. Completed measurements and any saved checkpoints are in Runs.')
    except Exception as e:
        traceback.print_exc()
        run.event(state='Error',message=f'{type(e).__name__}: {str(e)[:260]} · See run.log in Runs.')
        raise
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
