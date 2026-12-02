# usage: python3 mix.py voice.wav events.json out.wav total_seconds theme variant
# theme: paper|dark ; variant 0-3 (from the rotation rule in SKILL.md section 2) picks the music key and tempo
# sound kinds: cam marker print low pop drip buzz water fill stamp logo board click type glitch ding keys paper riser ring
# theme: paper|sun use the bright music table, dark|navy the dark one
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, lfilter
v, sr = sf.read(sys.argv[1]); v=v.astype(np.float32); ev=json.load(open(sys.argv[2])); total=float(sys.argv[4]); theme=sys.argv[5]; var=int(sys.argv[6])%4
N=int(total*sr); v=np.pad(v,(0,max(0,N-len(v))))[:N]; T=np.arange(N)/sr; rng=np.random.default_rng(5)
def env(n,a,r):
    e=np.ones(n,np.float32); ai=int(a*n) if a<1 else int(a*sr); ri=int(r*n) if r<1 else int(r*sr)
    if ai: e[:ai]=np.linspace(0,1,ai)
    if ri: e[-ri:]*=np.linspace(1,0,ri)
    return e
def bp(x,lo,hi):
    b,a=butter(2,[lo/(sr/2),hi/(sr/2)],btype='band'); return lfilter(b,a,x).astype(np.float32)
def lp(x,f):
    b,a=butter(2,f/(sr/2)); return lfilter(b,a,x).astype(np.float32)
def tone(f0,f1,dur,dec,harm=(1,)):
    n=int(dur*sr); t=np.arange(n)/sr; f=np.linspace(f0,f1,n); ph=2*np.pi*np.cumsum(f)/sr
    return (sum(np.sin(ph*h)/(i+1) for i,h in enumerate(harm))*np.exp(-t*dec)).astype(np.float32)
fx=np.zeros(N,np.float32)
def put(s,t,g):
    i=int(t*sr); j=min(N,i+len(s))
    if 0<=i<N: fx[i:j]+=g*s[:j-i]
camn=0
for kind,t,x in ev:
    if kind=='cam':
        d=max(0.35,x); n=int((d+0.25)*sr); w=rng.standard_normal(n).astype(np.float32)
        lo=500+300*(camn%3); y=bp(w,lo,lo*5); e=np.sin(np.linspace(0,np.pi,n))**2
        put(y*e,t-0.05,0.55 if d<1 else 0.4); camn+=1
    elif kind=='marker':
        n=int(x*sr); w=rng.standard_normal(n).astype(np.float32); y=bp(w,2200,5200)
        am=0.55+0.45*np.abs(np.sin(2*np.pi*7.5*np.arange(n)/sr+rng.random()*3)); put(y*am*env(n,0.08,0.2),t,0.10)
    elif kind=='print':
        for k in range(12):
            n=int(0.02*sr); y=bp(rng.standard_normal(n).astype(np.float32),1500,6000)*env(n,0.05,0.6); put(y,t+k*0.04,0.22)
    elif kind=='low': put(tone(98,49,1.2,2.5,(1,2)),t,0.32)
    elif kind=='pop': put(tone(520,880,0.07,45),t,0.16)
    elif kind=='drip': put(tone(1300,600,0.16,28),t,0.2)
    elif kind=='buzz': put(lp((np.sign(np.sin(2*np.pi*100*np.arange(int(0.35*sr))/sr))*env(int(0.35*sr),0.03,0.6)).astype(np.float32),900),t,0.12)
    elif kind=='water':
        n=int(1.4*sr); put(bp(rng.standard_normal(n).astype(np.float32),300,2500)*env(n,0.3,0.6),t,0.12)
    elif kind=='fill':
        n=int(1.2*sr); w=rng.standard_normal(n).astype(np.float32); y=bp(w,400,1800)
        put(y*env(n,0.15,0.4),t,0.2); put(tone(400,900,1.1,1.5),t,0.05)
    elif kind=='stamp':
        n=int(0.16*sr); put(lp(rng.standard_normal(n).astype(np.float32),1200)*env(n,0.01,0.9),t,0.9); put(tone(80,45,0.35,9),t,0.7)
    elif kind=='logo':
        put(tone(659.25,659.25,1.8,2.0,(1,2.01,3.02)),t,0.2); put(tone(987.77,987.77,2.1,1.8,(1,2.01,3.02)),t+0.17,0.17)
    elif kind=='board':
        n=int(1.8*sr); y=sum(tone(f,f,1.8,1.2) for f in (220,277.18,329.63,440)); put(y*env(n,0.4,0.5),t,0.06)
    elif kind=='click': put(bp(rng.standard_normal(int(0.012*sr)).astype(np.float32),2000,7000)*env(int(0.012*sr),0.05,0.7),t,0.35); put(tone(1800,1500,0.03,90),t,0.08)
    elif kind=='type':
        for k in range(max(2,int((x or 0.6)/0.085))):
            n=int(0.015*sr); put(bp(rng.standard_normal(n).astype(np.float32),1800,6500)*env(n,0.05,0.7),t+k*0.085+0.02*rng.random(),0.18+0.08*rng.random())
    elif kind=='glitch':
        n=int(0.32*sr); w=rng.standard_normal(n).astype(np.float32); w=np.repeat(w[::40],40)[:n]
        g=(np.sin(2*np.pi*13*np.arange(n)/sr)>0).astype(np.float32); put(bp(w,300,4000)*g*env(n,0.02,0.4),t,0.16)
    elif kind=='ding': put(tone(1318.5,1318.5,1.2,4.5,(1,2.76,5.4)),t,0.13)
    elif kind=='keys':
        for k in range(6):
            f=2400+1900*rng.random(); put(tone(f,f,0.25,22,(1,1.51)),t+k*0.05+0.03*rng.random(),0.05)
    elif kind=='paper':
        n=int(0.5*sr); w=bp(rng.standard_normal(n).astype(np.float32),900,6000); am=np.abs(np.sin(2*np.pi*11*np.arange(n)/sr+1)); put(w*am*env(n,0.1,0.5),t,0.12)
    elif kind=='ring':
        for k in range(2):
            n=int(0.42*sr); tt=np.arange(n)/sr; f=np.where(np.sin(2*np.pi*18*tt)>0,1320.0,1680.0)
            y=np.sin(2*np.pi*np.cumsum(f)/sr).astype(np.float32)*env(n,0.02,0.15); put(y,t+k*0.55,0.10)
    elif kind=='riser':
        d=max(0.6,x or 1.0); n=int(d*sr); put(bp(rng.standard_normal(n).astype(np.float32),600,5000)*np.linspace(0,1,n)**2,t,0.10); put(tone(200,600,d,0.5),t,0.04)
    else: raise SystemExit('unknown sound kind: '+kind)
