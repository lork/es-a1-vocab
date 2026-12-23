# -*- coding: utf-8 -*-
"""
动词变位权威核对器。

数据源：GitHub 上两个独立的西语变位数据集
  1. iamsashapopov/Spanish_verbs_app → verbs.json（585 动词，含自反代词）
  2. realrentao/verbos-espanol → gen_spanish.py（内嵌变位引擎 + 614 动词表）

用法：
  python3 scripts/verify_conjugations.py            # 全量核对
  python3 scripts/verify_conjugations.py --fix      # 用权威源修正不匹配的条目
"""

import argparse
import json
import pathlib
import re
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
APP = HERE.parent

REF_JSON = HERE / "_ref_verbs.json"
REF_GEN = HERE / "_ref_gen_spanish.py"

URLS = {
    "verbs.json":
        "https://raw.githubusercontent.com/iamsashapopov/Spanish_verbs_app/main/verbs.json",
    "gen_spanish.py":
        "https://raw.githubusercontent.com/realrentao/verbos-espanol/main/gen_spanish.py",
}

UA = {"User-Agent": "es-a1-vocab/1.0 (educational; conjugation verification)"}


def fetch(name):
    """下载参考数据（已存在则复用）。"""
    dest = HERE / ("_ref_" + name)
    if dest.exists():
        return dest
    print(f"  下载 {name} ...", flush=True)
    req = urllib.request.Request(URLS[name], headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        dest.write_bytes(r.read())
    return dest


def load_ref_json():
    p = fetch("verbs.json")
    return json.loads(p.read_text(encoding="utf-8"))


def load_merged_ref():
    """优先使用双源合并表（fetch_ref_conjugations.py 产出）。"""
    merged = HERE / "_ref_conjugations.json"
    if merged.exists():
        data = json.loads(merged.read_text(encoding="utf-8"))
        return data.get("conj", {}), data.get("sources", {}), data.get("conflicts", {})
    return {}, {}, {}


def load_ref_gen():
    """从 gen_spanish.py 里提取变位引擎与动词表。"""
    p = fetch("gen_spanish.py")
    src = p.read_text(encoding="utf-8")
    ns = {}
    # 只执行到 VERBOS 定义之前的部分，取出 MODELS / VERBOS 等数据结构
    m = re.search(r"^VERBS\s*=", src, re.M)
    if m:
        try:
            exec(src[: m.start()], ns)
        except Exception:
            pass
    return src, ns


def collect_targets():
    """收集项目里所有动词变位数据。"""
    out = {}

    # A1 词库：scripts/conjugations.json
    cj = HERE / "conjugations.json"
    if cj.exists():
        for verb, forms in json.loads(cj.read_text(encoding="utf-8")).items():
            out[("a1", verb)] = forms

    # 新词库：scripts/data_mod1.js 里的 v 字段
    dj = HERE / "data_mod1.js"
    if dj.exists():
        src = dj.read_text(encoding="utf-8")
        for m in re.finditer(r'w:"((?:[^"\\]|\\.)*)"[^}]*?v:\[([^\]]*)\]', src):
            verb = json.loads(f'"{m.group(1)}"')
            forms = [json.loads(f'"{x}"') for x in
                     re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(2))]
            out[("mod1", verb)] = forms

    # HTML 内联词条里的 v 字段（权威副本）
    html = APP / "西班牙语A1单词本.html"
    if html.exists():
        h = html.read_text(encoding="utf-8")
        for m in re.finditer(r'w:"((?:[^"\\]|\\.)*)"[^}]*?v:\[([^\]]*)\]', h):
            verb = json.loads(f'"{m.group(1)}"')
            forms = [json.loads(f'"{x}"') for x in
                     re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(2))]
            out[("html", verb)] = forms

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true", help="用权威源修正不匹配的条目")
    args = ap.parse_args()

    print("== 加载权威参考源 ==")
    ref, src_map, conflicts = load_merged_ref()
    print(f"  合并表覆盖 {len(ref)} 个动词")
    dbl = sum(1 for v in src_map.values() if len(v) == 2)
    print(f"  双源确认 {dbl} 个，单源 {len(ref) - dbl} 个")
    if conflicts:
        print(f"  两源冲突 {len(conflicts)} 个（以 verbs.json 静态表为准）")

    print("\n== 收集项目变位数据 ==")
    targets = collect_targets()
    verbs_all = sorted({v for _, v in targets})
    print(f"  目标动词 {len(verbs_all)} 个，来源条目 {len(targets)} 处")

    # 逐动词比对
    print("\n== 逐条核对 ==")
    ok, mismatch, norefs = [], [], []
    for verb in verbs_all:
        forms = None
        for src in ("a1", "mod1", "html"):
            key = (src, verb)
            if key in targets:
                forms = targets[key]
                break
        if not forms:
            continue

        ref_forms = ref.get(verb)
        if not ref_forms:
            norefs.append(verb)
            continue
        nsrc = len(src_map.get(verb, []))

        if list(forms) == list(ref_forms):
            ok.append((verb, nsrc))
        else:
            mismatch.append((verb, list(forms), list(ref_forms), nsrc))

    ok2 = sum(1 for _, n in ok if n == 2)
    print(f"  ✓ 与权威源一致：{len(ok)}（其中双源确认 {ok2}）")
    print(f"  ✗ 不一致：{len(mismatch)}")
    print(f"  ?  参考源未收录：{len(norefs)}")

    if mismatch:
        print("\n== 不一致明细 ==")
        for verb, mine, theirs, nsrc in mismatch:
            tag = "双源确认" if nsrc == 2 else "单源"
            print(f"  ✗ {verb}  [{tag}]")
            print(f"      本项目: {mine}")
            print(f"      权威源: {theirs}")

    if norefs:
        print("\n== 参考源未收录（需人工核对）==")
        print("  " + ", ".join(norefs))

    # 三个来源之间是否一致
    print("\n== 内部一致性（a1 / mod1 / html 三处）==")
    conflicts = []
    for verb in verbs_all:
        vals = {}
        for src in ("a1", "mod1", "html"):
            if (src, verb) in targets:
                vals[src] = tuple(targets[(src, verb)])
        if len(set(vals.values())) > 1:
            conflicts.append((verb, vals))
    if conflicts:
        for verb, vals in conflicts:
            print(f"  ✗ {verb}: " + " | ".join(f"{k}={list(v)}" for k, v in vals.items()))
    else:
        print("  ✓ 三处数据完全一致")

    if args.fix and mismatch:
        print("\n== 用权威源修正 ==")
        fixed = 0
        cj_path = HERE / "conjugations.json"
        cj = json.loads(cj_path.read_text(encoding="utf-8"))
        for verb, mine, theirs, _n in mismatch:
            if verb in cj:
                cj[verb] = theirs
                fixed += 1
        cj_path.write_text(json.dumps(cj, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  已修正 conjugations.json 中 {fixed} 个动词")

    return 0 if not mismatch else 1


if __name__ == "__main__":
    sys.exit(main())
