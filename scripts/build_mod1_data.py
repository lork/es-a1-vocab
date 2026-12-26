# -*- coding: utf-8 -*-
"""
构建现代西班牙语（第一册）完整词条数据 → scripts/data_mod1.js

在 scripts/vocab_moderno1.json（教材转录骨架）基础上补齐：
  g    主题分组（按教材单元）
  pron 音标式读音提示
  gen  阴阳性
  num  单复数
  m    中文释义（主释义）
  d    3 个干扰项
  ex/ez 例句 + 中文翻译
  c    常见固定搭配
  t    语法小注
  v    一般现在时变位（动词，由 conj_engine 生成）
  base 变位形式所属动词
  p    句型结构的结构解析
  say  发音朗读文本（句型结构用自然读法）

用法：python3 scripts/build_mod1_data.py
"""

import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from conj_engine import conjugate, is_reflexive  # noqa: E402

SRC = HERE / "vocab_moderno1.json"
OUT = HERE / "data_mod1.js"
GENDER_FILE = HERE / "gender_mod1.json"

# 阴阳性 / 单复数对照表（逐条标注，见 gen_mod1_gender.py）
GENDER_MAP = json.loads(GENDER_FILE.read_text(encoding="utf-8")) if GENDER_FILE.exists() else {}

# 音标：优先继承存量 A1 词库的人工校验结果，其次用 pron_gen 规则生成
PRON_MAP = {}
_A1 = HERE.parent / "西班牙语A1单词本.html"
if _A1.exists():
    _s = _A1.read_text(encoding="utf-8")
    for _m in re.finditer(r'w:"([^"]+)",[^}]*?pron:"([^"]+)"', _s):
        PRON_MAP.setdefault(_m.group(1), _m.group(2))

try:
    from pron_gen import make_pron
except Exception:  # pragma: no cover
    make_pron = None

# 常见固定搭配（逐条编写，见 gen_mod1_coll.py）
COLL_FILE = HERE / "coll_mod1.json"
COLL_MAP = json.loads(COLL_FILE.read_text(encoding="utf-8")) if COLL_FILE.exists() else {}

# ══════════════════════════════════════════════════════════
# 主题分组：按教材单元 + 语义场
# ══════════════════════════════════════════════════════════
GROUPS = {
    "1-3": "1-3 · 问候与人称",
    "2-3": "2-3 · 国籍与校园",
    "3-3": "3-3 · 家庭与住所",
    "3-3 补充": "3-3 · 家庭补充",
    "4-3": "4-3 · 日常与学习",
}

# ══════════════════════════════════════════════════════════
# 阴阳性 / 单复数：按后缀规则自动推导
# ══════════════════════════════════════════════════════════
FEM_SUFFIX = ("a", "e", "ía", "ie", "dad", "ción", "sión", "tad", "umbre")


def gender_of(w, zh, pos):
    """返回 (性标签, 数标签)。优先取对照表，其次按规则推导。"""
    # 动词 / 代词 / 副词 / 介词 / 连词 / 感叹词：无性数
    if any(k in pos for k in ("动词", "代词", "副词", "介词", "连词", "感叹词",
                              "疑问", "结构", "数词", "冠词", "短语", "前缀")):
        if "数词" in pos or "冠词" in pos:
            pass
        else:
            return "无变化", "无变化"

    # 名词 / 形容词：从教材释义里找「阴性 X」提示
    for marker in ("（阴性 ", "（", "阴性"):
        if marker in zh and marker == "（阴性 ":
            fem = zh.split("（阴性 ", 1)[1].split("）")[0].split("；")[0].strip()
            if fem:
                return f"阳性（阴性 {fem}）", "见词条"
    return "见词条", "见词条"


# ══════════════════════════════════════════════════════════
# 干扰项：从同单元同词性的其他词条中挑选
# ══════════════════════════════════════════════════════════
def build_distractors(rows, target, pos_key):
    """
    从同类词条里挑 3 个释义作干扰项。

    选取原则：
    1. 同词性大类（形容词/名词/动词…），保证选项风格一致
    2. 排除与正确答案近义的（释义包含关系、相同）
    3. 优先选「常见度低但仍有区分度」的词条，避免干扰项过于生僻
    4. 数量不足时逐级放宽：同类 → 全同类 → 全书
    """
    tk = target.get("k", "normal")
    tgt_m = target["m"]

    def usable(pool):
        out = []
        for r in pool:
            m = r["m"]
            if m == tgt_m:
                continue
            # 释义包含关系 → 近义，跳过
            if tgt_m and (tgt_m in m or m in tgt_m):
                continue
            out.append(m)
        return out

    # 手工指定优先（支持 w@m / w@pos / w 三级精确匹配）
    for mk in (f"{target['w']}@{tgt_m}", f"{target['w']}@{target['pos']}", target["w"]):
        if mk in MANUAL_DISTRACTORS:
            return MANUAL_DISTRACTORS[mk][:3]

    same = [r for r in rows
            if r["w"] != target["w"]
            and r.get("k", "normal") == tk
            and _pos_class(r["pos"]) == _pos_class(target["pos"])]
    pool = usable(same)

    # 语义场优先：同一语义场的词条区分度最好
    tf = _field_of(target["w"])
    if tf:
        field = [r for r in same if _field_of(r["w"]) == tf]
        if len(field) >= 3:
            pool = usable(field)

    if len(pool) < 3:
        same = [r for r in rows
                if r["w"] != target["w"]
                and _pos_class(r["pos"]) == _pos_class(target["pos"])]
        pool = usable(same)
    if len(pool) < 3:
        same = [r for r in rows if r["w"] != target["w"]]
        pool = usable(same)

    # 去重并保持顺序
    seen, out = set(), []
    for p in pool:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out[:3]



