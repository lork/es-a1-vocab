# -*- coding: utf-8 -*-
"""
一般现在时变位引擎。

覆盖：
- 规则动词 -ar / -er / -ir
- 正字法变化：c→z（-er/-ir 在 o/e 前）、g→j（-ir 在 e 前）、y→e（-er/-ir）、z→c（-ar 在 e/o 前）、-yar 的 yo 变 diphthong
- 不规则动词：显式表
- 自反动词：自动加 me / te / se / nos / os / se

用法：
    from conj_engine import conjugate
    conjugate("hablar")     # ['hablo','hablas',...]
    conjugate("llamarse")   # ['me llamo','te llamas',...]
"""

# ── 不规则动词：完整六人称现显 ──────────────────────────────
IRREGULAR = {
    "ser": ["soy", "eres", "es", "somos", "sois", "son"],
    "estar": ["estoy", "estás", "está", "estamos", "estáis", "están"],
    "ir": ["voy", "vas", "va", "vamos", "vais", "van"],
    "tener": ["tengo", "tienes", "tiene", "tenemos", "tenéis", "tienen"],
    "hacer": ["hago", "haces", "hace", "hacemos", "hacéis", "hacen"],
    "decir": ["digo", "dices", "dice", "decimos", "decís", "dicen"],
    "saber": ["sé", "sabes", "sabe", "sabemos", "sabéis", "saben"],
    "venir": ["vengo", "vienes", "viene", "venimos", "venís", "vienen"],
    "salir": ["salgo", "sales", "sale", "salimos", "salís", "salen"],
    "ver": ["veo", "ves", "ve", "vemos", "veis", "ven"],
    "haber": ["he", "has", "ha", "hemos", "habéis", "han"],
    "poder": ["puedo", "puedes", "puede", "podemos", "podéis", "pueden"],
    "querer": ["quiero", "quieres", "quiere", "queremos", "queréis", "quieren"],
    "poner": ["pongo", "pones", "pone", "ponemos", "ponéis", "ponen"],
    "seguir": ["sigo", "sigues", "sigue", "seguimos", "seguís", "siguen"],
    "encontrar": ["encuentro", "encuentras", "encuentra", "encontramos",
                  "encontráis", "encuentran"],
    "perder": ["pierdo", "pierdes", "pierde", "perdemos", "perdéis", "pierden"],
    "recordar": ["recuerdo", "recuerdas", "recuerda", "recordamos",
                 "recordáis", "recuerdan"],
    "contar": ["cuento", "cuentas", "cuenta", "contamos", "contáis", "cuentan"],
    "dormir": ["duermo", "duermes", "duerme", "dormimos", "dormís", "duermen"],
    "pedir": ["pido", "pides", "pide", "pedimos", "pedís", "piden"],
    "llegar": ["llego", "llegas", "llega", "llegamos", "llegáis", "llegan"],
    "pasar": ["paso", "pasas", "pasa", "pasamos", "pasáis", "pasan"],
    "deber": ["debo", "debes", "debe", "debemos", "debéis", "deben"],
}

# ── 词干变化型动词：无法用通用规则推导，显式登记 ─────────────
# 这些动词的 yo 变位涉及词干内部的元音变化或辅音变化。
STEM_CHANGERS = {
    "empezar":   ["empiezo", "empiezas", "empieza", "empezamos", "empezáis", "empiezan"],
    "comenzar":  ["comienzo", "comienzas", "comienza", "comenzamos", "comenzáis", "comienzan"],
    "almorzar":  ["almuerzo", "almuerzas", "almuerza", "almorzamos", "almorzáis", "almuerzan"],
    "organizar": ["organizo", "organizas", "organiza", "organizamos", "organizáis", "organizan"],
    "alcanzar":  ["alcanzo", "alcanzas", "alcanza", "alcanzamos", "alcanzáis", "alcanzan"],
    "avanzar":   ["avanzo", "avanzas", "avanza", "avanzamos", "avanzáis", "avanzan"],
    "elegir":    ["elijo", "eliges", "elige", "elegimos", "elegís", "eligen"],
    "seguir":    ["sigo", "sigues", "sigue", "seguimos", "seguís", "siguen"],
    "llegar":    ["llego", "llegas", "llega", "llegamos", "llegáis", "llegan"],
    "pegar":     ["pego", "pegas", "pega", "pegamos", "pegáis", "pegan"],
    "conocer":   ["conozco", "conoces", "conoce", "conocemos", "conocéis", "conocen"],
    "parecer":   ["parezco", "pareces", "parece", "parecemos", "parecéis", "parecen"],
    "suponer":   ["supongo", "supones", "supone", "suponemos", "suponéis", "suponen"],
    "acostarse": ["me acuesto", "te acuestas", "se acuesta", "nos acostamos",
                  "os acostáis", "se acuestan"],
    "acostar":   ["acuesto", "acuestas", "acuesta", "acostamos", "acostáis", "acuestan"],
    "producir":  ["produzco", "produces", "produce", "producimos", "producís", "producen"],
    "conducir":  ["conduzco", "conduces", "conduce", "conducimos", "conducís", "conducen"],
    "reducir":   ["reduzco", "reduces", "reduce", "reducimos", "reducís", "reducen"],
    "elegir":    ["elijo", "eliges", "elige", "elegimos", "elegís", "eligen"],
    "corregir":  ["corrijo", "corriges", "corrige", "corregimos", "corregís", "corrigen"],
    "sentir":    ["siento", "sientes", "siente", "sentimos", "sentís", "sienten"],
    "convertir": ["conviertes", "conviertes", "convierte", "convertimos", "convertís", "convierten"],
    "preferir":  ["prefiero", "prefieres", "prefiere", "preferimos", "preferís", "prefieren"],
    "soler":     ["suelo", "sueles", "suele", "solemos", "soléis", "suelen"],
    "volver":    ["vuelvo", "vuelves", "vuelve", "volvemos", "volvéis", "vuelven"],
    "encontrar": ["encuentro", "encuentras", "encuentra", "encontramos", "encontráis", "encuentran"],
    "enviar":    ["envío", "envías", "envía", "enviamos", "enviáis", "envían"],
    "estudiar":  ["estudio", "estudias", "estudia", "estudiamos", "estudiáis", "estudian"],
    "cambiar":   ["cambio", "cambias", "cambia", "cambiamos", "cambiáis", "cambian"],
    "empezar2":  [],
}

