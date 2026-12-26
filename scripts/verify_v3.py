# -*- coding: utf-8 -*-
"""APK v3.3 综合验证：包结构 / 新功能注入 / 音频 STORED / 证书 / App 内桥接冒烟"""
import zipfile, re, io, os, subprocess, pathlib

import os

HERE = pathlib.Path(__file__).resolve().parent
APP = HERE.parent
APK = str(APP / '西班牙语A1单词本.apk')
WORK = os.environ.get('WORK', '/tmp/es_apk')
TOOLCHAIN = os.environ.get('TOOLCHAIN', f'{WORK}/toolchain')
PROJ_HTML = f'{WORK}/project/assets/index.html'


def _find_dir(root, pattern):
    hits = sorted(pathlib.Path(root).glob(pattern)) if pathlib.Path(root).exists() else []
    return str(hits[0]) if hits else ''


BT = _find_dir(f'{TOOLCHAIN}/bt', 'android-*')
# JDK：直接找含 bin/keytool 的目录
JDK = ''
for _c in sorted(pathlib.Path(TOOLCHAIN).glob('**/bin/keytool')):
    JDK = str(_c.parent.parent)
    break
PLAT = _find_dir(f'{TOOLCHAIN}/platform', 'android-*')

# 签名密钥：环境变量 → 仓库外约定路径（不含任何个人绝对路径）
KS = os.environ.get('KS', '')
if not KS:
    for c in (pathlib.Path.home() / '.config' / 'es-a1-vocab' / 'keystore',
              pathlib.Path.home() / '.es_a1_keystore.keystore'):
        if c.exists():
            KS = str(c)
            break

# 口令：环境变量 KS_PASS → 口令文件 KS_PASS_FILE
KS_PASS = os.environ.get('KS_PASS', '')
KS_PASS_FILE = os.environ.get('KS_PASS_FILE',
                               str(pathlib.Path.home() / '.config' / 'es-a1-vocab' / 'ks_pass'))
KS_ALIAS = os.environ.get('KS_ALIAS', 'esa1')


def _keystore_pass_args():
    """返回 (ks_pass_arg, key_pass_arg)；都拿不到时返回 (None, None)。

    注意：较新版 apksigner 的 file: 方式解析有缺陷（报 end of file reached），
    这里统一用 pass: 传递。
    """
    if KS_PASS:
        return f'pass:{KS_PASS}', f'pass:{KS_PASS}'
    pf = pathlib.Path(KS_PASS_FILE)
    if pf.exists():
        pw = pf.read_text(encoding='utf-8').splitlines()[0].strip() if pf.read_text(encoding='utf-8').splitlines() else ''
        if pw:
            return f'pass:{pw}', f'pass:{pw}'
    return None, None

z = zipfile.ZipFile(APK)
names = z.namelist()
html = z.read('assets/index.html').decode('utf-8')
proj = io.open(PROJ_HTML, encoding='utf-8').read()
# MainActivity.java 源码（用于断言桥接层的修复点）
_java_path = f'{WORK}/project/src/com/buddy/esa1vocab/MainActivity.java'
_java = io.open(_java_path, encoding='utf-8').read() if os.path.exists(_java_path) else ''
audio = [n for n in names if n.startswith('assets/audio/') and n.endswith('.mp3')]
stored = [n for n in audio if z.getinfo(n).compress_type == zipfile.ZIP_STORED]

print('== 包结构 ==')
print('总条目', len(names))
print('音频', len(audio), '条 / STORED', len(stored), '条')
print('HTML 与工程产物一致:', html == proj)

