"""CPU mini model and text adapter training. No connection to Ollama."""
import os, json, time, sys, math, threading
from pathlib import Path
for key in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY','HF_HUB_DISABLE_UPDATE_CHECK'):
    os.environ[key]='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
os.environ['HF_HOME']=str(Path(__file__).resolve().parents[1]/'models'/'cache')
from download import MODEL,ready,manifest

def train_demo(work):
    import torch
    from torch import nn
    torch.set_num_threads(2)
    torch.manual_seed(37)
    def dataset(n):
        x=torch.randn(n,2)
        return x,((x[:,0]*x[:,1]+.15*x[:,0])>0).long()
    x,y=dataset(256)
    v,t=dataset(1024)
    y[:40]=1-y[:40]
    model=nn.Sequential(nn.Linear(2,128),nn.SiLU(),nn.Linear(128,64),nn.SiLU(),nn.Linear(64,2))
    opt=torch.optim.Adam(model.parameters(),lr=.012)
    loss=nn.CrossEntropyLoss()
    prev=model[0].weight.detach().clone()
    work.report('Practice · training on 256 points and testing on 1,024 unseen points')
    for s in range(301):
        work.check()
        if s:
            opt.zero_grad(set_to_none=True)
            loss(model(x),y).backward()
            opt.step()
        with torch.no_grad():
            a,b=model(x),model(v)
            units=model[:2](torch.tensor([[.8,-.6]]))[0]
            w=model[0].weight
            work.row(s,loss(a,y),loss(b,t),units,w.grad,w-prev,
                (a.argmax(1)==y).float().mean(),(b.argmax(1)==t).float().mean())
            prev.copy_(w)
        time.sleep(.15)