# 手工指定的干扰项（规则选不出好选项时）：键为词条，值为 3 个干扰释义
MANUAL_DISTRACTORS = {
    "cómo": ["为什么", "什么时候", "（在）哪里"],
    "cuánto": ["哪一个", "谁（单数）", "怎么"],
    "cuánta": ["哪一个", "谁（单数）", "怎么"],
    "dónde": ["为什么", "什么时候", "怎么"],
    "qué@感叹副词/限定词": ["如此地", "相当地", "几乎"],
    "qué@疑问代词": ["谁（单数）", "（在）哪里", "怎么"],
    "qué": ["谁（单数）", "（在）哪里", "怎么"],
    "quién": ["什么", "（在）哪里", "谁，哪几位（复数）"],
    "quiénes": ["什么", "（在）哪里", "谁（单数）"],
    "por qué": ["怎么", "什么时候", "（在）哪里"],
    "hola": ["再见", "早上好", "晚上好"],
    "buenos días": ["晚上好", "再见", "谢谢"],
    "bueno": ["坏的", "新的", "大的"],
    "buena": ["坏的", "新的", "大的"],
    "amigo": ["朋友（女）", "学生（男）", "哥哥；弟弟（兄弟）"],
    "amiga": ["朋友（男）", "学生（女）", "姐姐；妹妹（姐妹）"],
    "novio": ["女朋友；未婚妻", "朋友（男）", "小伙子；男孩"],
    "novia": ["男朋友；未婚夫", "朋友（女）", "小姑娘；女孩"],
    "chico": ["小姑娘；女孩", "男人", "男朋友；未婚夫"],
    "chica": ["小伙子；男孩", "女人", "女朋友；未婚妻"],
    "señor": ["女士；太太", "小伙子；男孩", "教师（男）"],
    "señora": ["先生", "小姑娘；女孩", "教师（女）"],
    "hombre": ["女人", "小伙子；男孩", "父亲"],
    "mujer": ["男人", "小姑娘；女孩", "母亲"],
    "encantado": ["很高兴……（女用）", "忙碌的", "累的，疲劳的"],
    "encantada": ["很高兴……（男用）", "忙碌的", "累的，疲劳的"],
    "ser": ["有", "在", "叫……名字"],
    # tener / haber 的答案都是「有」，干扰项不能再出现「有」
    "tener": ["是", "去", "在"],
    "haber": ["是", "去", "在"],
    "estar": ["是", "有", "去"],
    "ir": ["来", "是", "在"],
    "venir": ["去", "是", "在"],
    "familia": ["父亲", "母亲", "家庭作业"],
    "padre": ["母亲", "爷爷；外公（祖父 / 外祖父）", "儿子"],
    "madre": ["父亲", "奶奶；外婆（祖母 / 外祖母）", "女儿"],
    "hijo": ["女儿", "父亲", "哥哥；弟弟（兄弟）"],
    "hija": ["儿子", "母亲", "姐姐；妹妹（姐妹）"],
    "hermano": ["姐姐；妹妹（姐妹）", "父亲", "堂兄弟；表兄弟"],
    "hermana": ["哥哥；弟弟（兄弟）", "母亲", "堂姐妹；表姐妹"],
    "abuelo": ["奶奶；外婆（祖母 / 外祖母）", "父亲", "伯父；叔叔；舅舅"],
    "abuela": ["爷爷；外公（祖父 / 外祖父）", "母亲", "姑姑；阿姨；婶婶"],
    "tío": ["姑姑；阿姨；婶婶", "父亲", "侄子；外甥"],
    "tía": ["伯父；叔叔；舅舅", "母亲", "侄女；外甥女"],
    "primo": ["堂姐妹；表姐妹", "哥哥；弟弟（兄弟）", "侄子；外甥"],
    "prima": ["堂兄弟；表兄弟", "姐姐；妹妹（姐妹）", "侄女；外甥女"],
    "sobrino": ["侄女；外甥女", "儿子", "堂兄弟；表兄弟"],
    "sobrina": ["侄子；外甥", "女儿", "堂姐妹；表姐妹"],
    "casa": ["学校", "医院", "商店"],
    "escuela": ["家", "医院", "图书馆"],
    "hospital": ["学校", "家", "银行"],
    "ciudad": ["国家", "语言", "学校"],
    "trabajo": ["学习", "休息", "假期"],
    "trabajar": ["学习", "休息", "睡觉"],
    "estudiar": ["工作", "吃饭", "睡觉"],
    "comer": ["喝", "睡", "工作"],
    "beber": ["吃", "睡", "工作"],
    "dormir": ["起床", "吃", "工作"],
    "desayunar": ["吃午饭", "吃晚饭", "睡觉"],
    "almorzar": ["吃早饭", "吃晚饭", "睡觉"],
    "cenar": ["吃早饭", "吃午饭", "睡觉"],
    "tiempo": ["空间", "金钱", "工作"],
    "hora": ["分钟", "天", "星期"],
    "día": ["小时", "年", "星期"],
    "año": ["月", "日", "小时"],
    "uno": ["一个（阴性）", "二，两个", "三"],
    "una": ["一个（阳性）", "二，两个", "三"],
    "dos": ["一个（阳性）", "三", "四"],
    "tres": ["二，两个", "四", "五"],
    "cuatro": ["二，两个", "三", "五"],
    "cinco": ["三", "四", "六"],
    "rojo": ["蓝色", "绿色", "黑色"],
    "azul": ["红色", "绿色", "黑色"],
    "verde": ["红色", "蓝色", "黑色"],
    "blanco": ["红色", "蓝色", "黑色"],
    "negro": ["红色", "蓝色", "白色"],
    "grande": ["小的", "新的", "好的"],
    "pequeño": ["大的", "新的", "好的"],
    "nuevo": ["旧的", "大的", "好的"],
    "nueva": ["旧的", "大的", "好的"],
    "viejo": ["新的", "年轻的", "高的"],
    "joven": ["学生（男/女通用）", "小伙子；男孩", "先生"],
    "alto": ["矮的", "新的", "好的"],
    "bajo": ["高的", "新的", "好的"],
    "contento": ["难过的", "累的", "生病的"],
    "cansado": ["高兴的", "空闲的", "年轻的"],
    "ocupado": ["空闲的", "高兴的", "年轻的"],
    "libre": ["忙碌的", "累的", "难过的"],
    "feliz": ["难过的", "生病的", "累的"],
    "triste": ["高兴的", "累的", "生病的"],
    "enfermo": ["健康的", "高兴的", "累的"],
    "cansada": ["高兴的", "空闲的", "年轻的"],
    "contenta": ["难过的", "累的", "生病的"],
    "ocupada": ["空闲的", "高兴的", "年轻的"],
    "español": ["西班牙人（女）", "古巴人（男）", "智利人（男）"],
    "española": ["西班牙人（男）", "古巴人（女）", "智利人（女）"],
    "cubano": ["古巴人（女）", "西班牙人（男）", "智利人（男）"],
    "cubana": ["古巴人（男）", "西班牙人（女）", "智利人（女）"],
    "chileno": ["智利人（女）", "西班牙人（男）", "古巴人（男）"],
    "chilena": ["智利人（男）", "西班牙人（女）", "古巴人（女）"],
    "mexicano": ["墨西哥人（女）", "西班牙人（男）", "古巴人（男）"],
    "mexicana": ["墨西哥人（男）", "西班牙人（女）", "古巴人（女）"],
    "argentino": ["阿根廷人（女）", "西班牙人（男）", "墨西哥人（男）"],
    "argentina": ["阿根廷人（男）", "西班牙人（女）", "墨西哥人（女）"],
    "panameño": ["巴拿马人（女）", "古巴人（男）", "墨西哥人（男）"],
    "panameña": ["巴拿马人（男）", "古巴人（女）", "墨西哥人（女）"],
    "latinoamericano": ["拉丁美洲的（阴）；拉丁美洲人（女）", "西班牙人（男）", "阿根廷人（男）"],
    "latinoamericana": ["拉丁美洲的（阳）；拉丁美洲人（男）", "西班牙人（女）", "阿根廷人（女）"],
    "chino@汉语，中文": ["西班牙语", "英语", "德语"],
    "chino@中国人（男）": ["中国人（女）", "西班牙人（男）", "墨西哥人（男）"],
    "china": ["中国人（男）", "西班牙人（女）", "墨西哥人（女）"],
    "alemán": ["西班牙语", "汉语，中文", "英语"],
    "inglés": ["西班牙语", "汉语，中文", "德语"],
    "lengua": ["国家", "城市", "学校"],
    "país": ["城市", "语言", "学校"],
    "estudiante": ["教师（男）", "医生（男）", "青年人（男/女通用）"],
    "alumno": ["学生（女）", "教师（男）", "医生（男）"],
    "alumna": ["学生（男）", "教师（女）", "医生（女）"],
    "profesor": ["教师（女）", "学生（男）", "医生（男）"],
    "profesora": ["教师（男）", "学生（女）", "医生（女）"],
    "médico": ["医生（女）", "教师（男）", "学生（男）"],
    "médica": ["医生（男）", "教师（女）", "学生（女）"],
    "mi": ["我们的", "你的", "他的"],
    "su": ["我的", "我们的", "你的"],
    "nuestro": ["我的", "你的", "他的"],
    "nuestra": ["我的", "你的", "她的"],
    "este": ["那个", "这些", "那些"],
    "esta": ["那个", "这些", "那些"],
    "estos": ["这个", "那个", "那些"],
    "estas": ["这个", "那个", "那些"],
    "esos": ["这个", "这些", "那个"],
    "esas": ["这个", "这些", "那个"],
    "ese": ["这个", "这些", "那些"],
    "esa": ["这个", "这些", "那些"],
    "todo": ["每个", "某些", "没有"],
    "toda": ["每个", "某些", "没有"],
    "cada": ["一些", "很多", "所有"],
    "otro": ["这个", "那个", "同一个"],
    "otra": ["这个", "那个", "同一个"],
    "varios": ["每一个", "所有的", "很多的"],
    "varias": ["每一个", "所有的", "很多的"],
    "mucho": ["很少", "一点", "全部"],
    "mucha": ["很少", "一点", "全部"],
    "solo": ["同样，也", "总是", "已经；好了"],
    "él": ["她，它（阴性）", "我", "你"],
    "ella": ["他", "我", "你"],
    "ellos": ["她们；它们（阴性）", "我", "你"],
    "ellas": ["他们", "我", "你"],
    "lo": ["她，它，您（女性）（第三人称单数阴性宾格代词）", "我", "你"],
    "la": ["他，它，您（男性）（第三人称单数阳性宾格代词）", "我", "你"],
    "los@代词": ["她们，你们（礼貌式，阴性宾格代词）", "我", "您"],
    "las@代词": ["他们，你们（礼貌式，阳性/混合宾格代词）", "我", "您"],
}

