"""한국 주요 사이트에서 오작동 위험이 있는 규칙 후보 추출. 사용: python3 -I risk_scan.py <upstream>"""
import sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
d=sys.argv[1]
SITES=r'naver\.(com|net)|pstatic\.net|daum\.net|daumcdn\.net|kakao|coupang|tistory|melon|toss\.im|kbstar|shinhan|wooribank|hanabank|nonghyup|ibk\.co\.kr|kjbank|kakaobank|banksalad|hometax|nts\.go\.kr|gov\.kr|go\.kr|\.or\.kr|danawa|11st|gmarket|auction\.co\.kr|ssg\.com|tving|wavve|youtube|nate\.com|zum\.com|payco|samsungpay|tosspayments|nicepay|inicis|kcp\.co\.kr|kgmobilians|iamport|portone'
files=['easylist.txt','easyprivacy.txt','fanboy-annoyance.txt','youslist.txt','list-kr-adguard.txt','filterslists-ko-classic.txt']
RISK_HOSTS=r'(kakaocdn\.net/(kakao_js_sdk|js)|developers\.kakao|accounts\.kakao|kauth\.kakao|nid\.naver|static\.nid|ssl\.pstatic|static\.nid\.naver|login\.|pay\.|payment|tosspayments|inicis|nicepay|kcp\.co\.kr|iamport|portone|recaptcha|gstatic|/api/|captcha|\.go\.kr|hometax)'
out=[]
for f in files:
    for l in load(os.path.join(d,f)):
        s=l.strip()
        if not is_rule(s): continue
        if not re.search(SITES,s,re.I): continue
        if s.startswith('@@'): continue
        net = not re.search(r'#@?\??#|#%#|#\$#',s)
        broad_cosm = (not net) and not re.match(r'^[^#]*[a-z0-9-]+\.[a-z]{2,}[^#]*##',s)
        why=[]
        if net and re.search(RISK_HOSTS,s,re.I): why.append('로그인·결제·SDK·정부 주소 포함')
        if net and re.match(r'^\|\|(naver\.com|daum\.net|kakao\.com|coupang\.com|pstatic\.net|kakaocdn\.net|daumcdn\.net|tistory\.com)\^?(\$|$)',s): why.append('대형 도메인 전체 차단')
        if net and '$third-party' not in s and '$domain' not in s and re.match(r'^\|\|[a-z0-9.-]*(naver|kakao|daum|coupang)[a-z0-9.-]*/',s) and re.search(r'\.js|api|sdk',s): why.append('스크립트·API 경로 차단')
        if net and re.search(r'\$[^ ]*(script|xmlhttprequest)',s) and re.search(r'(naver|kakao|daum|coupang)',s): why.append('script/xhr 유형 차단')
        if re.search(r'^(naver\.com|[a-z.]*\.naver\.com|[a-z.]*\.kakao\.com|[a-z.]*\.coupang\.com|[a-z.]*\.daum\.net)##',s) and re.search(r'(login|pay|header|nav|menu|popup|layer|modal|banner)',s,re.I) and not re.search(r'ad|banner',s,re.I): why.append('로그인·메뉴·팝업 계열 숨김')
        if re.search(r'(bank|kbstar|shinhan|woori|hana|nonghyup|ibk|toss|hometax|\.go\.kr|gov\.kr)',s,re.I): why.append('은행·정부·간편결제 사이트 규칙')
        if why: out.append((f,s,'; '.join(why)))
print(len(out))
for f,s,w in out: print(f'{f}\t{w}\t{s}')
