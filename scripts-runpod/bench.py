import json,time,subprocess,threading,statistics,re,os,sys,urllib.request
U="http://127.0.0.1:11434/api/generate";M="qwen3.8:27b";OUT="/workspace/results"
os.makedirs(OUT,exist_ok=True)
def gen(p,o,think=None):
    b={"model":M,"prompt":p,"stream":False,"options":o}
    if think is not None:b["think"]=think
    r=urllib.request.Request(U,json.dumps(b).encode(),{"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(r,timeout=5400))
class Peak:
    def __enter__(s):
        s.p=0;s.stop=0;s.t=threading.Thread(target=s.run);s.t.start();return s
    def run(s):
        while not s.stop:
            try:s.p=max(s.p,int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"]).split()[0]))
            except Exception:pass
            time.sleep(0.5)
    def __exit__(s,*a):s.stop=1;s.t.join()
def log(x):
    print(json.dumps(x),flush=True)
    open(f"{OUT}/log.jsonl","a").write(json.dumps(x)+"\n")
def speed(name,prompt,ctx,npred):
    gen("hi",{"num_ctx":ctx,"num_predict":1},think=False)  # warm load at this ctx
    with Peak() as pk:
        t0=time.time();r=gen(prompt,{"num_ctx":ctx,"temperature":0,"num_predict":npred},think=False);wall=time.time()-t0
    pe=r["prompt_eval_duration"]/1e9
    row={"test":name,"num_ctx":ctx,"prompt_tokens":r["prompt_eval_count"],"prefill_tps":round(r["prompt_eval_count"]/pe,1),"prefill_s":round(pe,2),
         "ttft_s":round((r.get("load_duration",0)+r["prompt_eval_duration"])/1e9,2),"gen_tokens":r["eval_count"],
         "gen_tps":round(r["eval_count"]/(r["eval_duration"]/1e9),1),"peak_vram_gb":round(pk.p/1024,2),"wall_s":round(wall,1),"answer":r["response"][:80]}
    log(row);return row
def ps():
    try:return subprocess.check_output(["ollama","ps"]).decode()
    except Exception as e:return str(e)
words="the quick brown fox jumps over lazy dog while reading logs about servers and caches".split()
def longdoc(n):return "Below is a long log.\n"+"\n".join(f"[{i}] "+" ".join(words[(i+j)%len(words)] for j in range(25)) for i in range(n))+"\nQuestion: what is the first word after the marker [777]? Answer in one word."
stage=sys.argv[1] if len(sys.argv)>1 else "all"
if stage in("all","speed"):
    speed("short","Write a Python function that checks whether a number is prime. Keep it short.",8192,512)
    speed("long_40k",longdoc(1450),65536,64)
    log({"ollama_ps_after_40k":ps()})
T=[("t1_palindrome","is_palindrome(s)","Return True if string s is a palindrome ignoring case and non-alphanumeric characters.",
"assert is_palindrome('A man, a plan, a canal: Panama')\nassert not is_palindrome('hello')\nassert is_palindrome('')\nassert is_palindrome('No lemon, no melon')"),
("t2_fizzbuzz","fizzbuzz(n)","Return a list of strings for 1..n: 'Fizz' for multiples of 3, 'Buzz' for 5, 'FizzBuzz' for both, else the number as string.",
"assert fizzbuzz(5)==['1','2','Fizz','4','Buzz']\nassert fizzbuzz(15)[-1]=='FizzBuzz'\nassert fizzbuzz(0)==[]"),
("t3_merge_intervals","merge_intervals(iv)","Given a list of [start,end] integer pairs, merge overlapping (including touching) intervals and return them as a list of [start,end] lists sorted by start.",
"assert merge_intervals([[1,3],[2,6],[8,10],[15,18]])==[[1,6],[8,10],[15,18]]\nassert merge_intervals([[1,4],[4,5]])==[[1,5]]\nassert merge_intervals([])==[]\nassert merge_intervals([[5,7],[1,2]])==[[1,2],[5,7]]"),
("t4_word_freq","word_freq(text,k)","Return the k most frequent words in text (words are runs of letters a-z, compared case-insensitively and returned lowercase) as a list of (word,count) tuples, sorted by count descending then word ascending.",
"assert word_freq('a b a c b a',2)==[('a',3),('b',2)]\nassert word_freq('Hello, hello! World.',1)==[('hello',2)]\nassert word_freq('x y z',5)==[('x',1),('y',1),('z',1)]"),
("t5_roman","roman_to_int(s)","Convert a Roman numeral string (I,V,X,L,C,D,M with subtractive notation) to an integer.",
"assert roman_to_int('III')==3\nassert roman_to_int('LVIII')==58\nassert roman_to_int('MCMXCIV')==1994\nassert roman_to_int('IV')==4")]
if stage in("all","code"):
    csv=open(f"{OUT}/attempts.csv","w");csv.write("task_id,attempt,passed,wall_seconds,output_tokens,prompt_tokens,hit_max_tokens,error\n")
    rows=[]
    for tid,sig,desc,tests in T:
        for k in range(1,4):
            p=f"Write a Python function `{sig}`. {desc}\nReturn only the code in a single ```python block, no explanation."
            err="";ok=False;dt=0;ot=0;pt=0;hit=False
            try:
                t0=time.time();r=gen(p,{"temperature":0.2,"num_ctx":40960,"num_predict":32768});dt=time.time()-t0
                ot=r["eval_count"];pt=r["prompt_eval_count"];hit=r.get("done_reason")=="length"
                m=re.search(r"```(?:python)?\n(.*?)```",r["response"],re.S)
                if not m:err="no_code_block"
                code=m.group(1) if m else r["response"]
                d=f"/tmp/tasks/{tid}_{k}";os.makedirs(d,exist_ok=True)
                open(f"{d}/sol.py","w").write(code)
                open(f"{d}/test_sol.py","w").write("from sol import *\ndef test_it():\n"+"".join("    "+l+"\n" for l in tests.splitlines()))
                pr=subprocess.run([sys.executable,"-m","pytest","-q","-p","no:cacheprovider",d],capture_output=True,cwd=d,timeout=60)
                ok=pr.returncode==0
                if not ok and not err:err="tests_failed"
            except Exception as e:err=type(e).__name__
            csv.write(f"{tid},{k},{'y' if ok else 'n'},{dt:.1f},{ot},{pt},{'y' if hit else 'n'},{err}\n");csv.flush()
            rows.append((ok,dt,ot,hit));log({"task":tid,"attempt":k,"pass":ok,"wall_s":round(dt,1),"out_tokens":ot,"hit_max":hit,"err":err})
    log({"summary":True,"passed":f"{sum(r[0] for r in rows)}/{len(rows)}","median_s":round(statistics.median(r[1] for r in rows),1),
         "median_out_tokens":statistics.median(r[2] for r in rows),"hit_max_count":sum(r[3] for r in rows)})
if stage in("all","long90"):
    try:
        speed("long_90k",longdoc(3250),98304,64);log({"ollama_ps_after_90k":ps()})
    except Exception as e:log({"test":"long_90k","error":repr(e)})
log({"done":True})
