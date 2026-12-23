# -*- coding: utf-8 -*-
"""
西语音标（读音提示）生成器 —— v2

风格对齐存量 A1 词库：按音节切分，重音音节大写，多音节词用空格分词。
  hola        → HO-la
  amigo      → a-MI-go
  hablar     → ha-BLAR
  conocer    → co-no-CER

重音判定（西语标准规则）：
1. 有变音符号（á é í ó ú）→ 重音在该元音所在音节
2. 无变音符号时，看词干（去掉词尾 -r/-s/-n/-d 或元音结尾后的部分）：
   · 词干末元音是「自然元音」(a/e/o) → 词尾是辅音时重音在词干末音节
     （hablar → ha-BLAR，amigo → a-MI-go，conocer → co-no-CER）
   · 词干末元音是「强元音」(i/u) 或词干以辅音结尾 → 词尾元音时重音在词尾音节
     （habitual → ha-bi-TUAL，universidad → u-ni-ver-si-DAD）
3. 词尾 -n/-s 或元音结尾 → 重音在末音节

音节切分：辅音群归属后一音节（a-MI-go / es-CUE-la / ha-BLAR）
"""

import re

VOWELS = "aeiouáéíóúü"
ACCENTS = "áéíóú"

# 人工校正表：规则算不准的词直接写死
SPECIAL = {
    "hola": "HO-la", "adiós": "a-DIÓS", "buenos días": "BUE-nos DI-as",
    "buenas noches": "BUE-nas NO-ches", "gracias": "GRA-cias",
    "perdón": "per-DÓN", "por favor": "por fa-VOR",
    "cómo": "CO-mo", "cuánto": "CUAN-to", "cuánta": "CUAN-ta",
    "qué": "QUÉ", "quién": "QUIÉN", "quiénes": "QUIÉ-nes",
    "sí": "SI", "tú": "TÚ", "yo": "YO", "él": "EL", "usted": "us-TED",
    "ustedes": "us-TE-des", "ellos": "E-llos", "ellas": "E-llas",
    "nosotros": "no-SO-tros", "vosotros": "vo-SO-tros",
    "nos": "NOS", "os": "OS", "me": "ME", "te": "TE", "se": "SE",
    "mi": "MI", "su": "SU", "y": "I", "o": "O", "e": "E", "a": "A",
    "de": "DE", "en": "EN", "con": "CON", "sin": "SIN", "por": "POR",
    "para": "PA-ra", "al": "AL", "del": "DEL", "lo": "LO", "la": "LA",
    "un": "UN", "una": "U-na", "uno": "U-no", "unos": "U-nos", "unas": "U-nas",
    "más": "MÁS", "muy": "MUY", "ya": "YA", "no": "NO", "sí": "SI",
    "bien": "BIEN", "mal": "MAL", "todo": "TO-do", "todos": "TO-dos",
    "toda": "TO-da", "todas": "TO-das", "cada": "CA-da", "algo": "AL-go",
    "nada": "NA-da", "nadie": "NA-die", "bien": "BIEN",
    "ahora": "a-O-ra", "entonces": "en-TO-ces", "después": "des-PUÉS",
    "antes": "AN-tes", "todavía": "to-DA-ví-a", "apenas": "a-PE-nas",
    "bastante": "bas-TAN-te", "casi": "CA-si", "quizá": "ki-SÁ",
    "hace": "HA-ce", "hay": "HAY", "ha": "HA", "he": "HE",
    "país": "pa-ÍS", "día": "DÍ-a", "café": "ca-FÉ", "lección": "le-SIÓN",
    "nación": "na-SIÓN", "opinión": "o-pi-NIÓN",
    "español": "es-PA-ñol", "española": "es-PA-ño-la",
    "España": "es-PA-ña", "Perú": "pe-RÚ", "Cuba": "CU-ba",
    "China": "CHI-na", "Alemania": "a-le-MA-nia", "Lima": "LI-ma",
    "hispano hablante": "his-PA-no ha-BLAN-te",
    "ser": "SER", "estar": "es-TAR", "ir": "IR", "haber": "a-BER",
    "tener": "te-NER", "hacer": "a-CER", "decir": "de-CIR",
    "saber": "sa-BER", "querer": "que-RER", "poder": "po-DER",
    "poner": "po-NER", "venir": "ve-NIR", "salir": "sa-LIR",
    "ver": "VER", "conocer": "co-no-CER", "aprender": "a-pren-DER",
    "leer": "le-ER", "caer": "ca-ER", "creer": "cre-ER",
    "comenzar": "ko-MEN-sar", "empezar": "em-pe-ZAR",
    "almorzar": "al-mor-SAR", "organizar": "or-ga-ni-SAR",
    "estudiar": "es-tu-DIAR", "trabajar": "tra-ba-JAR",
    "preguntar": "pre-gun-TAR", "explicar": "ex-pli-CAR",
    "atender": "a-ten-DER", "querer": "que-RER",
    "vivir": "vi-VIR", "beber": "be-BER", "comer": "co-MER",
    "correr": "co-RER", "vender": "ven-DER", "perder": "per-DER",
    "caballo": "ca-BA-llo", "mañana": "ma-ÑA-na", "tarde": "TA-rde",
    "familia": "fa-MI-lia", "madre": "MA-dre", "padre": "PA-dre",
    "amigo": "a-MI-go", "amiga": "a-MI-ga", "profesor": "pro-fe-SOR",
    "profesora": "pro-fe-SO-ra", "alumno": "a-LUM-no", "alumna": "a-LUM-na",
    "chico": "CHI-co", "chica": "CHI-ca", "joven": "JO-ven",
    "estudiante": "es-tu-DIAN-te", "trabajo": "tra-BA-jo",
    "hospital": "os-pi-TAL", "médico": "ME-di-co", "medico": "ME-di-co",
    "médica": "ME-di-ca", "escuela": "es-CUE-la", "familia": "fa-MI-lia",
    "universidad": "u-ni-ver-si-DAD", "ciudad": "ciu-DAD",
    "mujer": "mu-JER", "hombre": "OM-bre", "leche": "LE-che",
    "queso": "QUE-so", "carne": "CAR-ne", "pescado": "pes-CA-do",
    "pollo": "PO-llo", "huevo": "HUE-vo", "pan": "PAN",
    "verano": "ve-RA-no", "invierno": "in-VIER-no",
    "primavera": "pri-ma-VE-ra", "otoño": "o-TO-ño",
    "lengua": "LEN-gua", "cocina": "co-CI-na", "casa": "CA-sa",
    "habitación": "a-bi-ta-SIÓN", "cama": "CA-ma", "mesa": "ME-sa",
    "silla": "SI-lla", "libro": "LI-bro", "ventana": "ben-TA-na",
    "puerta": "PUER-ta", "calle": "CA-lle", "ciudad": "ciu-DAD",
    "trabajar": "tra-ba-JAR", "descansar": "des-can-SAR",
    "respirar": "res-pi-RAR", "acostarse": "a-cos-TAR-se",
    "levantarse": "le-van-TAR-se", "bañarse": "ba-ÑAR-se",
    "cepillarse": "se-pi-CHAR-se", "peinarse": "pei-NAR-se",
    "quedarse": "ke-DAR-se", "prepararse": "pre-pa-RAR-se",
    "encargarse": "en-car-GAR-se", "quedar": "ke-DAR",
    "terminar": "ter-mi-NAR", "empezar": "em-pe-ZAR",
    "leer": "le-ER", "repasar": "re-pa-SAR", "regresar": "re-gre-SAR",
    "seguir": "se-GUIR", "elegir": "e-le-GIR",
    "gentil": "jen-TIL", "fácil": "FÁ-cil", "difícil": "di-FÍ-cil",
    "útil": "Ú-til", "joven": "JO-ven", "mismo": "MIS-mo",
    "también": "tam-BIÉN", "así": "a-SÍ", "aquí": "a-KÍ", "allí": "a-Í",
    "más": "MÁS", "después de": "des-PUÉS de", "antes de": "AN-tes de",
    "por la mañana": "por la ma-ÑA-na", "por la tarde": "por la TA-rde",
    "por la noche": "por la NO-che", "por eso": "por ES-o",
    "al mediodía": "al me-di-O-DÍ-a", "en punto": "en PUN-to",
    "en realidad": "en re-a-li-DAD", "lo mismo": "lo MIS-mo",
    "sala de estar": "SA-la de es-TAR", "cuarto de baño": "CUAR-to de BA-ño",
    "trabajo de casa": "tra-BA-jo de CA-sa",
    "a la": "a LA", "de la": "de LA", "a el": "a EL",
    "y": "I", "e": "E",
}


