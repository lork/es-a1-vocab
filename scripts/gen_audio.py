# -*- coding: utf-8 -*-
"""生成离线发音：Microsoft Edge TTS（es-ES-ElviraNeural，常速）。

音频来源：edge-tts 在线合成 → mp3。每段文本对应一个文件：
  - 单词  w0000.mp3 ...
  - 例句  e0000.mp3 ...
  - 动词变位 c0000.mp3 ...（一般现在时 6 人称，去重）

输出（默认写回项目 scripts/audio，便于随仓库分发）：
  scripts/audio/*.mp3        音频文件
  scripts/audio_map.js       const AUDIO_MAP={文本:文件名}
  scripts/speak_fn.js        App 内 speak()：本地音频优先，回退原生 TTS，再回退浏览器 Web Speech

用法：
  python3 scripts/gen_audio.py                          # 全量生成到 scripts/audio
  python3 scripts/gen_audio.py --out /tmp/es_apk/audio  # 指定输出目录（供 APK 打包链路）
  python3 scripts/gen_audio.py --workers 4              # 并发数（默认 6）
"""
import argparse, asyncio, hashlib, json, pathlib, re, sys

try:
    import edge_tts
except ImportError:
    sys.exit('缺少 edge-tts，请先 pip install edge-tts')

HERE = pathlib.Path(__file__).resolve().parent
VOICE = 'es-ES-ElviraNeural'

# speak()：App 内优先播放本地音频，失败回退原生 TTS，再回退浏览器 Web Speech
SPEAK_FN = '''function speak(text){
  const af=(typeof AUDIO_MAP!=="undefined")&&AUDIO_MAP[text];
  if(af&&window.EsNative&&EsNative.playAudio){try{if(EsNative.playAudio(af))return}catch(e){}}
  if(window.EsNative&&EsNative.speak){try{EsNative.speak(text);return}catch(e){}}
  if(!("speechSynthesis" in window))return;
  try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang="es-ES";u.rate=.82;u.pitch=1;speechSynthesis.speak(u)}catch(e){}
}
'''


def _split_entries(src):
    """把 DATA_MOD1 的源码切成单条词条（按顶层花括号配对）。"""
    entries = []
    depth = 0
    start = None
    in_str = False
    esc = False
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


def build_jobs():
    """返回 (任务列表, 映射表)。任务项 = (文件名, 文本)；文本去重后共用同一文件。

    文件名由「文本内容的哈希」决定，与出现顺序完全无关：
      文件名 = <前缀><sha1前8位>.mp3
    这样增删词条、调整顺序都不会让任何已有音频改名，
    git 只需传输真正变化的音频文件（否则每轮都要重传 1900+ 个）。
    """
    jobs, amap, seen = [], {}, {}
    pending = {}          # 文本 → 前缀（收集阶段）
    counters = {}         # 前缀 → 已分配数量

    def collect(prefix, text, idx=None):
        if not text:
            return
        if text in pending:
            return
        pending[text] = prefix

    def add(prefix, text, idx=None):
        if not text:
            return
        if text in seen:            # 文本重复：共用已生成的文件
            amap[text] = seen[text]
            return
        # 内容寻址：文件名由文本哈希决定，与顺序无关
        digest = hashlib.sha1(text.encode('utf-8')).hexdigest()[:8]
        name = f'{prefix}{digest}.mp3'
        seen[text] = name
        amap[text] = name
        jobs.append((name, text))

    # ── A1 单词本 ──
    items = json.loads((HERE / 'words.json').read_text(encoding='utf-8'))
    assert len(items) == 510, f'词条数异常: {len(items)}'
    conj = json.loads((HERE / 'conjugations.json').read_text(encoding='utf-8'))

    for i, it in enumerate(items):
        collect('w', it['w'], i)   # 单词
        collect('e', it['ex'], i)  # 例句

    ci = 0
    for verb, forms in conj.items():
        for form in forms:         # 动词 6 人称变位
            collect('c', form, ci)
            ci += 1

    # ── 现代西班牙语（第一册）──
    # 词条数据在 data_mod1.js 里（JS 字面量），用正则提取 w / ex / v 字段。
    mod1 = HERE / 'data_mod1.js'
    if mod1.exists():
        src = mod1.read_text(encoding='utf-8')
        # 按顶层花括号切分条目（条目内含 c:[[..],[..]] 这类嵌套数组，
        # 不能用 [^}]*? 匹配，否则会在嵌套处截断）
        for blob in _split_entries(src):
            w_m = re.search(r'w:"((?:[^"\\]|\\.)*)"', blob)
            if not w_m:
                continue
            w = json.loads(f'"{w_m.group(1)}"')

            # 朗读文本：句型结构等条目用 say 字段的自然读法，
            # 其余用单词本身（与前端 data-say 完全一致）
            say_m = re.search(r'say:"((?:[^"\\]|\\.)*)"', blob)
            say = json.loads(f'"{say_m.group(1)}"') if say_m else None
            collect('m', say or w, 0)     # 单词/句型结构的朗读文本

            ex_m = re.search(r'ex:"((?:[^"\\]|\\.)*)"', blob)
            if ex_m:
                ex = json.loads(f'"{ex_m.group(1)}"')
                if ex:
                    collect('m', ex, 0)   # 新词库例句

            # 动词变位
            v_m = re.search(r'v:\[([^\]]*)\]', blob)
            if v_m:
                for form in re.findall(r'"((?:[^"\\]|\\.)*)"', v_m.group(1)):
                    if form:
                        collect('m', json.loads(f'"{form}"'), 0)

    # ── 分配阶段：内容寻址命名 ──
    for text in pending:
        add(pending[text], text)

    return jobs, amap


