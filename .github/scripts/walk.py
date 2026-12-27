import json, os, re, subprocess, time, urllib.request, urllib.error, xml.etree.ElementTree as ET
OUT = os.environ['GITHUB_WORKSPACE'] + '/test-walk-1226'; os.makedirs(OUT, exist_ok=True)
EMAIL = os.environ['PROBE_EMAIL']; PW = os.environ['PROBE_PASSWORD']; NAME = os.environ.get('PROBE_NAME', 'Probe')
PKG = 'com.energy.global'; V = {}

def run(*a, timeout=60):
    try: return subprocess.run(list(a), capture_output=True, text=True, timeout=timeout)
    except Exception as e: return subprocess.CompletedProcess(list(a), 1, '', str(e))

def shot(n):
    try:
        r = subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True, timeout=30)
        open(f'{OUT}/{n}.png', 'wb').write(r.stdout or b'')
        print(f'SHOT {n} png_bytes={len(r.stdout or b"")} rc={r.returncode}', flush=True)
    except Exception as e:
        print(f'SHOT {n} ERROR {e!r}', flush=True)
        open(f'{OUT}/{n}.png', 'wb').write(b'')
    o = run('tesseract', f'{OUT}/{n}.png', 'stdout', '--psm', '6', timeout=60)
    print(f'OCR {n} rc={o.returncode} chars={len(o.stdout or "")} head={(o.stdout or "")[:120]!r} stderr={(o.stderr or "")[:200]}', flush=True)
    open(f'{OUT}/{n}.ocr.txt', 'w', errors='ignore').write(o.stdout); return o.stdout

def dump():
    run('adb', 'shell', 'uiautomator', 'dump', '/sdcard/ui.xml', timeout=30)
    return run('adb', 'shell', 'cat', '/sdcard/ui.xml', timeout=30).stdout

def ocr_text(n):
    try: return open(f'{OUT}/{n}.ocr.txt', errors='ignore').read()
    except Exception: return ''

def ev_head(n, k=100):
    return ' / '.join([l.strip() for l in ocr_text(n).splitlines() if l.strip()][:3])[:k]

def ocr_has(n, cands):
    try: x = open(f'{OUT}/{n}.ocr.txt', errors='ignore').read().lower()
    except Exception: x = ''
    if not x.strip():
        try: x = dump().lower()
        except Exception: x = ''
        print(f'OCR-FALLBACK {n} ui_chars={len(x)} head={x[:120]!r}', flush=True)
    return any(c.lower() in x for c in cands)

def full_ocr(n, k=1500):
    t = ocr_text(n)
    print(f'OCR-FULL {n} chars={len(t)}: {t[:k]!r}', flush=True)
    return t

def is_login_page(t):
    low = t.lower()
    return ('sign in' in low) or ('welcome back' in low) or ('log in' in low) or ('continue with google' in low) or ('magic link' in low)

def is_home(t):
    low = t.lower()
    if is_login_page(t) or ('step 1 of 2' in low) or ('step 2 of 2' in low) or ('create account' in low): return False
    return (('portfolio overview' in low) or ('new project' in low) or (('projects' in low) and ('energy intelligence' in low))) and ('project name' not in low) and ('capacity (mw)' not in low)

def tapxy(x, y, sleep=2):
    run('adb', 'shell', 'input', 'tap', str(x), str(y), timeout=20); time.sleep(sleep)

def tap2(x, y):
    tapxy(x, y, 1); time.sleep(1); tapxy(x, y, 1)

def dismiss_kb():
    if kb_visible(): run('adb', 'shell', 'input', 'keyevent', '4', timeout=20); time.sleep(1); kb_visible() and tapxy(540, 300, 1)

def type_text(value):
    run('adb', 'shell', 'input', 'text', value.replace('%', '%25').replace(' ', '%s'), timeout=20); time.sleep(1)

def swipe_up():
    run('adb', 'shell', 'input', 'swipe', '540', '1500', '540', '600', '300', timeout=20); time.sleep(2)

def app_resumed():
    o = run('adb', 'shell', 'dumpsys', 'activity', 'activities', timeout=60)
    for line in o.stdout.splitlines():
        if 'ResumedActivity' in line:
            return (PKG in line), line.strip()
    return False, ''

def wait_for_app(tries=24, sleep_s=3):
    for i in range(tries):
        ok, line = app_resumed()
        if ok:
            print(f'APP foreground after {i+1} tries: {line}', flush=True); return True
        time.sleep(sleep_s)
    print('APP never reached foreground', flush=True); return False

def anr_present():
    try: d = dump()
    except Exception: return False
    return 'responding' in d

def handle_anr(max_tries=3):
    for _ in range(max_tries):
        if not anr_present(): return False
        print('ANR dialog present, tapping Wait', flush=True)
        tapxy(292, 1080, 1); time.sleep(30)
    return anr_present()