# 词性 → 默认西语缩写（教材未给 pe 时使用）
DEFAULT_PE = {
    "名词": "s.",
    "动词": "v.",
    "形容词": "adj.",
    "副词": "adv.",
    "代词": "pron.",
    "介词": "prep.",
    "感叹词": "interj.",
    "短语": "loc.",
    "固定短语": "loc.",
    "地名": "n. p.",
    "过去分词/形容词": "adj.",
    "及物动词": "tr.",
    "不及物动词": "intr.",
    "反身动词": "prnl.",
    "动词变位形式": "v.",
    "句型结构": "estructura",
    "系动词": "v. cop.",
    "数词": "num.",
    "冠词": "art.",
    "连词": "conj.",
    "疑问词": "interr.",
}

# 逐条指定的缩写（比默认更贴切的优先）
PE_DEFAULT = {
    "buenos días": "loc.",
    "mucho gusto": "loc.",
    "¡Qué va!": "interj.",
    "Cuba": "n. p.",
    "China": "n. p.",
    "Alemania": "n. p.",
    "Lima": "n. p.",
    "Perú": "n. p.",
    "España": "n. p.",
    "lo mismo": "loc.",
    "por la tarde": "loc.",
    "por la noche": "loc.",
    "trabajo de casa": "loc.",
}


def _pos_class(pos):
    """把词性归到大类，用于挑选干扰项。"""
    for k in ("动词变位形式", "句型结构", "动词", "名词", "形容词", "副词",
              "介词", "代词", "数词", "冠词", "感叹词", "短语", "固定短语", "疑问"):
        if k in pos:
            return k
    return "其他"


