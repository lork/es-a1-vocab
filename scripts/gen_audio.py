import json, subprocess, pathlib, concurrent.futures, sys

ROOT = pathlib.Path('/tmp/es_apk')
AUDIO = ROOT / 'audio'
TMP = ROOT / 'tmp'
AUDIO.mkdir(exist_ok=True)
TMP.mkdir(exist_ok=True)

items = json.loads((ROOT / 'words.json').read_text(encoding='utf-8'))
assert len(items) == 510, f'词条数异常: {len(items)}'

jobs = []
amap = {}
for i, it in enumerate(items):
    wn, en = f'w{i:04d}.m4a', f'e{i:04d}.m4a'
    jobs.append((wn, it['w']))
    jobs.append((en, it['ex']))
    amap[it['w']] = wn
    amap[it['ex']] = en

if len(amap) != len(jobs):
    print(f'注意: 有 {len(jobs)-len(amap)} 个文本重复，映射键合并', flush=True)


def make(job):
    name, text = job
    out = AUDIO / name
    aiff = TMP / (name + '.aiff')
    try:
        r1 = subprocess.run(['say', '-v', 'Mónica', '-o', str(aiff), text],
                            capture_output=True, text=True, timeout=30)
        if not aiff.exists() or aiff.stat().st_size < 100:
            return (name, 0, 'say: ' + (r1.stderr or '')[:80])
        r2 = subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '32000',
                             str(aiff), str(out)],
                            capture_output=True, text=True, timeout=30)
        if not out.exists() or out.stat().st_size < 500:
            return (name, 0, 'afconvert: ' + (r2.stderr or '')[:80])
        return (name, out.stat().st_size, None)
    except Exception as e:
        return (name, 0, repr(e)[:80])
    finally:
        try:
            aiff.unlink(missing_ok=True)
        except Exception:
            pass


results = []
done = 0
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    for res in pool.map(make, jobs):
        results.append(res)
        done += 1
        if done % 200 == 0:
            ok = sum(1 for r in results if r[2] is None)
            print(f'  进度 {done}/{len(jobs)}  成功 {ok}', flush=True)

errors = [r for r in results if r[2]]
total = sum(r[1] for r in results)
print(f'生成完成: {len(results)-len(errors)}/{len(jobs)} 成功, 合计 {total/1024/1024:.2f} MB', flush=True)
if errors:
    print('失败样本:', errors[:10], flush=True)
    sys.exit(1)

# 映射表（JS 对象，键为西语原文，值为 assets/audio 下的文件名）
js = json.dumps(amap, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
(ROOT / 'audio_map.js').write_text('const AUDIO_MAP=' + js + ';\n', encoding='utf-8')

# 新的 speak()：App 内优先播本地音频，失败回退原生 TTS，再回退浏览器 Web Speech
(ROOT / 'speak_fn.js').write_text('''function speak(text){
  const af=window.AUDIO_MAP&&AUDIO_MAP[text];
  if(af&&window.EsNative&&EsNative.playAudio){try{if(EsNative.playAudio(af))return}catch(e){}}
  if(window.EsNative&&EsNative.speak){try{EsNative.speak(text);return}catch(e){}}
  if(!("speechSynthesis" in window))return;
  try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang="es-ES";u.rate=.82;u.pitch=1;speechSynthesis.speak(u)}catch(e){}
}
''', encoding='utf-8')
print('audio_map.js / speak_fn.js 已生成', flush=True)