print('\n== 新版内容与注入 ==')
# 按词库分段统计（HTML 内含两本词库）
_a1_start = html.index('const DATA_A1 = [')
_a1_end = html.index('const DATA_MOD1 = [')
_a1_block = html[_a1_start:_a1_end]
_mod1_start = _a1_end
_mod1_end = html.index('const BOOKS')
_mod1_block = html[_mod1_start:_mod1_end]
checks = {
    '固定多巴胺配色': '--nav-bg:#5B2BE0' in html and 'data-theme="mono"' not in html,
    '换肤入口已移除': 'id="themeBtn"' not in html and 'id="themeMask"' not in html,
    '扁平化无阴影': 'box-shadow' not in html and 'backdrop-filter' not in html,
    'SPK_SVG': 'const SPK_SVG' in html,
    'picked 选中态': '.opt.picked' in html,
    '离线音频映射': 'const AUDIO_MAP=' in html,
    'speak 走 playAudio': 'EsNative.playAudio(af)' in html,
    '复制走原生桥接': 'EsNative.copy(text)' in html,
    '无旧 5 套残留': not any(x in html for x in ['海盐蓝', '经典红', '暖阳橙', '书页米', '暗夜黑']),
    'A1 510 条词数据': len(re.findall(r'\{g:"', _a1_block)) == 510,
    # v3.1
    '默认未学栏位': 'let filter="unseen"' in html,
    '无全部筛选按钮': 'data-f="all"' not in html,
    '词库入口': 'id="vocabBtn"' in html and 'id="vocabMask"' in html and 'function vocabRender' in html,
    'A1 67 动词变位': len(re.findall(r',v:\[', _a1_block)) == 67,
    '变位表渲染': '一般现在时变位' in html and 'CJ_LABEL' in html,
    '无预览调试字样': '当前只是预览' not in html,
    '无性数旧文案': '无性数变化' not in html,
    # v3.2 多单词本
    'BOOKS 注册表': 'const BOOKS=[' in html,
    'A1 词库数据': 'const DATA_A1 = [' in html,
    '现代西语词库数据': 'const DATA_MOD1 = [' in html,
    '首页容器': 'id="home"' in html,
    '首页选本逻辑': 'function showHome' in html and 'function enterBook' in html,
    '进度分区': 'es_a1_vocab_v1' in html and 'es_a1_vocab_mod1' in html,
    'MOD1 303 条': len(re.findall(r'\{g:"', _mod1_block)) == 303,
    '两库合计 813 条': len(re.findall(r'\{g:"', html)) == 813,
    '变位形式卡片': 'd.k==="form"' in html and '所属动词' in html,
    '句型结构卡片': 'd.k==="struct"' in html and '结构解析' in html,
    '自反动词变位带代词': 'me llamo' in html and 'os llamáis' in html,
    '无「答对了」提示': '答对了！详解已解锁' not in html,
    # v3.2.1 修复点
    '唯一 id 分配': 'function assignIds' in html,
    'sk 用唯一 id': 'DATA[i].id||DATA[i].w' in html,
    'count 按词条统计': 'for(let i=0;i<DATA.length;i++)' in html,
    'pe 空值保护': 'd.pe?' in html,
    'WebChromeClient 注入': 'setWebChromeClient' in _java,
    'MediaPlayer 释放': 'releasePlayer' in _java,
    '文件名白名单': 'matches("^[A-Za-z0-9._-]+$")' in _java,
    '音频完成自动释放': 'OnCompletionListener' in _java,
    'onDestroy 释放播放器': 'releasePlayer();' in _java,
    '返回键钩子': 'window.__onBack' in html,
    '词库标题动态': 'vocabTitle' in html,
    'markTimer 清理': 'clearTimeout(markTimer)' in html,
    # v3.3.0 小测验 + 去换肤
    '小测验容器与入口': 'id="quizView"' in html and 'id="quizBtn"' in html and 'function startQuiz' in html,
    '4档筛选含已搞定': 'data-f="done"' in html,
    '阴阳性脱敏与判题': 'function maskGen' in html and 'function normAns' in html,
    '首页不显示没记住': '✗ 没记住 ${no}' not in html,
    '原生固定多巴胺': 'applyDopamineTheme' in _java and 'setTheme' not in _java,
    # v3.3.1 长单词西语断行 + 词性/男女修复
    '西语 RAE 断词': 'function hyphenateEsWord' in html and 'hyphens:manual' in html,
    '长词自适应缩字号': 'function fitWordEl' in html and '.word.w-xl' in html,
}
for k, v in checks.items():
    print(('  PASS ' if v else '  FAIL ') + k)
