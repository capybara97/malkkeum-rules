"""제안한 차단기 3개로 목록을 합쳐 실제 변환(ConverterTool) 후 규칙 수를 셉니다.
사용: python3 -I build_estimate.py <filters 폴더> <작업 폴더(임시)>"""
import sys,os,json,subprocess,collections
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here)
from common import *
from classify import classify
root,work=sys.argv[1],sys.argv[2]; os.makedirs(work,exist_ok=True)
up=os.path.join(root,'upstream'); tool=os.path.join(root,'vendor/SafariConverterLib/.build/release/ConverterTool')
KEEP={'net_block','net_exception','cosm_hide','cosm_exception'}
def rules(f):
    out=[];drop=collections.Counter()
    for l in load(os.path.join(up,f)):
        if not is_rule(l): continue
        c=classify(l)
        if c in KEEP: out.append(l.strip())
        else: drop[c]+=1
    return out,drop
def merge(files,seen):
    res=[];dups=0;drops=collections.Counter()
    for f in files:
        r,d=rules(f); drops.update(d)
        for x in r:
            if x in seen: dups+=1; continue
            seen.add(x); res.append(x)
    return res,dups,drops
def convert(name,lines):
    p=os.path.join(work,name+'.txt'); open(p,'w',encoding='utf8').write('\n'.join(lines)+'\n')
    j=os.path.join(work,name+'.json')
    r=subprocess.run([tool,'convert','--safari-version','26.0','--input-path',p,'--safari-rules-json-path',j,'--advanced-blocking-rules-path',os.path.join(work,name+'.adv.txt')],capture_output=True,text=True)
    data=json.load(open(j)); t=collections.Counter(x['action']['type'] for x in data)
    return len(data),os.path.getsize(j),dict(t),r.returncode,r.stderr.strip()[:200]
variants={'KR':'list-kr-adguard.txt','KO':'filterslists-ko-classic.txt'}
for vk,vf in variants.items():
    seen=set()
    cfg={'ads':['easylist.txt','youslist.txt',vf],'tracking':['easyprivacy.txt'],'annoy':['fanboy-annoyance.txt']}
    print(f'\n=== 변형 {vk} ===')
    tot=0
    for b,fs in cfg.items():
        r,dups,dr=merge(fs,seen)
        n,sz,t,rc,err=convert(f'{b}_{vk}',r)
        tot+=n
        print(f'{b}: 입력(변환 가능 규칙) {len(r)}  교차중복 제거 {dups}  변환후 Safari 규칙 {n}  JSON {sz/1e6:.1f}MB  유형 {t}  rc={rc} {err}')
    print('합계',tot)
# 한국어 목록 합집합(KR+KO) 추가 변형
seen=set(); r,dups,_=merge(['easylist.txt','youslist.txt','list-kr-adguard.txt','filterslists-ko-classic.txt'],seen)
print('\nads (EL+Yous+KR+KO 모두)',convert('ads_all',r)[:3],'중복',dups)
# 비교용: AdGuard 최적화판 단독
for f,n in (('adguard-base-safari-opt.txt','agbase'),('adguard-tracking-safari-opt.txt','agtrack')):
    r,_=rules(f); print('비교',n,len(r),convert(n,list(dict.fromkeys(r)))[:3])
