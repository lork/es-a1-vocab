# -*- coding: utf-8 -*-
"""
《现代西班牙语（第一册）》词汇表 —— 从教材词汇表图片转录生成。

数据来源：用户提供的 7 张教材词汇表照片
  图1 = 1-3 第一页   图2 = 1-3 第二页
  图3 = 2-3         图4 = 3-3 第一页   图5 = 3-3 第二页（含补充词汇）
  图6 = 4-3 第一页  图7 = 4-3 第二页

字段：
  w     规范词条（教材中「x, y」并列书写的性数配对已拆为两个独立词条）
  pe    教材原词性缩写
  pos   词性（中文）
  zh    中文释义
  unit  所属单元
  kind  normal 普通词 / form 变位形式 / struct 句型结构 / name 人名 / place 地名
  pair  教材中以「x, y」并列书写的性数配对形式（拆分后两条记录共享同一 pair 值）
  base  kind=form 时所属的原形动词（并入该动词的一般现在时变位表）
  note  备注

设计约定（2026-12-23 与用户确认）：
  1. 教材中带逗号的「x, y」一律视为两个词（如 amigo, ga → amigo / amiga），
     拆成两条独立词条，各自作为可背诵条目存在。
  2. 两个单词本（A1单词 / 现代西班牙语第一册）完全独立，允许同形词重复，
     背诵进度互不影响。
  3. 教材单列的 8 条变位形式仍保留在词本中可被刷到，但归属于对应动词的
     一般现在时变位表（kind=form + base 字段），不在卡片里重复展示一套变位。
  4. 句型结构（kind=struct）使用独立的卡片样式。

用法：python3 scripts/gen_moderno1_vocab.py
"""