# 语义场细分：同一场内挑选的干扰项区分度更好
SEM_FIELD = {
    # 疑问类
    "cómo": "疑问", "cuánto": "疑问", "cuánta": "疑问", "dónde": "疑问",
    "qué": "疑问", "quién": "疑问", "quiénes": "疑问", "por qué": "疑问",
    # 人称代词
    "yo": "人称", "tú": "人称", "él": "人称", "ella": "人称", "ellos": "人称",
    "ellas": "人称", "usted": "人称", "ustedes": "人称", "nos": "人称",
    "me": "人称", "te": "人称", "se": "人称", "mi": "人称", "su": "人称",
    "nuestro": "人称", "nuestra": "人称", "lo": "人称", "la": "人称",
    # 数词
    "dos": "数词", "tres": "数词", "cuatro": "数词", "cinco": "数词",
    "seis": "数词", "siete": "数词", "ocho": "数词", "nueve": "数词",
    "once": "数词", "uno": "数词", "una": "数词",
    # 国籍
    "español": "国籍", "española": "国籍", "cubano": "国籍", "cubana": "国籍",
    "chileno": "国籍", "chilena": "国籍", "mexicano": "国籍", "mexicana": "国籍",
    "panameño": "国籍", "panameña": "国籍", "argentino": "国籍",
    "argentina": "国籍", "latinoamericano": "国籍", "latinoamericana": "国籍",
    "chino": "国籍", "china": "国籍",
    # 国家地名
    "Cuba": "地名", "China": "地名", "Alemania": "地名", "España": "地名",
    "Lima": "地名", "Perú": "地名",
    # 家庭
    "padre": "家庭", "madre": "家庭", "hijo": "家庭", "hija": "家庭",
    "hermano": "家庭", "hermana": "家庭", "abuelo": "家庭", "abuela": "家庭",
    "tío": "家庭", "tía": "家庭", "primo": "家庭", "prima": "家庭",
    "sobrino": "家庭", "sobrina": "家庭", "familia": "家庭",
    # 校园
    "alumno": "校园", "alumna": "校园", "estudiante": "校园", "profesor": "校园",
    "profesora": "校园", "asignatura": "校园", "lección": "校园", "examen": "校园",
    "facultad": "校园", "instituto": "校园", "colegio": "校园", "secundaria": "校园",
    "bachillerato": "校园", "horario": "校园", "universidad": "校园", "curso": "校园",
    # 时间
    "tarde": "时间", "hora": "时间", "día": "时间", "mañana": "时间",
    "noche": "时间", "fin de semana": "时间", "ahora": "时间", "antes": "时间",
    "después": "时间", "siempre": "时间", "nunca": "时间", "todavía": "时间",
    "jornada": "时间", "semana": "时间", "mes": "时间", "año": "时间",
    "verano": "时间", "invierno": "时间",
    # 场所
    "casa": "场所", "escuela": "场所", "hospital": "场所", "ciudad": "场所",
    "calle": "场所", "biblioteca": "场所", "cocina": "场所", "dormitorio": "场所",
    "habitación": "场所", "cama": "场所", "mesa": "场所", "silla": "场所",
    "comedor": "场所", "residencia": "场所", "campus": "场所",
    # 饮食
    "pan": "饮食", "leche": "饮食", "agua": "饮食", "carne": "饮食",
    "pescado": "饮食", "fruta": "饮食", "verdura": "饮食", "queso": "饮食",
    "pollo": "饮食", "huevo": "饮食", "arroz": "饮食", "café": "饮食",
    "almuerzo": "饮食", "desayuno": "饮食", "cena": "饮食", "zanahoria": "饮食",
    "tomate": "饮食", "cebolla": "饮食", "papa": "饮食", "patata": "饮食",
    # 身体
    "cabeza": "身体", "mano": "身体", "pie": "身体", "ojo": "身体",
    "boca": "身体", "nariz": "身体", "oreja": "身体", "brazo": "身体",
    "pierna": "身体", "dedo": "身体", "pelo": "身体", "diente": "身体",
    # 衣物
    "camisa": "衣物", "pantalón": "衣物", "vestido": "衣物", "falda": "衣物",
    "abrigo": "衣物", "zapato": "衣物", "gorra": "衣物", "bufanda": "衣物",
    # 颜色
    "rojo": "颜色", "azul": "颜色", "verde": "颜色", "blanco": "颜色",
    "negro": "颜色", "amarillo": "颜色", "gris": "颜色",
    # 形容词·性质
    "bueno": "性质", "malo": "性质", "grande": "性质", "pequeño": "性质",
    "nuevo": "性质", "viejo": "性质", "joven": "性质", "alto": "性质",
    "bajo": "性质", "largo": "性质", "corto": "性质", "gordo": "性质",
    "delgado": "性质", "bonito": "性质", "guapo": "性质", "feo": "性质",
    "limpio": "性质", "sucio": "性质", "caro": "性质", "barato": "性质",
    "fácil": "性质", "difícil": "性质", "ocupado": "性质", "libre": "性质",
    "contento": "性质", "cansado": "性质", "simpático": "性质",
    "inteligente": "性质", "triste": "性质", "enfermo": "性质",
    "aburrido": "性质", "divertido": "性质", "contento": "性质",
    "real": "性质", "recargado": "性质", "apretado": "性质",
    "estudiantil": "性质", "mayor": "性质", "menor": "性质",
    # 介词
    "de": "介词", "en": "介词", "con": "介词", "sin": "介词", "para": "介词",
    "por": "介词", "hasta": "介词", "desde": "介词", "sobre": "介词",
    "entre": "介词", "hacia": "介词",
}


def _field_of(w):
    return SEM_FIELD.get(w, "")


# ══════════════════════════════════════════════════════════
# 句型结构：结构解析与朗读文本
# ══════════════════════════════════════════════════════════
STRUCT_PARSE = {
    "al + inf.": [
        ["al", "= a + el，介词与冠词的缩合形式"],
        ["+ inf.", "= 后面接动词原形，构成时间状语从句"],
        ["例", "Al llegar a casa, te llamo."],
    ],
    "tener que + inf.": [
        ["tener que", "= 必须（义务表达）"],
        ["+ inf.", "= 后面接动词原形"],
        ["例", "Tengo que estudiar español."],
    ],
    "volver a + inf.": [
        ["volver a", "= 再次、重新（动词短语）"],
        ["+ inf.", "= 后面接动词原形"],
        ["例", "Vuelvo a leer el libro."],
    ],
    "no... hasta": [
        ["no", "= 否定词，加强语气"],
        ["... hasta", "= 直到……才"],
        ["例", "No llegaré hasta las ocho."],
    ],
    "llevar + 表示时间的名词 + 地点": [
        ["llevar", "= 待在（某地）、持续（某时段）"],
        ["+ 表示时间的名词 + 地点", "= 表示在某地待了多久"],
        ["例", "Llevo dos años en Hainan."],
    ],
}

STRUCT_SAY = {
    "al + inf.": "al más infinitivo",
    "tener que + inf.": "tener que más infinitivo",
    "volver a + inf.": "volver a más infinitivo",
    "no... hasta": "no hasta",
    "llevar + 表示时间的名词 + 地点": "llevar más",
}

