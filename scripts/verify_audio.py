# -*- coding: utf-8 -*-
"""校验离线音频资产：文件数量、非空、映射表完整性、变位覆盖。"""
import json, re, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
AUDIO = HERE / 'audio'
ok = True

def check(label, cond, detail=''):
    global ok
    line = ('  PASS ' if cond else '  FAIL ') + label
    if not cond and detail:
        line += '  ' + str(detail)
    print(line)
    ok = ok and cond

print('== 音频文件 ==')
files = sorted(AUDIO.glob('*.mp3'))
check(f'mp3 数量 = 1914 (实际 {len(files)})', len(files) == 1914)
empty = [f.name for f in files if f.stat().st_size < 500]
check(f'无空/损坏文件 (异常 {len(empty)})', not empty)
total = sum(f.stat().st_size for f in files) / 1024 / 1024
print(f'  合计 {total:.2f} MB')

print('\n== 映射表 ==')
amap_js = (HERE / 'audio_map.js').read_text(encoding='utf-8')
m = re.match(r'const AUDIO_MAP=(\{.*\});\s*$', amap_js, re.S)
check('audio_map.js 语法', bool(m))
amap = json.loads(m.group(1)) if m else {}
check(f'映射项 = 1914 (实际 {len(amap)})', len(amap) == 1914)
missing_files = [v for v in amap.values() if not (AUDIO / v).exists()]
check(f'映射指向的文件均存在 (缺失 {len(missing_files)})', not missing_files)

print('\n== 词条与变位覆盖 ==')
items = json.loads((HERE / 'words.json').read_text(encoding='utf-8'))
conj = json.loads((HERE / 'conjugations.json').read_text(encoding='utf-8'))
check('510 单词均有映射', all(it['w'] in amap for it in items))
check('例句覆盖', sum(1 for it in items if it['ex'] in amap) >= 500)
forms = [f for fs in conj.values() for f in fs]
check(f'{len(forms)} 个变位形式均有映射', all(f in amap for f in forms))
check('67 个动词', len(conj) == 67)

def _split_entries(src):
    """把 DATA_MOD1 源码切成单条词条（按顶层花括号配对）。"""
    entries, depth, start, in_str, esc = [], 0, None, False, False
    for i, ch in enumerate(src):
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start is not None:
                entries.append(src[start:i + 1])
                start = None
    return entries


# v3.2：现代西班牙语（第一册）词库覆盖
mod1 = HERE / 'data_mod1.js'
if mod1.exists():
    src = mod1.read_text(encoding='utf-8')
    import re as _re
    mw = _re.findall(r'w:"((?:[^"\\]|\\.)*)"', src)
    mw = [json.loads(f'"{x}"') for x in mw]
    me = _re.findall(r'ex:"((?:[^"\\]|\\.)*)"', src)
    me = [json.loads(f'"{x}"') for x in me]
    mv = _re.findall(r'v:\[([^\]]*)\]', src)
    mforms = []
    for blk in mv:
        mforms += [json.loads(f'"{x}"') for x in _re.findall(r'"((?:[^"\\]|\\.)*)"', blk)]
    # v3.2.1：句型结构用 say 字段的自然读法朗读，映射里存的是 say 而非原始 w
    msays = _re.findall(r'say:"((?:[^"\\]|\\.)*)"', src)
    msays = [json.loads(f'"{x}"') for x in msays]
    # 每条词条的朗读文本 = say（若有）否则 w
    msay_set = set(msays)
    speak_targets = []
    for blob in _split_entries(src):
        w_m = _re.search(r'w:"((?:[^"\\]|\\.)*)"', blob)
        if not w_m:
            continue
        w = json.loads(f'"{w_m.group(1)}"')
        say_m = _re.search(r'say:"((?:[^"\\]|\\.)*)"', blob)
        say = json.loads(f'"{say_m.group(1)}"') if say_m else None
        speak_targets.append(say or w)

    miss_t = [t for t in speak_targets if t not in amap]
    check(f'新词库 {len(speak_targets)} 条朗读文本均有映射',
          not miss_t, str(miss_t[:5]))
    check(f'新词库 {len(msays)} 条 say 自然读法均有映射',
          all(x in amap for x in msays if x),
          str([x for x in msays if x not in amap][:5]))
    check(f'新词库 {len(me)} 例句均有映射', all(e in amap for e in me if e))
    check(f'新词库 {len(mforms)} 变位均有映射', all(f in amap for f in mforms if f))
    # 映射表不应残留含中文的键（句型结构的原始 w 含中文，无法朗读）
    cn = [k for k in amap if _re.search(r'[\u4e00-\u9fff]', k)]
    check('映射表无中文键', not cn, str(cn[:3]))

print('\n== speak() 桥接 ==')
sf = (HERE / 'speak_fn.js').read_text(encoding='utf-8')
check('本地音频优先', 'EsNative.playAudio' in sf)
check('原生 TTS 回退', 'EsNative.speak' in sf)
check('浏览器 Web Speech 回退', 'speechSynthesis' in sf)

sys.exit(0 if ok else 1)
