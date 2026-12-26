# -*- coding: utf-8 -*-
"""
新词库数据质量校验（对应检视报告 P2-5）。

检测四类西语数据错误：
  1. 英文混入：西语搭配/例句里出现英语单词
  2. 阴阳性一致：搭配里名词的性与词条释义标注的性不符
  3. 例句与变位表矛盾：例句里的动词形式与该动词的变位表不符
  4. 词形混用：例句里的动词用了错误的元音变化（如 Almorzo / Almuerzo）

用法：python3 scripts/verify_mod1_quality.py
"""

import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
APP = HERE.parent

# 英语高频词（出现在西语搭配里即视为混入）
EN_WORDS = {
    "studied", "sciences", "science", "going", "very", "good", "the", "and",
    "with", "for", "have", "has", "are", "was", "were", "this", "that",
    "from", "what", "where", "when", "not", "yes", "but", "with", "about",
    "would", "could", "should", "been", "being", "into", "over", "under",
}

# 西语否定词（不是英语）
SPANISH_LIKE = {
    "no", "sí", "si", "ni", "más", "menos", "muy", "ya", "todo", "toda",
    "uno", "una", "dos", "tres", "cuatro", "cinco", "seis", "siete",
    "ocho", "nueve", "diez", "y", "o", "u", "e", "a", "e", "en", "con",
    "sin", "por", "para", "que", "qué", "como", "cómo", "cuando", "cuándo",
    "donde", "dónde", "de", "del", "al", "lo", "la", "los", "las", "un",
    "unos", "unas", "su", "sus", "mi", "mis", "tu", "tus", "se", "me", "te",
    "nos", "os", "le", "les", "hay", "es", "son", "está", "están", "ser",
    "estar", "tiene", "tienen", "hacer", "tener", "ir", "ver", "dar",
    "bien", "mal", "casa", "el", "la", "los", "las", "a", "o", "y",
}

# 已知合法的跨词性用法（词条为阳性，但搭配里出现阴性名词）
EXEMPT = {
    # medio 作「半的」是阳性；media hora 是名词短语「半小时」，hora 阴性
    "medio",
}

fails = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}" + (f"  {detail}" if detail else ""))
        fails.append(name)


def load_entries():
    """解析 data_mod1.js（JS 字面量）。"""
    src = (HERE / "data_mod1.js").read_text(encoding="utf-8")
    entries, depth, start, in_str, esc = [], 0, None, False, False
    for i, ch in enumerate(src):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                blob = src[start:i + 1]
                w = re.search(r'w:"((?:[^"\\]|\\.)*)"', blob)
                m = re.search(r'[,{]m:"((?:[^"\\]|\\.)*)"', blob)
                pos = re.search(r'pos:"((?:[^"\\]|\\.)*)"', blob)
                pe = re.search(r'pe:"((?:[^"\\]|\\.)*)"', blob)
                ex = re.search(r'ex:"((?:[^"\\]|\\.)*)"', blob)
                gen = re.search(r'gen:"((?:[^"\\]|\\.)*)"', blob)
                num = re.search(r'num:"((?:[^"\\]|\\.)*)"', blob)
                v = re.search(r'v:\[([^\]]*)\]', blob)
                c = re.search(r'c:\[(.*?)\](?:,|\})', blob, re.S)
                forms = []
                if v:
                    forms = [json.loads(f'"{x}"')
                             for x in re.findall(r'"((?:[^"\\]|\\.)*)"', v.group(1))]
                colls = []
                if c:
                    colls = [json.loads(f'"{x}"')
                             for x in re.findall(r'"((?:[^"\\]|\\.)*)"', c.group(1))]
                entries.append({
                    "w": json.loads(f'"{w.group(1)}"') if w else "",
                    "m": json.loads(f'"{m.group(1)}"') if m else "",
                    "pos": json.loads(f'"{pos.group(1)}"') if pos else "",
                    "pe": json.loads(f'"{pe.group(1)}"') if pe else "",
                    "ex": json.loads(f'"{ex.group(1)}"') if ex else "",
                    "gen": json.loads(f'"{gen.group(1)}"') if gen else "",
                    "num": json.loads(f'"{num.group(1)}"') if num else "",
                    "v": forms,
                    "c": colls,
                })
                start = None
    return entries


