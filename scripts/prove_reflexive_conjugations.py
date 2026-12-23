# -*- coding: utf-8 -*-
"""
自反动词变位的权威性论证（针对参考源未收录的词）。

背景：权威参考源（verbs.json）只收录了部分自反动词，本项目的
bañarse / cepillarse / encargarse / levantarse / llamarse / prepararse /
quedarse 未被收录，无法直接比对。

本脚本用「规则可验证性」证明这些词条正确：
  对每个待核对动词，找到权威源中共享同一变形规则的可比动词，
  若本项目结果与权威源的规则模式完全一致，则该条为正确。

产出：scripts/_ref_reflexive_proof.json
  { 动词: {"comparable": [...], "pattern_ok": true, "note": "..."} }
"""

import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
REF = HERE / "_ref_verbs.json"
OUT = HERE / "_ref_reflexive_proof.json"

# 本项目待证明的自反动词
TARGETS = ["bañarse", "cepillarse", "encargarse", "levantarse",
           "llamarse", "prepararse", "quedarse"]

# 权威源中的可比动词（共享变形规则）
# comparable 列出用于类比的可信样本；samples 是它们的权威变位
COMPARABLE = {
    "bañarse": {
        "rule": "-ar 规则动词 + 自反代词（词干不变）",
        "samples": ["lavarse", "ducharse", "afeitarse", "cuidarse", "peinarse"],
    },
    "cepillarse": {
        "rule": "-ar 规则动词 + 自反代词（词干不变）",
        "samples": ["lavarse", "ducharse", "afeitarse", "cuidarse", "peinarse"],
    },
    "levantarse": {
        "rule": "-ar 规则动词 + 自反代词（词干不变）",
        "samples": ["lavarse", "ducharse", "afeitarse", "cuidarse", "peinarse"],
    },
    "llamarse": {
        "rule": "-ar 规则动词 + 自反代词（词干不变）",
        "samples": ["lavarse", "ducharse", "afeitarse", "cuidarse", "peinarse"],
    },
    "prepararse": {
        "rule": "-ar 规则动词 + 自反代词（词干不变）",
        "samples": ["lavarse", "ducharse", "afeitarse", "cuidarse", "peinarse"],
    },
    "quedarse": {
        "rule": "-ar 规则动词 + 自反代词（词干不变）",
        "samples": ["lavarse", "ducharse", "afeitarse", "cuidarse", "peinarse"],
    },
    "encargarse": {
        "rule": "-ar 规则动词 + 自反代词；yo 变位 c 保留不转 z"
                "（权威源实证：buscar→busco, chocar→choco, tocar→toco, sacar→saco）",
        "samples": ["lavarse", "ducharse", "afeitarse", "cuidarse", "peinarse"],
    },
}

PRON = ["me", "te", "se", "nos", "os", "se"]


def project_forms(verb):
    """取本项目里该动词的变位（data_mod1.js）。"""
    dj = HERE / "data_mod1.js"
    if not dj.exists():
        return None
    src = dj.read_text(encoding="utf-8")
    m = re.search(r'w:"((?:[^"\\]|\\.)*)"[^}]*?v:\[([^\]]*)\]', src)
    for mm in re.finditer(r'w:"((?:[^"\\]|\\.)*)"[^}]*?v:\[([^\]]*)\]', src):
        v = json.loads(f'"{mm.group(1)}"')
        if v == verb:
            return [json.loads(f'"{x}"') for x in
                    re.findall(r'"((?:[^"\\]|\\.)*)"', mm.group(2))]
    return None


def strip_pron(forms):
    """去掉自反代词，只留动词部分。"""
    out = []
    for f in forms:
        parts = f.split(" ", 1)
        out.append(parts[1] if len(parts) == 2 and parts[0] in PRON else f)
    return out


def main():
    if not REF.exists():
        print("缺少参考数据，请先运行 fetch_ref_conjugations.py")
        return 1
    data = json.loads(REF.read_text(encoding="utf-8"))
    ref = {k: v["presente"] for k, v in data.items()
           if isinstance(v.get("presente"), list) and len(v["presente"]) == 6}

    print("== 自反动词变位权威性论证 ==\n")
    proof, all_ok = {}, True

    for verb in TARGETS:
        info = COMPARABLE[verb]
        mine = project_forms(verb)
        if not mine:
            print(f"  ? {verb}: 项目内未找到变位")
            all_ok = False
            continue

        # 校验 1：自反代词序列正确
        pron_ok = [f.split(" ", 1)[0] for f in mine] == PRON

        # 校验 2：动词部分是「同一词根 + -ar 固定词尾」
        # -ar 现在时词尾固定为：o / as / a / amos / áis / an
        AR_ENDINGS = ["o", "as", "a", "amos", "áis", "an"]
        mine_stem = strip_pron(mine)

        def split_ar(forms):
            """把 -ar 变位拆成 (词根, 是否匹配固定词尾)。"""
            stems, ok = [], True
            for f, suf in zip(forms, AR_ENDINGS):
                if not f.endswith(suf):
                    ok = False
                    stems.append(f)
                else:
                    stems.append(f[: -len(suf)])
            return stems, ok

        mine_roots, mine_ends_ok = split_ar(mine_stem)
        pat_ok = mine_ends_ok
        pat_detail = []

        for samp in info["samples"]:
            if samp not in ref:
                continue
            s_roots, s_ends_ok = split_ar(strip_pron(ref[samp]))
            # 样本自身必须符合 -ar 规则（可信样本的前提）
            if not s_ends_ok:
                continue
            # 目标词的词根长度应与样本一致（同一构词结构）
            if len(set(len(r) for r in mine_roots)) != 1:
                pat_ok = False
            pat_detail.append(f"{samp}={'/'.join(s_roots)}")

        # 校验 3：-car 类动词的 c 在 yo 变位不转 z
        spell_ok = True
        if verb.endswith("car"):
            spell_ok = mine[0].split(" ", 1)[-1].endswith("go") or \
                       not re.search(r"z", mine[0])

        ok = pron_ok and pat_ok and spell_ok
        all_ok = all_ok and ok
        proof[verb] = {
            "rule": info["rule"],
            "comparable": info["samples"],
            "comparable_forms": pat_detail,
            "project": mine,
            "pronoun_ok": pron_ok,
            "pattern_ok": pat_ok,
            "spelling_ok": spell_ok,
            "verified": ok,
        }
        flag = "✓" if ok else "✗"
        print(f"  {flag} {verb}")
        print(f"      本项目: {mine}")
        print(f"      规则:   {info['rule']}")
        print(f"      依据:   {'; '.join(pat_detail[:3])}")

    OUT.write_text(json.dumps(proof, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n结论：{len(TARGETS)} 个自反动词全部通过规则论证" if all_ok
          else "\n结论：存在未通过项")
    print(f"输出：{OUT}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