# ── 正字法变化：词干替换表 ──────────────────────────────────
# 键为动词原形，值为 (词干变化规则, 人称后缀组)
# 规则作用于「去掉原形后缀后的词干 + 人称后缀」


def _stem(word):
    """拆出词干与原形后缀。"""
    for suf in ("arse", "erse", "irse", "ar", "er", "ir"):
        if word.endswith(suf):
            return word[: -len(suf)], suf
    return word, ""


def _orth(stem, ending, person):
    """
    对词干做正字法变化。
    person: 0..5 对应 yo/tú/él/nosotros/vosotros/ellos

    西班牙语正字法变位规则（只影响特定人称）：
      · -er/-ir 词干以 c 结尾 → 仅 yo 变 c→z（conocer → conozco）
      · -ar  词干以 z 结尾 → 仅 yo 变 z→c（empezar → empiezo）
      · -ir  词干以 g 结尾 → 仅 yo 变 g→j（elegir → elijo）
      · -ar  词干以 y 结尾 → 仅 yo 变 y→í（enviar → envío）
      · -er/-ir 词干以 y 结尾 → 全部人称 y→e（leer → leo, lees, lee…）
    """
    yo = person == 0
    # -er / -ir：词干以 c 结尾时，yo 变位 c→z（conocer → conozco, parecer → parezco）
    # 注意：buscar/encargar 这类 -ar 动词，c 后接 a/o 时不变 z
    if ending in ("er", "ir") and stem.endswith("c") and yo:
        stem = stem[:-1] + "z"
    # -ir：g 在 yo 变位变 j（elegir → elijo）
    if ending == "ir" and stem.endswith("g") and yo:
        stem = stem[:-1] + "j"
    # -ar：z 在 yo 变位变 c（empezar → empiezo）
    if ending == "ar" and stem.endswith("z") and yo:
        stem = stem[:-1] + "c"
    # -er / -ir：y 在全部人称变 e（leer → leo）
    if ending in ("er", "ir") and stem.endswith("y"):
        stem = stem[:-1] + "e"
    # -yar：yo 变位 y→í（enviar → envío）
    if ending == "ar" and stem.endswith("y") and yo:
        stem = stem[:-1] + "í"
    return stem


# 各后缀的六人称词尾
ENDINGS = {
    "ar": ["o", "as", "a", "amos", "áis", "an"],
    "er": ["o", "es", "e", "emos", "éis", "en"],
    "ir": ["o", "es", "e", "imos", "ís", "en"],
}

# 自反代词
REFLEXIVE = ["me", "te", "se", "nos", "os", "se"]


def conjugate(inf):
    """
    返回一般现在时六人称变位列表。
    自反动词自动带自反代词（me llamo / te llamas / ...）。
    """
    word = inf.strip().lower()

    # 自反动词：原形以 -se 结尾，去掉 se 后是一个合法的动词原形
    # llamarse → llamar（词干 llam + ar），sentirse → sentir，acostarse → acostar
    reflexive = False
    base = word
    if word.endswith("se") and len(word) > 3:
        cand = word[:-2]          # 去掉末尾的 se
        st, en = _stem(cand)     # 再按动词规则切词干
        if en in ENDINGS and len(st) >= 2:
            reflexive = True
            base = cand

    # 自反动词也可能有词干变化（acostarse → me acuesto）
    # 表中已按「含自反代词」的完整形式登记
    if word in STEM_CHANGERS:
        return list(STEM_CHANGERS[word])
    if not reflexive and word in IRREGULAR:
        return list(IRREGULAR[word])

    stem, ending = _stem(base)
    if ending not in ENDINGS:
        raise ValueError(f"无法处理的动词：{inf}")

    out = []
    for i, suf in enumerate(ENDINGS[ending]):
        st = _orth(stem, ending, i)
        out.append(st + suf)
    if reflexive:
        out = [REFLEXIVE[i] + " " + out[i] for i in range(6)]
    return out


def is_reflexive(inf):
    w = inf.strip().lower()
    if w.endswith("se") and len(w) > 3:
        cand = w[:-2]
        st, en = _stem(cand)
        return en in ENDINGS and len(st) >= 2
    return False


if __name__ == "__main__":
    tests = ["hablar", "comer", "vivir", "conocer", "empezar", "almorzar",
             "leer", "elevar", "enviar", "llamarse", "sentirse", "acostarse",
             "ser", "estar", "ir", "tener", "hacer", "decir", "saber",
             "venir", "salir", "ver", "haber", "seguir", "dormir"]
    for t in tests:
        print(f"{t:<12} → {', '.join(conjugate(t))}")
