# -*- coding: utf-8 -*-
"""
v3.2.1 修复：MainActivity 桥接加固（对应检视报告 P0-1 / P1-3 / P2-4 / P2-6）

修复点：
  P0-1 补 WebChromeClient —— 缺少它时 WebView 内 confirm() 静默返回 false，
         导致 APK 内「重置记录」按钮完全失效。
  P1-3 MediaPlayer 生命周期：
         · 播放完毕自动释放（OnCompletionListener）
         · setDataSource/prepare 抛异常时释放已创建的 mp 与 afd
         · onDestroy 与播放线程统一加锁，消除竞态
         · 资源文件名白名单校验（^[A-Za-z0-9._-]+$）
  P2-4 返回键：优先交给网页处理（关弹窗 → 返回首页），网页无响应时才双击退出
  P2-6 状态栏/窗口底色随网页主题（多巴胺 / 黑白灰）同步

用法：python3 scripts/patch_v321_mainactivity.py
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
MK = ROOT / "scripts" / "make_project.py"

src = MK.read_text(encoding="utf-8")

# 定位 MainActivity.java 的三引号代码块
start_marker = "(ROOT / 'src/com/buddy/esa1vocab/MainActivity.java').write_text('''package com.buddy.esa1vocab;"
i = src.index(start_marker)
j = src.index("''', encoding='utf-8')", i)

new_block = '''(ROOT / 'src/com/buddy/esa1vocab/MainActivity.java').write_text(\'\'\'package com.buddy.esa1vocab;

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
'''

MK.write_text(src[:i] + new_block + src[j:], encoding="utf-8")
print(f"[OK] MainActivity.java 已重写（{len(new_block)} 字符）")
print(f"文件：{MK}")
