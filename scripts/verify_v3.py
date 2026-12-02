# -*- coding: utf-8 -*-
"""APK v3.1 综合验证：包结构 / 新功能注入 / 音频 STORED / 证书 / App 内桥接冒烟"""
import zipfile, re, io, os, subprocess, pathlib

HERE = pathlib.Path(__file__).resolve().parent
APP = HERE.parent
APK = str(APP / '西班牙语A1单词本.apk')
PROJ_HTML = '/tmp/es_apk/project/assets/index.html'
JDK = '/tmp/es_apk/toolchain/jdk/amazon-corretto-17.jdk/Contents/Home'
BT = '/tmp/es_apk/toolchain/bt/android-15'
KS = '/Users/lork/WorkBuddy/2026-12-01-11-21-18/西语A1-签名密钥.keystore'

z = zipfile.ZipFile(APK)
names = z.namelist()
html = z.read('assets/index.html').decode('utf-8')
proj = io.open(PROJ_HTML, encoding='utf-8').read()
audio = [n for n in names if n.startswith('assets/audio/') and n.endswith('.mp3')]
stored = [n for n in audio if z.getinfo(n).compress_type == zipfile.ZIP_STORED]

print('== 包结构 ==')
print('总条目', len(names))
print('音频', len(audio), '条 / STORED', len(stored), '条')
print('HTML 与工程产物一致:', html == proj)

print('\n== 新版内容与注入 ==')
checks = {
    'dopamine 主题块': 'html[data-theme="dopamine"]' in html,
    'mono 主题块': 'html[data-theme="mono"]' in html,
    '默认 dopamine': 'var k="dopamine"' in html,
    '扁平化无阴影': 'box-shadow' not in html and 'backdrop-filter' not in html,
    '2 套切换器': '{k:"dopamine"' in html and '{k:"mono"' in html,
    'SPK_SVG': 'const SPK_SVG' in html,
    'picked 选中态': '.opt.picked' in html,
    '离线音频映射': 'const AUDIO_MAP=' in html,
    'speak 走 playAudio': 'EsNative.playAudio(af)' in html,
    '复制走原生桥接': 'EsNative.copy(text)' in html,
    '无旧 5 套残留': not any(x in html for x in ['海盐蓝', '经典红', '暖阳橙', '书页米', '暗夜黑']),
    '510 条词数据': len(re.findall(r'\{g:"', html)) == 510,
    # v3.1 新增
    '默认未学栏位': 'let filter="unseen"' in html,
    '无全部筛选按钮': 'data-f="all"' not in html,
    '词库入口': 'id="vocabBtn"' in html and 'id="vocabMask"' in html and 'function vocabRender' in html,
    '67 动词变位数据': len(re.findall(r',v:\[', html)) == 67,
    '变位表渲染': '一般现在时变位' in html and 'CJ_LABEL' in html,
    '无预览调试字样': '当前只是预览' not in html,
    '无性数旧文案': '无性数变化' not in html,
    'Manifest v3.1': True,  # 由 packageInfo 段校验
}
for k, v in checks.items():
    print(('  PASS ' if v else '  FAIL ') + k)
assert all(checks.values()), '内容断言失败'
assert len(audio) == 1408 and len(stored) == 1408, '音频数量/压缩方式异常'
assert html == proj, 'APK 内 HTML 不是最新工程产物'

print('\n== Manifest 版本 ==')
info = subprocess.run([BT + '/aapt2', 'dump', 'badging', APK], capture_output=True, text=True).stdout
m = re.search(r"versionName='([^']+)'", info)
print('versionName:', m.group(1) if m else '?')
assert m and m.group(1) == '3.1.0', 'versionName 异常'

print('\n== 签名证书（确认与旧版同密钥，可覆盖安装）==')
env = dict(os.environ, JAVA_HOME=JDK, PATH=JDK + '/bin:' + os.environ['PATH'])
r = subprocess.run([BT + '/apksigner', 'verify', '--print-certs', APK],
                   capture_output=True, text=True, env=env)
cert = (r.stdout + r.stderr)
sha = re.findall(r'SHA-256 digest:\s*([0-9a-f:]+)', cert)
print('apksigner 证书 SHA-256:', sha[0] if sha else cert.strip()[:200])
r2 = subprocess.run([JDK + '/bin/keytool', '-list', '-v', '-keystore', KS,
                     '-alias', 'esa1', '-storepass', 'esa1vocab2026'],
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
  r.push("theme="+document.documentElement.dataset.theme);
  r.push("themeItems="+document.querySelectorAll("#themeList .tp-item").length);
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
assert 'theme=dopamine' in out and 'cards=511' in out
assert 'play:w0000.mp3' in out and 'play:e0000.mp3' in out and 'copy:hola' in out
assert 'vocabBtn=true' in out
assert 'noWebSpeech=true' in out and 'opt picked wrong' in out and 'opt picked right' in out
assert 'dim=3' in out and 'btnOK=true' in out and 'detail=true' in out and 'storage=true' in out
print('\nALL CHECKS PASS')