assert all(checks.values()), '内容断言失败'
assert len(audio) == 1914 and len(stored) == 1914, f'音频数量/压缩方式异常: {len(audio)}/{len(stored)}'
assert html == proj, 'APK 内 HTML 不是最新工程产物'

print('\n== Manifest 版本 ==')
info = subprocess.run([BT + '/aapt2', 'dump', 'badging', APK], capture_output=True, text=True).stdout
m = re.search(r"versionName='([^']+)'", info)
mc = re.search(r"versionCode='([^']+)'", info)
print('versionName:', m.group(1) if m else '?', 'versionCode:', mc.group(1) if mc else '?')
assert m and m.group(1) == '3.3.1', 'versionName 异常'
assert mc and mc.group(1) == '8', 'versionCode 异常'

print('\n== 签名证书（确认与旧版同密钥，可覆盖安装）==')
env = dict(os.environ, JAVA_HOME=JDK, PATH=JDK + '/bin:' + os.environ['PATH'])
r = subprocess.run([BT + '/apksigner', 'verify', '--print-certs', APK],
                   capture_output=True, text=True, env=env)
cert = (r.stdout + r.stderr)
sha = re.findall(r'SHA-256 digest:\s*([0-9a-f:]+)', cert)
print('apksigner 证书 SHA-256:', sha[0] if sha else cert.strip()[:200])
_ks_pass, _key_pass = _keystore_pass_args()
if _ks_pass is None:
    print('（未提供密钥口令，跳过证书比对）')
else:
    _pass_arg = _ks_pass.split(':', 1)[1]
    r2 = subprocess.run([JDK + '/bin/keytool', '-list', '-v', '-keystore', KS,
                         '-alias', KS_ALIAS, '-storepass', _pass_arg],
                        capture_output=True, text=True, env=env)
    kt = re.findall(r'SHA256:\s*([0-9A-F:]+)', r2.stdout + r2.stderr)
    print('keystore  证书 SHA-256:', kt[0] if kt else '未取到')
    if sha and kt:
        norm = lambda s: s.replace(':', '').lower()
        print('证书一致:', norm(sha[0]) == norm(kt[0]))
        assert norm(sha[0]) == norm(kt[0]), '签名证书与旧密钥不一致，无法覆盖安装'