def _vowels_of(w):
    return [i for i, c in enumerate(w) if c in VOWELS]


def _syllables(word):
    """
    音节切分：辅音群归属后一音节。
    hola → ['ho','la']; amigo → ['a','mi','go']; hablar → ['ha','blar']
    """
    w = word.lower()
    if not w:
        return []
    sylls = []
    i, n = 0, len(w)
    while i < n:
        cons_start = i
        while i < n and w[i] not in VOWELS:
            i += 1
        if i >= n:
            # 词尾只有辅音（如 hablar 的 r）→ 并入上一个音节
            if sylls:
                sylls[-1] += w[cons_start:]
            break
        v_start = i
        while i < n and w[i] in VOWELS:
            i += 1
        sylls.append(w[cons_start:i])
    return sylls


def _stress_index(word, sylls):
    """
    判定重音音节序号（0 起）。

    西语标准重音规则（无变音符号时）：
    1. 有变音符号（á é í ó ú）→ 重音在该元音所在音节
    2. 词尾是元音 / -n / -s → LLANA（平缓型）→ 重音在**倒数第二**音节
       casa → CA-sa，amigo → a-MI-go，madre → MA-dre
    3. 词尾是其他辅音 → AGUDA（尖锐型）→ 重音在**末**音节
       hablar → ha-BLAR，ciudad → ciu-DAD，conocer → co-no-CER
    """
    w = word.lower()
    if not w or not sylls:
        return None
    # 1. 变音符号
    for ch in ACCENTS:
        if ch in w:
            for n, sg in enumerate(sylls):
                if ch in sg:
                    return n
    # 2 / 3
    last = w[-1]
    if last in VOWELS or last in "ns":
        return len(sylls) - 2 if len(sylls) >= 2 else 0
    return len(sylls) - 1


