import json,sys,urllib.request
label=sys.argv[1];U="http://127.0.0.1:11434/api/generate";M="qwen3.8:27b";CTX=131072
words="the quick brown fox jumps over lazy dog while reading logs about servers and caches".split()
doc="Below is a long log.\n"+"\n".join(f"[{i}] "+" ".join(words[(i+j)%len(words)] for j in range(25)) for i in range(2950))
def gen(q,n):
    b={"model":M,"prompt":doc+q,"stream":False,"think":False,"options":{"num_ctx":CTX,"temperature":0,"num_predict":n}}
    return json.load(urllib.request.urlopen(urllib.request.Request(U,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=3600))
gen("\nQuestion: what is the first word after the marker [777]? Answer in one word.",4)  # prefill (cache warm)
r=gen("\nTask: copy the full text of lines [100] through [110] exactly.",256)
row={"kv":label,"new_prompt_tokens":r["prompt_eval_count"],"gen_tokens":r["eval_count"],"gen_tps":round(r["eval_count"]/(r["eval_duration"]/1e9),1)}
print(json.dumps(row));open("/workspace/results/gen.jsonl","a").write(json.dumps(row)+"\n")
