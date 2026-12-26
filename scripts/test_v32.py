# -*- coding: utf-8 -*-
"""
v3.2 核心逻辑自测。

覆盖：
1. 变位引擎（规则动词 / 不规则 / 自反 / 正字法）
2. 词库数据完整性（字段齐全、干扰项数量、变位表长度）
3. 音标生成器（重音规则）
4. HTML 结构（配平、关键断言）

用法：python3 scripts/test_v32.py
"""

import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
APP = HERE.parent
sys.path.insert(0, str(HERE))

fails = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}  {detail}")
        fails.append(name)


# ══════════════════════════════════════════════════════════
print("== 1. 变位引擎 ==")
from conj_engine import conjugate, is_reflexive  # noqa: E402

CASES = {
    "hablar": ["hablo", "hablas", "habla", "hablamos", "habláis", "hablan"],
    "comer": ["como", "comes", "come", "comemos", "coméis", "comen"],
    "vivir": ["vivo", "vives", "vive", "vivimos", "vivís", "viven"],
    "conocer": ["conozco", "conoces", "conoce", "conocemos", "conocéis", "conocen"],
    "empezar": ["empiezo", "empiezas", "empieza", "empezamos", "empezáis", "empiezan"],
    "almorzar": ["almuerzo", "almuerzas", "almuerza", "almorzamos", "almorzáis", "almuerzan"],
    "leer": ["leo", "lees", "lee", "leemos", "leéis", "leen"],
    "ser": ["soy", "eres", "es", "somos", "sois", "son"],
    "estar": ["estoy", "estás", "está", "estamos", "estáis", "están"],
    "ir": ["voy", "vas", "va", "vamos", "vais", "van"],
    "tener": ["tengo", "tienes", "tiene", "tenemos", "tenéis", "tienen"],
    "hacer": ["hago", "haces", "hace", "hacemos", "hacéis", "hacen"],
    "decir": ["digo", "dices", "dice", "decimos", "decís", "dicen"],
    "saber": ["sé", "sabes", "sabe", "sabemos", "sabéis", "saben"],
    "venir": ["vengo", "vienes", "viene", "venimos", "venís", "vienen"],
    "salir": ["salgo", "sales", "sale", "salimos", "salís", "salen"],
    "haber": ["he", "has", "ha", "hemos", "habéis", "han"],
    "llamarse": ["me llamo", "te llamas", "se llama", "nos llamamos", "os llamáis", "se llaman"],
    "parecer": ["parezco", "pareces", "parece", "parecemos", "parecéis", "parecen"],
    "suponer": ["supongo", "supones", "supone", "suponemos", "suponéis", "suponen"],
    # 正字法变位边界（检视报告 P1-5）
    "convertir": ["convierto", "conviertes", "convierte", "convertimos", "convertís", "convierten"],
    "cruzar": ["cruzo", "cruzas", "cruza", "cruzamos", "cruzáis", "cruzan"],
    "vencer": ["venzo", "vences", "vence", "vencemos", "vencéis", "vencen"],
    "buscar": ["busco", "buscas", "busca", "buscamos", "buscáis", "buscan"],
    "encargar": ["encargo", "encargas", "encarga", "encargamos", "encargáis", "encargan"],
    "empezar": ["empiezo", "empiezas", "empieza", "empezamos", "empezáis", "empiezan"],
    "almorzar": ["almuerzo", "almuerzas", "almuerza", "almorzamos", "almorzáis", "almuerzan"],
    "organizar": ["organizo", "organizas", "organiza", "organizamos", "organizáis", "organizan"],
    "leer": ["leo", "lees", "lee", "leemos", "leéis", "leen"],
    "enviar": ["envío", "envías", "envía", "enviamos", "enviáis", "envían"],
    "sentir": ["siento", "sientes", "siente", "sentimos", "sentís", "sienten"],
    "elegir": ["elijo", "eliges", "elige", "elegimos", "elegís", "eligen"],
    "seguir": ["sigo", "sigues", "sigue", "seguimos", "seguís", "siguen"],
    "llegar": ["llego", "llegas", "llega", "llegamos", "llegáis", "llegan"],
    "encontrar": ["encuentro", "encuentras", "encuentra", "encontramos", "encontráis", "encuentran"],
    "acostarse": ["me acuesto", "te acuestas", "se acuesta", "nos acostamos", "os acostáis", "se acuestan"],
    "quedarse": ["me quedo", "te quedas", "se queda", "nos quedamos", "os quedáis", "se quedan"],
    "prepararse": ["me preparo", "te preparas", "se prepara", "nos preparamos", "os preparáis", "se preparan"],
    "bañarse": ["me baño", "te bañas", "se baña", "nos bañamos", "os bañáis", "se bañan"],
    "cepillarse": ["me cepillo", "te cepillas", "se cepilla", "nos cepillamos", "os cepilláis", "se cepillan"],
    "peinarse": ["me peino", "te peinas", "se peina", "nos peinamos", "os peináis", "se peinan"],
    "levantarse": ["me levanto", "te levantas", "se levanta", "nos levantamos", "os levantáis", "se levantan"],
    "encargarse": ["me encargo", "te encargas", "se encarga", "nos encargamos", "os encargáis", "se encargan"],
}
for verb, expect in CASES.items():
    got = conjugate(verb)
    check(f"变位 {verb}", got == expect, f"期望 {expect} 实际 {got}")

