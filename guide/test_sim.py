"""Checks that the web simulation gives the same answers as the board's own software. Needs Node.js. Run: python test_sim.py"""
import collections
import importlib.util
import json
import os
import random
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
for m in ("analogio", "board", "digitalio"):
    sys.modules[m] = types.ModuleType(m)
os.chdir(HERE.parent / "software")                          # words.txt and names.txt are there
spec = importlib.util.spec_from_file_location("trng_code", HERE.parent / "software" / "code.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
R = random.Random(3)
PLAIN = [d for d in C.DICE if " to " in d[0]]
TEXTS = lambda label: ("-" if label[0] == "+" and R.random() < .5 else "") + str(R.randint(10 ** 14, 10 ** 15 - 1)) + ("" if label[0] == "+" else "7")
CASED = [(c, len(C.CASES[c])) for c in ("code", "Code", "Code!")]
cases = {"dice": [list(d) for d in C.DICE], "consts": [C.FIRST, C.MOST, C.SLEEP, C.WARM, C.LOW, C.FULL, C.QUIET, C.LOUD, C.CLIPPED, C.HOLD, C.CLOCK, list(C.YEARS)], "jump": [C.jump(k) for k in range(len(C.DICE))],
         "spell": [[w, n, C.spell(w, n)] for w, top in C.DATES + C.LETTERS + C.GAMES[:-1] + CASED + PLAIN for n in {1, top, *(R.randint(1, top) for _ in range(3000)), *range(1, min(top, 3000) + 1)}], "screens": [], "result": [], "fault": [], "pages": [], "level": []}
for label, n in C.DICE + CASED + [("+-15 DIGITS", 9)]:
    for c in range(1, C.MOST + 1):
        for m in ((0,) if C.group(label) else (0, 1, 2)):
            for _ in range(4):
                d, left = [TEXTS(label) if label in C.LONG else R.randint(1, n) for _ in range(c * (C.LOTTO[0] if label == C.PICK else 2 if m else 1))], R.choice([None, 0, 7, R.randint(0, n)])
                one, two = C.result(label, n, c, m, d)
                cases["result"].append([[label, n, c, m, d], [one, two]])
                cases["screens"].append([[label, n, c, m, d, left], C.screens(label, n, c, m, d, left)])
                cases["pages"].append([two, C.pages(two)])
cases["draw"] = []
for _ in range(500):                                        # taking things out of a hat
    n = R.randint(1, 60)
    gone = R.sample(range(1, n + 1), R.randint(0, n - 1))
    rolls = [R.randint(1, n - len(gone) - i) for i in range(R.randint(1, min(10, n - len(gone))))]
    cases["draw"].append([rolls, gone, C.draw(rolls, gone)])
cases["swap"] = []
for label, n in C.DICE + CASED + [("+-15 DIGITS", 9)]:
    if C.group(label):
        out = {}
        cases["swap"].append([label, n, [[C.swap(label, out), label in out, C.prompt(label, n, out)] for _ in range(3)]])
for _ in range(120):
    s, k = R.choice([0.01, .05, .07, .2, .3, .55, .7, 1.5]), R.choice([0, 0, .3, .7, 1])
    a = [max(0, min(65535, int((1.58 + R.gauss(0, s)) * C.VOLT))) for _ in range(512)]
    b = [max(0, min(65535, int((1.58 + k * (a[i] / C.VOLT - 1.58) + R.gauss(0, .25 * (1.05 - k))) * C.VOLT))) for i in range(512)]
    v = R.choice([12.0, 12.0, 12.0, 11.2, 4.6, 16.0])
    cases["fault"].append([a, b, v, C.fault(a, b, v)])
for i in range(300, 440):
    v = i / 100 + 0.003
    cases["level"].append([v, max(0, min(4, int((v - C.LOW) / (C.FULL - C.LOW) * 4 + 0.5)))])
cases["pick"], real, r = [], C.gather, C.Roller(None, None, None)
r.volts12 = lambda: 12.0
for _ in range(40):                                         # the same readings must give the same numbers, and leave the same memory behind
    a, b = ([int((1.58 + R.gauss(0, .3)) * C.VOLT) & 65535 for _ in range(512)] for _ in "ab")
    C.gather = lambda *_: (C.array("H", a), C.array("H", b))
    sides = [R.choice([2, 6, 20, 80, 2938, 52596000]) for _ in range(R.randint(1, 40))]
    out, why = r.pick(sides)
    cases["pick"].append([a, b, sides, [out, why], r.pool.hex()])
C.gather = real
js = r"""
const T=require(process.argv[1]), c=JSON.parse(require('fs').readFileSync(0,'utf8')), eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b); let bad=[];
if(!eq(T.DICE,c.dice)) bad.push('dice list'); if(!eq([T.FIRST,T.MOST,T.SLEEP,T.WARM,T.LOW,T.FULL,T.QUIET,T.LOUD,T.CLIPPED,T.HOLD,T.CLOCK,T.YEARS],c.consts)) bad.push('limits');
for(const [a,w] of c.result) if(!eq(T.result(...a),w)) bad.push(['result',a,T.result(...a),w]);
for(const [a,w] of c.screens) if(!eq(T.screens(...a),w)) bad.push(["screens",a,T.screens(...a),w]);
if(!eq(c.jump,T.DICE.map((_,k)=>T.jump(k)))) bad.push("jump"); for(const [l,n,w] of c.spell) if(T.spell(l,n)!==w) bad.push(["spell",l,n,T.spell(l,n),w]);
for(const [a,w] of c.pages) if(!eq(T.pages(a),w)) bad.push(['pages',a,w]);
for(const [a,b,v,w] of c.fault){const g=T.fault(a,b,v); if(g!==w) bad.push(['fault',v,g,w]);}
for(const [r,g,w] of c.draw) if(!eq(T.draw(r,g),w)) bad.push(['draw',r,g,w]); for(const [l,n,w] of c.swap){const o={}, g=[0,1,2].map(()=>[T.swap(l,o),!!o[l],T.prompt(l,n,o)]); if(!eq(g,w)) bad.push(['swap',l,g,w]);}
for(const [v,w] of c.level) if(T.level(v)!==w) bad.push(['level',v,T.level(v),w]);
(async()=>{ let now; const same=new T.Roller(()=>now,()=>12); for(const [a,b,s,w,h] of c.pick){now=[Uint16Array.from(a),Uint16Array.from(b)]; const g=await same.pick(s); if(!eq(g,w)||Buffer.from(same.pool).toString('hex')!==h) bad.push(['pick',s,g,w]);}
 const base={noiseA:.03,noiseB:.03,turnA:.88,turnB:.88,volts12:12,broken:''}, say={};
 for(const [n,ch] of Object.entries({good:{},q1:{broken:'q1'},hum:{broken:'hum'},copy:{broken:'copy'},no12:{volts12:0.4},quiet:{turnB:0,noiseB:.012},loud:{turnA:1,noiseA:.05}})){
  const k={...base,...ch}, r=new T.Roller(()=>T.gather(k),()=>k.volts12); say[n]=(await r.roll(6,1))[1]; }
 const r=new T.Roller(()=>T.gather(base),()=>12), t=Array(20).fill(0); for(let i=0;i<600;i++) for(const v of (await r.roll(20,10))[0]) t[v-1]++;
 const o={CARD:[]}, got=[]; while(got.length<52) got.push(...(await T.play(r,'CARD',52,5,0,o))[0]); if(!eq([...got].sort((a,b)=>a-b),got.map((_,i)=>i+1))||got.length!==52) bad.push('deck');
 for(const [l,re] of [['16 DIGITS',/^[1-9]\d{15}$/],['+-15 DIGITS',/^-?[1-9]\d{14}$/]]){const v=[]; for(let i=0;i<40;i++) v.push(...(await T.play(r,l,0,10,0,{}))[0]); const m=v.filter(x=>x[0]==='-').length; if(!v.every(x=>re.test(x))||new Set(v).size!==400||(l[0]==='+'?m<140||m>260:m)) bad.push(['long',l,m]);}
 for(let i=0;i<200;i++){const v=(await T.play(r,T.PICK,49,1,0,{}))[0]; if(v.length!==6||new Set(v).size!==6||v.some((x,j)=>x<1||x>49||j&&x<v[j-1])) bad.push(['lotto',v]);}
 console.log(JSON.stringify({bad:bad.slice(0,5),n:bad.length,say,t})); })();"""
r = subprocess.run(["node", "-e", js, str(HERE / "sim-core.js")], input=json.dumps(cases), capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr)
o = json.loads(r.stdout)
print(f"compared with code.py: {len(cases['result'])} rolls, {len(cases['pages'])} lists, {len(cases['spell'])} dates, times and words, {len(cases['draw'])} draws from a hat, {len(cases['pick'])} rolls from the same readings, {len(cases['fault'])} noise checks {dict(collections.Counter(str(f[3])[:9] for f in cases['fault']))}, {len(cases['level'])} battery levels: {o['n']} differences")
print("simulated faults:", o["say"])
chi = sum((x - 300) ** 2 / 300 for x in o["t"])
print(f"6000 simulated D20: chi-squared {chi:.1f} (under 43.8 is normal)")
assert not o["n"], o["bad"]
assert o["say"] == {"good": None, "q1": "A TOO QUIET", "hum": "A IS HUMMING", "copy": "A COPIES B", "no12": "12V IS 0.4V", "quiet": "B TOO QUIET", "loud": "A TOO LOUD"}
assert chi < 43.8