# ══════════════════════════════════════════════════════════
# 例句：教材风格的基础例句（按词条给出）
# ══════════════════════════════════════════════════════════
EXAMPLES = {
    "cómo": ("¿Cómo estás?", "你好吗？"),
    "llamarse": ("Me llamo Carlos.", "我叫卡洛斯。"),
    "hola": ("¡Hola, Ana! ¿Qué tal?", "你好，安娜！最近怎么样？"),
    "bueno": ("Este libro es muy bueno.", "这本书很好。"),
    "buena": ("Esta casa es muy buena.", "这栋房子很好。"),
    "día": ("Hoy es un día bonito.", "今天是个漂亮的日子。"),
    "buenos días": ("Buenos días, ¿un café, por favor?", "早上好，来杯咖啡吧。"),
    "yo": ("Yo soy de China.", "我是中国人。"),
    "ser": ("Yo soy estudiante de español.", "我是西班牙语专业的学生。"),
    "y": ("Pan y queso, por favor.", "请给我面包和奶酪。"),
    "tú": ("Tú hablas español muy bien.", "你西班牙语说得很好。"),
    "ellos": ("Ellos son mis hermanos.", "他们是我的兄弟。"),
    "mi": ("Mi hermana se llama Ana.", "我姐姐叫安娜。"),
    "amigo": ("Es un amigo de la escuela.", "他是学校的一个朋友。"),
    "amiga": ("Ella es mi amiga de la escuela.", "她是我学校的朋友。"),
    "ella": ("Ella se llama María.", "她叫玛丽亚。"),
    "él": ("Él es mi hermano.", "他是我哥哥。"),
    "usted": ("Usted es muy amable.", "您很和蔼。"),
    "ustedes": ("Ustedes son muy amables.", "您们都很和蔼。"),
    "español": ("Mi profesor es español.", "我的男老师是西班牙人。"),
    "española": ("Ella es española.", "她是西班牙人。"),
    "cubano": ("Mi amigo es cubano.", "我朋友是古巴人。"),
    "cubana": ("Ella es cubana.", "她是古巴人。"),
    "chileno": ("Mi vecino es chileno.", "我邻居是智利人。"),
    "chilena": ("Ella es chilena.", "她是智利人。"),
    "encantado": ("Encantado de conocerte.", "很高兴认识你。"),
    "encantada": ("Encantada de conocerte.", "很高兴认识你。"),
    "de": ("El libro de Ana.", "安娜的书。"),
    "conocer": ("¿Conoces a Pedro?", "你认识佩德罗吗？"),
    "los@代词": ("Los conozco muy bien.", "我很了解他们。"),
    "las@代词": ("Las conozco muy bien.", "我很了解她们。"),
    "los": ("Los estudiantes están aquí.", "学生们在这儿。"),
    "las": ("Las clases son interesantes.", "这些课很有意思。"),
    "mucho gusto": ("Mucho gusto, soy Ana.", "很高兴认识你，我是安娜。"),
    "profesor": ("El profesor explica la lección.", "老师在讲课。"),
    "profesora": ("Mi profesora es muy simpática.", "我老师很和蔼。"),
    "sí": ("Sí, quiero un café.", "是的，我想要一杯咖啡。"),
    "chino@汉语，中文": ("El chino es un idioma difícil.", "汉语是一门难学的语言。"),
    "chino": ("Mi amigo es chino.", "我朋友是中国人。"),
    "ah": ("¡Ah, ya entiendo!", "啊，我明白了！"),
    "nuestro": ("Nuestro país es muy grande.", "我们的国家很大。"),
    "nuestra": ("Nuestra clase es interesante.", "我们的课很有趣。"),
    "entonces": ("Entonces, ¿qué hacemos?", "那么，我们做什么？"),
    "su": ("Su casa está cerca.", "他家很近。"),
    "alumno": ("El alumno lee un libro.", "那个学生在读书。"),
    "alumna": ("La alumna habla muy bien.", "那个女学生说得很好。"),
    "quién": ("¿Quién es él?", "他是谁？"),
    "quiénes": ("¿Quiénes son ellos?", "他们是谁？"),
    "el": ("El libro está en la mesa.", "书在桌子上。"),
    "chico": ("El chico juega al fútbol.", "那个男孩在踢足球。"),
    "chica": ("La chica estudia español.", "那个女孩学西班牙语。"),
    "mexicano": ("Mi primo es mexicano.", "我表哥是墨西哥人。"),
    "mexicana": ("Ella es mexicana.", "她是墨西哥人。"),
    "las": ("Las flores son bonitas.", "这些花很漂亮。"),
    "dos": ("Tengo dos hermanos.", "我有两个兄弟。"),
    "estudiante": ("Soy estudiante de medicina.", "我是医学专业的学生。"),
    "esos": ("Esos libros son míos.", "那些书是我的。"),
    "esas": ("Esas carpetas son tuyas.", "那些文件夹是你的。"),
    "joven": ("Ese joven estudia aquí.", "那位年轻人在这里学习。"),
    "ellas": ("Ellas son mis amigas.", "她们是我的朋友。"),
    "ese": ("Ese hombre es mi tío.", "那个男人是我叔叔。"),
    "esa": ("Esa tienda cierra pronto.", "那家商店很快就关门。"),
    "no": ("No, no quiero azúcar.", "不，我不要糖。"),
    "panameño": ("Mi amigo es panameño.", "我朋友是巴拿马人。"),
    "panameña": ("Ella es panameña.", "她是巴拿马人。"),
    "novio": ("Mi novio es muy simpático.", "我男朋友很和蔼。"),
    "novia": ("Mi novia estudia medicina.", "我女朋友学医学。"),
    "¡Qué va!": ("¡Qué va! No es así.", "才不是！不是这样的。"),
    "solo": ("Solo hay un problema.", "只有一个问题。"),
    "estar": ("Estoy en casa.", "我在家。"),
    "tres": ("Hay tres sillas en la sala.", "客厅里有三把椅子。"),
    "latinoamericano": ("Soy latinoamericano.", "我是拉丁美洲人。"),
    "latinoamericana": ("Ella es latinoamericana.", "她是拉丁美洲人。"),
    "argentino": ("Mi amigo es argentino.", "我朋友是阿根廷人。"),
    "argentina": ("Ella es argentina.", "她是阿根廷人。"),
    "Cuba": ("Mi familia es de Cuba.", "我家是古巴的。"),
    "Carlos": ("Carlos es mi amigo.", "卡洛斯是我的朋友。"),
    "tarde@副词": ("Lo siento, llego tarde.", "抱歉，我迟到了。"),
    "tarde": ("Es de tarde.", "已经是下午了。"),
    "bien": ("Hablo bien el español.", "我西班牙语说得很好。"),
    "gracias": ("Muchas gracias por tu ayuda.", "非常感谢你的帮助。"),
    "le": ("Le doy el libro.", "我把书给他。"),
    "presentar": ("Voy a presentar a mi amigo.", "我要介绍我的朋友。"),
    "dónde": ("¿Dónde está la estación?", "车站在哪里？"),
    "también": ("Yo también quiero ir.", "我也想去。"),
    "pero": ("Es pequeño, pero muy cómodo.", "它很小，但很舒服。"),
    "ahora": ("Ahora estoy trabajando.", "我现在正在工作。"),
    "China": ("Mi familia es de China.", "我家是中国的。"),
    "china": ("Ella es china.", "她是中国人。"),
    "enseñar": ("Me enseña a cocinar.", "他教我做饭。"),
    "lengua": ("El español es una lengua bonita.", "西班牙语是一门优美的语言。"),
    "en": ("El libro está en la mesa.", "书在桌子上。"),
    "uno": ("Quiero un café, por favor.", "我想要一杯咖啡。"),
    "una": ("Tengo una hermana.", "我有一个姐姐。"),
    "universidad": ("Estudio en la universidad.", "我在大学学习。"),
    "este": ("Este libro es mío.", "这本书是我的。"),
    "esta": ("Esta casa es muy grande.", "这栋房子很大。"),
    "país": ("España es un país bonito.", "西班牙是个美丽的国家。"),
    "hispano hablante": ("Mi abuelo es hispanohablante.", "我爷爷是说西班牙语的人。"),
    "ocupado": ("Estoy ocupado esta tarde.", "我今天下午没空。"),
    "ocupada": ("La sala está ocupada.", "会议室被占了。"),
    "contento": ("Estoy contento con mi trabajo.", "我对我的工作很满意。"),
    "contenta": ("Está contenta con el regalo.", "她对礼物很满意。"),
    "cuatro": ("Somos cuatro en la familia.", "我们家四口人。"),
    "Alemania": ("Mi hermana vive en Alemania.", "我姐姐住在德国。"),
    "estudiar": ("Estudio español por la noche.", "我晚上学西班牙语。"),
    "alemán": ("El alemán es difícil.", "德语很难。"),
    "tener": ("Tengo dos hermanos.", "我有两个兄弟。"),
    "mucho": ("Hay mucha gente en la calle.", "街上人很多。"),
    "mucha": ("Hay mucha comida.", "吃的很多。"),
    "clase": ("La clase empieza a las nueve.", "课九点开始。"),
    "todo": ("Todo está en su sitio.", "一切都在原处。"),
    "toda": ("Toda la clase trabaja hoy.", "全班今天都在忙。"),
    "siempre": ("Siempre desayuno a las siete.", "我总是七点吃早饭。"),
    "muy": ("El café está muy caliente.", "咖啡很烫。"),
    "me": ("Me llamo Ana.", "我叫安娜。"),
    "preguntar": ("Quiero preguntar una cosa.", "我想问一件事。"),
    "pues": ("Pues, no sé.", "嗯，我不知道。"),
    "varios": ("Tengo varios libros.", "我有几本书。"),
    "varias": ("Tengo varias ideas.", "我有几个想法。"),
    "hombre": ("El hombre lee el periódico.", "那个男人在看报纸。"),
    "mujer": ("Esa mujer es profesora.", "那位女士是老师。"),
    "cada": ("Cada alumno trae un libro.", "每个学生带一本书。"),
    "encargarse": ("Me encargo de las tareas.", "我负责这些作业。"),
    "asignatura": ("¿Cuál es tu asignatura favorita?", "你最喜欢的科目是什么？"),
    "lectura": ("La lectura es muy interesante.", "这篇阅读很有意思。"),
    "gramática": ("La gramática española es difícil.", "西班牙语语法很难。"),
    "conversación": ("La conversación fue larga.", "这次谈话很长。"),
    "otro": ("Quiero otro café.", "我还想再来一杯咖啡。"),
    "otra": ("Busco otra casa.", "我在找另一栋房子。"),
    "cosa": ("¿Qué cosa quieres?", "你想要什么？"),
    "trabajar": ("Trabajo en un banco.", "我在银行工作。"),
    "casa": ("Voy a casa a las seis.", "我六点回家。"),
    "habitación": ("Mi habitación es pequeña.", "我的房间很小。"),
    "Lima": ("Lima es una ciudad grande.", "利马是座大城市。"),
    "Perú": ("El Perú es un país arqueológico.", "秘鲁是个考古资源丰富的国家。"),
    "familia": ("Mi familia es muy grande.", "我家人很多。"),
    "vivir": ("Vivo en Hainan.", "我住在海南。"),
    "padre": ("Mi padre trabaja en un hospital.", "我父亲在医院工作。"),
    "médico": ("Tengo que ir al médico.", "我得去看医生。"),
    "médica": ("Mi hermana es médica.", "我姐姐是医生。"),
    "hospital": ("El hospital está cerca.", "医院就在附近。"),
    "madre": ("Mi madre cocina muy bien.", "我母亲做饭很好。"),
    "inglés": ("El inglés es fácil.", "英语很容易。"),
    "colegio": ("Mi hija va al colegio andando.", "我女儿走路去上学。"),
    "hermano": ("Mi hermano tiene cinco años.", "我弟弟五岁。"),
    "hermana": ("Mi hermana estudia medicina.", "我姐姐学医学。"),
    "menor": ("Mi hermano es menor que yo.", "我弟弟比我小。"),
    "ir": ("Voy a la escuela en coche.", "我坐车去上学。"),
    "abuelo": ("Mi abuelo tiene ochenta años.", "我爷爷八十岁了。"),
    "abuela": ("Mi abuela cocina muy bien.", "我奶奶做饭很好。"),
    "ya": ("Ya he comido.", "我已经吃过了。"),
    "mayor": ("Mi hermano es mayor que yo.", "我哥哥比我大。"),
    "bachillerato": ("Estudio en el bachillerato.", "我读高中。"),
    "secundaria": ("En la secundaria hay muchos alumnos.", "中学里学生很多。"),
    "levantarse": ("Me levanto a las siete.", "我七点起床。"),
    "temprano": ("Hoy me levanto temprano.", "今天我起得早。"),
    "bañarse": ("Me baño por la mañana.", "我早上洗澡。"),
    "cepillarse": ("Me cepillo los dientes.", "我刷牙。"),
    "diente": ("Me duele un diente.", "我牙疼。"),
    "peinarse": ("Ella se peina por la mañana.", "她早上梳头。"),
    "después de": ("Después de clase, voy a casa.", "下课后我回家。"),
    "desayunar": ("Desayuno café con leche.", "我早餐喝牛奶咖啡。"),
    "primero": ("Primero hago ejercicio.", "我先锻炼。"),
    "llevar": ("Llevo una hora esperando.", "我等了一小时了。"),
    "escuela": ("Los niños van a la escuela.", "孩子们去上学。"),
    "luego": ("Luego vamos al cine.", "然后我们去看电影。"),
    "tomar": ("Tomo el autobús cada mañana.", "我每天早上坐公交。"),
    "autobús": ("El autobús llega a las ocho.", "公交八点到。"),
    "para": ("Este regalo es para ti.", "这礼物是给你的。"),
    "instituto": ("En el instituto hay una biblioteca.", "中学有个图书馆。"),
    "centro": ("El centro está en el centro.", "中心在市中心。"),
    "estudio": ("El estudio es mi lugar favorito.", "书房是我最喜欢的地方。"),
    "por la mañana": ("Hago deporte por la mañana.", "我早上运动。"),
    "por eso": ("Llueve, por eso no salgo.", "下雨了，所以我不出门。"),
    "regresar": ("Regreso a casa a las diez.", "我十点回家。"),
    "cuánto": ("¿Cuánto cuesta el libro?", "这本书多少钱？"),
    "cuánta": ("¿Cuánta leche quieres?", "你要多少牛奶？"),
    "señor": ("El señor García es mi jefe.", "加西亚先生是我老板。"),
    "señora": ("Buenas tardes, señora López.", "下午好，洛佩斯女士。"),
    "parecer": ("Me parece una buena idea.", "我觉得这是个好主意。"),
    "grande": ("Vivimos en una casa grande.", "我们住在大房子里。"),
    "ciudad": ("Madrid es una ciudad grande.", "马德里是座大城市。"),
    "bastante": ("El examen es bastante difícil.", "考试相当难。"),
    "allí": ("Estudio allí por la noche.", "我晚上在那儿学习。"),
    "con": ("Voy al cine con mis amigos.", "我和朋友去看电影。"),
    "verdad": ("La verdad es que tengo razón.", "事实是我是对的。"),
    "siete": ("Son las siete de la mañana.", "早上七点了。"),
    "suponer": ("Supongo que vendrás.", "我以为你会来。"),
    "sala de estar": ("La sala de estar es amplia.", "客厅很宽敞。"),
    "dormitorio": ("Mi dormitorio es pequeño.", "我的卧室很小。"),
    "cocina": ("La cocina es moderna.", "厨房很现代。"),
    "cuarto de baño": ("El cuarto de baño es pequeño.", "卫生间很小。"),
    "todavía": ("Todavía no he terminado.", "我还没做完。"),
    "qué@感叹副词/限定词": ("¡Qué vestido tan bonito!", "这条裙子真漂亮！"),
    "tan": ("Es tan grande que no cabe.", "它大得装不下。"),
    "recargado": ("Tengo un trabajo recargado.", "我的工作很繁重。"),
    "recargada": ("La agenda está recargada.", "日程排得很满。"),
    "tiempo": ("No tengo tiempo hoy.", "我今天没时间。"),
    "cinco": ("Son las cinco de la tarde.", "下午五点了。"),
    "hijo": ("Mi hijo tiene cinco años.", "我儿子五岁。"),
    "hija": ("Mi hija va al colegio.", "我女儿去上学。"),
    "primo": ("Mi primo vive en Madrid.", "我表哥住在马德里。"),
    "prima": ("Mi prima estudia medicina.", "我表姐学医学。"),
    "seis": ("Son las seis en punto.", "六点整。"),
    "sobrino": ("Mi sobrino cumple cinco años.", "我侄子五岁了。"),
    "sobrina": ("Mi sobrina es muy lista.", "我侄女很聪明。"),
    "tío": ("Mi tío vive en Madrid.", "我叔叔住在马德里。"),
    "tía": ("Mi tía es profesora de inglés.", "我姑姑是英语老师。"),
    "por qué": ("¿Por qué estudias español?", "你为什么学西班牙语？"),
    "hablar": ("Hablamos de la familia.", "我们谈论家庭。"),
    "más": ("Quiero más café.", "我还要咖啡。"),
    "vida": ("La vida es bonita.", "生活很美好。"),
    "España": ("España está en Europa.", "西班牙在欧洲。"),
    "casualidad": ("Fue una casualidad.", "那是巧合。"),
    "alegría": ("La alegría ilumina su cara.", "喜悦照亮了她的脸。"),
    "volver a + inf.": ("Vuelvo a leer el libro.", "我重新读这本书。"),
    "ver": ("Veo la luna desde aquí.", "我从这儿能看见月亮。"),
    "te": ("Te doy el libro.", "我把书给你。"),
    "qué": ("¿Qué quieres decir?", "你想说什么？"),
    "hacer": ("¿Qué haces ahora?", "你现在做什么？"),
    "por": ("Por mi trabajo, viajo mucho.", "因为我的工作，我经常出差。"),
    "aquí": ("Aquí hace mucho calor.", "这里很热。"),
    "venir": ("¿Vienes con nosotros?", "你跟我们一起来吗？"),
    "curso": ("El curso empieza en septiembre.", "课程九月开始。"),
    "verano": ("En verano vamos a la playa.", "夏天我们去海滩。"),
    "organizar": ("Voy a organizar una fiesta.", "我要组织一个聚会。"),
    "estos": ("Estos días son largos.", "这些日子很长。"),
    "estas": ("Estas flores son bonitas.", "这些花很漂亮。"),
    "año": ("Tengo veinte años.", "我二十岁。"),
    "llevar + 表示时间的名词 + 地点": ("Llevo dos años en Hainan.", "我在海南两年了。"),
    "medio": ("Es media hora de camino.", "路程半小时。"),
    "doctorado": ("Tiene un doctorado en historia.", "他有历史学博士学位。"),
    "sin": ("Un café sin azúcar, por favor.", "一杯不加糖的咖啡。"),
    "saber": ("No sé la respuesta.", "我不知道答案。"),
    "lo": ("Lo veo desde aquí.", "我从这儿能看见它。"),
    "la": ("La veo todos los días.", "我每天都见到她。"),
    "en realidad": ("En realidad, no tengo tiempo.", "实际上我没时间。"),
    "haber": ("Hay mucha gente aquí.", "这里人很多。"),
    "decir": ("¿Qué dices?", "你说什么？"),
    "lo mismo": ("Lo mismo de siempre.", "老样子。"),
    "en punto": ("Llega a las nueve en punto.", "九点整到。"),
    "comedor": ("El comedor está lleno.", "饭厅满了。"),
    "no... hasta": ("No llegaré hasta las ocho.", "我八点前到不了。"),
    "comenzar": ("La clase comienza a las nueve.", "课九点开始。"),
    "nueve": ("Son las nueve de la noche.", "晚上九点了。"),
    "leer": ("Leo el periódico cada mañana.", "我每天早上看报纸。"),
    "repasar": ("Repaso las notas antes del examen.", "考试前我复习笔记。"),
    "lección": ("La lección de hoy es difícil.", "今天的课很难。"),
    "estudiado": ("He estudiado la lección.", "我学过这节课了。"),
    "estudiada": ("La materia bien estudiada.", "那门课学得很好。"),
    "prepararse": ("Me preparo para el examen.", "我准备考试。"),
    "nuevo": ("Mi coche es nuevo.", "我的车是新的。"),
    "nueva": ("Tengo una idea nueva.", "我有个新想法。"),
    "ocho": ("Son las ocho de la mañana.", "早上八点了。"),
    "salir": ("Salgo de casa a las ocho.", "我八点出门。"),
    "residencia": ("La residencia está cerca.", "宿舍很近。"),
    "facultad": ("La facultad de derecho está aquí.", "法学院在这儿。"),
    "metro": ("El metro llega a las diez.", "地铁十点到。"),
    "horario": ("El horario de clases es flexible.", "课程时间很灵活。"),
    "apretado": ("El tren va apretado.", "火车里很挤。"),
    "apretada": ("La agenda está apretada.", "日程排得很满。"),
    "eso": ("¿Qué es eso?", "那是什么？"),
    "antes de": ("Antes de clase, desayuno.", "上课前我吃早饭。"),
    "jornada": ("La jornada de trabajo es larga.", "工作日很长。"),
    "real": ("El examen es real.", "考试是真的。"),
    "al mediodía": ("Al mediodía comemos.", "我们中午吃饭。"),
    "almorzar": ("Almuerzo a las dos.", "我两点吃午饭。"),
    "campus": ("El campus es muy grande.", "校园很大。"),
    "quedarse": ("Me quedo en casa hoy.", "我今天待在家。"),
    "biblioteca": ("Estudio en la biblioteca.", "我在图书馆学习。"),
    "casi": ("Casi termino el trabajo.", "我快干完了。"),
    "universitario": ("El precio universitario es especial.", "大学生价格优惠。"),
    "universitaria": ("La vida universitaria es dura.", "大学生活很辛苦。"),
    "si": ("Si llueve, no salgo.", "如果下雨，我不出门。"),
    "nos": ("Nos vemos mañana.", "我们明天见。"),
    "quedar": ("Queda un poco de café.", "还剩一点咖啡。"),
    "algo": ("Quiero algo de comer.", "我想吃点东西。"),
    "al + inf.": ("Al llegar a casa, te llamo.", "我到家的时候给你打电话。"),
    "apenas": ("Apenas tengo tiempo.", "我几乎没有时间。"),
    "respirar": ("Respira profundo.", "深呼吸。"),
    "almuerzo": ("El almuerzo está listo.", "午饭好了。"),
    "tener que + inf.": ("Tengo que estudiar español.", "我必须学西班牙语。"),
    "descansar": ("Necesito descansar.", "我需要休息。"),
    "hora": ("Es hora de irnos.", "该走了。"),
    "por la tarde": ("Trabajo por la tarde.", "我下午工作。"),
    "deporte": ("Hago deporte tres veces por semana.", "我一周运动三次。"),
    "por la noche": ("Leo el libro por la noche.", "我晚上看书。"),
    "trabajo de casa": ("Tengo mucho trabajo de casa.", "我家庭作业很多。"),
    "acostarse": ("Me acuesto a las once.", "我十一点睡觉。"),
    "once": ("Son las once de la noche.", "晚上十一点了。"),
    "estudiantil": ("El ambiente es estudiantil.", "氛围很学生气。"),
    "aunque": ("Aunque es difícil, me gusta.", "虽然很难，但我喜欢。"),
    "terminar": ("Termino el trabajo a las seis.", "我六点做完工作。"),
    "cansado": ("Estoy muy cansado hoy.", "我今天很累。"),
    "cansada": ("Mi hermana está cansada.", "我妹妹累了。"),
}