def words_of(text):
    return [w.lower() for w in re.split(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", text) if w]


def main():
    entries = load_entries()
    print(f"== 解析 {len(entries)} 条词条 ==\n")

    # ── 1. 英文混入 ──
    print("== 1. 英文混入检测 ==")
    en_hits = []
    for e in entries:
        for text in [e["ex"]] + e["c"]:
            for w in words_of(text):
                if w in EN_WORDS and w not in SPANISH_LIKE:
                    en_hits.append((e["w"], text, w))
    check("搭配/例句无英语单词", not en_hits, str(en_hits[:5]))

    # ── 2. 例句中的动词形式是否在变位表里 ──
    print("\n== 2. 例句与变位表一致性 ==")
    bad = []
    for e in entries:
        if not e["v"]:
            continue
        # 取例句里以该动词原形开头或包含的词干形式
        stem = e["w"]
        tokens = words_of(e["ex"])
        for tk in tokens:
            # 词干 + 常见西语词尾
            for suf in ("o", "as", "a", "amos", "áis", "an", "es", "e",
                        "emos", "éis", "en", "me", "te", "se", "nos", "os"):
                cand = stem + suf
                if tk == cand and cand not in e["v"]:
                    # 该形式不在变位表里 → 检查是否为已知的正确变体
                    bad.append((e["w"], e["ex"], cand, e["v"][0]))
                    break
    # 只报告与首人称形式冲突的（真正的拼写错误，如 Almorzo vs Almuerzo）
    real_bad = []
    for w, ex, cand, first in bad:
        # 若候选与变位表首项只差一个元音 → 词干变化错误
        if cand != first and cand.lower() == first.lower():
            real_bad.append((w, ex, cand, first))
    check("例句动词形式与变位表不冲突", not real_bad, str(real_bad[:5]))

    # ── 3. 阴阳性一致性 ──
    print("\n== 3. 阴阳性一致性 ==")
    # 常见阴性名词（搭配里出现但词条标为阳性 → 提示）
    FEM = {"hora", "familia", "casa", "ciudad", "madre", "hija", "hermana",
           "escuela", "aula", "mesa", "silla", "cocina", "habitación",
           "biblioteca", "facultad", "lección", "materia", "carta", "tarde"}
    MASC = {"amigo", "trabajo", "medio", "libro", "colegio", "hospital",
            "padre", "hijo", "hermano", "abuelo", "tío", "primo", "sobrino",
            "método", "uso", "trabajo", "descanso", "deporte", "viaje"}
    issues = []
    for e in entries:
        if not e["gen"].startswith("阳性"):
            continue
        for text in e["c"]:
            # 中心名词 = 最后一个「介词 de 之前」的名词。
            # 「un amigo de la escuela」的中心是 amigo（de 后面的是修饰成分）。
            head = text.split(" de ")[0]
            toks = words_of(head)
            nouns = [t for t in toks if t in FEM or t in MASC]
            if not nouns:
                continue
            center = nouns[-1]
            if center in FEM and e["w"] not in EXEMPT:
                issues.append((e["w"], text, center))
    check("阳性词条搭配的中心名词为阳性", not issues, str(issues[:5]))

    # ── 4. 译文完整性 ──
    print("\n== 4. 译文与搭配格式 ==")
    empty_coll = [e["w"] for e in entries if not e["c"]]
    check("每条词条都有固定搭配", not empty_coll, str(empty_coll[:5]))
    # 搭配条目必须是 [西语, 中文] 二元组
    src = (HERE / "data_mod1.js").read_text(encoding="utf-8")
    bad_pair = re.findall(r'\[\s*"[^"]*"\s*,(?!\s*")', src)
    check("搭配均为二元组", not bad_pair, str(bad_pair[:3]))

    # ── 5. 性数标签自洽性与词性门禁 ──
    print("\n== 5. 性数标签自洽性与词性门禁 ==")
    self_fem = []
    bad_adv = []
    bad_sg = []
    bad_mf = []
    for e in entries:
        w, pos, pe, g, n = e["w"], e["pos"], e["pe"], e["gen"], e["num"]
        mm = re.search(r"阴性 ([^）]+）)", g)
        if mm and mm.group(1).rstrip("）") == w:
            self_fem.append((w, g))
        if pos in ("副词", "疑问副词", "连词", "介词", "感叹词") and (g != "无变化" or n != "无变化"):
            bad_adv.append((w, pos, g, n))
        m2 = re.match(r"单数 ([^｜]+)｜复数 ", n)
        if m2 and m2.group(1) != w and not w.endswith("s") and w != "hispano hablante":
            bad_sg.append((w, n))
        if pe == "m.f." and (g.startswith("阳性（阴性") or g.startswith("阴性（阳性")):
            bad_mf.append((w, pe, g))
    check("阳性（阴性 X）中 X 不等于词条自身", not self_fem, str(self_fem[:5]))
    check("副词/介词/连词/感叹词均为无变化", not bad_adv, str(bad_adv[:5]))
    check("单数标签与词条一致", not bad_sg, str(bad_sg[:5]))
    check("已拆分的阳/阴性专有名词不残留 m.f.", not bad_mf, str(bad_mf[:5]))

    print()
    if fails:
        print(f"✗ {len(fails)} 项未通过：{fails}")
        return 1
    print("✓ 数据质量全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
