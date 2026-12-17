"""말끔 필터 파이프라인: 목록 받기 → 거르기 → 합치기 → Safari 규칙 변환 → 검사 → dist/ 출력

사용 예:
  python3 -I pipeline/build.py --converter <ConverterTool 경로> --out dist
  python3 -I pipeline/build.py --offline ...          (받지 않고 upstream/ 의 파일만 씀)
  python3 -I pipeline/build.py --previous prev.json   (지난 manifest 와 규칙 수 비교)
  버전은 지난 공개 버전에서 올립니다 (--bump patch|minor, --previous-version 1.0.3|none)
  python3 -I pipeline/build.py --compile              (macOS WebKit 컴파일 검사까지)

검사에 하나라도 걸리면 종료 코드 1로 끝나고, GitHub Actions 는 공개하지 않습니다(지난 결과 유지)
외부 패키지 없이 파이썬 표준 라이브러리만 씁니다
"""
import argparse, collections, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from common import preprocess, is_rule  # noqa: E402
from classify import classify  # noqa: E402

KEEP = {'net_block', 'net_exception', 'cosm_hide', 'cosm_exception'}
USER_AGENT = 'MalkkeumFilterBuilder/1.0'


def log(msg):
    print(msg, flush=True)


# 1. 받기 -----------------------------------------------------------------

def header_value(text, key):
    m = re.search(r'^!\s*' + key + r'\s*:\s*(.+)$', text[:4000], re.M | re.I)
    return m.group(1).strip() if m else None


def license_ok(src, text):
    """목록 머리말의 라이선스 줄이 우리가 확인한 그대로인지 (바뀌면 사람이 다시 확인해야 함)"""
    want = src.get('expect_license')
    got = header_value(text, 'Licen[cs]e') or ''
    return not want or want in got


def count_rules(text):
    return sum(1 for l in text.splitlines() if is_rule(l))


def fetch(src, upstream, offline, warnings):
    path = os.path.join(upstream, src['file'])
    etag_path = path + '.etag'
    if not offline:
        req = urllib.request.Request(src['url'], headers={'User-Agent': USER_AGENT})
        if os.path.exists(path) and os.path.exists(etag_path):
            req.add_header('If-None-Match', open(etag_path).read().strip())
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode('utf8', errors='replace')
                n = count_rules(body)
                if n < src['min_rules']:
                    raise ValueError(f'규칙 {n}개로 너무 적음(최소 {src["min_rules"]})')
                if not license_ok(src, body):
                    raise ValueError('라이선스 표기가 바뀌었음')
                open(path, 'w', encoding='utf8').write(body)
                if r.headers.get('ETag'):
                    open(etag_path, 'w').write(r.headers['ETag'])
                log(f'  받음 {src["file"]} ({n}개)')
        except urllib.error.HTTPError as e:
            if e.code == 304:
                log(f'  바뀌지 않음 {src["file"]}')
            else:
                warnings.append(f'{src["title"]} 받기 실패(HTTP {e.code}), 이전 파일을 씁니다')
        except Exception as e:  # 네트워크 오류나 이상한 내용이면 이전 파일을 씁니다
            warnings.append(f'{src["title"]} 받기 실패({e}), 이전 파일을 씁니다')
    if not os.path.exists(path):
        raise SystemExit(f'오류: {src["file"]} 이(가) 없습니다')
    return open(path, encoding='utf8', errors='replace').read()


# 2. 거르기와 예외 ----------------------------------------------------------

def usable_rules(text, drops):
    out = []
    for line in preprocess(text.splitlines()):
        if not is_rule(line):
            continue
        kind = classify(line)
        if kind in KEEP:
            out.append(line.strip())
        else:
            drops[kind] += 1
    return out


def read_exceptions(path):
    """custom/exceptions.txt 의 REMOVE·ALLOW 구역에서 켜진 줄만 읽습니다 (! 로 시작하는 줄은 꺼진 줄)"""
    remove, allow, section = set(), [], None
    for raw in open(path, encoding='utf8'):
        s = raw.strip()
        if s == '!## REMOVE':
            section = 'remove'
        elif s == '!## ALLOW':
            section = 'allow'
        elif s and not s.startswith('!') and not s.startswith('['):
            (remove.add(s) if section == 'remove' else allow.append(s) if section == 'allow' else None)
    return remove, allow