async def synth_one(sem, text, out, skip_existing=True):
    async with sem:
        # 增量：文件已存在且大小正常则跳过
        if skip_existing and out.exists() and out.stat().st_size > 500:
            return True
        for attempt in range(4):
            try:
                await edge_tts.Communicate(text, VOICE).save(str(out))
                if out.exists() and out.stat().st_size > 500:
                    return True
            except Exception as e:
                if attempt == 3:
                    print(f'  失败: {text[:30]!r} -> {e}', flush=True)
            await asyncio.sleep(1.2 * (attempt + 1))
    return False


async def main_async(jobs, out_dir, workers, skip_existing=True):
    out_dir.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(workers)
    # 生成前统计已存在的数量（用于准确报告新增/复用）
    preexisting = sum(1 for name, _ in jobs
                       if (out_dir / name).exists() and (out_dir / name).stat().st_size > 500)
    tasks = [asyncio.create_task(synth_one(sem, text, out_dir / name, skip_existing))
             for name, text in jobs]
    ok = 0
    for name, t in zip(jobs, tasks):
        if await t:
            ok += 1
    total = sum((out_dir / name).stat().st_size for name, _ in jobs if (out_dir / name).exists())
    reused = preexisting if skip_existing else 0
    print(f'生成完成: {ok}/{len(jobs)} 成功'
          + (f'（复用 {reused} 段，新生成 {len(jobs)-reused} 段）' if skip_existing
             else '（--force 全量重建）')
          + f'，合计 {total/1024/1024:.2f} MB', flush=True)
    return ok == len(jobs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(HERE / 'audio'), help='音频输出目录')
    ap.add_argument('--workers', type=int, default=6, help='并发数')
    ap.add_argument('--force', action='store_true', help='强制重新生成全部音频')
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out)
    jobs, amap = build_jobs()
    print(f'待生成 {len(jobs)} 段音频 ({len(amap)} 个唯一文本)，音色 {VOICE}，常速', flush=True)

    ok = asyncio.run(main_async(jobs, out_dir, args.workers, not args.force))
    if not ok:
        sys.exit('有音频生成失败，请重试')

    # 映射表（JS 对象，键为原文，值为文件名）
    js = json.dumps(amap, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    (HERE / 'audio_map.js').write_text('const AUDIO_MAP=' + js + ';\n', encoding='utf-8')
    (HERE / 'speak_fn.js').write_text(SPEAK_FN, encoding='utf-8')
    print(f'audio_map.js ({len(amap)} 项) / speak_fn.js 已写入 {HERE}', flush=True)


if __name__ == '__main__':
    main()