check("自反识别 llamarse", is_reflexive("llamarse"))
check("自反识别 hablar 非自反", not is_reflexive("hablar"))
check("自反识别 acostarse", is_reflexive("acostarse"))

# ══════════════════════════════════════════════════════════
print("\n== 2. 词库数据完整性 ==")
mod1_js = HERE / "data_mod1.js"
if mod1_js.exists():
    # 解析 JS 字面量：键无引号，字符串值有引号
    _txt = mod1_js.read_text(encoding="utf-8")
    _entries = re.findall(r'\{g:"[^"]*",w:"(?:[^"\\]|\\.)*".*?\},', _txt, re.S)

    def _f(blob, key):
        m = re.search(key + r':"((?:[^"\\]|\\.)*)"', blob)
        return json.loads('"' + m.group(1) + '"') if m else None

    def _arr(blob, key):
        m = re.search(key + r':\[([^\]]*)\]', blob)
        if not m:
            return []
        return [json.loads('"' + x + '"')
                for x in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))]

    _d_lists = {}   # 词条 → 干扰项列表（供断言用）
    _m_map = {}     # 词条 → 释义

    rows = []
    for blob in _entries:
        _w = _f(blob, "w")
        _d_lists[_w] = _arr(blob, "d")
        _m_map[_w] = _f(blob, "m")
        rows.append([
            _f(blob, "w"), _f(blob, "m"),
            len(_arr(blob, "d")), len(_arr(blob, "c")),
            len(_arr(blob, "v")), _f(blob, "k") or "", _f(blob, "base") or "",
            len(_arr(blob, "p")), _f(blob, "gen") or "", _f(blob, "num") or "",
            _f(blob, "pron") or "", _f(blob, "ex") or "", _f(blob, "ez") or "",
            _f(blob, "pe") or "",
        ])

    check("解析到 303 条", len(rows) == 303, f"实际 {len(rows)}")
    if rows:
        check("释义非空", all(r[1] for r in rows))
        # v3.2.1：干扰项不得包含正确答案，且三个互不相同
        bad_d = [w for w, dl in _d_lists.items() if dl and _m_map.get(w) in dl]
        check("干扰项不含正确答案", not bad_d, str(bad_d[:5]))
        dup_d = [w for w, dl in _d_lists.items() if len(set(dl)) != len(dl)]
        check("干扰项互不重复", not dup_d, str(dup_d[:5]))
        # v3.2.1：pe 字段不得缺失（否则卡片显示 undefined）
        no_pe = [r[0] for r in rows if not r[13]]
        check("词性缩写 pe 均已填写", not no_pe, str(no_pe[:8]))
        check("干扰项均 3 个", all(r[2] == 3 for r in rows),
              str([r[0] for r in rows if r[2] != 3][:5]))
        check("搭配均 >=1 条", all(r[3] >= 1 for r in rows),
              str([r[0] for r in rows if r[3] < 1][:5]))
        check("例句非空", all(r[11] for r in rows))
        check("例句译文非空", all(r[12] for r in rows))
        check("音标非空", all(r[10] for r in rows))
        check("性标签非空", all(r[8] for r in rows))
        check("数标签非空", all(r[9] for r in rows))
        verbs = [r for r in rows if r[4] == 6]
        check("动词变位表均 6 人称", len(verbs) == 43, f"实际 {len(verbs)}")
        forms = [r for r in rows if r[5] == "form"]
        check("变位形式均带 base", all(r[6] for r in forms), str([r[0] for r in forms if not r[6]]))
        check("变位形式 8 条", len(forms) == 8, f"实际 {len(forms)}")
        structs = [r for r in rows if r[5] == "struct"]
        check("句型结构均带解析", all(r[7] for r in structs))
        check("句型结构 5 条", len(structs) == 5, f"实际 {len(structs)}")
        names = ["Ana", "Paco", "Susana", "Tomás", "Manolo", "Elena", "Mario",
                 "Carmen", "Fernando", "Carlos", "Ramírez", "Víctor", "Pablo",
                 "Pilar", "Juan", "José", "Yolanda"]
        ws = {r[0] for r in rows}
        check("17 个人名已剔除", not any(n in ws for n in names),
              str([n for n in names if n in ws]))