def blocks_whole_domain(rule, protected):
    """'||naver.com^' 처럼 지켜야 할 도메인 전체를 막는 규칙인지 (domain= 로 범위를 좁힌 규칙은 제외)"""
    if rule.startswith('@@'):
        return None
    m = re.match(r'^\|\|([a-z0-9.-]+)\^?(\$(.*))?$', rule, re.I)
    if not m:
        return None
    if m.group(3) and 'domain=' in m.group(3):
        return None
    host = m.group(1).lower()
    return host if host in protected else None


# 3. 변환과 검사 -------------------------------------------------------------

def convert(converter, version, lines, work, name):
    src = os.path.join(work, name + '.txt')
    out = os.path.join(work, name + '.json')
    open(src, 'w', encoding='utf8').write('\n'.join(lines) + '\n')
    r = subprocess.run([converter, 'convert', '--safari-version', version, '--input-path', src,
                        '--safari-rules-json-path', out,
                        '--advanced-blocking-rules-path', os.path.join(work, name + '.advanced.txt')],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f'오류: {name} 변환 실패\n{r.stderr[-2000:]}')
    return json.load(open(out, encoding='utf8'))


def generic_hiding(rules):
    """도메인 조건 없이 모든 페이지에 들어가는 숨김 규칙 수 (속도에 가장 큰 영향)"""
    n = 0
    for r in rules:
        t = r.get('trigger', {})
        if r.get('action', {}).get('type') == 'css-display-none' and not any(
                k in t for k in ('if-domain', 'unless-domain', 'if-top-url', 'unless-top-url', 'if-frame-url')):
            n += 1
    return n


def compile_check(paths):
    script = os.path.join(ROOT, 'tools', 'compile_check.swift')
    r = subprocess.run(['swift', script, *paths], capture_output=True, text=True, timeout=900)
    log(r.stdout.strip())
    return r.returncode == 0 and r.stdout.count('컴파일 성공') == len(paths), r.stdout.strip()


# 3-1. 버전 (말끔 필터 X.Y.Z) -----------------------------------------------

PUBLISHED_MANIFEST_URL = 'https://capybara97.github.io/malkkeum-rules/manifest.json'
SEMVER = re.compile(r'^(\d+)\.(\d+)\.(\d+)$')


def next_version(previous, bump):
    """지난 버전에서 다음 버전을 계산합니다
    previous 가 None 이거나 'none' 이거나 X.Y.Z 형식이 아니면(옛 날짜 형식) 1.0.0 부터 시작합니다"""
    if bump not in ('patch', 'minor'):
        raise ValueError(f'bump 는 patch 또는 minor 여야 합니다: {bump}')
    m = SEMVER.match(previous or '')
    if not m:
        return '1.0.0'
    major, minor, patch = (int(x) for x in m.groups())
    return f'{major}.{minor + 1}.0' if bump == 'minor' else f'{major}.{minor}.{patch + 1}'


def same_content(prev, blockers):
    """차단기별 파일 해시가 지난 공개본과 모두 같으면 True"""
    pb = (prev or {}).get('blockers') or {}
    return bool(pb) and set(pb) == set(blockers) and all(pb[n].get('sha256') == b['sha256'] for n, b in blockers.items())


def fetch_published_manifest():
    """공개된 manifest 를 받습니다. (manifest 또는 None, 받기 실패 여부) — 404 는 '아직 없음'"""
    try:
        with urllib.request.urlopen(PUBLISHED_MANIFEST_URL, timeout=30) as r:
            return json.loads(r.read().decode('utf8')), False
    except urllib.error.HTTPError as e:
        return None, e.code != 404
    except (urllib.error.URLError, OSError, ValueError):
        return None, True


