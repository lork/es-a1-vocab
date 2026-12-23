import pathlib, zlib, struct, shutil, sys, os

HERE = pathlib.Path(__file__).resolve().parent   # 项目 scripts/ 目录
APP = HERE.parent                                # 项目根目录
ROOT = pathlib.Path('/tmp/es_apk/project')       # 临时 WebView 工程
SRC = APP / '西班牙语A1单词本.html'
SDK = HERE                                       # audio_map.js / speak_fn.js 位于 scripts/
if ROOT.exists():
    shutil.rmtree(ROOT)
for d in ['assets', 'res/mipmap-mdpi', 'res/mipmap-hdpi', 'res/mipmap-xhdpi',
          'res/mipmap-xxhdpi', 'res/mipmap-xxxhdpi', 'src/com/buddy/esa1vocab']:
    (ROOT / d).mkdir(parents=True, exist_ok=True)

# ---------- 1. App 专用 HTML：注入音频映射 + 新 speak() + 复制桥接 ----------
h = SRC.read_text(encoding='utf-8')
audio_map = (SDK / 'audio_map.js').read_text(encoding='utf-8')
speak_fn = (SDK / 'speak_fn.js').read_text(encoding='utf-8')
old_speak = '''function speak(text){
  if(!("speechSynthesis" in window))return;
  try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang="es-ES";u.rate=.82;u.pitch=1;speechSynthesis.speak(u)}catch(e){}
}'''
assert h.count(old_speak) == 1, '原 speak 函数未唯一命中'
h = h.replace(old_speak, audio_map + speak_fn, 1)
old_copy = '  const legacy=()=>{'
assert h.count(old_copy) == 1, 'copyWord 注入点未唯一命中'
h = h.replace(old_copy, '  if(window.EsNative&&EsNative.copy){try{EsNative.copy(text);flash(true);return}catch(e){}}\n' + old_copy, 1)
(ROOT / 'assets/index.html').write_text(h, encoding='utf-8')
print('assets/index.html:', len(h.encode('utf-8')), '字节')

# ---------- 2. 图标 ----------
# 从用户提供的源图生成各密度 PNG（逻辑见 scripts/make_icon.py）
sys.path.insert(0, str(HERE))
import make_icon
ICON_SRC = pathlib.Path(os.environ.get('ICON_SRC', make_icon.DEFAULT_SRC))
if ICON_SRC.exists():
    make_icon.generate(str(ICON_SRC), out_root=ROOT)
    print(f'图标: 5 个密度已生成（源图 {ICON_SRC.name}）')
else:
    print(f'图标: 未找到源图 {ICON_SRC}，跳过图标生成（可用 ICON_SRC 指定）')

# ---------- 2b. 自适应图标资源（Android 8.0+）----------
# 前景用 ic_launcher_fg（内容缩在 72dp 安全区内），背景取图标主色红
_ADAPTIVE_XML = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_bg"/>
    <foreground android:drawable="@mipmap/ic_launcher_fg"/>
</adaptive-icon>
'''
(ROOT / 'res/mipmap-anydpi-v26').mkdir(parents=True, exist_ok=True)
(ROOT / 'res/mipmap-anydpi-v26/ic_launcher.xml').write_text(_ADAPTIVE_XML, encoding='utf-8')
(ROOT / 'res/values').mkdir(parents=True, exist_ok=True)
(ROOT / 'res/values/colors.xml').write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<resources>\n'
    '    <color name="ic_launcher_bg">#DC2E2F</color>\n'
    '</resources>\n', encoding='utf-8')
print('自适应图标资源已生成')

# ---------- 3. Manifest ----------
(ROOT / 'AndroidManifest.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.buddy.esa1vocab"
    android:versionCode="6"
    android:versionName="3.2.1">
    <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="34" />
    <application
        android:label="西语A1"
        android:icon="@mipmap/ic_launcher"\n        android:roundIcon="@mipmap/ic_launcher"
        android:theme="@android:style/Theme.Material.Light.NoActionBar"
        android:allowBackup="true"
        android:hardwareAccelerated="true">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden|uiMode|density"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
''', encoding='utf-8')