def train_qwen(work,records,folder=MODEL,small=False):
    import torch
    from torch import nn
    from safetensors.torch import save_file,load_file
    from transformers import AutoTokenizer, Qwen3ForCausalLM
    torch.set_num_threads(min(6,max(1,(os.cpu_count() or 4)//2)))
    torch.manual_seed(41)
    if not small and not ready(folder):raise ValueError('Get Qwen3-1.7B first.')
    work.report('Opening the local Qwen checkpoint on CPU')
    tok=AutoTokenizer.from_pretrained(str(folder),trust_remote_code=False,local_files_only=True)
    work.check()
    # On Windows use FP32 for broad CPU compatibility. BF16 is optional for development tests.
    dtype=torch.bfloat16 if os.environ.get('LAB_TEST_BF16')=='1' else torch.float32
    model=Qwen3ForCausalLM.from_pretrained(str(folder),dtype=dtype,attn_implementation='eager',local_files_only=True,use_safetensors=True)
    work.check()
    model.requires_grad_(False)
    model.config.use_cache=False
    model.eval()
    last=model.model.layers[-1]
    params={}
    rank=8
    class Adapt(nn.Module):
        def __init__(self,original,prefix):
            super().__init__()
            self.frozen=original
            self.A=nn.Linear(original.in_features,rank,bias=False,dtype=torch.float32)
            self.B=nn.Linear(rank,original.out_features,bias=False,dtype=torch.float32)
            nn.init.zeros_(self.B.weight)
            for suffix,value in (('A',self.A.weight),('B',self.B.weight)):
                params[prefix+'.lora_'+suffix+'.weight']=value
        def forward(self,x):
            return self.frozen(x)+(2*self.B(self.A(x.float()))).to(x.dtype)
    for name in ['q_proj','v_proj']:
        prefix=f'base_model.model.model.layers.{len(model.model.layers)-1}.self_attn.{name}'
        setattr(last.self_attn,name,Adapt(getattr(last.self_attn,name),prefix))
    train=[];val=[]
    for sample in records:
        messages=[dict(role='system',content='You write short Gujlish replies for a shop clerk. Use only English letters and digits, never Gujarati script. Repeat the requested items as a question. Ask for missing information. Do not promise a booking. Example input: Biscuits na be packet joie. Example reply: Biscuits na 2 packet, barabar?'),dict(role='user',content=sample['question'])]
        prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,enable_thinking=False)
        ids=tok.encode(prompt,add_special_tokens=False)
        ans=tok.encode(sample['answer'],add_special_tokens=False)+[tok.eos_token_id]
        if len(ids)+len(ans)>256:raise ValueError('An example is over 256 tokens. Shorten the question or answer.')
        (train if sample['split']=='train' else val).append((torch.tensor([ids+ans[:-1]]),torch.tensor(ans)))
    work.report('Checking the starting model. The first CPU pass can take a few minutes.')
    def score(pair):
        x,y=pair
        z=model(x,use_cache=False,logits_to_keep=len(y)).logits[0].float()
        return nn.functional.cross_entropy(z,y),float((z.detach().argmax(1)==y).float().mean())
    opt=torch.optim.AdamW(list(params.values()),lr=0.0004)
    tracker=last.self_attn.v_proj.B.weight
    prev=tracker.detach().clone()
    def checkpoint(name):
        dest=work.path/name
        dest.mkdir(exist_ok=True)
        cfg=dict(base_model_name_or_path='Qwen/Qwen3-1.7B',revision=manifest['revision'],peft_type='LORA',task_type='CAUSAL_LM',
                 r=8,lora_alpha=16,lora_dropout=0.0,bias='none',inference_mode=True,target_modules=['q_proj','v_proj'],
                 layers_to_transform=[len(model.model.layers)-1],layers_pattern='layers')
        (dest/'adapter_config.json').write_text(json.dumps(cfg,indent=2))
        tmp=dest/'weights.tmp'
        save_file({k:v.detach().cpu().contiguous() for k,v in params.items()},str(tmp))
        tmp.replace(dest/'adapter_model.safetensors')
    def average(pairs):
        ls=[];ac=[]
        for example in pairs:
            work.check()
            loss,acc=score(example)
            ls.append(float(loss));ac.append(acc)
        return sum(ls)/len(ls),sum(ac)/len(ac)
    @torch.no_grad()
    def measure(step):
        probe=[]
        # Sample the final PROMPT token, before any reference answer is visible.
        position=train[0][0].shape[1]-len(train[0][1])
        def hook(mod,args):probe.append(args[0][0,position,:128].float().clone())
        token=last.mlp.down_proj.register_forward_pre_hook(hook)
        try:tl,ta=average(train[:2])
        finally:token.remove()
        vl,va=average(val)
        improved=not work.best or vl<work.best[1]
        if not math.isfinite(vl+tl):raise ValueError('Unstable loss. Stopped without saving this measurement.')
        if improved:checkpoint('best')
        work.row(step,tl,vl,probe[0],tracker.grad,tracker.detach()-prev,ta,va)
        prev.copy_(tracker.detach())
    work.check()
    measure(0)
    for i,example in enumerate(train,1):
        work.check()
        work.report(f'Qwen3-1.7B · training example {i} of {len(train)}')
        opt.zero_grad(set_to_none=True)
        loss,_=score(example)
        loss.backward()
        norm=nn.utils.clip_grad_norm_(list(params.values()),1,error_if_nonfinite=True)
        opt.step()
        checkpoint('latest')
        work.report(f'Checking step {i} on the same two training examples and the validation set')
        measure(i)
    out=load_file(str(work.path/'latest'/'adapter_model.safetensors'))
    if not all(torch.equal(v.detach(),out[k]) for k,v in params.items()):raise ValueError('Adapter verification failed.')
    work.report('Verified the saved adapter. Checking a short result on the first validation message.')
    with torch.inference_mode():
        x,y=val[0]
        x=x[:,:x.shape[1]-len(y)+1]
        generated=[]
        # Generation is bounded and only runs locally.
        cache=None
        for _ in range(28):
            work.check()
            out=model(x,use_cache=True,past_key_values=cache,logits_to_keep=1)
            cache=out.past_key_values
            z=out.logits
            nxt=int(z[0,-1].argmax())
            if nxt==tok.eos_token_id:break
            generated.append(nxt)
            x=torch.tensor([[nxt]])
    work.result=tok.decode(generated,skip_special_tokens=True)
    (work.path/'sample.txt').write_text(work.result,encoding='utf-8')
