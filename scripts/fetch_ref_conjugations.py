# -*- coding: utf-8 -*-
"""
从两个独立的西语变位数据集导出「现在时陈述式六人称」权威表。

源 1：iamsashapopov/Spanish_verbs_app → verbs.json（静态表，含自反代词）
源 2：realrentao/verbos-espanol → gen_spanish.py（JS 变位引擎 + 614 动词表）

输出：scripts/_ref_conjugations.json
  { 动词: [6 个形式], "_sources": {"动词": ["json","js"]} }

用法：python3 scripts/fetch_ref_conjugations.py
"""

import json
import pathlib
import re
import subprocess
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "_ref_conjugations.json"

URL_VERBS = ("https://raw.githubusercontent.com/iamsashapopov/"
             "Spanish_verbs_app/main/verbs.json")
URL_GEN = ("https://raw.githubusercontent.com/realrentao/"
           "verbos-espanol/main/gen_spanish.py")

UA = {"User-Agent": "es-a1-vocab/1.0 (educational; conjugation verification)"}


def _download(url, dest):
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    print(f"  下载 {url.rsplit('/', 1)[-1]} ...", flush=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        dest.write_bytes(r.read())
    return dest


def from_verbs_json():
    """源 1：静态表。"""
    p = _download(URL_VERBS, HERE / "_ref_verbs.json")
    data = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    for verb, info in data.items():
        pres = info.get("presente")
        if isinstance(pres, list) and len(pres) == 6:
            out[verb] = pres
    return out


def from_gen_spanish():
    """源 2：跑它自带的 JS 引擎算出现变位。"""
    p = _download(URL_GEN, HERE / "_ref_gen_spanish.py")
    src = p.read_text(encoding="utf-8")

    # 提取 ENGINE_JS
    i = src.index('ENGINE_JS = r"""')
    j = src.index('"""', i + 14)
    engine = src[i + 14:j]

    # 提取 VERBOS 表（用 exec 执行 Python 部分拿到 FINAL）
    ns = {"__file__": str(HERE / "_ref_gen_spanish.py"), "__name__": "__main__"}
    m = re.search(r"^VERBS\s*=\s*FINAL", src, re.M)
    if not m:
        return {}, ""
    try:
        exec(src[: m.start()], ns)
    except Exception as e:
        print(f"  [警告] gen_spanish.py 执行失败: {e}", file=sys.stderr)
        return {}, engine

    verbs = ns.get("FINAL") or ns.get("VERBS") or []
    # Python 端元组结构（见 V()）：(i, 中文, ch, pp, b, x)
    # JS 引擎字段：i=原形 b=基础动词 x=前缀 ch=词干变化 p=过去分词
    vlist = []
    for v in verbs:
        if not isinstance(v, (list, tuple)) or not v:
            continue
        item = {"i": v[0]}
        if len(v) > 2 and v[2]:
            item["ch"] = v[2]
        if len(v) > 3 and v[3]:
            item["p"] = v[3]
        if len(v) > 4 and v[4]:
            item["b"] = v[4]
        if len(v) > 5 and v[5]:
            item["x"] = v[5]
        vlist.append(item)

    # 组装 node 脚本
    # HABER / MODELS 定义在 Python 侧，需注入 JS
    haber_js = json.dumps(ns.get("HABER", {}), ensure_ascii=False)
    models_js = json.dumps(ns.get("MODELS", {}), ensure_ascii=False)
    node_js = engine + "\n" + (
        "var HABER = " + haber_js + ";\n"
        "var MODELS = " + models_js + ";\n"
        "const VERBS = " + json.dumps(vlist, ensure_ascii=False) + ";\n"
        "const out = {};\n"
        "for (const v of VERBS) {\n"
        "  try {\n"
        "    const full = buildFull(v);\n"
        "    if (full && full.ind_pres && full.ind_pres.length === 6) out[v.i] = full.ind_pres;\n"
        "  } catch (e) {}\n"
        "}\n"
        "process.stdout.write(JSON.stringify(out));\n"
    )
    tmp = HERE / "_ref_engine_run.js"
    tmp.write_text(node_js, encoding="utf-8")
    r = subprocess.run(["node", str(tmp)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"  [警告] node 执行失败: {r.stderr[:200]}", file=sys.stderr)
        return {}, engine
    return json.loads(r.stdout), engine


def main():
    print("== 源 1：verbs.json（静态表）==")
    s1 = from_verbs_json()
    print(f"  提取 {len(s1)} 个动词的现在时变位")

    print("== 源 2：gen_spanish.py（JS 引擎计算）==")
    s2, _ = from_gen_spanish()
    print(f"  计算 {len(s2)} 个动词的现在时变位")

    # 合并：两源一致才算「双源确认」
    merged, sources, conflict = {}, {}, []
    for verb in set(s1) | set(s2):
        in1, in2 = verb in s1, verb in s2
        if in1 and in2:
            if list(s1[verb]) == list(s2[verb]):
                merged[verb] = s1[verb]
                sources[verb] = ["verbs.json", "gen_spanish.js"]
            else:
                conflict.append((verb, s1[verb], s2[verb]))
        elif in1:
            merged[verb] = s1[verb]
            sources[verb] = ["verbs.json"]
        else:
            merged[verb] = s2[verb]
            sources[verb] = ["gen_spanish.js"]

    print(f"\n== 合并结果 ==")
    print(f"  覆盖 {len(merged)} 个动词")
    dbl = sum(1 for v in sources.values() if len(v) == 2)
    print(f"  双源确认 {dbl} 个，单源 {len(merged) - dbl} 个")
    if conflict:
        print(f"  ! 两源冲突 {len(conflict)} 个：")
        for verb, a, b in conflict[:10]:
            print(f"    {verb}: json={a}  js={b}")

    payload = {"conj": merged, "sources": sources,
               "conflicts": {v: {"json": a, "js": b} for v, a, b in conflict}}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n输出：{OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
