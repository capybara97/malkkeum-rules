"""한국어 목록 3종 겹침과 EasyList 계열 포함 여부. 사용: python3 -I korea_overlap.py <upstream>"""
import sys,os,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
d=sys.argv[1]
names={'youslist':'youslist.txt','listkr':'list-kr-adguard.txt','ko':'filterslists-ko-classic.txt'}
rules={};hosts={};
for k,f in names.items():
    r=[l.strip() for l in load(os.path.join(d,f)) if is_rule(l)]
    rules[k]=set(r); hosts[k]={block_host(x) for x in r if block_host(x)}
    print(k,'rules',len(r),'unique',len(rules[k]),'||host^ rules',len(hosts[k]))
def inter(a,b): return len(a&b)
ks=list(names)
print('\n정확히 같은 규칙 겹침')
for i in range(3):
    for j in range(i+1,3): print(ks[i],ks[j],inter(rules[ks[i]],rules[ks[j]]))
print('3종 모두',len(rules['youslist']&rules['listkr']&rules['ko']))
print('\n차단 호스트 겹침')
for i in range(3):
    for j in range(i+1,3): print(ks[i],ks[j],inter(hosts[ks[i]],hosts[ks[j]]))
print('3종 모두',len(hosts['youslist']&hosts['listkr']&hosts['ko']))
print('List-KR 에만 있음(KO 대비)',len(hosts['listkr']-hosts['ko']),' KO 에만 있음',len(hosts['ko']-hosts['listkr']))
allr=rules['youslist']|rules['listkr']|rules['ko']
print('합집합 규칙',len(allr))
# EasyList 계열 포함
ref={}
for f in ('easylist.txt','easyprivacy.txt','fanboy-annoyance.txt'):
    ref[f]=[l.strip() for l in load(os.path.join(d,f)) if is_rule(l)]
refrules=set().union(*[set(v) for v in ref.values()])
refhosts={block_host(x) for x in refrules if block_host(x)}
refregs={reg_domain(h) for h in refhosts}
print('\nEasyList+EasyPrivacy+Fanboy 가 이미 같은 규칙으로 가진 한국어 규칙')
for k in ks: print(k,len(rules[k]&refrules),'/',len(rules[k]))
print('\n한국어 목록 차단 호스트 중 EasyList 계열이 호스트 또는 등록 도메인으로 이미 막는 비율')
for k in ks:
    h=hosts[k]; ex=sum(1 for x in h if x in refhosts); dm=sum(1 for x in h if reg_domain(x) in refregs)
    print(k,len(h),'정확히 같은 호스트',ex,'같은 등록도메인',dm)
# 지정 광고망
nets={'Kakao AdFit':['adfit','kakao'],'Dable':['dable'],'Mobon':['mobon'],'Criteo':['criteo'],'Naver ads':['naver','pstatic'],'Cauly':['cauly'],'Tnk/Adpopcorn':['adpopcorn','tnk'],'Realclick':['realclick'],'Taboola':['taboola'],'Coupang ads':['coupang'],'Google ads':['doubleclick','googlesyndication'],'AdMixer/Adsmoa':['admixer','adsmoa'],'Cashslide/ADOP':['adop.cc','cashslide'],'Tapjoy':['tapjoy'],'NHN Ace':['nhnace','ace.nhn'],'Appier':['appier'],'DSP/TPMN':['tpmn'],'Fyber/Adpie':['adpie']}
allhosts=hosts['youslist']|hosts['listkr']|hosts['ko']
print('\n광고망 키워드별 호스트 수 (한국어 목록 합집합 / EasyList·Privacy·Fanboy)')
for n,kws in nets.items():
    a=sorted(h for h in allhosts if any(w in h for w in kws))
    b=sorted(h for h in refhosts if any(w in h for w in kws))
    print(f'{n}: 한국어목록 {len(a)} / 영어목록 {len(b)}  예: {a[:4]}')
# 한국어 목록 전용 호스트(영어목록이 못 막는)
only=sorted(h for h in allhosts if h not in refhosts and reg_domain(h) not in refregs)
print('\n영어 목록에 전혀 없는 한국어 목록 호스트',len(only))
tld=collections.Counter(reg_domain(h).split('.')[-1] for h in only); print(tld.most_common(6))
open(os.path.join(os.path.dirname(d.rstrip('/')),'tools','korea_only_hosts.txt'),'w').write('\n'.join(only)+'\n')
