#!/bin/bash
set -e
AJ=${AJ:-$(pwd)/android-34.jar}  # https://raw.githubusercontent.com/Sable/android-platforms/master/android-34/android.jar
declare -A NAME=([gukgi]="국세기본법" [gukjing]="국세징수법" [jocheo]="조세범처벌법" [sodeuk]="소득세법" [beobin]="법인세법" [bugase]="부가가치세법" [gukjo]="국제조세조정법" [sangjeung]="상속세및증여세법" [gaeso]="개별소비세법" [jibang]="지방세법" [joteuk]="조세특례제한법")
declare -A COL=([gukgi]="#111111" [gukjing]="#1d4ed8" [jocheo]="#dc2626" [sodeuk]="#059669" [beobin]="#6d28d9" [bugase]="#0284c7" [gukjo]="#db2777" [sangjeung]="#475569" [gaeso]="#ea580c" [jibang]="#3f6212" [joteuk]="#78350f")
L="gukgi gukjing jocheo sodeuk beobin bugase gukjo sangjeung gaeso jibang joteuk"
W=work/one; rm -rf $W; mkdir -p $W/src/kr/sebeop/note $W/res/mipmap-xxxhdpi $W/res/mipmap-anydpi-v26 $W/res/values $W/assets $W/obj $W/dex
ACT=""; STR=""
for s in $L; do
  grep -v "fonts.googleapis.com\|fonts.gstatic.com" ../vol/$s.html > $W/assets/$s.html; mkdir -p ../app; cp $W/assets/$s.html ../app/$s.html
  cp ic_${s}_legacy.png $W/res/mipmap-xxxhdpi/ic_$s.png
  cp ic_${s}_fg.png $W/res/mipmap-xxxhdpi/fg_$s.png
  echo "<?xml version=\"1.0\" encoding=\"utf-8\"?><adaptive-icon xmlns:android=\"http://schemas.android.com/apk/res/android\"><background android:drawable=\"@color/bg_$s\"/><foreground android:drawable=\"@mipmap/fg_$s\"/></adaptive-icon>" > $W/res/mipmap-anydpi-v26/ic_$s.xml
  STR="$STR<string name=\"n_$s\">${NAME[$s]}</string><color name=\"bg_$s\">${COL[$s]}</color>"
  C="A_$s"
  ACT="$ACT<activity android:name=\".$C\" android:label=\"@string/n_$s\" android:icon=\"@mipmap/ic_$s\" android:taskAffinity=\"kr.sebeop.note.$s\" android:exported=\"true\" android:configChanges=\"orientation|screenSize|screenLayout|smallestScreenSize|density|keyboard|keyboardHidden|navigation|uiMode\"><intent-filter><action android:name=\"android.intent.action.MAIN\"/><category android:name=\"android.intent.category.LAUNCHER\"/></intent-filter></activity>"
  echo "package kr.sebeop.note; public class $C extends Base { String page(){ return \"$s\"; } }" > $W/src/kr/sebeop/note/$C.java