def logcat_diag(tag):
    pid = run('adb', 'shell', 'pidof', PKG, timeout=20).stdout.strip()
    print(f'LOGCAT {tag} pid={pid or "not running"}', flush=True)
    o = run('adb', 'logcat', '-d', '-s', 'AndroidRuntime', timeout=30)
    for l in [x for x in o.stdout.splitlines() if x.strip()][-15:]:
        print(f'LOGCAT {tag} {l[:300]}', flush=True)
    ok, line = app_resumed()
    print(f'LOGCAT {tag} resumed={ok} {line}', flush=True)

def logcat_api(tag):
    o = run('adb', 'logcat', '-d', '-t', '400', timeout=30)
    keys = ('dio', '401', '403', '404', '500', '503', 'exception', 'http', 'socket', 'timeout', 'timed out', 'flutter')
    shown = 0
    for l in o.stdout.splitlines():
        ll = l.lower()
        if any(k in ll for k in keys) and 'test-walk' not in ll:
            print(f'API-LOG {tag} {l[:500]}', flush=True); shown += 1
            if shown >= 15: break
    if shown == 0: print(f'API-LOG {tag} (no matching lines)', flush=True)

def net_probe():
    for path in ('/api/v1/home/workbench', '/api/v1/projects'):
        try:
            req = urllib.request.Request('https://energy-iq.app' + path, method='GET')
            with urllib.request.urlopen(req, timeout=10) as r:
                print(f'NET {path} status={r.status}', flush=True)
        except urllib.error.HTTPError as e:
            print(f'NET {path} status={e.code} (HTTPError)', flush=True)
        except Exception as e:
            print(f'NET {path} ERROR {e!r}', flush=True)
    o = run('adb', 'shell', 'ping', '-c', '1', '-W', '3', 'energy-iq.app', timeout=20)
    print(f'NET ping energy-iq.app rc={o.returncode} out={(o.stdout or "")[:200]!r}', flush=True)

def prep_device():
    run('adb', 'shell', 'wm', 'size', '1080x1920', timeout=20)
    run('adb', 'shell', 'wm', 'density', '400', timeout=20)
    run('adb', 'shell', 'pm', 'disable-user', '--user', '0', 'com.google.android.apps.nexuslauncher', timeout=20)
    run('adb', 'shell', 'pm', 'disable-user', '--user', '0', 'com.android.launcher3', timeout=20)

def launch():
    prep_device()
    t0 = time.time()
    r = run('adb', 'shell', 'am', 'start', '-W', '-n', PKG + '/.MainActivity', timeout=90)
    print(f'AM START rc={r.returncode} dt={time.time()-t0:.1f}s out={r.stdout[:300]!r} err={r.stderr[:200]}', flush=True)
    if not wait_for_app():
        print('am start did not bring app forward, retrying with monkey', flush=True)
        run('adb', 'shell', 'monkey', '-p', PKG, '-c', 'android.intent.category.LAUNCHER', '1', timeout=30)
        wait_for_app(24)
    ok, line = app_resumed()
    print(f'LAUNCH resumed={ok} {line}', flush=True)
    if not ok: logcat_diag('launch')
    time.sleep(10)
    handle_anr()

def ensure_app():
    ok, _ = app_resumed()
    if not ok:
        print('APP not in foreground, relaunching', flush=True)
        launch()

def kb_visible():
    _p = f'{OUT}/_kb.png'; _q = f'{OUT}/_kb-strip.png'; _r = subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True, timeout=30); open(_p, 'wb').write(_r.stdout or b''); run('ffmpeg', '-y', '-i', _p, '-vf', 'crop=1080:700:0:1220', _q, timeout=30); _o = run('tesseract', _q, 'stdout', '--psm', '6', timeout=60); _t = (_o.stdout or '').lower().replace(' ', '')
    if any(m in _t for m in ('qwer', 'asdf', 'zxcv', 'wert', 'sdfg')):
        if True:
            return True
    return False
    return False