# ---------- 4. MainActivity：本地音频播放 + TTS 兜底 ----------
(ROOT / 'src/com/buddy/esa1vocab/MainActivity.java').write_text('''package com.buddy.esa1vocab;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.media.MediaPlayer;
import android.os.Build;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.util.Locale;

public class MainActivity extends Activity {
    private WebView web;
    private TextToSpeech tts;
    private volatile boolean ttsReady = false;
    private MediaPlayer player;
    private long lastBack = 0L;

    /* 主题配色（与网页 CSS 变量一致） */
    private static final int DOPAMINE_BG    = 0xFFFFF4DC;
    private static final int DOPAMINE_BAR   = 0xFF5B2BE0;
    private static final int MONO_BG        = 0xFFF1F1F1;
    private static final int MONO_BAR       = 0xFF121212;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(true);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setTextZoom(100);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        if (Build.VERSION.SDK_INT >= 29) {
            web.setForceDarkAllowed(false);
        }
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        applyTheme("dopamine");
        web.setWebViewClient(new WebViewClient());
        /* 关键：没有 WebChromeClient 时 WebView 内的 confirm() 不弹窗、直接返回 false，
           会导致「重置记录」按钮在 APK 内彻底失效。 */
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Bridge(), "EsNative");
        web.loadUrl("file:///android_asset/index.html");

        tts = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                int r = tts.setLanguage(new Locale("es", "ES"));
                if (r == TextToSpeech.LANG_MISSING_DATA || r == TextToSpeech.LANG_NOT_SUPPORTED) {
                    tts.setLanguage(Locale.getDefault());
                }
                ttsReady = true;
            }
        });
    }

    /* 主题切换：同步状态栏与窗口底色，避免黑白灰主题下顶栏仍是亮紫 */
    private void applyTheme(String theme) {
        boolean mono = "mono".equals(theme);
        int bg  = mono ? MONO_BG  : DOPAMINE_BG;
        int bar = mono ? MONO_BAR : DOPAMINE_BAR;
        getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(bg));
        if (Build.VERSION.SDK_INT >= 21) {
            getWindow().setStatusBarColor(bar);
        }
        if (Build.VERSION.SDK_INT >= 23) {
            /* 亮紫底用浅色状态栏图标，黑底也用浅色 */
            getWindow().getDecorView().setSystemUiVisibility(0);
        }
        if (web != null) {
            web.setBackgroundColor(bg);
        }
    }

    /* 统一释放播放器：playAudio / 播放完成 / onDestroy 共用，避免句柄驻留与竞态 */
    private synchronized void releasePlayer() {
        if (player != null) {
            try { player.stop(); } catch (Exception ignored) {}
            try { player.release(); } catch (Exception ignored) {}
            player = null;
        }
    }

    private class Bridge {
        @JavascriptInterface
        public boolean playAudio(String name) {
            /* 文件名白名单：只允许字母数字与 . _ -，杜绝路径穿越 */
            if (name == null || !name.matches("^[A-Za-z0-9._-]+$")) {
                return false;
            }
            MediaPlayer mp = null;
            AssetFileDescriptor afd = null;
            try {
                synchronized (Bridge.this) {
                    releasePlayer();
                    afd = getAssets().openFd("audio/" + name);
                    mp = new MediaPlayer();
                    mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                    afd.close();
                    afd = null;
                    mp.prepare();
                    mp.setOnCompletionListener(new MediaPlayer.OnCompletionListener() {
                        @Override public void onCompletion(MediaPlayer m) {
                            synchronized (Bridge.this) {
                                try { m.release(); } catch (Exception ignored) {}
                                if (player == m) player = null;
                            }
                        }
                    });
                    mp.start();
                    player = mp;
                }
                return true;
            } catch (Exception e) {
                /* 失败时也要释放已创建的资源，避免句柄泄漏 */
                if (afd != null) { try { afd.close(); } catch (Exception ignored) {} }
                if (mp != null) { try { mp.release(); } catch (Exception ignored) {} }
                return false;
            }
        }

        @JavascriptInterface
        public void speak(String text) {
            runOnUiThread(() -> {
                if (ttsReady && tts != null && text != null) {
                    tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "esA1");
                }
            });
        }

        @JavascriptInterface
        public void copy(String text) {
            runOnUiThread(() -> {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm != null) {
                    cm.setPrimaryClip(ClipData.newPlainText("word", text == null ? "" : text));
                }
            });
        }

        /* 网页主题切换时同步原生状态栏配色 */
        @JavascriptInterface
        public void setTheme(String theme) {
            runOnUiThread(() -> applyTheme(theme));
        }

        /* 供 Android 返回键调用：网页侧优先处理（关弹窗 → 返回首页），
           返回 true 表示网页已处理，Activity 不再退出。 */
        @JavascriptInterface
        public boolean onBack() {
            try {
                web.evaluateJavascript(
                    "(window.__onBack && window.__onBack()) ? '1' : '0'",
                    value -> {});
                return true;
            } catch (Exception e) {
                return false;
            }
        }
    }

    @Override
    public void onBackPressed() {
        /* 先问网页要不要自己处理（关弹窗 / 返回首页） */
        try {
            web.evaluateJavascript(
                "window.__onBack ? (window.__onBack() ? '1' : '0') : '0'",
                value -> {
                    if (value != null && value.contains("1")) return;
                    confirmExit();
                });
            return;
        } catch (Exception e) {
            confirmExit();
            return;
        }
    }

    private void confirmExit() {
        long now = System.currentTimeMillis();
        if (now - lastBack < 2000) {
            super.onBackPressed();
        } else {
            lastBack = now;
            Toast.makeText(this, "再按一次退出", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onDestroy() {
        releasePlayer();
        if (tts != null) {
            tts.stop();
            tts.shutdown();
            tts = null;
        }
        if (web != null) {
            web.removeJavascriptInterface("EsNative");
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
''', encoding='utf-8')
print('Manifest / MainActivity.java 已生成（含 playAudio）')
print('项目根目录:', ROOT)
