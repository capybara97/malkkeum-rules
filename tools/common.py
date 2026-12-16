"""공용 함수: 전처리(!#if 조건), 규칙 읽기, 도메인 추출."""
import re, os
TRUE_FLAGS={'adguard','adguard_ext_safari','adguard_app_ios'}
def _eval(expr):
    expr=expr.strip()
    toks=re.findall(r'\|\||&&|!|\(|\)|[A-Za-z0-9_]+',expr)
    py=[]
    for t in toks:
        if t=='||': py.append(' or ')
        elif t=='&&': py.append(' and ')
        elif t=='!': py.append(' not ')
        elif t in '()': py.append(t)
        else: py.append('True' if t in TRUE_FLAGS else 'False')
    return eval(''.join(py),{'__builtins__':{}})
def preprocess(lines):
    """!#if / !#else / !#endif 를 평가해 활성 줄만 돌려줍니다. !#include 와 safari_cb_affinity 는 버립니다."""
    out=[];stack=[]
    for raw in lines:
        s=raw.rstrip('\n')
        t=s.strip()
        if t.startswith('!#if '):
            c=_eval(t[5:]); stack.append(c); continue
        if t=='!#else':
            stack[-1]=not stack[-1]; continue
        if t=='!#endif':
            stack.pop(); continue
        if t.startswith('!#'): continue
        if all(stack): out.append(s)
    return out
def load(path):
    return preprocess(open(path,encoding='utf8',errors='replace').read().splitlines())
def is_rule(s):
    s=s.strip()
    return bool(s) and not s.startswith('!') and not (s.startswith('[') and s.endswith(']'))
HOST=re.compile(r'^\|\|([a-z0-9._*-]+?)(?:\^|/|\$|$)',re.I)
def block_host(s):
    """||host^ 형태 차단 규칙에서 호스트만 뽑습니다. 아니면 None."""
    if s.startswith('@@'): return None
    m=HOST.match(s)
    return m.group(1).lower() if m else None
def reg_domain(h):
    p=h.split('.')
    if len(p)>=3 and p[-2] in ('co','or','go','ne','re','pe','ac','com','net','org') and p[-1] in('kr','uk','jp','cn','au'):
        return '.'.join(p[-3:])
    return '.'.join(p[-2:])