done
echo "<?xml version=\"1.0\" encoding=\"utf-8\"?><resources><string name=\"app\">세법 암기노트</string>$STR</resources>" > $W/res/values/v.xml
cat > $W/AndroidManifest.xml <<X
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="kr.sebeop.note" android:versionCode="7" android:versionName="2026.12.22-7">
<uses-sdk android:minSdkVersion="26" android:targetSdkVersion="34"/>
<uses-permission android:name="android.permission.INTERNET"/>
<uses-permission android:name="android.permission.FOREGROUND_SERVICE"/>
<uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK"/>
<uses-permission android:name="android.permission.WAKE_LOCK"/>
<uses-permission android:name="android.permission.VIBRATE"/>
<uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>
<queries><intent><action android:name="android.intent.action.TTS_SERVICE"/></intent></queries>
<application android:label="@string/app" android:icon="@mipmap/ic_gukgi" android:theme="@android:style/Theme.Material.Light.NoActionBar" android:allowBackup="true">$ACT<service android:name=".PlayService" android:foregroundServiceType="mediaPlayback" android:exported="false"/></application></manifest>
X
cat > $W/src/kr/sebeop/note/PlayService.java <<'X'
package kr.sebeop.note;
import android.app.Notification; import android.app.NotificationChannel; import android.app.NotificationManager; import android.app.PendingIntent; import android.app.Service;
import android.content.Intent; import android.os.Build; import android.os.IBinder; import android.os.PowerManager;
public class PlayService extends Service {
  PowerManager.WakeLock wl;
  public IBinder onBind(Intent i) { return null; }
  public int onStartCommand(Intent in, int f, int id) {
    if (in != null && "stop".equals(in.getAction())) { Base.stopAll(); stopForeground(true); stopSelf(); return START_NOT_STICKY; }
    try {
      NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
      nm.createNotificationChannel(new NotificationChannel("read", "읽어 주기", NotificationManager.IMPORTANCE_LOW));
      PendingIntent stop = PendingIntent.getService(this, 1, new Intent(this, PlayService.class).setAction("stop"), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
      String t = in != null && in.getStringExtra("t") != null ? in.getStringExtra("t") : "세법 암기노트";
      Notification n = new Notification.Builder(this, "read").setSmallIcon(android.R.drawable.ic_media_play)
        .setContentTitle(t).setContentText("읽어 주는 중").setOngoing(true)
        .addAction(new Notification.Action.Builder(null, "멈춤", stop).build()).build();
      if (Build.VERSION.SDK_INT >= 29) startForeground(7, n, 2); else startForeground(7, n);
      if (wl == null) { wl = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "sebeop:read"); wl.setReferenceCounted(false); }
      wl.acquire(4 * 60 * 60 * 1000L);
    } catch (Exception e) {}
    return START_NOT_STICKY;
  }
  public void onDestroy() { try { if (wl != null && wl.isHeld()) wl.release(); } catch (Exception e) {} super.onDestroy(); }
}
X
cat > $W/src/kr/sebeop/note/Base.java <<'X'
package kr.sebeop.note;
import android.app.Activity; import android.content.Intent; import android.net.Uri; import android.os.Bundle;
import android.webkit.WebView; import android.webkit.WebViewClient; import android.webkit.JavascriptInterface;
import android.hardware.Sensor; import android.hardware.SensorEvent; import android.hardware.SensorEventListener; import android.hardware.SensorManager; import android.media.AudioManager; import android.os.Build; import android.os.VibrationEffect; import android.os.Vibrator; import android.view.View; import android.view.WindowManager;
import android.speech.tts.TextToSpeech; import android.speech.tts.UtteranceProgressListener; import android.speech.tts.Voice;
import java.util.Locale; import java.util.Set;
import java.io.*; import java.net.HttpURLConnection; import java.net.URL; import java.util.Arrays;
public abstract class Base extends Activity {
  static final String SRC = "https://raw.githubusercontent.com/jonggyu666-wq/sebeop-note/main/app/";
  abstract String page();
  WebView w; volatile boolean alive = true;
  TextToSpeech tts; volatile boolean ttsReady; volatile String engine = "";
  void js(final String kind, final String id) {
    w.post(new Runnable() { public void run() { if (alive) w.evaluateJavascript("window.__tts&&window.__tts('" + kind + "','" + id + "')", null); } });
  }
  static String esc(String s) { return s == null ? "" : s.replace("\\", "").replace("\"", "").replace("'", ""); }
  void initTts(final String pkg) {
    ttsReady = false;
    try { if (tts != null) tts.shutdown(); } catch (Exception e) {}
    TextToSpeech.OnInitListener l = new TextToSpeech.OnInitListener() { public void onInit(int st) {
      if (st != TextToSpeech.SUCCESS) { js("x", ""); return; }
      try { tts.setLanguage(Locale.KOREA); } catch (Exception e) {}
      tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
        public void onStart(String id) { js("s", id); }
        public void onDone(String id) { js("d", id); }
        public void onError(String id) { js("e", id); }
      });
      try { engine = tts.getDefaultEngine(); } catch (Exception e) {}
      if (pkg != null && pkg.length() > 0) engine = pkg;
      ttsReady = true; js("r", "");
    } };
    tts = (pkg == null || pkg.length() == 0) ? new TextToSpeech(this, l) : new TextToSpeech(this, l, pkg);
  }
  static volatile Base reader;
  static void stopAll() { Base b = reader; if (b != null) { try { b.tts.stop(); } catch (Exception e) {} b.js("q", ""); } }
  class Bridge {
    @JavascriptInterface public void bg(final boolean on, final String title) {
      runOnUiThread(new Runnable() { public void run() {
        try {
          Intent i = new Intent(Base.this, PlayService.class);
          if (on) {
            reader = Base.this;
            if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != 0) requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 1);
            i.putExtra("t", title); startForegroundService(i);
          } else stopService(i);
        } catch (Exception e) {}
      } });
    }
    @JavascriptInterface public boolean ready() { return ttsReady; }
    @JavascriptInterface public String engine() { return engine; }
    @JavascriptInterface public String engines() {
      StringBuilder sb = new StringBuilder("[");
      try { for (TextToSpeech.EngineInfo e : tts.getEngines()) { if (sb.length() > 1) sb.append(","); sb.append("{\"n\":\"").append(esc(e.name)).append("\",\"l\":\"").append(esc(e.label)).append("\"}"); } } catch (Exception e) {}
      return sb.append("]").toString();
    }
    @JavascriptInterface public void setEngine(final String pkg) { runOnUiThread(new Runnable() { public void run() { initTts(pkg); } }); }
    @JavascriptInterface public String voices() {
      StringBuilder sb = new StringBuilder("[");
      try { Set<Voice> vs = tts.getVoices(); if (vs != null) for (Voice v : vs) {
        Locale lc = v.getLocale(); if (lc == null || !"ko".equals(lc.getLanguage())) continue;
        if (sb.length() > 1) sb.append(",");
        sb.append("{\"n\":\"").append(esc(v.getName())).append("\",\"net\":").append(v.isNetworkConnectionRequired()).append(",\"f\":\"").append(esc(String.valueOf(v.getFeatures()))).append("\"}");
      } } catch (Exception e) {}
      return sb.append("]").toString();
    }
    @JavascriptInterface public void voice(String name) {
      try { for (Voice v : tts.getVoices()) if (v.getName().equals(name)) { tts.setVoice(v); return; } } catch (Exception e) {}
    }
    @JavascriptInterface public void rate(double r) { try { tts.setSpeechRate((float) r); } catch (Exception e) {} }
    @JavascriptInterface public void pitch(double p) { try { tts.setPitch((float) p); } catch (Exception e) {} }
    @JavascriptInterface public void speak(String text, String id, boolean flush) {
      try { tts.speak(text, flush ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD, null, id); } catch (Exception e) {}
    }
    @JavascriptInterface public void stop() { try { tts.stop(); } catch (Exception e) {} }
  }
  SensorManager sm; Sensor hinge; float lastDeg = -1;
  final SensorEventListener hl = new SensorEventListener() {
    public void onAccuracyChanged(Sensor s, int a) {}
    public void onSensorChanged(SensorEvent e) { if (e.values.length > 0 && Math.abs(e.values[0] - lastDeg) >= 1f) { lastDeg = e.values[0]; sendHinge(); } }
  };
  void sendHinge() { if (alive && w != null && lastDeg >= 0) w.evaluateJavascript("window.__hinge&&window.__hinge(" + lastDeg + ")", null); }
  void full() {
    getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
  }
  public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) full(); }
  protected void onResume() { super.onResume(); try { if (hinge != null) sm.registerListener(hl, hinge, SensorManager.SENSOR_DELAY_GAME); } catch (Exception e) {} }
  protected void onPause() { try { if (sm != null) sm.unregisterListener(hl); } catch (Exception e) {} super.onPause(); }
  void book() {
    try {
      WindowManager.LayoutParams lp = getWindow().getAttributes();
      if (Build.VERSION.SDK_INT >= 30) lp.layoutInDisplayCutoutMode = 3; else if (Build.VERSION.SDK_INT >= 28) lp.layoutInDisplayCutoutMode = 1;
      lp.preferredRefreshRate = 120f;
      getWindow().setAttributes(lp);
      sm = (SensorManager) getSystemService(SENSOR_SERVICE);
      hinge = sm.getDefaultSensor(36);
      if (hinge == null) for (Sensor s : sm.getSensorList(Sensor.TYPE_ALL)) if ("android.sensor.hinge_angle".equals(s.getStringType())) { hinge = s; break; }
    } catch (Exception e) {}
  }
  class Book {
    @JavascriptInterface public void haptic() {
      try {
        Vibrator v = (Vibrator) getSystemService(VIBRATOR_SERVICE);
        if (Build.VERSION.SDK_INT >= 29) v.vibrate(VibrationEffect.createPredefined(VibrationEffect.EFFECT_TICK)); else v.vibrate(VibrationEffect.createOneShot(8, 60));
      } catch (Exception e) {}
    }
    @JavascriptInterface public boolean silent() {
      try { return ((AudioManager) getSystemService(AUDIO_SERVICE)).getRingerMode() != AudioManager.RINGER_MODE_NORMAL; } catch (Exception e) { return false; }
    }
  }
  File local() { return new File(getFilesDir(), page() + ".html"); }
  static byte[] read(InputStream in) throws IOException {
    ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[16384]; int n;
    while ((n = in.read(b)) > 0) o.write(b, 0, n);
    in.close(); return o.toByteArray();
  }
  void show() {
    File f = local();
    if (f.exists() && f.length() > 10000) w.loadUrl("file://" + f.getAbsolutePath());
    else w.loadUrl("file:///android_asset/" + page() + ".html");
  }
  protected void onCreate(Bundle b) {
    super.onCreate(b);
    w = new WebView(this);
    w.getSettings().setJavaScriptEnabled(true);
    w.getSettings().setDomStorageEnabled(true);
    w.getSettings().setAllowFileAccess(true);
    w.setWebViewClient(new WebViewClient() {
      public void onPageFinished(WebView v, String url) { sendHinge(); }
      public boolean shouldOverrideUrlLoading(WebView v, String url) {
        if (url.startsWith("file:")) return false;
        try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); } catch (Exception e) {}
        return true;
      }
    });
    w.getSettings().setMediaPlaybackRequiresUserGesture(false);
    w.addJavascriptInterface(new Bridge(), "NoteTTS");
    w.addJavascriptInterface(new Book(), "NoteBook");
    book();
    initTts(null);
    setContentView(w);
    show();
    new Thread(new Runnable() { public void run() { update(); } }).start();
  }
  protected void onDestroy() { alive = false; if (reader == this) { reader = null; try { stopService(new Intent(this, PlayService.class)); } catch (Exception e) {} } try { if (tts != null) { tts.stop(); tts.shutdown(); } } catch (Exception e) {} super.onDestroy(); }
  void update() {
    try {
      HttpURLConnection c = (HttpURLConnection) new URL(SRC + page() + ".html").openConnection();
      c.setConnectTimeout(8000); c.setReadTimeout(15000); c.setUseCaches(false);
      if (c.getResponseCode() != 200) return;
      byte[] neu = read(c.getInputStream());
      String tail = new String(neu, Math.max(0, neu.length - 200), Math.min(200, neu.length), "UTF-8");
      if (neu.length < 10000 || !tail.contains("</html>")) return;
      File f = local();
      byte[] old = (f.exists() && f.length() > 10000) ? read(new FileInputStream(f)) : read(getAssets().open(page() + ".html"));
      if (Arrays.equals(old, neu)) return;
      File t = new File(getFilesDir(), page() + ".tmp");
      FileOutputStream o = new FileOutputStream(t); o.write(neu); o.close();
      if (!t.renameTo(f)) return;
      runOnUiThread(new Runnable() { public void run() { if (alive) show(); } });
    } catch (Exception e) {}
  }
}
X
aapt package -f -m -J $W/src -M $W/AndroidManifest.xml -S $W/res -I $AJ
javac -nowarn --release 8 -cp $AJ -d $W/obj $(find $W/src -name '*.java') 2>&1 | grep -v "Picked up\|warning\|^$" || true
dalvik-exchange --dex --output=$W/dex/classes.dex $W/obj 2>&1 | grep -v "Picked up" || true
aapt package -f -M $W/AndroidManifest.xml -S $W/res -A $W/assets -I $AJ -F $W/u.apk
(cd $W/dex && aapt add ../u.apk classes.dex >/dev/null)
zipalign -f 4 $W/u.apk $W/a.apk
apksigner sign --ks key.jks --ks-pass env:KS_PASS --min-sdk-version 26 --out out/sebeop-note.apk $W/a.apk 2>&1 | grep -v "Picked up" || true
apksigner verify --min-sdk-version 26 -v out/sebeop-note.apk 2>&1 | grep -E "^Verifies|v2"
aapt dump badging out/sebeop-note.apk | grep -c "launchable-activity"; aapt dump xmltree out/sebeop-note.apk AndroidManifest.xml | grep -c "category.LAUNCHER"; ls -la out/sebeop-note.apk | awk '{print $5}'