def _cap(syll):
    """
    重音音节整体大写（对齐存量 A1 词库写法：a-BLAR / ko-MER / es-PA-ñol）。
    """
    return syll.upper()


def _style(syll):
    """
    把音节转成存量 A1 词库的「拼音近似」写法。

    存量风格特征（来自 510 条人工校验音标）：
      · c 在 a/o/u 前读 k  → KA-sa、KO-che、pe-KE-nyo
      · ch 读 ch           → ku-CHI-llo、mo-CHI-la
      · ñ 读 ny            → ma-NYA-na、se-NYO-ra
      · ll 在元音前读 y    → YA-be、bi-YE-te、se-LYA-ma
      · ll 在词尾保留      → KA-lle、SI-lla、PO-llo
      · 单独 ll 音节读 LLA → LLA
      · 不使用重音符（DI-a 而非 DÍ-a）
    """
    out = syll
    # ñ → ny
    if "ñ" in out:
        out = out.replace("ñ", "ny")
    # ch → ch（已是正字法，仅确保大写形式一致）
    if "ch" in out.lower():
        for a, b in (("CH", "ch"), ("Ch", "ch")):
            out = out.replace(a, b)
    # ll 单独成音节（前后无元音）→ LLA
    if out.lower() == "ll":
        return "LLA"
    # ll 在元音前 → y
    if "ll" in out:
        idx = out.lower().index("ll")
        nxt = out[idx + 2] if idx + 2 < len(out) else ""
        if nxt and nxt in "aeiouáéíóú":
            out = out[:idx] + "y" + out[idx + 2:]
    # c 在 a/o/u 前 → k
    i = 0
    while i < len(out):
        if out[i] == "c":
            nxt = out[i + 1] if i + 1 < len(out) else ""
            if nxt in "aou":
                out = out[:i] + "k" + out[i + 1:]
        i += 1
    # 去掉重音符（存量不用重音符）
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"),
                 ("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U")):
        out = out.replace(a, b)
    return out


def make_pron(word):
    """生成读音提示。"""
    if not word:
        return ""
    key = word.lower().strip()
    if key in SPECIAL:
        return SPECIAL[key]

    # 句型结构（含 + 或 ...）
    if "+" in word or "..." in word:
        return word.upper()

    # 多词短语
    if " " in word.strip():
        parts = [make_pron(p) for p in word.split() if p.strip()]
        return " ".join(p for p in parts if p)

    sylls = _syllables(word)
    if not sylls:
        return word.upper()
    if len(sylls) == 1:
        return word.upper()

    si = _stress_index(word, sylls)
    out = []
    for n, sg in enumerate(sylls):
        styled = _style(sg)
        out.append(_cap(styled) if n == si else styled)
    return "-".join(out)


if __name__ == "__main__":
    tests = ["hola", "amigo", "buenos días", "hablar", "conocer", "ser",
             "escuela", "madre", "niño", "trabajar", "español", "comenzar",
             "al + inf.", "no... hasta", "tener que + inf.",
             "llevar + 表示时间的名词 + 地点", "profesor", "estudiante",
             "el", "sí", "tú", "ustedes", "país", "día", "café",
             "habitual", "universidad", "amigos", "hablas", "hablo"]
    for t in tests:
        print(f"{t:<28} → {make_pron(t)}")