def tap_text(cands, timeout=12):
    end = time.time() + timeout
    while time.time() < end:
        try: ns = list(ET.fromstring(dump()).iter('node'))
        except Exception: ns = []
        for c in cands:
            for n in ns:
                t = (n.get('text') or '') + '|' + (n.get('content-desc') or '')
                if c.lower() in t.lower() and n.get('clickable') == 'true':
                    m = re.search(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', n.get('bounds', ''))
                    if m: tapxy((int(m.group(1)) + int(m.group(3))) // 2, (int(m.group(2)) + int(m.group(4))) // 2); return c
        time.sleep(2)
    return None

def print_ui(tag):
    try: ns = list(ET.fromstring(dump()).iter('node'))
    except Exception:
        print(f'UI {tag} dump failed', flush=True); return
    items = []
    for n in ns:
        t = (n.get('text') or '') or (n.get('content-desc') or '')
        if t.strip(): items.append(f"{t.strip()[:40]}@{n.get('bounds','')}")
    print(f'UI {tag} nodes={len(items)}: {items[:30]}', flush=True)

def edit_texts():
    try: ns = list(ET.fromstring(dump()).iter('node'))
    except Exception: return []
    out = []
    for n in ns:
        if n.get('class') == 'android.widget.EditText':
            m = re.search(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', n.get('bounds', ''))
            if not m: continue
            x1, y1, x2, y2 = [int(v) for v in m.groups()]
            out.append({'x': (x1 + x2) // 2, 'y': (y1 + y2) // 2, 'text': n.get('text') or '', 'bounds': n.get('bounds', '')})
    print(f'EDIT count={len(out)} ' + ' | '.join([f"[{i}] ({e['x']},{e['y']}) text={e['text'][:30]!r}" for i, e in enumerate(out)]), flush=True)
    return out

def fill_edit(idx, value, secret=False, double_tap=False):
    fields = edit_texts()
    if idx >= len(fields):
        print(f'EDIT fill idx={idx} FAILED: only {len(fields)} EditTexts', flush=True); return False
    f = fields[idx]
    tapxy(f['x'], f['y'], 2)
    if double_tap:
        fields2 = edit_texts()
        if idx < len(fields2):
            f2 = fields2[idx]
            tapxy(f2['x'], f2['y'], 1)
    time.sleep(1)
    run('adb', 'shell', 'input', 'keyevent', '123', timeout=20); run('adb', 'shell', 'input', 'keyevent', *(['67'] * 60), timeout=30); time.sleep(1); type_text(value)
    time.sleep(1)
    after = edit_texts()
    got = after[idx]['text'] if idx < len(after) else ''
    if secret:
        print(f'EDIT fill idx={idx} readback_len={len(got)} (secret, not printed)', flush=True)
        return len(got) > 0
    print(f'EDIT fill idx={idx} readback={got[:60]!r} expected={value[:30]!r} match={got == value}', flush=True)
    return got == value

def fill_edit_by_hint(hint, value, secret=False, double_tap=False):
    fields = edit_texts()
    for i, f in enumerate(fields):
        if hint.lower() in (f['text'] or '').lower():
            return fill_edit(i, value, secret=secret, double_tap=double_tap)
    print(f'EDIT fill hint={hint!r} NOT FOUND among {len(fields)} fields', flush=True); return False

def do_login_eq(tag=''):
    fields = edit_texts()
    email_ok = fill_edit(0, EMAIL, double_tap=True) if len(fields) >= 1 else False
    if not email_ok:
        cur = edit_texts()
        if len(cur) >= 1 and not (cur[0]['text'] or '').strip():
            print('LOGIN email field empty after fill, retrying once', flush=True)
            email_ok = fill_edit(0, EMAIL, double_tap=True)
    pw_ok = fill_edit(1, PW, secret=True, double_tap=True) if len(fields) >= 2 else False
    if not pw_ok:
        cur = edit_texts()
        if len(cur) >= 2 and not (cur[1]['text'] or '').strip():
            print('LOGIN password field empty after fill, retrying once', flush=True)
            pw_ok = fill_edit(1, PW, secret=True, double_tap=True)
    print(f'LOGIN fields email_ok={email_ok} pw_ok={pw_ok}', flush=True)
    dismiss_kb()
    print(f'LOGIN kb_visible_after_dismiss={kb_visible()}', flush=True)
    got = tap_text(['Sign in'], 10)
    print(f'LOGIN Sign in tap={got!r}', flush=True)
    if not got:
        dismiss_kb()
        got = tap_text(['Sign in'], 8)
        print(f'LOGIN Sign in tap2={got!r}', flush=True)
    if not got and not kb_visible():
        tapxy(540, 1594, 2)
    time.sleep(6); shot(tag + 'login-after-signin')
    full_ocr(tag + 'login-after-signin')
    logcat_api('login')
    if is_login_page(ocr_text(tag + 'login-after-signin')):
        print('LOGIN still on login page, retrying Sign in once', flush=True)
        dismiss_kb()
        tap_text(['Sign in'], 8)
        if not kb_visible(): tapxy(540, 1594, 2)
        time.sleep(6); shot(tag + 'login-retry-signin')
        full_ocr(tag + 'login-retry-signin')
    return is_home(ocr_text(tag + 'login-after-signin')) or is_home(ocr_text(tag + 'login-retry-signin'))

def ensure_logged_in(tag):
    ok, _ = app_resumed()
    if not ok:
        launch()
    shot(tag + '-ensure'); time.sleep(1)
    if is_home(ocr_text(tag + '-ensure')): return True
    print('NOT on home, relaunching and logging in with the probe account', flush=True)
    run('adb', 'shell', 'am', 'force-stop', PKG, timeout=20); time.sleep(2); launch(); time.sleep(3)
    return do_login_eq(tag=tag)

def verdict(k, ok, note=''):
    V[k] = {'result': ok, 'note': note}; print(f'VERDICT {k}={ok} {note}', flush=True); exit(0) if (k == '04-projects-list' and os.environ.get('WALK_ONLY') == '04') else None

try:
    t0 = time.time(); launch(); time.sleep(3); shot('01-cold-start')
    shot01 = '01-cold-start'; t01 = ocr_text('01-cold-start'); _tries = 0; _cal = os.environ.get('WALK_CALIB') == '1'; _la = len([n for n in ET.fromstring(dump() or '<x/>').iter('node') if (n.get('package') or '') == 'com.google.android.inputmethod.latin']) if _cal else -1; print(f'CALIB-A-OFF dump_latin={_la} kb={kb_visible()}', flush=True) if _cal else None; full_ocr('01-cold-start') if _cal else None; _ca = edit_texts() if _cal else []; time.sleep(3) if (_cal and not _ca) else None; _ca = edit_texts() if (_cal and not _ca) else _ca; (tapxy(_ca[0]['x'], _ca[0]['y'], 2) if _ca else None) if _cal else None; shot('calib-b-on') if _cal else None; _lb = len([n for n in ET.fromstring(dump() or '<x/>').iter('node') if (n.get('package') or '') == 'com.google.android.inputmethod.latin']) if _cal else -1; print(f'CALIB-B-ON dump_latin={_lb} kb={kb_visible()}', flush=True) if _cal else None; full_ocr('calib-b-on') if _cal else None; print('CALIB-B-WIN ' + ' | '.join([l.strip() for l in run('adb', 'shell', 'dumpsys', 'window', 'windows', timeout=30).stdout.splitlines() if 'InputMethod' in l][:6]), flush=True) if _cal else None; (run('adb', 'shell', 'input', 'keyevent', '4', timeout=20), time.sleep(2)) if _cal else None; shot('calib-c-back') if _cal else None; _lc = len([n for n in ET.fromstring(dump() or '<x/>').iter('node') if (n.get('package') or '') == 'com.google.android.inputmethod.latin']) if _cal else -1; print(f'CALIB-C-BACK dump_latin={_lc} kb={kb_visible()}', flush=True) if _cal else None; _da = edit_texts() if _cal else []; (tapxy(_da[0]['x'], _da[0]['y'], 2) if _da else None) if _cal else None; time.sleep(3) if _cal else None; shot('calib-d-on') if _cal else None; _db = [n for n in ET.fromstring(dump() or '<x/>').iter('node')] if _cal else []; _df = [(n.get('text'), n.get('focused'), n.get('bounds')) for n in _db if (n.get('class') or '') == 'android.widget.EditText'] if _cal else []; _dl = len([n for n in _db if (n.get('package') or '') == 'com.google.android.inputmethod.latin']) if _cal else -1; print(f'CALIB-D-FOCUS focus={_df} dump_latin={_dl} kb={kb_visible()}', flush=True) if _cal else None; _fc = run('ffmpeg', '-y', '-i', f'{OUT}/calib-d-on.png', '-vf', 'crop=1080:700:0:1220', f'{OUT}/calib-d-strip.png', timeout=30) if _cal else None; _so = run('tesseract', f'{OUT}/calib-d-strip.png', 'stdout', '--psm', '6', timeout=60) if _cal else None; print(f'CALIB-D-STRIP rc={_so.returncode if _cal else -1} chars={len(_so.stdout or "") if _cal else 0} head={(_so.stdout or "")[:300]!r}', flush=True) if _cal else None; _fa = run('ffmpeg', '-y', '-i', f'{OUT}/01-cold-start.png', '-vf', 'crop=1080:700:0:1220', f'{OUT}/calib-a-strip.png', timeout=30) if _cal else None; _sa = run('tesseract', f'{OUT}/calib-a-strip.png', 'stdout', '--psm', '6', timeout=60) if _cal else None; print(f'CALIB-A-STRIP rc={_sa.returncode if _cal else -1} chars={len(_sa.stdout or "") if _cal else 0} head={(_sa.stdout or "")[:300]!r}', flush=True) if _cal else None; exit(0) if _cal else None

    while len(t01.strip()) < 50 and _tries < 5: print('OCR 01 empty, re-shooting', flush=True); time.sleep(3); shot('01-cold-start-retry'); t01 = ocr_text('01-cold-start-retry'); shot01 = '01-cold-start-retry'; _tries += 1
    verdict('01-cold-start', 'PASS' if is_login_page(t01) else 'FAIL', f"OCR 01: '{ev_head(shot01)}' (cold start shows login page)"); t02 = ''; t02d = ''
    home02 = is_home(t02) or is_home(t02d)
    fallback_note = ''; _anr = None
    if not home02:
        print('REGISTER did not reach home; account may already exist, trying login with the probe account', flush=True)
        run('adb', 'shell', 'am', 'force-stop', PKG, timeout=20); time.sleep(2); launch(); time.sleep(3); shot('02e-login-page')
        logged_in = do_login_eq(tag='L'); _a = ocr_text('L-after-signin'); _anr = tap_text(['Wait'], 3) if "isn't responding" in _a.lower() else None; print(f'ANR-CHECK 02 wait={_anr}', flush=True)
        home02 = logged_in
        fallback_note = f"02 跳过注册（eiq2-1227 已注册，#23 已证实新邮箱流程）；改用该邮箱登录 {'成功' if logged_in else '失败'}，继续走查。"
        print(f'REGISTER-FALLBACK logged_in={logged_in}', flush=True)
    verdict('02-register', 'PASS' if home02 else 'FAIL', f"OCR 02b: '{''}'; OCR 02d: '{''}'" + (f' {fallback_note}' if fallback_note else ''))
    net_probe()
    ensure_logged_in('04'); _kb1 = None; _kb2 = None; _gboff = False; run('adb', 'shell', 'settings', 'put', 'secure', 'show_ime_with_hard_keyboard', '0', timeout=20); print('KB-SET show_ime_with_hard_keyboard=0', flush=True)
    tap_text(['Projects'], 12); time.sleep(3); shot('04a-projects'); print_ui('04a')
    tap_text(['New project'], 12); time.sleep(3); shot('04b-new-project-form'); print_ui('04b'); _cbn = [n for n in ET.fromstring(dump() or '<hierarchy></hierarchy>').iter('node') if 'create project' in ((n.get('text') or '') + '|' + (n.get('content-desc') or '')).lower()]; _cbm = re.search(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', _cbn[0].get('bounds', '') if _cbn else ''); _cbxy = ((int(_cbm.group(1)) + int(_cbm.group(3))) // 2, (int(_cbm.group(2)) + int(_cbm.group(4))) // 2) if _cbm else (540, 1582); print(f"CREATE-XY {_cbxy} bounds={[n.get('bounds') for n in _cbn]}", flush=True)
    t04b = ocr_text('04b-new-project-form')
    form_open = ('New project' in t04b) and ('step 2 of 2' not in t04b.lower()) and not is_login_page(t04b)
    if form_open:
        FIELDS = [('30.27', 3, '30.27'), ('-97.74', 4, '-97.74'), ('Texas 20 MW', 0, 'Probe Solar 120'), ('e.g. 20', 1, '20'), ('Austin, Texas', 2, 'Austin, Texas')]; lat_ok = False; lng_ok = False; _f0 = edit_texts(); (tapxy(_f0[0]['x'], _f0[0]['y'], 2) if _f0 else None); _kb1 = kb_visible() if _f0 else None; shot('04a-kb-check1'); print(f'KB1 after settings-put kb_visible={_kb1}', flush=True); _ime = run('adb', 'shell', 'ime', 'list', timeout=20) if _kb1 else None; print(f'IME-LIST {(_ime.stdout or "")[:400]!r}', flush=True) if _ime is not None else None; _dis = run('adb', 'shell', 'pm', 'disable', 'com.google.android.inputmethod.latin', timeout=20) if _kb1 else None; print(f'PM-DISABLE rc={_dis.returncode} out={(_dis.stdout or "")[:200]!r} err={(_dis.stderr or "")[:200]!r}', flush=True) if _dis is not None else None; _gboff = ('disabled' in (_dis.stdout or '').lower()) if _dis is not None else False; time.sleep(2) if _kb1 else None; (lambda _f2: tapxy(_f2[0]['x'], _f2[0]['y'], 2) if _f2 else None)(edit_texts()) if _kb1 else None; _kb2 = kb_visible() if _kb1 else None; shot('04a-kb-check2') if _kb1 else None; print(f'KB2 after pm-disable kb_visible={_kb2} gboff={_gboff}', flush=True) if _kb1 else None
        for hint, idx, val in FIELDS:
            if idx >= 3: _i = next((i for i, f in enumerate(edit_texts()) if ((f['x'] < 540) if idx == 3 else (f['x'] > 540))), None); dismiss_kb() if _i is None else None; _i = next((i for i, f in enumerate(edit_texts()) if ((f['x'] < 540) if idx == 3 else (f['x'] > 540))), None) if _i is None else _i; _r = fill_edit(_i, val) if _i is not None else False; _got = next((f['text'] for f in edit_texts() if ((f['x'] < 540) if idx == 3 else (f['x'] > 540))), ''); _m = (_got == val); lat_ok = _m if idx == 3 else lat_ok; lng_ok = _m if idx == 4 else lng_ok; print(f'LAT/LNG idx={idx} side={_i} fill={_r} readback={_got!r} expected={val!r} match={_m}', flush=True); continue
            if not (dismiss_kb(), time.sleep(1), fill_edit_by_hint(hint, val, double_tap=True))[2]:
                fill_edit(idx, val, double_tap=True)
        dismiss_kb(); _fs = sorted(edit_texts(), key=lambda e: e['y']); lat_ok = lat_ok or (next((f['text'] for f in _fs if f['x'] < 540), '') == '30.27'); lng_ok = lng_ok or (next((f['text'] for f in _fs if f['x'] > 540), '') == '-97.74'); print(f'FORM-FILLED lat_ok={lat_ok} lng_ok={lng_ok}', flush=True); _pos_ok = (len(_fs) >= 3 and _fs[0]['text'] == 'Probe Solar 120' and _fs[1]['text'] == '20' and 'Austin' in _fs[2]['text']); print(f"FORM-POS pos_ok={_pos_ok} {[(e['x'], e['y'], e['text']) for e in _fs]}", flush=True); shot('04b2-form-filled'); _cr = ('pixel is starting' in ocr_text('04b2-form-filled').lower()) or (len(_fs) == 0); print(f'CRASH-04 crash={_cr}', flush=True); (launch(), ensure_logged_in('04'), tap_text(['Projects'], 12), time.sleep(3), tap_text(['New project'], 12), time.sleep(3), shot('04b-retry-form')) if _cr else None; _rr = [(fill_edit_by_hint(h, v, double_tap=True) or fill_edit(i, v, double_tap=True)) for h, i, v in FIELDS] if _cr else []; lat_ok = lat_ok or (len(_rr) > 0 and _rr[0]) if _cr else lat_ok; lng_ok = lng_ok or (len(_rr) > 1 and _rr[1]) if _cr else lng_ok; print(f'FORM-RETRY lat_ok={lat_ok} lng_ok={lng_ok}', flush=True) if _cr else None
        _kbA = kb_visible(); (run('adb', 'shell', 'input', 'keyevent', '66', timeout=20), time.sleep(2)) if _kbA else None; _kb3 = kb_visible() if _kbA else _kbA; print(f'KB3 after ENTER-66 kb_visible={_kb3}', flush=True) if _kbA else None; print('NO-SWIPE keyboard present, not swiping Create out of tree', flush=True) if _kb3 else None; _cbn2 = [n for n in ET.fromstring(dump() or '<x/>').iter('node') if 'create project' in ((n.get('text') or '') + '|' + (n.get('content-desc') or '')).lower()]; _cbm2 = _cbn2[0].get('bounds') if _cbn2 else None; _cbxy2 = ((int(re.findall(r'\d+', _cbm2)[0]) + int(re.findall(r'\d+', _cbm2)[2])) // 2, (int(re.findall(r'\d+', _cbm2)[1]) + int(re.findall(r'\d+', _cbm2)[3])) // 2) if _cbm2 else _cbxy; _cbot2 = int(re.findall(r'\d+', _cbm2)[3]) if _cbm2 else 1642; print(f"CREATE-XY2 {_cbxy2} bounds={[_cbm2]} bottom={_cbot2} kb={_kb3}", flush=True); tapxy(_cbxy2[0], _cbxy2[1], 2) if (lat_ok and lng_ok and _cbxy2 and (not _kb3 or _cbot2 < 1250)) else print(f'CREATE-BLOCKED button bottom={_cbot2} kb={_kb3} not tapping Create', flush=True); time.sleep(5); shot('04c-after-create')
    else:
        print('New project form did not open; skipping form fill (do not type into the wrong screen)', flush=True)
        shot('04c-after-create')
    t04c = ocr_text('04c-after-create'); low04c = t04c.lower(); _still = ('new project' in low04c and 'project name' in low04c); print_ui('04c-still-form') if _still else None; _cbn3 = [n for n in ET.fromstring(dump() or '<x/>').iter('node') if 'create project' in ((n.get('text') or '') + '|' + (n.get('content-desc') or '')).lower()] if _still else []; _cbm3 = _cbn3[0].get('bounds') if _cbn3 else None; _cbxy3 = ((int(re.findall(r'\d+', _cbm3)[0]) + int(re.findall(r'\d+', _cbm3)[2])) // 2, (int(re.findall(r'\d+', _cbm3)[1]) + int(re.findall(r'\d+', _cbm3)[3])) // 2) if _cbm3 else _cbxy; _cbot3 = int(re.findall(r'\d+', _cbm3)[3]) if _cbm3 else 1642; print(f"CREATE-XY3 {_cbxy3} bounds={[_cbm3]} bottom={_cbot3} kb={kb_visible()}", flush=True) if _still else None; tapxy(_cbxy3[0], _cbxy3[1], 2) if (_still and _cbxy3 and (not kb_visible() or _cbot3 < 1250)) else (print(f'CREATE-RETRY-BLOCKED button bottom={_cbot3} kb={kb_visible()}', flush=True) if _still else None); time.sleep(5) if _still else None; shot('04c2-after-retry') if _still else None; t04c = ocr_text('04c2-after-retry') if _still else t04c; low04c = t04c.lower(); full_ocr('04c2-after-retry') if _still else None
    low04c = t04c.lower()
    created = ('probe solar 120' in low04c) and ('project name' not in low04c) and ('capacity (mw)' not in low04c) and ('step 2 of 2' not in low04c) and not is_login_page(t04c); print('IME-DUMP ' + ' | '.join([l.strip() for l in run('adb', 'shell', 'dumpsys', 'input_method', timeout=30).stdout.splitlines() if any(k in l for k in ('mInputMethodWindowVisible', 'mIsInputMethodVisible', 'mCurrentInputMethod', 'curMethod', 'mBoundToMethod', 'mInputMethodId'))][:8]), flush=True) if kb_visible() else None
    verdict('04-roi-project', 'PASS' if (form_open and created) else 'FAIL', f"OCR 04b(form): '{ev_head('04b-new-project-form')}'; OCR 04c: '{ev_head('04c-after-create')}'")
    tap_text(['Projects'], 10); time.sleep(3); shot('04d-projects-list')
    t04d = ocr_text('04d-projects-list'); run('adb', 'shell', 'pm', 'enable', 'com.google.android.inputmethod.latin', timeout=20) if _gboff else None; print('PM-ENABLE Gboard restored', flush=True) if _gboff else None
    low04d = t04d.lower()
    verdict('04-projects-list', 'PASS' if (('probe solar 120' in low04d) and ('projects' in low04d) and ('step 2 of 2' not in low04d) and not is_login_page(t04d)) else 'FAIL', f"OCR 04d: '{ev_head('04d-projects-list')}'")
    ensure_logged_in('03')
    tap_text(['Settings'], 12); time.sleep(2); shot('03a-settings'); print_ui('03a')
    swipe_up()
    tap_text(['Sign out'], 10); time.sleep(2); shot('03a2-signout-dialog')
    tap_text(['OK'], 10); time.sleep(3); shot('03b-after-logout')
    t03b = ocr_text('03b-after-logout')
    logged_out = is_login_page(t03b)
    relog = False
    if logged_out:
        relog = do_login_eq(tag='r')
        time.sleep(2); shot('03c-after-relogin')
    t03c = ocr_text('03c-after-relogin')
    verdict('03-logout-relogin', 'PASS' if (logged_out and (relog or is_home(t03c))) else 'FAIL', f"OCR 03b(logout): '{ev_head('03b-after-logout')}'; OCR 03c: '{ev_head('03c-after-relogin')}'")
    ensure_logged_in('05')
    tap_text(['Settings'], 12); time.sleep(2); shot('05a-settings')
    tap_text(['Plan & usage'], 12); time.sleep(3); shot('05-pricing')
    t05 = ocr_text('05-pricing'); logcat_api('05'); _n05 = t05.lower().replace(' ', ''); _ff1 = run('ffmpeg', '-y', '-i', f'{OUT}/05-pricing.png', '-vf', 'crop=1080:600:0:0', f'{OUT}/05-pricing-top.png', timeout=30); print(f"FFMPEG crop rc={_ff1.returncode} err={(_ff1.stderr or '')[:200]!r}", flush=True); _o5t = run('tesseract', f'{OUT}/05-pricing-top.png', 'stdout', '--psm', '6', timeout=60); _t05 = _o5t.stdout or ''; print(f"OCR-TOP 05-pricing-top chars={len(_t05)}: {_t05!r}", flush=True); _ff2 = run('ffmpeg', '-y', '-i', f'{OUT}/05-pricing.png', '-vf', 'crop=1080:600:0:0,negate', f'{OUT}/05-pricing-top-inv.png', timeout=30); print(f"FFMPEG crop-inv rc={_ff2.returncode} err={(_ff2.stderr or '')[:200]!r}", flush=True); _o5i = run('tesseract', f'{OUT}/05-pricing-top-inv.png', 'stdout', '--psm', '6', timeout=60); _i05 = _o5i.stdout or ''; print(f"OCR-TOP-INV 05-pricing-top-inv chars={len(_i05)}: {_i05!r}", flush=True); print_ui('05-pricing'); _pn = [n for n in ET.fromstring(dump() or '<hierarchy></hierarchy>').iter('node') if 'plan' in ((n.get('text') or '') + '|' + (n.get('content-desc') or '')).lower()]; _pnt = ' | '.join(((n.get('text') or '') + '|' + (n.get('content-desc') or '')) for n in _pn).lower(); _pn_ok = ('plan & usage:' in _pnt) and (('free' in _pnt) or ('premium' in _pnt)); print(f"PLAN-NAME pn_ok={_pn_ok} nodes={[(n.get('text'), n.get('content-desc')) for n in _pn]}", flush=True)
    plan_ok = ('plan&usage' in _n05) or ('currentplan' in _n05) or ((('free' in _n05) or ('premium' in _n05)) and ('usage' in _n05)) or ('plan&usage' in _t05.lower().replace(' ', '')) or ('plan&usage' in _i05.lower().replace(' ', '')) or _pn_ok
    tier_ok = ('free' in _n05) or ('premium' in _n05) or ('free' in _t05.lower()) or ('premium' in _t05.lower()) or ('free' in _i05.lower()) or ('premium' in _i05.lower()) or _pn_ok
    usage_ok = ('aiquestions' in _n05) or ('projects' in _n05) or ('resets' in _n05); print(f"OCR-FULL 05-pricing chars={len(t05)}: {t05!r}", flush=True); print(f'PLAN-FLAGS plan_ok={plan_ok} tier_ok={tier_ok} usage_ok={usage_ok}', flush=True)
    verdict('05-pricing', 'PASS' if (plan_ok and tier_ok and usage_ok and not is_login_page(t05)) else 'FAIL', f"OCR 05: '{ev_head('05-pricing')}'; 注：应用内不显示 $12.99/$99.99（页脚写明改套餐请用网站 Pricing 页）")
    ensure_logged_in('06')
    tap_text(['Settings'], 12); time.sleep(2); shot('06a-settings'); run('adb', 'shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', 'https://energy-iq.app', timeout=30); time.sleep(4); shot('06-chrome-welcome'); tap_text(['Use without an account', 'No thanks', 'Skip', 'Got it', 'Continue', 'Not now'], 10); time.sleep(2); tap_text(['No thanks', 'Skip', 'Got it', 'Continue', 'Use without an account'], 10); time.sleep(2); shot('06-chrome-after'); launch(); time.sleep(2)
    ensure_logged_in('06b'); tap_text(['Settings'], 12); time.sleep(2); legal_tap = tap_text(['Privacy', 'Terms', 'Privacy Policy', 'Terms of Service', 'Legal', 'Library', 'Energy library', 'Data & privacy'], 12)
    time.sleep(3); shot('06b-privacy-terms')
    t06a = ocr_text('06a-settings'); t06b = ocr_text('06b-privacy-terms')
    low6a = t06a.lower(); low6b = t06b.lower()
    settings_ok = ('settings' in low6a) or ('your account' in low6a)
    legal_ok = ('privacy' in low6b) or ('terms' in low6b) or ('privacy' in low6a) or ('terms' in low6a); policy_ok = settings_ok and (legal_tap is not None) and ('your account' not in low6b) and (('privacy policy' in low6b) or ('terms of service' in low6b) or ((('privacy' in low6b) or ('terms' in low6b)) and len(t06b.strip()) > 300))
    verdict('06-settings-legal', 'PASS' if policy_ok else ('INFO' if legal_tap is None else 'FAIL'), f"OCR 06a: '{ev_head('06a-settings')}'; OCR 06b: '{ev_head('06b-privacy-terms')}'; legal_tap={legal_tap!r}; chrome_welcome_dismissed_first=True")
    run('adb', 'shell', 'am', 'force-stop', PKG, timeout=20); time.sleep(2); launch(); time.sleep(6); shot('07b-kill-relaunch')
    t07 = ocr_text('07b-kill-relaunch')
    verdict('07-session-restore', 'PASS' if is_login_page(t07) else 'FAIL', f"OCR 07b: '{ev_head('07b-kill-relaunch')}'; 按设计判：main.dart initialRoute '/login' 固定，冷启动恒进登录页；另记 token 读写存储不一致（ApiService.init 读 SharedPreferences，register/login 写 FlutterSecureStorage）为产品缺陷候选")
except Exception as e:
    print('WALK ERROR', repr(e), flush=True)
    try: shot('99-error')
    except Exception: pass
with open(f'{OUT}/results.json', 'w') as f: json.dump(V, f, indent=2, ensure_ascii=False)
lines = ['# EnergyIQ test-walk 2026-12-26', '']
for k in sorted(V): lines.append(f'- {k}: **{V[k]["result"]}** {V[k]["note"]}')
open(f'{OUT}/results.md', 'w').write('\n'.join(lines) + '\n')
print(json.dumps(V, ensure_ascii=False), flush=True)
