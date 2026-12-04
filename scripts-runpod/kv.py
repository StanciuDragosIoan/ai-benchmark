import json,time,subprocess,threading,sys,urllib.request
label=sys.argv[1];U="http://127.0.0.1:11434/api/generate";M="qwen3.8:27b";CTX=131072
words="the quick brown fox jumps over lazy dog while reading logs about servers and caches".split()
doc="Below is a long log.\n"+"\n".join(f"[{i}] "+" ".join(words[(i+j)%len(words)] for j in range(25)) for i in range(2950))+"\nQuestion: what is the first word after the marker [777]? Answer in one word."
expected=words[(777+0)%len(words)]
def gen(p,o):
    b={"model":M,"prompt":p,"stream":False,"think":False,"options":o}
    return json.load(urllib.request.urlopen(urllib.request.Request(U,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=3600))
gen("hi",{"num_ctx":CTX,"num_predict":1})
ps=subprocess.check_output(["ollama","ps"]).decode()
peak=[0];stop=[0]
def mon():
    while not stop[0]:
        try:peak[0]=max(peak[0],int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"]).split()[0]))
        except Exception:pass
        time.sleep(0.5)
t=threading.Thread(target=mon);t.start()
r=gen(doc,{"num_ctx":CTX,"temperature":0,"num_predict":64});stop[0]=1;t.join()
pe=r["prompt_eval_duration"]/1e9
row={"kv":label,"prompt_tokens":r["prompt_eval_count"],"prefill_tps":round(r["prompt_eval_count"]/pe,1),"ttft_s":round(pe,2),
"gen_tokens":r["eval_count"],"gen_tps":round(r["eval_count"]/(r["eval_duration"]/1e9),1) if r.get("eval_duration") else None,
"peak_vram_gb":round(peak[0]/1024,2),"answer":r["response"].strip()[:60],"expected":expected,
"correct":expected in r["response"].lower(),"ollama_ps":ps.strip().splitlines()[-1]}
print(json.dumps(row));open("/workspace/results/kv.jsonl","a").write(json.dumps(row)+"\n")
