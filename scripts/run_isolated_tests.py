import argparse
import concurrent.futures,json,os,pathlib,signal,subprocess,time
parser=argparse.ArgumentParser();parser.add_argument('--output',type=pathlib.Path);args=parser.parse_args()
root=pathlib.Path(__file__).resolve().parents[1];out=args.output or root/'test_data/2026-10-07_integration';out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,QT_QPA_PLATFORM='offscreen')
def run(p):
 start=time.monotonic();name=p.stem
 with (out/(name+'.log')).open('w') as f:
  proc=subprocess.Popen(['/usr/bin/python3','-m','unittest','tests.'+name,'-v'],stdout=f,stderr=subprocess.STDOUT,env=env,cwd=root,start_new_session=True)
  try:code=proc.wait(timeout=180)
  except subprocess.TimeoutExpired:
   os.killpg(proc.pid,signal.SIGKILL);proc.wait();code=124
 result=dict(module=name,exit=code,seconds=round(time.monotonic()-start,1));print(json.dumps(result),flush=True);return result
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(run,sorted((root/'tests').glob('test_*.py'))))
(out/'suite.json').write_text(json.dumps(results,indent=2))
print('FAILED:',[r['module'] for r in results if r['exit']],flush=True)

raise SystemExit(1 if any(r['exit'] for r in results) else 0)