else:
    check("data_mod1.js 存在", False)


print("\n== 3. 音标生成器 ==")
from pron_gen import make_pron  # noqa: E402

PRON_CASES = {
    "hola": "HO-la", "amigo": "a-MI-go", "hablar": "ha-BLAR",
    "conocer": "co-no-CER", "escuela": "es-CUE-la", "madre": "MA-dre",
    "trabajar": "tra-ba-JAR", "universidad": "u-ni-ver-si-DAD",
    "profesor": "pro-fe-SOR", "estudiante": "es-tu-DIAN-te",
}
for w, expect in PRON_CASES.items():
    got = make_pron(w)
    check(f"音标 {w}", got == expect, f"期望 {expect} 实际 {got}")

# ══════════════════════════════════════════════════════════
print("\n== 4. HTML 结构 ==")
html_path = APP / "西班牙语A1单词本.html"
if html_path.exists():
    h = html_path.read_text(encoding="utf-8")
    check("div 配平", h.count("<div") == h.count("</div>"))
    check("button 配平", h.count("<button") == h.count("</button>"))
    check("script 配平", h.count("<script") == h.count("</script>"))
    _i = h.index("const DATA_A1 = [")
    _j = h.index("const DATA_MOD1 = [")
    check("A1 词条 510", len(re.findall(r'\{g:"', h[_i:_j])) == 510)
    check("BOOKS 注册表", "const BOOKS=[" in h)
    check("DATA_A1", "const DATA_A1 = [" in h)
    check("DATA_MOD1", "const DATA_MOD1 = [" in h)
    check("进度分区 key", "es_a1_vocab_v1" in h and "es_a1_vocab_mod1" in h)
    check("首页容器", 'id="home"' in h)
    check("首页逻辑", "function showHome" in h and "function enterBook" in h)
    check("变位形式分支", 'd.k==="form"' in h)
    check("句型结构分支", 'd.k==="struct"' in h)
    check("无「答对了」提示", "答对了！详解已解锁" not in h)
    check("无全部筛选按钮", 'data-f="all"' not in h)
    check("无预览调试字样", "当前只是预览" not in h)
    check("无旧性数文案", "无性数变化" not in h)
    check("网页版 speak 存在", "function speak(text)" in h)
    _sp = HERE / "speak_fn.js"
    if _sp.exists():
        _t = _sp.read_text(encoding="utf-8")
        check("APK 桥接 speak 用 typeof 判断", 'typeof AUDIO_MAP!=="undefined"' in _t)
        check("APK 桥接走 playAudio", "EsNative.playAudio(af)" in _t)
    # 词条总数
    i = h.index("const DATA_MOD1 = [")
    j = h.index("const BOOKS")
    check("MOD1 词条 303", len(re.findall(r'\{g:"', h[i:j])) == 303)
    # v3.2.1：唯一 id 分配 + pe 空值保护
    check("唯一 id 分配函数", "function assignIds" in h)
    check("sk 使用唯一 id", "DATA[i].id||DATA[i].w" in h)
    check("count 按词条统计", "for(let i=0;i<DATA.length;i++)" in h)
    check("pe 渲染空值保护", "d.pe?" in h)
    # v3.3.0：小测验 + 移除换肤
    check("小测验视图容器", 'id="quizView"' in h)
    check("顶栏测验按钮", 'id="quizBtn"' in h and ">测验</button>" in h)
    check("4档筛选含已搞定", 'data-f="done"' in h)
    check("阴阳性脱敏函数", "function maskGen" in h)
    check("拼写规范化函数", "function normAns" in h)
    check("换肤功能已移除", 'id="themeBtn"' not in h and 'data-theme="mono"' not in h)
    check("小测验 Enter 保护组合态与按钮", "e.isComposing" in h and 'e.target.closest("button")' in h)
    # v3.3.1：西语 RAE 断词 + 长词单行缩放 + A1 动词性数修复
    check("西语 RAE 软连字符断词函数", "function hyphenateEsWord" in h and "function hyphenateEs" in h)
    check("长单词单行自适应缩放", "function fitWordEl" in h and ".word.w-xl" in h and "hyphens:manual" in h)
    check("A1 动词性数标签无写反", 'gen:"无（按人称变位）"' not in h)
    # v3.3.0 不变量：小测验提示唯一性、无模糊词形、无泄题
    def _mask_gen(g):
        if not g:
            return "无变化"
        s = str(g)
        if re.match(r"^阳性\s+\S+\s*/\s*阴性\s+\S+", s): return "阳性单数"
        if re.match(r"^随名词变化", s): return "阳性单数"
        if re.match(r"^阳性复数", s): return "阳性复数"
        if re.match(r"^阴性复数", s): return "阴性复数"
        if re.match(r"^通性复数", s): return "通性复数"
        if re.match(r"^阳性（阴性\s+[^）]+）", s): return "阳性（m.）"
        if re.match(r"^阴性（阳性\s+[^）]+）", s): return "阴性（f.）"
        if re.match(r"^阴阳性同形\s+", s): return "阴阳性同形"
        if re.match(r"^阳/阴均可", s): return "阳/阴均可"
        if s in ("阳性（m.）", "阴性（f.）", "阳性/中性单数", "阴性单数", "通性（el/la）", "通性（阴阳性同形）"):
            return s
        if re.search(r"[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]{2,}", s):
            s = re.sub(r"（[^）]*[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]+[^）]*）", "", s)
            s = re.sub(r"[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]+", "", s)
            s = re.sub(r"[：:/\s]+$", "", s).strip()
            return s or "无变化"
        return s

    for _bname, _btxt in [("A1", h[_i:_j]), ("MOD1", h[i:j])]:
        _groups = {}
        _vague = []
        _leaks = []
        for _em in re.finditer(r'\{g:"[^"]*",w:"(?:[^"\\]|\\.)*".*?\},', _btxt):
            _blob = _em.group(0)
            def _gf(k):
                mm = re.search(r'[,{]' + k + r':"((?:[^"\\]|\\.)*)"', _blob)
                return json.loads('"' + mm.group(1) + '"') if mm else ""
            if _gf("k") == "struct":
                continue
            _w, _m, _pos, _gen = _gf("w"), _gf("m"), _gf("pos"), _gf("gen")
            _mg = _mask_gen(_gen)
            if _mg in ("阳性 / 阴性变化", "随名词变化"):
                _vague.append(_w)
            if len(_w) >= 3 and _w.lower() in _mg.lower():
                _leaks.append((_w, _mg))
            _key = (_m.strip().lower(), _pos.strip(), _mg)
            _groups.setdefault(_key, set()).add(_w)
        _conflicts = {k: sorted(v) for k, v in _groups.items() if len(v) > 1}
        check(f"{_bname} 小测验提示无模糊词形", not _vague, str(_vague[:5]))
        check(f"{_bname} 小测验提示零泄题", not _leaks, str(_leaks[:5]))
        check(f"{_bname} 小测验提示唯一无多解题", not _conflicts, str(list(_conflicts.values())[:5]))