print('\n== App 内桥接冒烟（假 EsNative） ==')
smoke = r'''<script>
window.__calls=[];
window.EsNative={
  playAudio:function(n){window.__calls.push("play:"+n);return true},
  speak:function(t){window.__calls.push("tts:"+t)},
  copy:function(t){window.__calls.push("copy:"+t)}
};
try{window.speechSynthesis.speak=function(){window.__calls.push("webspeech")}}catch(e){}
window.addEventListener("load",function(){
 setTimeout(function(){
  var r=[];
  r.push("noThemeBtn="+(!document.getElementById("themeBtn")));
  r.push("homeOn="+document.getElementById("home").classList.contains("on"));
  r.push("books="+document.querySelectorAll("#home .bk").length);
  r.push("bookNames="+Array.from(document.querySelectorAll("#home .bk-name")).map(function(e){return e.textContent}).join("/"));
  r.push("homeNoBad="+(document.getElementById("home").textContent.indexOf("没记住")<0));
  document.querySelector('#home [data-book="0"]').click();
  r.push("afterEnter="+view);
  r.push("segCount="+document.querySelectorAll("#seg button").length);
  r.push("quizBtnText="+document.getElementById("quizBtn").textContent.trim());
  r.push("cards="+document.querySelectorAll(".card").length);
  r.push("speakSVG="+(!!document.querySelector(".speak svg")));
  r.push("vocabBtn="+(!!document.querySelector("#vocabBtn")));
  var c=document.querySelector(".card.active")||document.querySelector(".card");
  c.querySelector(".speak").click();
  c.querySelector(".copy").click();
  var bad=c.querySelector('.opt[data-c="0"]'); bad.click();
  r.push("wrong="+bad.className);
  var good=c.querySelector('.opt[data-c="1"]'); good.click();
  r.push("right="+good.className);
  r.push("dim="+c.querySelectorAll(".opt.dim").length);
  r.push("btnOK="+(!c.querySelector(".btn-ok").disabled));
  r.push("detail="+!!c.querySelector(".detail .dsec"));
  c.querySelector(".detail .spk").click();
  r.push("calls="+window.__calls.join(","));
  r.push("noWebSpeech="+(window.__calls.indexOf("webspeech")<0&&window.__calls.join(",").indexOf("tts:")<0));
  /* 小测验冒烟：脱敏 / 词库隔离 / 拼写正误 / 重音与标点 / 句型自评 / 返回键 */
  var leak=0;
  BOOKS.forEach(function(b){b.data.forEach(function(d){
    var mg=maskGen(d.gen);
    if(d.w.length>=3&&mg.toLowerCase().indexOf(d.w.toLowerCase())>-1)leak++;
  })});
  r.push("genLeak="+leak);
  /* 反向验证：bueno 提示明确为阳性单数且输入 buena 判错；nuestro/nuestra 提示不同 */
  var bObj=DATA_A1.find(function(x){return x.w==="bueno"});
  var nM=DATA_MOD1.find(function(x){return x.w==="nuestro"});
  var nF=DATA_MOD1.find(function(x){return x.w==="nuestra"});
  r.push("buenoHint="+(bObj&&maskGen(bObj.gen)==="阳性单数"));
  r.push("nuestroDiff="+(nM&&nF&&maskGen(nM.gen)!==maskGen(nF.gen)));
  r.push("normExcl="+(normAns("qué va")===normAns("¡Qué va!")));
  r.push("normAccent="+(normAns("adios")!==normAns("adiós")));
  store["hola"]="ok"; store["adiós"]="ok"; save();
  document.getElementById("quizBtn").click();
  r.push("quizView="+view);
  r.push("quizPool="+quizQueue.length);
  r.push("accKeys="+document.querySelectorAll("#quizView .acc-key").length);
  var firstWord=DATA[quizQueue[0]].w;
  var inp=document.getElementById("quizInput");
  inp.value=firstWord==="hola"?"HOLA":"adios";
  document.querySelector('[data-qact="submit"]').click();
  r.push("q1Res="+(firstWord==="hola"?(store["hola"]==="done"):(store["adiós"]==="no")));
  r.push("q1Speak="+(!!document.querySelector("#quizView .speak svg")));
  var backHandled=window.__onBack();
  r.push("backFromQuiz="+(backHandled&&view==="study"));
  /* 验证 MOD1 词库独立 + 句型结构卡片 */
  showHome();
  document.querySelector('#home [data-book="1"]').click();
  document.getElementById("quizBtn").click();
  r.push("mod1Empty="+(quizQueue.length===0&&document.getElementById("quizView").textContent.indexOf("暂无待测验")>-1));
  exitQuiz();
  store["tener que + inf."]="ok"; save();
  document.getElementById("quizBtn").click();
  r.push("structShown="+(document.getElementById("quizView").textContent.indexOf("tener que + inf.")>-1));
  document.querySelector('[data-qact="struct-done"]').click();
  r.push("structDone="+(store["tener que + inf."]==="done"));
  /* 全本通关页校验 */
  for(var ti=0;ti<DATA.length;ti++){store[sk(ti)]="done"}
  save(); startQuiz();
  r.push("allDonePage="+(document.getElementById("quizView").textContent.indexOf("整本单词全部搞定")>-1&&document.getElementById("quizView").textContent.indexOf(String(DATA.length))>-1));
  /* v3.3.1 验证：RAE 西语断词 + solo 词性 + novio/novia 性别区分 */
  r.push("shyLat="+(hyphenateEsWord("latinoamericana")==="la\u00ADti\u00ADnoa\u00ADme\u00ADri\u00ADca\u00ADna"));
  r.push("shyUni="+(hyphenateEsWord("universitario")==="uni\u00ADver\u00ADsi\u00ADta\u00ADrio"));
  r.push("shyAmi="+(hyphenateEsWord("amigo")==="ami\u00ADgo"));
  r.push("shyBac="+(hyphenateEsWord("bachillerato")==="ba\u00ADchi\u00ADlle\u00ADra\u00ADto"));
  var soloObj=DATA_MOD1.find(function(x){return x.w==="solo"});
  var novioObj=DATA_MOD1.find(function(x){return x.w==="novio"});
  var noviaObj=DATA_MOD1.find(function(x){return x.w==="novia"});
  r.push("soloAdv="+(soloObj&&soloObj.pos==="副词"&&soloObj.pe==="adv."&&soloObj.gen==="无变化"));
  r.push("novioGender="+(novioObj&&noviaObj&&novioObj.m.indexOf("男")>-1&&noviaObj.m.indexOf("女")>-1&&novioObj.m!==noviaObj.m));
  try{localStorage.setItem("__t","1");r.push("storage="+(localStorage.getItem("__t")==="1"))}catch(e){r.push("storage=err")}
  var o=document.createElement("div");o.id="smokeout";o.textContent=r.join(" | ");document.body.appendChild(o);
 },120);
});
</script>'''
io.open('/tmp/es_apk/build/smoke_v3.html', 'w', encoding='utf-8').write(
    html.replace('</body>', smoke + '</body>'))
chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
r3 = subprocess.run([chrome, '--headless=new', '--disable-gpu', '--no-sandbox',
                     '--allow-file-access-from-files', '--virtual-time-budget=2500',
                     '--dump-dom', 'file:///tmp/es_apk/build/smoke_v3.html'],
                    capture_output=True, text=True, timeout=90)
m = re.search(r'id="smokeout">([^<]*)', r3.stdout)
out = m.group(1) if m else 'NO OUTPUT'
print(out)
assert 'noThemeBtn=true' in out
assert 'homeOn=true' in out and 'books=2' in out and 'homeNoBad=true' in out
assert 'A1单词' in out and '现代西班牙语（一）' in out
assert 'afterEnter=study' in out and 'segCount=4' in out and 'quizBtnText=测验' in out and 'cards=511' in out
# 音频文件名改为内容寻址（w<hash>.mp3），此处按模式匹配
assert re.search(r'play:w[0-9a-f]{8}\.mp3', out), out
assert re.search(r'play:e[0-9a-f]{8}\.mp3', out), out
assert 'copy:hola' in out
assert 'vocabBtn=true' in out
assert 'noWebSpeech=true' in out and 'opt picked wrong' in out and 'opt picked right' in out
assert 'dim=3' in out and 'btnOK=true' in out and 'detail=true' in out and 'storage=true' in out
assert 'genLeak=0' in out and 'buenoHint=true' in out and 'nuestroDiff=true' in out
assert 'normExcl=true' in out and 'normAccent=true' in out
assert 'quizView=quiz' in out and 'quizPool=2' in out and 'accKeys=7' in out
assert 'q1Res=true' in out and 'q1Speak=true' in out and 'backFromQuiz=true' in out
assert 'mod1Empty=true' in out and 'structShown=true' in out and 'structDone=true' in out and 'allDonePage=true' in out
assert 'shyLat=true' in out and 'shyUni=true' in out and 'shyAmi=true' in out and 'shyBac=true' in out
assert 'soloAdv=true' in out and 'novioGender=true' in out
print('\nALL CHECKS PASS')