def latest_tag_version():
    """git 태그 rules-X.Y.Z 중 가장 높은 버전 (없으면 None)"""
    try:
        out = subprocess.run(['git', '-C', ROOT, 'tag', '-l', 'rules-*'], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    found = [tuple(int(x) for x in m.groups()) for t in out.split() if (m := SEMVER.match(t[len('rules-'):]))]
    return '.'.join(map(str, max(found))) if found else None


def tag_exists(version):
    try:
        out = subprocess.run(['git', '-C', ROOT, 'tag', '-l', f'rules-{version}'], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return False
    return bool(out.strip())


def resolve_previous(args):
    """(지난 manifest 또는 None, 지난 버전 문자열 또는 None). 추측하지 않고 못 정하면 멈춥니다"""
    prev = None
    fetch_failed = False
    if args.previous and os.path.exists(args.previous):
        try:
            prev = json.load(open(args.previous, encoding='utf8'))
        except (ValueError, OSError) as e:
            sys.exit(f'지난 manifest 를 읽지 못했습니다({e})')
    elif not args.offline:
        prev, fetch_failed = fetch_published_manifest()

    override = args.previous_version or os.environ.get('MALKKEUM_PREVIOUS_VERSION')
    if override:
        return prev, (None if override == 'none' else override)
    if prev and prev.get('version'):
        return prev, str(prev['version'])
    tag = latest_tag_version()
    if tag:
        log(f'  공개된 manifest 를 못 찾아 git 태그 rules-{tag} 를 지난 버전으로 씁니다')
        return prev, tag
    sys.exit('지난 버전을 알 수 없습니다 (공개 manifest 를 받지 못했고 rules-X.Y.Z 태그도 없음). '
             '처음 공개라면 --previous-version none 으로 다시 실행하세요'
             + (' (받기 실패: 네트워크 확인)' if fetch_failed else ''))


# 4. 본체 ------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--converter', required=True, help='SafariConverterLib 의 ConverterTool 경로')
    ap.add_argument('--out', default=os.path.join(ROOT, 'dist'))
    ap.add_argument('--previous', help='지난번 공개한 manifest.json 경로 (없으면 공개 주소에서 받음)')
    ap.add_argument('--previous-version', help='지난 버전 직접 지정 (X.Y.Z, 처음이면 none). 환경변수 MALKKEUM_PREVIOUS_VERSION 도 가능')
    ap.add_argument('--bump', choices=['patch', 'minor'], default=os.environ.get('BUMP') or 'patch', help='버전 올리는 방식 (기본 patch)')
    ap.add_argument('--offline', action='store_true')
    ap.add_argument('--compile', action='store_true')
    ap.add_argument('--force', action='store_true', help='규칙 수 급변 검사를 무시 (사람이 확인한 뒤에만)')
    args = ap.parse_args()

    cfg = json.load(open(os.path.join(ROOT, 'sources.json'), encoding='utf8'))
    upstream = os.path.join(ROOT, 'upstream')
    os.makedirs(upstream, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    work = tempfile.mkdtemp(prefix='malkkeum-')
    warnings, errors = [], []
    protected = set(cfg['protected_domains'])

    log('1. 목록 받기')
    texts, source_info = {}, []
    for sid, src in cfg['sources'].items():
        text = fetch(src, upstream, args.offline, warnings)
        texts[sid] = text
        if not license_ok(src, text):
            errors.append(f'{src["title"]}: 라이선스 표기가 예상({src["expect_license"]})과 다릅니다. 사람이 확인한 뒤 sources.json 을 고치세요')
        source_info.append({
            'id': sid, 'title': src['title'], 'url': src['url'], 'license': src['license'], 'author': src['author'],
            'spdx': src['spdx'], 'license_url': src['license_url'], 'homepage': src['homepage'], 'file': src['file'],
            'version': header_value(text, 'Version') or header_value(text, 'Last modified'),
            'sha256': hashlib.sha256(text.encode('utf8')).hexdigest(),
        })

    remove, allow = read_exceptions(os.path.join(ROOT, 'custom', 'exceptions.txt'))
    log(f'2. 예외: 지울 규칙 {len(remove)}개, 풀어 줄 규칙 {len(allow)}개')

    log('3. 합치기와 변환')
    seen_block = set()   # 차단·숨김 규칙은 차단기 사이에서도 한 번만
    blockers, built = {}, {}
    for name, b in cfg['blockers'].items():
        drops, lines, seen_here = collections.Counter(), [], set()
        removed, guarded, dup = 0, [], 0
        inputs = [texts[s] for s in b['sources']] + [open(os.path.join(ROOT, c), encoding='utf8').read() for c in b['custom']]
        for text in inputs:
            for rule in usable_rules(text, drops):
                if rule in remove:
                    removed += 1
                    continue
                host = blocks_whole_domain(rule, protected)
                if host:
                    guarded.append(rule)
                    continue
                is_exception = rule.startswith('@@') or '#@#' in rule
                key = rule
                if key in seen_here or (not is_exception and key in seen_block):
                    dup += 1
                    continue
                seen_here.add(key)
                if not is_exception:
                    seen_block.add(key)
                lines.append(rule)
        lines += [a for a in allow if a not in seen_here]
        for g in guarded:
            warnings.append(f'{name}: 큰 사이트 전체를 막는 규칙을 뺐습니다: {g}')

        rules = convert(args.converter, cfg['safari_version'], lines, work, name)
        data = json.dumps(rules, ensure_ascii=False, separators=(',', ':')).encode('utf8')
        path = os.path.join(args.out, f'{name}.json')
        open(path, 'wb').write(data)
        built[name] = path
        blockers[name] = {
            'file': f'{name}.json', 'spdx': b['spdx'], 'sources': b['sources'], 'custom': b['custom'], 'rules': len(rules), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest(), 'generic_hiding': generic_hiding(rules),
            'input_lines': len(lines), 'duplicates_removed': dup, 'exceptions_removed': removed,
            'unsupported_dropped': sum(drops.values()),
        }
        log(f'  {name}: 입력 {len(lines)}줄 → Safari 규칙 {len(rules)}개 ({len(data)/1e6:.1f}MB)')
        if len(rules) > cfg['max_rules']:
            errors.append(f'{name}: 규칙 {len(rules)}개가 상한 {cfg["max_rules"]}개를 넘습니다')
        if len(rules) == 0:
            errors.append(f'{name}: 규칙이 0개입니다')

    log('4. 지난 공개본과 비교')
    prev, prev_version = resolve_previous(args)
    log(f'  지난 버전: {prev_version or "없음 (처음 공개)"}')
    if prev:
        for name, info in blockers.items():
            before = (prev.get('blockers') or {}).get(name, {}).get('rules')
            if before:
                ratio = abs(info['rules'] - before) / before
                info['change_from_previous'] = round(ratio, 4)
                if ratio > cfg['max_change_ratio']:
                    msg = f'{name}: 규칙 수가 {before} → {info["rules"]} ({ratio:.0%}) 로 크게 바뀌었습니다'
                    (warnings if args.force else errors).append(msg)
    else:
        log('  지난 manifest 없음, 규칙 수 비교 생략')

    if args.compile:
        log('5. WebKit 컴파일 검사')
        ok, out = compile_check(list(built.values()))
        if not ok:
            errors.append('WebKit 컴파일 검사 실패\n' + out)

    now = datetime.datetime.now(datetime.timezone.utc)
    manifest = {
        'schema': 1,
        'name': '말끔 필터',
        'version': next_version(prev_version, args.bump),
        'generated_at': now.isoformat(timespec='seconds'),
        'safari_version': cfg['safari_version'],
        'blockers': blockers,
        'sources': source_info,
        'converter': cfg['converter'],
        'source_archive': 'source.zip',
        'warnings': warnings,
    }
    if not same_content(prev, blockers) and tag_exists(manifest['version']):
        errors.append(f'git 태그 rules-{manifest["version"]} 가 이미 있어 덮어쓰지 않습니다. 지난 버전 기록을 확인하세요')
    report = render_report(manifest, errors)
    open(os.path.join(args.out, 'report.md'), 'w', encoding='utf8').write(report)
    if errors:
        log('\n'.join(['', '공개하지 않습니다:'] + [f'- {e}' for e in errors]))
        sys.exit(1)
    if same_content(prev, blockers):
        log(f'\n변경 없음: 규칙이 지난 공개본({prev_version})과 같아 버전을 올리지 않고 공개하지 않습니다')
        set_output(changed='false', version=prev_version or '')
        return
    open(os.path.join(args.out, 'manifest.json'), 'w', encoding='utf8').write(json.dumps(manifest, ensure_ascii=False, indent=1))
    open(os.path.join(args.out, 'NOTICE.md'), 'w', encoding='utf8').write(render_notice(manifest))
    write_licenses(args.out)
    write_source_archive(args.out, cfg, manifest)
    set_output(changed='true', version=manifest['version'])
    log(f'\n완료: 말끔 필터 {manifest["version"]}  경고 {len(warnings)}개')


def set_output(**kv):
    """GitHub Actions 단계 출력 (Actions 밖에서는 아무것도 안 함)"""
    path = os.environ.get('GITHUB_OUTPUT')
    if path:
        with open(path, 'a', encoding='utf8') as f:
            f.writelines(f'{k}={v}\n' for k, v in kv.items())


def render_report(m, errors):
    rows = '\n'.join(f'| {n} | {b["rules"]:,} | {b["generic_hiding"]:,} | {b["bytes"]/1e6:.1f}MB | {b.get("change_from_previous", "-")} |'
                     for n, b in m['blockers'].items())
    out = [f'# 말끔 필터 {m["version"]}', '', '| 차단기 | 규칙 | 모든 페이지 숨김 | 크기 | 지난 공개본 대비 변화 |', '|---|---|---|---|---|', rows, '']
    if errors:
        out += ['## 공개 중단', *[f'- {e}' for e in errors], '']
    if m['warnings']:
        out += ['## 경고', *[f'- {w}' for w in m['warnings']], '']
    return '\n'.join(out)


def render_notice(m):
    """결과 폴더에 함께 두는 출처·라이선스 안내 (사람이 읽는 글)"""
    src = {s['id']: s for s in m['sources']}
    conv = m['converter']
    out = ['# 말끔 필터: 출처와 라이선스', '',
           f'말끔 필터 {m["version"]} ({m["generated_at"]} 생성)', '',
           '이 폴더의 JSON 파일은 아래 공개 필터 목록을 모아 Safari 콘텐츠 차단 형식으로 자동 변환한 결과입니다.',
           f'변환에는 {conv["name"]} {conv["version"]}({conv["spdx"]}, {conv["url"]})를 썼습니다.',
           '변환 과정에서 Safari가 지원하지 않는 규칙은 빠지고, 겹치는 규칙은 하나만 남깁니다.',
           '원래 목록의 작성자는 이 결과를 만들거나 검토하지 않았으며, 말끔과 관계가 없습니다.', '']
    for name, b in m['blockers'].items():
        out += [f'## {b["file"]}', '', f'라이선스: {b["spdx"]}', '', '들어간 목록:', '']
        for sid in b['sources']:
            s = src[sid]
            out.append(f'- {s["title"]} — {s["author"]}')
            out.append(f'  - 라이선스: {s["license"]} ({s["license_url"]})')
            out.append(f'  - 원본: {s["url"]} (버전 {s["version"] or "표기 없음"})')
        for c in b['custom']:
            out.append(f'- 말끔 추가 목록 {c} (GPL-3.0-only)')
        out.append('')
    out += ['## 대응 소스', '',
            f'같은 폴더의 `{m["source_archive"]}` 에 이 결과를 만들 때 쓴 원본 목록, 추가 목록, 설정과 변환 스크립트가 그대로 들어 있습니다.',
            '이전 버전의 결과와 원본은 저장소의 published 브랜치와 rules-<버전> 태그에 남아 있습니다.', '',
            '## 보증 없음', '',
            '이 결과는 GPL-3.0 제15·16조에 따라 어떠한 보증도 없이 제공됩니다.',
            '라이선스 전문은 `LICENSES/` 폴더에 있습니다.', '']
    return '\n'.join(out)


def write_licenses(out_dir):
    d = os.path.join(out_dir, 'LICENSES')
    os.makedirs(d, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, 'LICENSE'), os.path.join(d, 'GPL-3.0.txt'))
    open(os.path.join(d, 'CC-BY-4.0.txt'), 'w', encoding='utf8').write(
        'Creative Commons Attribution 4.0 International (CC BY 4.0)\n'
        'YousList 에 적용됩니다. 전문: https://creativecommons.org/licenses/by/4.0/legalcode\n')


def write_source_archive(out_dir, cfg, m):
    """이 결과를 다시 만들 수 있는 입력 전부를 source.zip 하나로 묶습니다 (GPL 대응 소스)"""
    files = [os.path.join('upstream', s['file']) for s in cfg['sources'].values()]
    files += [c for b in cfg['blockers'].values() for c in b['custom']]
    files += ['custom/exceptions.txt', 'sources.json', 'LICENSE', 'README.md', 'pipeline/build.py',
              'tools/common.py', 'tools/classify.py', 'tools/compile_check.swift']
    t = datetime.datetime.fromisoformat(m['generated_at'])
    stamp = (t.year, t.month, t.day, t.hour, t.minute, t.second - t.second % 2)
    with zipfile.ZipFile(os.path.join(out_dir, 'source.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(set(files)):
            info = zipfile.ZipInfo(f'malkkeum-rules-{m["version"]}/{f}', stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, open(os.path.join(ROOT, f), 'rb').read())
        info = zipfile.ZipInfo(f'malkkeum-rules-{m["version"]}/upstream/README.txt', stamp)
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, render_upstream_readme(cfg).encode('utf8'))


def render_upstream_readme(cfg):
    """source.zip 의 upstream/ 안내: 원본 목록은 각자 원래 라이선스를 따릅니다"""
    out = ['이 폴더의 원본 목록은 받은 그대로이며 머리말을 고치지 않았습니다.',
           '각 파일은 이 묶음의 다른 파일(GPL-3.0)과 상관없이 원래 라이선스를 따릅니다.', '']
    for s in cfg['sources'].values():
        out.append(f'{s["file"]}: {s["title"]} — {s["author"]}, {s["license"]} ({s["license_url"]}), 원본 {s["url"]}')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    main()