else:
    check("HTML 存在", False)

# ══════════════════════════════════════════════════════════
print("\n== 5. 音频资产 ==")
audio_dir = HERE / "audio"
if audio_dir.exists():
    mp3s = list(audio_dir.glob("*.mp3"))
    check("音频 1914 段", len(mp3s) == 1914, f"实际 {len(mp3s)}")
    empty = [p.name for p in mp3s if p.stat().st_size < 500]
    check("无空文件", not empty, str(empty[:5]))
    amap_file = HERE / "audio_map.js"
    if amap_file.exists():
        amap = json.loads(re.search(r"const AUDIO_MAP=(\{.*?\});",
                                    amap_file.read_text(encoding="utf-8"), re.S).group(1))
        check("映射 1914 项", len(amap) == 1914, f"实际 {len(amap)}")
        names = {p.name for p in mp3s}
        missing = [v for v in amap.values() if v not in names]
        check("映射文件均存在", not missing, str(missing[:5]))
        orphan = names - set(amap.values())
        check("无孤儿音频", not orphan, str(sorted(orphan)[:5]))
else:
    check("audio 目录存在", False)

# ══════════════════════════════════════════════════════════
print()
if fails:
    print(f"✗ {len(fails)} 项失败：")
    for f in fails:
        print(f"   - {f}")
    sys.exit(1)
print("✓ 全部自测通过")
