import pathlib, zlib, struct, shutil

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
GLYPH_A = ['00100','01010','10001','10001','11111','10001','10001']
GLYPH_1 = ['00100','01100','00100','00100','00100','00100','01110']

def png_chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

def make_icon(path, size):
    r = size * 0.23
    unit = max(2, int(size * 0.062))
    cols, rows = 11, 7
    ox, oy = (size - cols * unit) // 2, (size - rows * unit) // 2
    bitmap = [GLYPH_A[i] + '0' + GLYPH_1[i] for i in range(rows)]
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            px, py = x + 0.5, y + 0.5
            cx = min(max(px, r), size - r)
            cy = min(max(py, r), size - r)
            if (px - cx) ** 2 + (py - cy) ** 2 > r * r:
                raw += bytes((0, 0, 0, 0))
                continue
            R, G, B = 0xFF, 0x2E, 0x63
            gx, gy = int((x - ox) // unit), int((y - oy) // unit)
            if 0 <= gy < rows and 0 <= gx < cols and bitmap[gy][gx] == '1':
                R, G, B = 255, 255, 255
            raw += bytes((R, G, B, 255))
    ihdr = struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)
    data = (b'\x89PNG\r\n\x1a\n' + png_chunk(b'IHDR', ihdr)
            + png_chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + png_chunk(b'IEND', b''))
    path.write_bytes(data)

for folder, size in [('mipmap-mdpi', 48), ('mipmap-hdpi', 72), ('mipmap-xhdpi', 96),
                     ('mipmap-xxhdpi', 144), ('mipmap-xxxhdpi', 192)]:
    make_icon(ROOT / 'res' / folder / 'ic_launcher.png', size)
print('图标: 5 个密度已生成')

# ---------- 3. Manifest ----------
(ROOT / 'AndroidManifest.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.buddy.esa1vocab"
    android:versionCode="4"
    android:versionName="3.1.0">
    <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="34" />
    <application
        android:label="西语A1"
        android:icon="@mipmap/ic_launcher"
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
        // 多巴胺配色：奶油黄窗口底 + 亮紫状态栏，避免启动白闪
        getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(0xFFFFF4DC));
        if (Build.VERSION.SDK_INT >= 21) {
            getWindow().setStatusBarColor(0xFF5B2BE0);
        }
        if (Build.VERSION.SDK_INT >= 23) {
            getWindow().getDecorView().setSystemUiVisibility(0); // 亮紫底用白色状态栏图标
        }
        web.setBackgroundColor(0xFFFFF4DC);
        web.setWebViewClient(new WebViewClient());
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

    private class Bridge {
        @JavascriptInterface
        public boolean playAudio(String name) {
            try {
                synchronized (Bridge.this) {
                    if (player != null) {
                        try { player.stop(); player.release(); } catch (Exception ignored) {}
                        player = null;
                    }
                    AssetFileDescriptor afd = getAssets().openFd("audio/" + name);
                    MediaPlayer mp = new MediaPlayer();
                    mp.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                    afd.close();
                    mp.prepare();
                    mp.start();
                    player = mp;
                }
                return true;
            } catch (Exception e) {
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
    }

    @Override
    public void onBackPressed() {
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
        if (player != null) {
            try { player.stop(); player.release(); } catch (Exception ignored) {}
            player = null;
        }
        if (tts != null) {
            tts.stop();
            tts.shutdown();
        }
        super.onDestroy();
    }
}
''', encoding='utf-8')
print('Manifest / MainActivity.java 已生成（含 playAudio）')
print('项目根目录:', ROOT)
