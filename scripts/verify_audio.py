# -*- coding: utf-8 -*-
"""校验离线音频资产：文件数量、非空、映射表完整性、变位覆盖。"""
import json, re, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
AUDIO = HERE / 'audio'
ok = True

def check(label, cond):
    global ok
    print(('  PASS ' if cond else '  FAIL ') + label)
    ok = ok and cond

print('== 音频文件 ==')
files = sorted(AUDIO.glob('*.mp3'))
check(f'mp3 数量 = 1911 (实际 {len(files)})', len(files) == 1911)
empty = [f.name for f in files if f.stat().st_size < 500]
check(f'无空/损坏文件 (异常 {len(empty)})', not empty)
total = sum(f.stat().st_size for f in files) / 1024 / 1024
print(f'  合计 {total:.2f} MB')

print('\n== 映射表 ==')
amap_js = (HERE / 'audio_map.js').read_text(encoding='utf-8')
m = re.match(r'const AUDIO_MAP=(\{.*\});\s*$', amap_js, re.S)
check('audio_map.js 语法', bool(m))
amap = json.loads(m.group(1)) if m else {}
check(f'映射项 = 1911 (实际 {len(amap)})', len(amap) == 1911)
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
    check(f'新词库 {len(mw)} 词均有发音映射', all(w in amap for w in mw))
    check(f'新词库 {len(me)} 例句均有映射', all(e in amap for e in me if e))
    check(f'新词库 {len(mforms)} 变位均有映射', all(f in amap for f in mforms if f))

print('\n== speak() 桥接 ==')
sf = (HERE / 'speak_fn.js').read_text(encoding='utf-8')
check('本地音频优先', 'EsNative.playAudio' in sf)
check('原生 TTS 回退', 'EsNative.speak' in sf)
check('浏览器 Web Speech 回退', 'speechSynthesis' in sf)

sys.exit(0 if ok else 1)