# 变位形式的例句（教材给的）
FORM_EX = {
    "te llamas": ("¿Cómo te llamas?", "你叫什么名字？"),
    "soy": ("Yo soy de China.", "我是中国人。"),
    "me llamo": ("Me llamo Ana.", "我叫安娜。"),
    "son": ("Ellos son mis hermanos.", "他们是我的兄弟。"),
    "se llama": ("Se llama Ana.", "她叫安娜。"),
    "es": ("Mi casa es en Hainan.", "我家在海南。"),
    "somos": ("Somos cuatro en la familia.", "我们家四口人。"),
    "eres": ("¿Eres estudiante?", "你是学生吗？"),
}


def build():
    rows = json.loads(SRC.read_text(encoding="utf-8"))
    out = []
    for r in rows:
        if r["kind"] == "name":
            continue  # 人名剔除，不进入词库

        w = r["w"]
        zh = r["zh"]
        pos = r["pos"]
        unit = r["unit"]
        grp = GROUPS.get(unit, unit)
        kind = r["kind"]

        item = {"w": w, "g": grp}

        # 词性标签
        if kind == "form":
            item["pos"] = "动词变位形式"
            item["pe"] = r["pe"] or "v."
        elif kind == "struct":
            item["pos"] = "句型结构"
            item["pe"] = "estructura"
        else:
            item["pos"] = pos
            item["pe"] = r["pe"] or PE_DEFAULT.get(w, DEFAULT_PE.get(pos, ""))

    # 缺 pe 的词条：按词性给默认西语缩写（避免卡片显示 undefined）
    # 见 PE_DEFAULT / DEFAULT_PE

        # 释义
        item["m"] = zh

        # 阴阳性 / 单复数（支持 w@m / w@pos / w 三级精确匹配）
        gen, num = gender_of(w, zh, pos)
        if kind in ("form", "struct"):
            gen, num = "无变化", "无变化"
        else:
            for gk in (f"{w}@{zh}", f"{w}@{pos}", w):
                if gk in GENDER_MAP:
                    gen, num = GENDER_MAP[gk]
                    break
        item["gen"] = gen
        item["num"] = num

        # 音标式读音：继承存量 A1 人工校验结果，否则用规则生成
        if w in PRON_MAP:
            item["pron"] = PRON_MAP[w]
        elif make_pron:
            item["pron"] = make_pron(w)
        else:
            item["pron"] = r["w"].upper()

        # 例句（支持 w@m / w@pos / w 三级精确匹配）
        if kind == "form":
            ex = FORM_EX.get(w, ("", ""))
        else:
            ex = ("", "")
            for ek in (f"{w}@{zh}", f"{w}@{pos}", w):
                if ek in EXAMPLES:
                    ex = EXAMPLES[ek]
                    break
        item["ex"] = ex[0]
        item["ez"] = ex[1]

        # 固定搭配（支持 w@m / w@pos / w 三级精确匹配）
        coll = None
        for ck in (f"{w}@{zh}", f"{w}@{pos}", w):
            if ck in COLL_MAP:
                coll = COLL_MAP[ck]
                break
        item["c"] = coll or r.get("c") or []

        # 语法小注
        item["t"] = r.get("t") or r.get("note") or ""

        # 动词变位表
        if "动词" in item["pos"] and kind != "form":
            item["v"] = conjugate(w)

        # 变位形式：归属动词
        if kind == "form":
            item["base"] = r.get("base", "")
            item["k"] = "form"

        # 句型结构：结构解析 + 朗读文本
        if kind == "struct":
            item["k"] = "struct"
            item["p"] = STRUCT_PARSE.get(w, [])
            item["say"] = STRUCT_SAY.get(w, w)

        out.append(item)

    # 干扰项需在全部条目定稿后统一分配
    for item in out:
        item["d"] = build_distractors(out, item, item["pos"])

    return out