import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# (w, pe, pos, zh, unit, kind, pair, note)
ROWS = [
    # ===== 图1 · 1-3 左栏 =====
    ("cómo", "adv.", "疑问副词", "怎么", "1-3", "normal", "", ""),
    ("llamarse", "prnl.", "反身动词", "叫……名字", "1-3", "normal", "", ""),
    ("te llamas", "", "动词变位形式", "你叫", "1-3", "form", "", "llamarse 的陈述式变位"),
    ("Ana", "", "人名", "安娜（女子名）", "1-3", "name", "", "人名，按要求剔除"),
    ("hola", "interj.", "感叹词", "你好", "1-3", "normal", "", ""),
    ("bueno", "adj.", "形容词", "好", "1-3", "normal", "bueno,na", ""),
    ("buena", "adj.", "形容词", "好", "1-3", "normal", "bueno,na", ""),
    ("día", "m.", "名词", "天", "1-3", "normal", "", ""),
    ("buenos días", "", "短语", "早上好", "1-3", "normal", "", ""),
    ("Paco", "", "人名", "帕科（男子名）", "1-3", "name", "", "人名，按要求剔除"),
    ("yo", "pron.", "代词", "我", "1-3", "normal", "", ""),
    ("ser", "v.cop.", "系动词", "是", "1-3", "normal", "", ""),
    ("soy", "", "动词变位形式", "我是", "1-3", "form", "", "ser 的陈述式变位"),
    ("y", "conj.", "连词", "和，与", "1-3", "normal", "", ""),
    ("tú", "pron.", "代词", "你", "1-3", "normal", "", ""),
    ("me llamo", "", "动词变位形式", "我叫", "1-3", "form", "", ""),
    ("ellos", "pron.", "代词", "他们", "1-3", "normal", "", ""),
    ("son", "", "动词变位形式", "他（她）他们是；你们（礼貌式）是", "1-3", "form", "", ""),

    # ===== 图1 · 1-3 右栏 =====
    ("mi", "adj. pos.", "物主形容词", "我的", "1-3", "normal", "", ""),
    ("amigo", "m.", "名词", "朋友（男）", "1-3", "normal", "amigo, ga", ""),
    ("amiga", "f.", "名词", "朋友（女）", "1-3", "normal", "amigo, ga", ""),
    ("ella", "pron.", "代词", "她，它（阴性）", "1-3", "normal", "", ""),
    ("se llama", "", "动词变位形式", "他（她，您）叫", "1-3", "form", "", ""),
    ("Susana", "", "人名", "苏珊娜（女子名）", "1-3", "name", "", "人名，按要求剔除"),
    ("él", "pron.", "代词", "他", "1-3", "normal", "", "带重音符号，区别于定冠词 el"),
    ("Tomás", "", "人名", "托马斯（男子名）", "1-3", "name", "", "人名，按要求剔除"),
    ("ustedes", "pron.", "代词", "你们（礼貌式）", "1-3", "normal", "", ""),
    ("español", "m.", "名词", "西班牙人（男）", "1-3", "normal", "español, la", ""),
    ("española", "f.", "名词", "西班牙人（女）", "1-3", "normal", "español, la", ""),
    ("cubano", "m.", "名词", "古巴人（男）", "1-3", "normal", "cubano, na", ""),
    ("cubana", "f.", "名词", "古巴人（女）", "1-3", "normal", "cubano, na", ""),
    ("chileno", "m.", "名词", "智利人（男）", "1-3", "normal", "chileno, na", ""),
    ("chilena", "f.", "名词", "智利人（女）", "1-3", "normal", "chileno, na", ""),
    ("encantado", "p.p.", "过去分词/形容词", "很高兴……（男用）", "1-3", "normal", "encantado, da", "男性自称客套语"),
    ("encantada", "p.p.", "过去分词/形容词", "很高兴……（女用）", "1-3", "normal", "encantado, da", "女性自称客套语"),
    ("de", "prep.", "介词", "（表示所属、来源等关系）", "1-3", "normal", "", ""),
    ("conocer", "tr.", "及物动词", "认识，了解", "1-3", "normal", "", ""),
    ("los", "pron.", "代词", "他们，你们（礼貌式，阳性/混合宾格代词）", "1-3", "normal", "los, las", ""),
    ("las", "pron.", "代词", "她们，你们（礼貌式，阴性宾格代词）", "1-3", "normal", "los, las", ""),
    ("mucho gusto", "", "短语", "很高兴（认识你，您，你们，诸位）", "1-3", "normal", "", ""),

    # ===== 图2 · 1-3 第二页 左栏 =====
    ("es", "", "动词变位形式", "您（他，她，它）是……", "1-3", "form", "", "ser 的陈述式变位；教材释义跨行"),
    ("usted", "pron.", "代词", "您", "1-3", "normal", "", ""),
    ("profesor", "m.", "名词", "教师（男）", "1-3", "normal", "profesor, ra", ""),
    ("profesora", "f.", "名词", "教师（女）", "1-3", "normal", "profesor, ra", ""),
    ("sí", "adv.", "副词", "是的，对", "1-3", "normal", "", ""),
    ("chino", "m.", "名词", "汉语，中文", "1-3", "normal", "", ""),
    ("ah", "interj.", "感叹词", "啊", "1-3", "normal", "", ""),
    ("nuestro", "adj. pos.", "物主形容词", "我们的", "1-3", "normal", "nuestro, tra", ""),
    ("nuestra", "adj. pos.", "物主形容词", "我们的", "1-3", "normal", "nuestro, tra", ""),
    ("entonces", "adv.", "副词", "那么", "1-3", "normal", "", ""),
    ("somos", "", "动词变位形式", "我们是", "1-3", "form", "", "ser 的陈述式变位"),
    ("su", "adj. pos.", "物主形容词", "您（诸位，他[们]，她[们]）的", "1-3", "normal", "", ""),
    ("alumno", "m.", "名词", "学生（男）", "1-3", "normal", "alumno, na", ""),
    ("alumna", "f.", "名词", "学生（女）", "1-3", "normal", "alumno, na", ""),
    ("quién", "pron.", "疑问代词", "谁（单数）", "1-3", "normal", "quién, es", ""),
    ("quiénes", "pron.", "疑问代词", "谁，哪几位（复数）", "1-3", "normal", "quién, es", ""),
    ("el", "art.", "冠词", "（单数阳性定冠词）", "1-3", "normal", "", ""),
    ("chico", "m.", "名词", "小伙子；男孩", "1-3", "normal", "chico, ca", ""),
    ("chica", "f.", "名词", "小姑娘；女孩", "1-3", "normal", "chico, ca", ""),

    # ===== 图2 · 1-3 第二页 右栏 =====
    ("mexicano", "m.", "名词", "墨西哥人（男）", "1-3", "normal", "mexicano, na", ""),
    ("mexicana", "f.", "名词", "墨西哥人（女）", "1-3", "normal", "mexicano, na", ""),
    ("chino", "m.", "名词", "中国人（男）", "1-3", "normal", "chino, na", "与「汉语，中文」为同形不同义"),
    ("china", "f.", "名词", "中国人（女）", "1-3", "normal", "chino, na", ""),
    ("las", "art.", "冠词", "（复数阴性定冠词）", "1-3", "normal", "", ""),
    ("dos", "num.", "数词", "二，两个", "1-3", "normal", "", ""),
    ("estudiante", "m.f.", "名词", "学生（男/女通用）", "1-3", "normal", "", ""),
    ("eres", "", "动词变位形式", "你是", "1-3", "form", "", "ser 的陈述式变位"),
    ("esos", "adj. dem.", "指示形容词", "那些", "1-3", "normal", "esos, as", ""),
    ("esas", "adj. dem.", "指示形容词", "那些", "1-3", "normal", "esos, as", ""),
    ("joven", "m.f.", "名词", "青年人（男/女通用）", "1-3", "normal", "", ""),
    ("ellos", "pron.", "代词", "他们（含男女混合）；它们（阳性）", "1-3", "normal", "ellos, las", "与 1-3 左栏「他们」为同形词"),
    ("ellas", "pron.", "代词", "她们；它们（阴性）", "1-3", "normal", "ellos, las", ""),
    ("ese", "adj. dem.", "指示形容词", "那个", "1-3", "normal", "ese, sa", ""),
    ("esa", "adj. dem.", "指示形容词", "那个", "1-3", "normal", "ese, sa", ""),
    ("Manolo", "", "人名", "马诺罗（男子名）", "1-3", "name", "", "人名，按要求剔除"),
    ("no", "adv.", "副词", "不，不是", "1-3", "normal", "", ""),
    ("panameño", "m.", "名词", "巴拿马人（男）", "1-3", "normal", "panameño, ña", ""),
    ("panameña", "f.", "名词", "巴拿马人（女）", "1-3", "normal", "panameño, ña", ""),
    ("Elena", "", "人名", "艾莲娜（女子名）", "1-3", "name", "", "人名，按要求剔除"),
    ("novio", "m.", "名词", "男朋友；未婚夫", "1-3", "normal", "novio, via", ""),
    ("novia", "f.", "名词", "女朋友；未婚妻", "1-3", "normal", "novio, via", ""),
    ("¡Qué va!", "", "感叹词", "不是！哪里！", "1-3", "normal", "", ""),
    ("solo", "adv.", "副词", "只是，仅", "1-3", "normal", "", "作副词不变性数；作形容词 solo/sola 意为「独自的、唯一的」"),

    # ===== 图3 · 2-3 左栏 =====
    ("estar", "v.cop.", "系动词", "在，处于……状况", "2-3", "normal", "", ""),
    ("Mario", "", "人名", "马里奥（男子名）", "2-3", "name", "", "人名，按要求剔除"),
    ("Carmen", "", "人名", "卡门（女子名）", "2-3", "name", "", "人名，按要求剔除"),
    ("Fernando", "", "人名", "费尔南多（男子名）", "2-3", "name", "", "人名，按要求剔除"),
    ("tres", "num.", "数词", "三", "2-3", "normal", "", ""),
    ("latinoamericano", "adj. / m.", "形容词/名词", "拉丁美洲的（阳）；拉丁美洲人（男）", "2-3", "normal", "latinoamericano, na", ""),
    ("latinoamericana", "adj. / f.", "形容词/名词", "拉丁美洲的（阴）；拉丁美洲人（女）", "2-3", "normal", "latinoamericano, na", ""),
    ("argentino", "m.", "名词", "阿根廷人（男）", "2-3", "normal", "argentino, na", ""),
    ("argentina", "f.", "名词", "阿根廷人（女）", "2-3", "normal", "argentino, na", ""),
    ("Cuba", "", "地名", "古巴", "2-3", "place", "", "国家名"),
    ("los", "art.", "冠词", "（复数阳性定冠词）", "2-3", "normal", "", ""),
    ("Carlos", "", "人名", "卡洛斯（男子名）", "2-3", "name", "", "人名，按要求剔除"),
    ("Ramírez", "", "人名", "拉米雷斯（姓）", "2-3", "name", "", "姓氏，按要求剔除"),
    ("tarde", "f.", "名词", "下午", "2-3", "normal", "", "名词义"),
    ("bien", "adv.", "副词", "好", "2-3", "normal", "", ""),
    ("gracias", "f.pl.", "名词", "谢谢", "2-3", "normal", "", "仅复数形式"),
    ("le", "pron.", "代词", "您、他（她，它）（第三人称单数与格代词）", "2-3", "normal", "", ""),
    ("presentar", "tr.", "及物动词", "介绍", "2-3", "normal", "", ""),
    ("dónde", "adv.", "疑问副词", "（在）哪里", "2-3", "normal", "", ""),
    ("también", "adv.", "副词", "同样，也", "2-3", "normal", "", ""),
    ("pero", "conj.", "连词", "但是", "2-3", "normal", "", ""),
    ("ahora", "adv.", "副词", "现在", "2-3", "normal", "", ""),
    ("China", "", "地名", "中国", "2-3", "place", "", "国家名"),
    ("enseñar", "tr.", "及物动词", "教，授课", "2-3", "normal", "", ""),
    ("lengua", "f.", "名词", "语言", "2-3", "normal", "", ""),
    ("en", "prep.", "介词", "在……里（上）", "2-3", "normal", "", ""),
    ("uno", "art. / num.", "不定冠词/数词", "一个（阳性）", "2-3", "normal", "uno, na", "阳性单数名词前短尾作 un（un café）"),
    ("una", "art. / num.", "不定冠词/数词", "一个（阴性）", "2-3", "normal", "uno, na", ""),
    ("universidad", "f.", "名词", "大学", "2-3", "normal", "", ""),
    ("este", "adj. dem.", "指示形容词", "这个", "2-3", "normal", "este, ta", ""),
    ("esta", "adj. dem.", "指示形容词", "这个", "2-3", "normal", "este, ta", ""),
    ("país", "m.", "名词", "国家", "2-3", "normal", "", ""),
    ("hispano hablante", "m.f.", "名词", "以西班牙语为母语的人", "2-3", "normal", "", "教材作两词分写，RAE 现规范为 hispanohablante；词条保留教材原样"),

    # ===== 图3 · 2-3 右栏 =====
    ("ocupado", "adj.", "形容词", "忙碌的", "2-3", "normal", "ocupado, da", ""),
    ("ocupada", "adj.", "形容词", "忙碌的", "2-3", "normal", "ocupado, da", ""),
    ("contento", "adj.", "形容词", "高兴的", "2-3", "normal", "contento,ta", ""),
    ("contenta", "adj.", "形容词", "高兴的", "2-3", "normal", "contento,ta", ""),
    ("Víctor", "", "人名", "维克多（男子名）", "2-3", "name", "", "人名，按要求剔除"),
    ("Pablo", "", "人名", "巴布罗（男子名）", "2-3", "name", "", "人名，按要求剔除"),
    ("Pilar", "", "人名", "比拉尔（女子名）", "2-3", "name", "", "人名，按要求剔除"),
    ("cuatro", "num.", "数词", "四", "2-3", "normal", "", ""),
    ("Alemania", "", "地名", "德国", "2-3", "place", "", "国家名"),
    ("estudiar", "tr.intr.", "及物/不及物动词", "学习", "2-3", "normal", "", ""),
    ("alemán", "m.", "名词", "德语", "2-3", "normal", "", ""),
    ("tener", "tr.", "及物动词", "有", "2-3", "normal", "", ""),
    ("mucho", "adj.", "形容词", "很多的", "2-3", "normal", "mucho, cha", ""),
    ("mucha", "adj.", "形容词", "很多的", "2-3", "normal", "mucho, cha", ""),
    ("clase", "f.", "名词", "（一节）课", "2-3", "normal", "", ""),
    ("todo", "adj.", "形容词", "所有的", "2-3", "normal", "todo, da", ""),
    ("toda", "adj.", "形容词", "所有的", "2-3", "normal", "todo, da", ""),
    ("siempre", "adv.", "副词", "总是", "2-3", "normal", "", ""),
    ("muy", "adv.", "副词", "很", "2-3", "normal", "", ""),
    ("me", "pron.", "代词", "我（单数第一人称宾格与格代词）", "2-3", "normal", "", ""),
    ("preguntar", "tr.", "及物动词", "提问", "2-3", "normal", "", ""),
    ("pues", "conj.", "连词", "嗯，是这样", "2-3", "normal", "", ""),
    ("varios", "adj. pl.", "形容词", "几个", "2-3", "normal", "varios, rias", "表「几个」固定用复数 varios / varias"),
    ("varias", "adj. pl.", "形容词", "几个", "2-3", "normal", "varios, rias", "表「几个」固定用复数 varios / varias"),
    ("hombre", "m.", "名词", "男人", "2-3", "normal", "", ""),
    ("mujer", "f.", "名词", "女人", "2-3", "normal", "", ""),
    ("cada", "adj.", "形容词", "每一个", "2-3", "normal", "", ""),
    ("encargarse", "prnl.", "反身动词", "担任，承办", "2-3", "normal", "", ""),
    ("asignatura", "f.", "名词", "课程", "2-3", "normal", "", ""),
    ("lectura", "f.", "名词", "阅读", "2-3", "normal", "", ""),
    ("gramática", "f.", "名词", "语法", "2-3", "normal", "", ""),
    ("conversación", "f.", "名词", "会话，谈话", "2-3", "normal", "", ""),
    ("otro", "adj.", "形容词", "其他的", "2-3", "normal", "otro, tra", ""),
    ("otra", "adj.", "形容词", "其他的", "2-3", "normal", "otro, tra", ""),
    ("cosa", "f.", "名词", "事情", "2-3", "normal", "", ""),
    ("trabajar", "tr.intr.", "及物/不及物动词", "工作，劳动", "2-3", "normal", "", ""),

    # ===== 图4 · 3-3 左栏 =====
    ("casa", "f.", "名词", "家，房子", "3-3", "normal", "", ""),
    ("Juan", "", "人名", "胡安（男子名）", "3-3", "name", "", "人名，按要求剔除"),
    ("habitación", "f.", "名词", "房间", "3-3", "normal", "", ""),
    ("Lima", "", "地名", "利马", "3-3", "place", "", "城市名"),
    ("Perú", "", "地名", "秘鲁", "3-3", "place", "", "国家名"),
    ("familia", "f.", "名词", "家庭", "3-3", "normal", "", ""),
    ("vivir", "intr.", "不及物动词", "住，生活", "3-3", "normal", "", ""),
    ("padre", "m.", "名词", "父亲", "3-3", "normal", "", ""),
    ("médico", "m.", "名词", "医生（男）", "3-3", "normal", "médico, ca", ""),
    ("médica", "f.", "名词", "医生（女）", "3-3", "normal", "médico, ca", ""),
    ("hospital", "m.", "名词", "医院", "3-3", "normal", "", ""),
    ("madre", "f.", "名词", "母亲", "3-3", "normal", "", ""),
    ("inglés", "m.", "名词", "英语", "3-3", "normal", "", ""),
    ("colegio", "m.", "名词", "小学", "3-3", "normal", "", ""),
    ("hermano", "m.", "名词", "哥哥；弟弟（兄弟）", "3-3", "normal", "hermano, na", ""),
    ("hermana", "f.", "名词", "姐姐；妹妹（姐妹）", "3-3", "normal", "hermano, na", ""),
    ("menor", "adj.", "形容词", "年纪较小的", "3-3", "normal", "", ""),
    ("ir", "intr.", "不及物动词", "去", "3-3", "normal", "", ""),
    ("abuelo", "m.", "名词", "爷爷；外公（祖父 / 外祖父）", "3-3", "normal", "abuelo, la", ""),
    ("abuela", "f.", "名词", "奶奶；外婆（祖母 / 外祖母）", "3-3", "normal", "abuelo, la", ""),
    ("ya", "adv.", "副词", "已经；好了", "3-3", "normal", "", ""),
    ("mayor", "adj.", "形容词", "年纪大的", "3-3", "normal", "", ""),

    # ===== 图4 · 3-3 右栏 =====
    ("bachillerato", "m.", "名词", "高中", "3-3", "normal", "", ""),
    ("secundaria", "f.", "名词", "中学", "3-3", "normal", "", ""),
    ("levantarse", "prnl.", "反身动词", "起床", "3-3", "normal", "", ""),
    ("temprano", "adv.", "副词", "早", "3-3", "normal", "", ""),
    ("bañarse", "prnl.", "反身动词", "泡澡", "3-3", "normal", "", ""),
    ("cepillarse", "prnl.", "反身动词", "刷牙", "3-3", "normal", "", ""),
    ("diente", "m.", "名词", "牙", "3-3", "normal", "", ""),
    ("peinarse", "prnl.", "反身动词", "梳头", "3-3", "normal", "", ""),
    ("después de", "loc.adv.", "固定短语", "在……之后", "3-3", "normal", "", ""),
    ("desayunar", "intr.", "不及物动词", "吃早饭", "3-3", "normal", "", ""),
    ("primero", "adv.", "副词", "首先", "3-3", "normal", "", ""),
    ("llevar", "tr.", "及物动词", "送去，带去", "3-3", "normal", "", ""),
    ("escuela", "f.", "名词", "学校", "3-3", "normal", "", ""),
    ("luego", "adv.", "副词", "之后", "3-3", "normal", "", ""),
    ("tomar", "tr.", "及物动词", "拿；乘坐", "3-3", "normal", "", ""),
    ("autobús", "m.", "名词", "公共汽车", "3-3", "normal", "", ""),
    ("para", "prep.", "介词", "为了", "3-3", "normal", "", ""),
    ("instituto", "m.", "名词", "中学", "3-3", "normal", "", ""),
    ("centro", "m.", "名词", "中心", "3-3", "normal", "", ""),
    ("estudio", "m.", "名词", "学习，研究", "3-3", "normal", "", ""),
    ("por la mañana", "loc.adv.", "固定短语", "上午", "3-3", "normal", "", ""),

    # ===== 图5 · 3-3 第二页 左栏 =====
    ("por eso", "conj.", "固定短语/连词", "因此", "3-3", "normal", "", ""),
    ("regresar", "intr.", "不及物动词", "回，返回", "3-3", "normal", "", ""),
    ("tarde", "adv.", "副词", "晚", "3-3", "normal", "", "副词义，与 2-3 名词义「下午」分列"),
    ("cuánto", "adj.:pron.", "疑问词", "多少", "3-3", "normal", "cuánto, ta", ""),
    ("cuánta", "adj.:pron.", "疑问词", "多少", "3-3", "normal", "cuánto, ta", ""),
    ("señor", "m.", "名词", "先生", "3-3", "normal", "señor, ra", ""),
    ("señora", "f.", "名词", "女士；太太", "3-3", "normal", "señor, ra", ""),
    ("José", "", "人名", "何塞（男子名）", "3-3", "name", "", "人名，按要求剔除"),
    ("parecer", "intr.", "不及物动词", "好像", "3-3", "normal", "", ""),
    ("grande", "adj.", "形容词", "大", "3-3", "normal", "", ""),
    ("ciudad", "f.", "名词", "城市", "3-3", "normal", "", ""),
    ("bastante", "adv.", "副词", "相当地", "3-3", "normal", "", ""),
    ("allí", "adv.", "副词", "那里", "3-3", "normal", "", ""),
    ("con", "prep.", "介词", "和，用", "3-3", "normal", "", ""),

    # ===== 图5 · 3-3 第二页 右栏 =====
    ("verdad", "f.", "名词", "真实", "3-3", "normal", "", ""),
    ("siete", "num.", "数词", "七", "3-3", "normal", "", ""),
    ("suponer", "tr.", "及物动词", "设想，猜测", "3-3", "normal", "", ""),
    ("sala de estar", "f.", "名词", "客厅", "3-3", "normal", "", ""),
    ("dormitorio", "m.", "名词", "卧室", "3-3", "normal", "", ""),
    ("cocina", "f.", "名词", "厨房", "3-3", "normal", "", ""),
    ("cuarto de baño", "m.", "名词", "卫生间", "3-3", "normal", "", ""),
    ("todavía", "adv.", "副词", "仍然，还", "3-3", "normal", "", ""),
    ("qué", "adv. / adj.", "感叹副词/限定词", "多么", "3-3", "normal", "", "用于感叹句 ¡Qué + 名词/形容词/副词!，形式不变"),
    ("tan", "adv.", "副词", "如此地", "3-3", "normal", "", ""),
    ("recargado", "adj.", "形容词", "繁重的", "3-3", "normal", "recargado, da", ""),
    ("recargada", "adj.", "形容词", "繁重的", "3-3", "normal", "recargado, da", ""),
    ("tiempo", "m.", "名词", "时间", "3-3", "normal", "", ""),

    # ===== 图5 · 补充词汇 PALABRAS ADICIONALES =====
    ("cinco", "num.", "数词", "五", "3-3 补充", "normal", "", ""),
    ("hijo", "m.", "名词", "儿子", "3-3 补充", "normal", "hijo, ja", ""),
    ("hija", "f.", "名词", "女儿", "3-3 补充", "normal", "hijo, ja", ""),
    ("primo", "m.", "名词", "堂兄弟；表兄弟", "3-3 补充", "normal", "primo, ma", ""),
    ("prima", "f.", "名词", "堂姐妹；表姐妹", "3-3 补充", "normal", "primo, ma", ""),
    ("seis", "num.", "数词", "六", "3-3 补充", "normal", "", ""),
    ("sobrino", "m.", "名词", "侄子；外甥", "3-3 补充", "normal", "sobrino, na", ""),
    ("sobrina", "f.", "名词", "侄女；外甥女", "3-3 补充", "normal", "sobrino, na", ""),
    ("tío", "m.", "名词", "伯父；叔叔；舅舅", "3-3 补充", "normal", "tío, a", ""),
    ("tía", "f.", "名词", "姑姑；阿姨；婶婶", "3-3 补充", "normal", "tío, a", ""),

    # ===== 图6 · 4-3 左栏 =====
    ("por qué", "adv.", "疑问副词", "为什么", "4-3", "normal", "", ""),
    ("hablar", "intr.", "不及物动词", "谈论", "4-3", "normal", "", "此处为「谈论」义，与 A1 词库的「说」为同词不同义"),
    ("más", "adv.", "副词", "更多地", "4-3", "normal", "", ""),
    ("vida", "f.", "名词", "生活", "4-3", "normal", "", ""),
    ("Yolanda", "", "人名", "约兰达（女子名）", "4-3", "name", "", "人名，按要求剔除"),
    ("España", "", "地名", "西班牙", "4-3", "place", "", "国家名"),
    ("casualidad", "f.", "名词", "偶然性", "4-3", "normal", "", ""),
    ("alegría", "f.", "名词", "欢乐，欣喜", "4-3", "normal", "", ""),
    ("volver a + inf.", "", "句型结构", "再一次，重新", "4-3", "struct", "", "动词短语结构"),
    ("ver", "tr.", "及物动词", "看见", "4-3", "normal", "", ""),
    ("te", "pron.", "代词", "你（第二人称单数宾格、与格代词）", "4-3", "normal", "", ""),
    ("qué", "pron.", "疑问代词", "什么", "4-3", "normal", "", "与 3-3 的形容词义「多么」分列"),
    ("hacer", "tr.", "及物动词", "做，干", "4-3", "normal", "", ""),
    ("por", "prep.", "介词", "（课文）在……；为了……", "4-3", "normal", "", ""),
    ("aquí", "adv.", "副词", "这里", "4-3", "normal", "", ""),
    ("venir", "intr.", "不及物动词", "来", "4-3", "normal", "", ""),
    ("curso", "m.", "名词", "学年；教程", "4-3", "normal", "", ""),
    ("verano", "m.", "名词", "夏天", "4-3", "normal", "", ""),
    ("organizar", "tr.", "及物动词", "组织", "4-3", "normal", "", ""),
    ("estos", "adj. dem.", "指示形容词", "这些", "4-3", "normal", "estos, tas", ""),
    ("estas", "adj. dem.", "指示形容词", "这些", "4-3", "normal", "estos, tas", ""),
    ("año", "m.", "名词", "年", "4-3", "normal", "", ""),
    ("llevar + 表示时间的名词 + 地点", "", "句型结构", "呆在……地方……时间", "4-3", "struct", "", "语法结构条目"),
    ("medio", "adj.", "形容词", "半", "4-3", "normal", "", ""),

    # ===== 图6 · 4-3 右栏 =====
    ("doctorado", "m.", "名词", "博士学位", "4-3", "normal", "", ""),
    ("sin", "prep.", "介词", "没有", "4-3", "normal", "", ""),
    ("saber", "tr.", "及物动词", "知道", "4-3", "normal", "", ""),
    ("lo", "pron.", "代词", "他，它，您（男性）（第三人称单数阳性宾格代词）", "4-3", "normal", "lo, la", ""),
    ("la", "pron.", "代词", "她，它，您（女性）（第三人称单数阴性宾格代词）", "4-3", "normal", "lo, la", ""),
    ("en realidad", "loc.adv.", "固定短语", "实际上", "4-3", "normal", "", ""),
    ("haber", "v.imp.", "无人称动词", "有", "4-3", "normal", "", ""),
    ("decir", "tr.", "及物动词", "说", "4-3", "normal", "", ""),
    ("lo mismo", "", "固定短语", "同样的事情", "4-3", "normal", "", ""),
    ("en punto", "loc.adv.", "固定短语", "整点", "4-3", "normal", "", ""),
    ("comedor", "m.", "名词", "饭厅，食堂", "4-3", "normal", "", ""),
    ("no... hasta", "", "句型结构", "直到……才", "4-3", "struct", "", ""),
    ("comenzar", "tr.intr.", "及物/不及物动词", "开始", "4-3", "normal", "", ""),
    ("nueve", "num.", "数词", "九", "4-3", "normal", "", ""),
    ("leer", "tr.intr.", "及物/不及物动词", "读，看", "4-3", "normal", "", ""),
    ("repasar", "tr.", "及物动词", "复习", "4-3", "normal", "", ""),
    ("lección", "f.", "名词", "功课", "4-3", "normal", "", ""),
    ("estudiado", "p.p.", "过去分词/形容词", "学过的", "4-3", "normal", "estudiado, da", ""),
    ("estudiada", "p.p.", "过去分词/形容词", "学过的", "4-3", "normal", "estudiado, da", ""),
    ("prepararse", "prnl.", "反身动词", "准备", "4-3", "normal", "", ""),
    ("nuevo", "adj.", "形容词", "新", "4-3", "normal", "nuevo, va", ""),
    ("nueva", "adj.", "形容词", "新", "4-3", "normal", "nuevo, va", ""),
    ("ocho", "num.", "数词", "八", "4-3", "normal", "", ""),
    ("salir", "intr.", "不及物动词", "离开", "4-3", "normal", "", ""),
    ("residencia", "f.", "名词", "公寓", "4-3", "normal", "", ""),
    ("facultad", "f.", "名词", "（院）系", "4-3", "normal", "", ""),
    ("metro", "m.", "名词", "地铁", "4-3", "normal", "", ""),
    ("horario", "m.", "名词", "作息时间", "4-3", "normal", "", ""),

    # ===== 图7 · 4-3 第二页 左栏 =====
    ("apretado", "adj.", "形容词", "拥挤的；紧要的", "4-3", "normal", "apretado, da", ""),
    ("apretada", "adj.", "形容词", "拥挤的；紧要的", "4-3", "normal", "apretado, da", ""),
    ("eso", "pron.", "代词", "那", "4-3", "normal", "", ""),
    ("antes de", "loc.adv.", "固定短语", "在……之前", "4-3", "normal", "", ""),
    ("jornada", "f.", "名词", "工作日", "4-3", "normal", "", ""),
    ("real", "adj.", "形容词", "真正的", "4-3", "normal", "", ""),
    ("al mediodía", "loc.adv.", "固定短语", "中午", "4-3", "normal", "", ""),
    ("almorzar", "intr.", "不及物动词", "吃午饭", "4-3", "normal", "", ""),
    ("campus", "m.", "名词", "大学校园", "4-3", "normal", "", ""),
    ("quedarse", "prnl.", "反身动词", "呆，留在", "4-3", "normal", "", ""),
    ("biblioteca", "f.", "名词", "图书馆", "4-3", "normal", "", ""),
    ("casi", "adv.", "副词", "几乎", "4-3", "normal", "", ""),
    ("universitario", "adj.", "形容词", "大学的", "4-3", "normal", "universitario, ria", ""),
    ("universitaria", "adj.", "形容词", "大学的", "4-3", "normal", "universitario, ria", ""),
    ("si", "conj.", "连词", "如果", "4-3", "normal", "", "注意与条件句 es si 的区别"),
    ("nos", "pron.", "代词", "我们（第一人称复数宾格、与格代词）", "4-3", "normal", "", ""),
    ("quedar", "intr.", "不及物动词", "剩下，还有", "4-3", "normal", "", ""),
    ("algo", "pron.", "代词", "一点的，一些", "4-3", "normal", "", ""),

    # ===== 图7 · 4-3 第二页 右栏 =====
    ("al + inf.", "", "句型结构", "当……时候；……就", "4-3", "struct", "", ""),
    ("apenas", "adv.", "副词", "几乎没有，几乎不", "4-3", "normal", "", ""),
    ("respirar", "tr.intr.", "及物/不及物动词", "呼吸", "4-3", "normal", "", ""),
    ("almuerzo", "m.", "名词", "午餐", "4-3", "normal", "", ""),
    ("tener que + inf.", "", "句型结构", "必须", "4-3", "struct", "", ""),
    ("descansar", "intr.", "不及物动词", "休息", "4-3", "normal", "", ""),
    ("hora", "f.", "名词", "小时", "4-3", "normal", "", ""),
    ("por la tarde", "", "固定短语", "下午", "4-3", "normal", "", ""),
    ("deporte", "m.", "名词", "运动", "4-3", "normal", "", ""),
    ("por la noche", "", "固定短语", "晚上", "4-3", "normal", "", ""),
    ("trabajo de casa", "loc. m.", "名词短语", "作业", "4-3", "normal", "", ""),
    ("acostarse", "prnl.", "反身动词", "上床睡觉", "4-3", "normal", "", ""),
    ("once", "num.", "数词", "十一", "4-3", "normal", "", ""),
    ("estudiantil", "adj.", "形容词", "学生的", "4-3", "normal", "", ""),
    ("aunque", "conj.", "连词", "虽然", "4-3", "normal", "", ""),
    ("terminar", "tr.", "及物动词", "结束", "4-3", "normal", "", ""),
    ("cansado", "adj.", "形容词", "累的，疲劳的", "4-3", "normal", "cansado, da", ""),
    ("cansada", "adj.", "形容词", "累的，疲劳的", "4-3", "normal", "cansado, da", ""),
]

