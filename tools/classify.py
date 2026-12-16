"""필터 목록 규칙 분류기. 사용: python3 -I classify.py <upstream 폴더>"""
import re, sys, os, json
def classify(line):
    s=line.strip()
    if not s: return 'empty'
    if s.startswith('[') and s.endswith(']'): return 'comment'
    if s.startswith('!') or (s.startswith('#') and not re.match(r'#[@?$%]?#|#@?\$#|#%#',s) and not s.startswith('##') and ' ' in s[:3]): return 'comment'
    if s.startswith('!#'): return 'comment'
    # 확장 CSS / 스크립트
    if '##+js' in s or '#@#+js' in s or '#%#' in s or '#@%#' in s or '#$#' in s or '#@$#' in s: return 'unconv_script'
    if '$$' in s or '##^' in s: return 'unconv_html'
    m=re.search(r'#@?\??#',s)
    if m and not re.match(r'^[^#]*#@?\$',s):
        if '#@#' in s or '#@?#' in s: return 'cosm_exception'
        sel=s[m.end():]
        if re.search(r':(has-text|xpath|contains|-abp-[a-z-]+|matches-css[a-z-]*|matches-media|matches-path|min-text-length|watch-attr|upward|remove|style|nth-ancestor|if|if-not)\(|\+js|:-abp|:-moz',sel) or '#?#' in s:
            return 'unconv_procedural'
        return 'cosm_hide'
    if s.startswith('@@'):
        return 'net_exception_unconv' if re.search(r'\$.*(redirect|removeparam|csp|replace|cookie|header|app=)',s) else 'net_exception'
    if '$' in s:
        mods=s.rsplit('$',1)[1] if not re.search(r'\$/$',s) else ''
        if re.search(r'(^|,)~?(redirect(-rule)?|removeparam|csp|replace|cookie|header|app|urltransform|permissions|rewrite|queryprune|hls|jsonprune|xmlprune)(=|,|$)',mods): return 'unconv_modifier'
    return 'net_block'
def main(d):
    out={}
    for f in sorted(os.listdir(d)):
        if not f.endswith('.txt'): continue
        cnt={}
        for l in open(os.path.join(d,f),encoding='utf8',errors='replace'):
            c=classify(l); cnt[c]=cnt.get(c,0)+1
        out[f]=cnt
    return out
if __name__=='__main__':
    res=main(sys.argv[1])
    cols=['net_block','net_exception','cosm_hide','cosm_exception','unconv_script','unconv_html','unconv_procedural','unconv_modifier','net_exception_unconv','comment','empty']
    print('file',*cols,'rules','convertible%',sep='\t')
    for f,c in res.items():
        rules=sum(v for k,v in c.items() if k not in('comment','empty'))
        ok=sum(c.get(k,0) for k in ('net_block','net_exception','cosm_hide','cosm_exception'))
        print(f,*[c.get(k,0) for k in cols],rules,'%.1f'%(100*ok/max(rules,1)),sep='\t')
    json.dump(res,open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])),'tools','classify_result.json'),'w'),indent=1)