def main():
    items = build()
    lines = ["const DATA_MOD1 = ["]
    for it in items:
        parts = [f'g:{json.dumps(it["g"], ensure_ascii=False)}',
                 f'w:{json.dumps(it["w"], ensure_ascii=False)}',
                 f'pos:{json.dumps(it["pos"], ensure_ascii=False)}']
        if it["pe"]:
            parts.append(f'pe:{json.dumps(it["pe"], ensure_ascii=False)}')
        parts += [f'gen:{json.dumps(it["gen"], ensure_ascii=False)}',
                  f'num:{json.dumps(it["num"], ensure_ascii=False)}',
                  f'pron:{json.dumps(it["pron"], ensure_ascii=False)}',
                  f'm:{json.dumps(it["m"], ensure_ascii=False)}',
                  f'd:{json.dumps(it["d"], ensure_ascii=False)}',
                  f'ex:{json.dumps(it["ex"], ensure_ascii=False)}',
                  f'ez:{json.dumps(it["ez"], ensure_ascii=False)}',
                  f'c:{json.dumps(it["c"], ensure_ascii=False)}']
        if it["t"]:
            parts.append(f't:{json.dumps(it["t"], ensure_ascii=False)}')
        if "v" in it:
            parts.append(f'v:{json.dumps(it["v"], ensure_ascii=False)}')
        if "base" in it:
            parts.append(f'base:{json.dumps(it["base"], ensure_ascii=False)}')
        if "p" in it:
            parts.append(f'p:{json.dumps(it["p"], ensure_ascii=False)}')
        if "say" in it:
            parts.append(f'say:{json.dumps(it["say"], ensure_ascii=False)}')
        if "k" in it:
            parts.append(f'k:{json.dumps(it["k"], ensure_ascii=False)}')
        lines.append("{" + ",".join(parts) + "},")
    lines.append("];")
    OUT.write_text("\n".join(lines), encoding="utf-8")

    from collections import Counter
    print(f"条目数：{len(items)}")
    print(f"按 kind：{dict(Counter(i.get('k','normal') for i in items))}")
    print(f"带变位表：{sum(1 for i in items if 'v' in i)}")
    print(f"缺例句：{sum(1 for i in items if not i['ex'])}")
    print(f"干扰项不足 3：{sum(1 for i in items if len(i['d'])<3)}")
    print(f"输出：{OUT}")


if __name__ == "__main__":
    main()