# music bed: pad + soft pulse; key differs per theme so videos don't sound identical
mt='dark' if theme in ('dark','navy') else 'paper'
root={'dark':[73.42,65.41,77.78,69.30],'paper':[82.41,87.31,92.50,98.00]}[mt][var]
fr=[root,root*1.5,root*2,root*2.38,root*3,root*4.49]
pad=sum(np.sin(2*np.pi*f*T+0.25*np.sin(2*np.pi*0.13*T+i)) for i,f in enumerate(fr)).astype(np.float32)/len(fr)
pad*=(0.65+0.35*np.sin(2*np.pi*0.1*T)).astype(np.float32); pad*=env(N,2.0,1.5)
bpm={'dark':[84,80,88,76],'paper':[92,96,88,100]}[mt][var]; beat=60/bpm; pulse=np.zeros(N,np.float32)
for k in range(int(total/beat)):
    i=int(k*beat*sr); s=tone(root*0.75,root*0.7,0.4,9); j=min(N,i+len(s)); pulse[i:j]+=s[:j-i]*(0.6 if k%4==0 else 0.35)
music=pad*0.05+pulse*0.06
ve=np.convolve(np.abs(v),np.ones(int(0.2*sr))/int(0.2*sr),mode='same'); duck=np.clip(1-ve*6,0.5,1).astype(np.float32)
# voice first: every effect stays under the voice (8 dB under in pauses, 12 dB under while she speaks)
from scipy.ndimage import minimum_filter1d, uniform_filter1d
def env_db(x,win): return 10*np.log10(uniform_filter1d(x.astype(np.float64)**2,max(1,int(win*sr)))+1e-12)
vdb=env_db(v,0.05); act=vdb>vdb.max()-30
vref=10*np.log10(np.mean(v[act].astype(np.float64)**2)+1e-12)
speaking=uniform_filter1d(act.astype(np.float64),int(0.25*sr))>0.2
cap=np.where(speaking,vref-12,vref-8); g=np.minimum(0,cap-env_db(fx,0.05))
g=uniform_filter1d(minimum_filter1d(g,int(0.03*sr)),int(0.15*sr)); fx=(fx*10**(g/20)).astype(np.float32)
fdb=env_db(fx,0.4); fa=fdb>vref-40
avg_under=vref-10*np.log10(np.mean(fx[fa].astype(np.float64)**2)+1e-12) if fa.any() else 99.0
loudest=float(np.max(fdb-vref))
mix=v+music*duck+fx; mix/=max(1.0,np.abs(mix).max()/0.89); sf.write(sys.argv[3],mix,sr)
print('mix ok, peak',round(float(np.abs(mix).max()),3),'| music root',root,'Hz',bpm,'bpm')
print(f'balance: effects on average {avg_under:.1f} dB under the voice (need 10 or more), loudest effect moment {loudest:+.1f} dB vs voice (need -4 or lower)')
if avg_under<10 or loudest>-4: raise SystemExit('ERROR: effects too loud against the voice')