FIELDS = ("w", "pe", "pos", "zh", "unit", "kind", "pair", "note")

# kind=form 的 8 条教材单列变位形式 → 归属的原形动词。
# 这些词条仍保留在词本中可被刷到，但卡片上不重复展示一套变位，
# 而是标注它属于哪个动词的变位表。
BASE_MAP = {
    "te llamas": "llamarse",
    "me llamo": "llamarse",
    "se llama": "llamarse",
    "soy": "ser",
    "eres": "ser",
    "es": "ser",
    "somos": "ser",
    "son": "ser",
}


def build():
    out = []
    for r in ROWS:
        d = dict(zip(FIELDS, r))
        if d["kind"] == "form":
            d["base"] = BASE_MAP.get(d["w"], "")
        out.append(d)
    return out


def main():
    rows = build()
    path = HERE / "vocab_moderno1.json"
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    from collections import Counter
    total = len(rows)
    by_kind = Counter(r["kind"] for r in rows)
    by_unit = Counter(r["unit"] for r in rows)

    names = [r["w"] for r in rows if r["kind"] == "name"]
    places = [r["w"] for r in rows if r["kind"] == "place"]
    forms = [r["w"] for r in rows if r["kind"] == "form"]
    structs = [r["w"] for r in rows if r["kind"] == "struct"]
    verbs = [r["w"] for r in rows if "动词" in r["pos"]]

    learnable = total - len(names)

    print(f"总条目（教材原行拆分后）：{total}")
    print(f"按类型：{dict(by_kind)}")
    print(f"按单元：{dict(by_unit)}")
    print()
    print(f"人名（剔除，共 {len(names)}）：{', '.join(names)}")
    print(f"地名（保留，共 {len(places)}）：{', '.join(places)}")
    print(f"变位形式（共 {len(forms)}）：{', '.join(forms)}")
    print(f"句型结构（共 {len(structs)}）：{', '.join(structs)}")
    print(f"动词词条（共 {len(verbs)}）：需补一般现在时变位表")
    print()
    print(f"→ 剔除人名后进入学习的条目：{learnable}")
    print(f"输出：{path}")


if __name__ == "__main__":
    main()
