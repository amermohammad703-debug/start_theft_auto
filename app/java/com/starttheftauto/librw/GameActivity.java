package com.starttheftauto.librw;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.os.Bundle;
import android.system.Os;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.RelativeLayout;
import org.libsdl.app.SDLActivity;
import java.io.*;
import java.util.ArrayList;
import java.util.HashMap;

public class GameActivity extends SDLActivity {
    static native void nativeStick(float x, float y);
    static native void nativeHeld(int bits);
    static native void nativePress(int bit);
    static native void nativeLook(float x, float y);
    static native void nativeMapTap(float x, float y);
    static native void nativeQuality(int q);
    static native void nativeBlur(boolean on);
    static native int nativeState();
    static native String nativePerf();

    static final String[] QUALITY = {"LOW", "MEDIUM", "HIGH"};
    static final int[] RENDER_HEIGHT = {540, 720, 900};
    SharedPreferences prefs;
    Controls controls;
    volatile boolean ready = false;
    int quality = 1;
    boolean halfRes = false;
    Radio radio;
    boolean resumed = false;
    static final int PICK_SONGS = 71;

    @Override protected String[] getLibraries() { return new String[]{"SDL2", "main"}; }

    @Override protected void onCreate(Bundle state) {
        prefs = getSharedPreferences("game", MODE_PRIVATE);
        quality = prefs.getInt("quality", 1);
        try { if (prefs.getBoolean("aa", false)) Os.setenv("GAME_AA", "1", true); else Os.unsetenv("GAME_AA"); } catch (Exception ignored) { }
        super.onCreate(state);
        if (mBrokenLibraries) return;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        radio = new Radio(this, prefs);
        controls = new Controls(this);
        mLayout.addView(controls, new RelativeLayout.LayoutParams(-1, -1));
        immersive();
    }

    static final String BUILD = "0.1 build 23";

    // Runs on the game thread, so the first-launch unpack does not freeze the screen.
    @Override protected String[] getArguments() {
        File root = new File(getFilesDir(), "assets");
        final File record = new File(getFilesDir(), "last-start.txt");
        String previous = read(record);
        if (previous.length() > 0 && !previous.contains("RUNNING")) report("The last start did not finish. Please screenshot this.", previous);
        append(record, false, "Start theft auto " + BUILD + " | " + android.os.Build.MODEL + " | Android " + android.os.Build.VERSION.RELEASE);
        final Thread.UncaughtExceptionHandler standard = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((thread, error) -> {
            StringWriter text = new StringWriter(); error.printStackTrace(new PrintWriter(text));
            append(record, true, "JAVA " + text);
            if (standard != null) standard.uncaughtException(thread, error);
        });
        try {
            if (!unpack(root)) {
                append(record, true, "game data missing");
                report("Game data is missing on this phone. Install the FULL file once, then updates can be small.", BUILD);
                System.exit(0);
            }
            DataPatch.apply(name -> getAssets().open(name), getFilesDir(), root, "patched-23");
        } catch (IOException e) {
            append(record, true, "UNPACK FAIL " + e);
            report("Could not prepare the game files. Check free space and screenshot this.", e.toString());
            System.exit(0);
        }
        append(record, true, "game files ready");
        nativeQuality(quality);
        nativeBlur(prefs.getBoolean("blur", true));
        ready = true;
        return new String[]{root.getAbsolutePath()};
    }

    static String read(File f) {
        try (InputStream in = new FileInputStream(f)) {
            byte[] b = new byte[4000]; int n = in.read(b);
            return n > 0 ? new String(b, 0, n, "UTF-8") : "";
        } catch (IOException e) { return ""; }
    }
    static void append(File f, boolean keep, String line) {
        try (OutputStream o = new FileOutputStream(f, keep)) { o.write((line + "\n").getBytes("UTF-8")); } catch (IOException ignored) { }
    }
    // Blocks the game thread until the message is dismissed.
    void report(final String title, final String body) {
        final java.util.concurrent.CountDownLatch closed = new java.util.concurrent.CountDownLatch(1);
        runOnUiThread(() -> new android.app.AlertDialog.Builder(this).setTitle(title).setMessage(body).setCancelable(false)
            .setPositiveButton("Continue", (d, w) -> closed.countDown()).show());
        try { closed.await(); } catch (InterruptedException ignored) { }
    }

    // False when this is a small update and no earlier install left the data behind.
    boolean unpack(File root) throws IOException {
        File done = new File(getFilesDir(), "unpacked-1");
        if (done.exists() && new File(root, "market.rwg").exists() && new File(root, "world/layout.txt").exists()) return true;
        InputStream index;
        try { index = getAssets().open("files.txt"); } catch (FileNotFoundException e) { return false; }
        byte[] buffer = new byte[1 << 16];
        try (BufferedReader list = new BufferedReader(new InputStreamReader(index))) {
            for (String name; (name = list.readLine()) != null; ) {
                File out = new File(root, name);
                out.getParentFile().mkdirs();
                try (InputStream in = getAssets().open("game/" + name); OutputStream o = new FileOutputStream(out)) {
                    for (int n; (n = in.read(buffer)) > 0; ) o.write(buffer, 0, n);
                }
            }
        }
        done.createNewFile();
        return true;
    }

    @Override public void setOrientationBis(int w, int h, boolean resizable, String hint) {
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
    }

    void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }
    @Override public void onWindowFocusChanged(boolean focus) { super.onWindowFocusChanged(focus); if (focus) immersive(); }

    // A centred 16:9 picture; the quality level sets how many pixels the GPU draws into it.
    void layoutGame(int w, int h) {
        if (w <= 0 || h <= 0 || mSurface == null) return;
        int gw = Math.min(w, h * 16 / 9), gh = gw * 9 / 16;
        RelativeLayout.LayoutParams p = new RelativeLayout.LayoutParams(gw, gh);
        p.addRule(RelativeLayout.CENTER_IN_PARENT);
        mSurface.setLayoutParams(p);
        int rh = Math.min(RENDER_HEIGHT[quality], gh);
        if (halfRes) rh /= 2; // only during the TEST button's second step
        mSurface.getHolder().setFixedSize(rh * 16 / 9, rh);
    }

    @Override protected void onResume() { super.onResume(); resumed = true; }
    @Override protected void onPause() { resumed = false; if (radio != null) radio.play(false); super.onPause(); }
    @Override protected void onDestroy() { if (radio != null) radio.release(); super.onDestroy(); }

    // The system's own file picker, so the game needs no storage permission.
    void pickSongs() {
        android.content.Intent pick = new android.content.Intent(android.content.Intent.ACTION_OPEN_DOCUMENT)
            .addCategory(android.content.Intent.CATEGORY_OPENABLE).setType("audio/*")
            .putExtra(android.content.Intent.EXTRA_ALLOW_MULTIPLE, true);
        try { startActivityForResult(pick, PICK_SONGS); }
        catch (android.content.ActivityNotFoundException e) { toast("No file app found on this phone"); }
    }
    void songsMenu() {
        controls.release();
        if (radio.songs().length == 0) { pickSongs(); return; }
        new android.app.AlertDialog.Builder(this).setTitle("My songs: " + radio.songs().length)
            .setPositiveButton("Add songs", (d, w) -> pickSongs())
            .setNeutralButton("Remove all", (d, w) -> radio.removeAll())
            .setNegativeButton("Cancel", null).show();
    }
    void toast(String text) { android.widget.Toast.makeText(this, text, android.widget.Toast.LENGTH_LONG).show(); }

    @Override protected void onActivityResult(int request, int result, android.content.Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK_SONGS || result != RESULT_OK || data == null) return;
        final ArrayList<android.net.Uri> picked = new ArrayList<>();
        android.content.ClipData many = data.getClipData();
        if (many != null) for (int i = 0; i < many.getItemCount(); i++) picked.add(many.getItemAt(i).getUri());
        else if (data.getData() != null) picked.add(data.getData());
        new Thread(() -> {
            int done = 0;
            for (android.net.Uri uri : picked) if (radio.add(uri)) done++;
            final int added = done;
            runOnUiThread(() -> {
                if (added > 0) radio.added();
                toast("Added " + added + " of " + picked.size() + " songs");
            });
        }).start();
    }

    static class Button {
        String label; final int press, held; float x, y, r;
        Button(String label, int press, int held) { this.label = label; this.press = press; this.held = held; }
    }

    class Controls extends View {
        final Paint fill = new Paint(1), line = new Paint(1), text = new Paint(1);
        final Button enter = new Button("E ENTER", 1, 0), brake = new Button("BRAKE", 0, 1), run = new Button("RUN", 0, 2),
            back = new Button("LOOK BACK", 0, 4), left = new Button("\u25C0", 2, 0), right = new Button("\u25B6", 4, 0),
            hazard = new Button("HAZ", 8, 0), wipers = new Button("WIPE", 16, 0), map = new Button("MAP", 32, 0),
            clear = new Button("CLEAR PIN", 64, 0), qualityButton = new Button("", 0, 0), aa = new Button("", 0, 0),
            test = new Button("TEST", 128, 0), blur = new Button("", 0, 0),
            // Driving controls: these replace the stick behind the wheel.
            steerLeft = new Button("\u25C0", 0, 8), steerRight = new Button("\u25B6", 0, 16),
            gas = new Button("GAS", 0, 32), reverse = new Button("REV", 0, 64),
            radioButton = new Button("RADIO", 0, 0), addSongs = new Button("ADD SONGS", 0, 0);
        final Button[] all = {steerLeft, steerRight, gas, reverse, enter, brake, run, back, left, right, hazard, wipers, map, clear, qualityButton, aa, test, radioButton, addSongs, blur};
        final HashMap<Integer, Button> holding = new HashMap<>();
        final HashMap<Integer, float[]> looking = new HashMap<>();
        int stickId = -1, state = 0;
        float sx, sy, kx, ky, u, gx, gy, gw, gh;

        Controls(Context c) {
            super(c);
            text.setColor(0xffffffff); text.setTextAlign(Paint.Align.CENTER);
            // Arial-metric face for every button and readout; other scripts fall back to the phone's fonts.
            try { text.setTypeface(android.graphics.Typeface.createFromAsset(getContext().getAssets(), "ui_sans.ttf")); }
            catch (RuntimeException e) { text.setFakeBoldText(true); }
            line.setStyle(Paint.Style.STROKE); line.setColor(0x99ffffff);
        }

        @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
            u = h / 100f; gw = Math.min(w, h * 16f / 9); gh = gw * 9 / 16; gx = (w - gw) / 2; gy = (h - gh) / 2;
            line.setStrokeWidth(u * .4f);
            sx = 22 * u; sy = 55 * u;
            put(enter, w - 13 * u, 58 * u, 9); put(brake, w - 34 * u, 84 * u, 11); put(run, w - 12 * u, 82 * u, 9);
            put(back, w - 33 * u, 61 * u, 7); put(map, w - 9 * u, 10 * u, 6); put(qualityButton, w - 24 * u, 10 * u, 6);
            put(aa, w - 39 * u, 10 * u, 6); put(test, w - 54 * u, 10 * u, 6); put(blur, 72 * u, 24 * u, 6); // under the indicators, clear of the money and stars put(clear, w - 24 * u, 10 * u, 6);
            put(steerLeft, 12 * u, 56 * u, 11); put(steerRight, 36 * u, 56 * u, 11);
            put(gas, w - 12 * u, 82 * u, 10); put(reverse, w - 54 * u, 86 * u, 8);
            // The minimap has the top left corner now, so these sit towards the middle.
            put(left, 72 * u, 10 * u, 6); put(right, 86 * u, 10 * u, 6); put(hazard, 100 * u, 10 * u, 6); put(wipers, 114 * u, 10 * u, 6);
            put(radioButton, w - 9 * u, 27 * u, 6); put(addSongs, w - 9 * u, 41 * u, 6);
            post(() -> layoutGame(w, h));
        }
        void put(Button b, float x, float y, float r) { b.x = x; b.y = y; b.r = r * u; }

        boolean shown(Button b) {
            boolean driving = (state & 1) != 0, chart = (state & 2) != 0;
            if (b == map) return true;
            if (b == clear) return chart;
            if (chart) return false;
            if (b == radioButton || b == addSongs) return driving && (state & 32) == 0; // no radio in the police car
            if (b == steerLeft || b == steerRight || b == gas || b == reverse) return driving;
            if (b == blur || b == brake || b == back || b == left || b == right || b == hazard || b == wipers) return driving;
            if (b == run) return !driving;
            if (b == enter) return driving || (state & 4) != 0;
            return true;
        }

        @Override protected void onDraw(Canvas c) {
            state = ready ? nativeState() : 0;
            if ((state & 1) != 0 && stickId >= 0) { stickId = -1; kx = ky = 0; nativeStick(0, 0); }
            if (ready && ((state & 16) != 0) != halfRes) { halfRes = !halfRes; layoutGame(getWidth(), getHeight()); }
            if (!ready) {
                text.setTextSize(5 * u);
                c.drawText("Start theft auto  0.1  -  preparing game files...", getWidth() / 2f, getHeight() / 2f, text);
                postInvalidateDelayed(200);
                return;
            }
            // In a car only, never the police car. The open map is still the car.
            radio.play(resumed && (state & 1) != 0 && (state & 32) == 0);
            qualityButton.label = QUALITY[quality];
            aa.label = prefs.getBoolean("aa", false) ? "AA ON" : "AA OFF";
            blur.label = prefs.getBoolean("blur", true) ? "BLUR ON" : "BLUR OFF";
            if ((state & 3) == 0) { // the stick is for walking only
                fill.setColor(0x33000000); c.drawCircle(sx, sy, 15 * u, fill); c.drawCircle(sx, sy, 15 * u, line);
                fill.setColor(0x99ffffff); c.drawCircle(sx + kx * 11 * u, sy + ky * 11 * u, 6 * u, fill);
            }
            for (Button b : all) {
                if (!shown(b)) continue;
                fill.setColor(holding.containsValue(b) ? 0x88ffffff : 0x66000000);
                c.drawCircle(b.x, b.y, b.r, fill); c.drawCircle(b.x, b.y, b.r, line);
                text.setTextSize(b == steerLeft || b == steerRight ? b.r * .9f : Math.min(b.r * .42f, b.r * 3f / Math.max(5, b.label.length())));
                c.drawText(b.label, b.x, b.y + text.getTextSize() * .35f, text);
            }
            if (shown(radioButton)) {
                text.setTextSize(2.4f * u); text.setTextAlign(Paint.Align.RIGHT);
                String air = radio.nowPlaying();
                c.drawText(air.isEmpty() ? radio.station() : radio.station() + "  |  " + air, radioButton.x - radioButton.r - u, radioButton.y + 19 * u, text); // below the counters, stars and district name
                text.setTextAlign(Paint.Align.CENTER);
            }
            text.setTextSize(3.1f * u);
            String[] readout = nativePerf().split("\n");
            // The two live lines sit at the bottom, clear of the minimap; long TEST results start lower down the middle.
            if (readout.length <= 2) text.setTextSize(2.4f * u);
            float top = readout.length <= 2 ? 94 * u : 36 * u;
            for (String row : readout) {
                if (row.isEmpty()) continue;
                float half = text.measureText(row) / 2 + u;
                fill.setColor(0xaa000000); c.drawRect(getWidth() / 2f - half, top - 3.2f * u, getWidth() / 2f + half, top + 1.1f * u, fill);
                c.drawText(row, getWidth() / 2f, top, text);
                top += 4.4f * u;
            }
            postInvalidateDelayed(100);
        }

        void sendHeld() {
            int bits = 0;
            for (Button b : holding.values()) bits |= b.held;
            nativeHeld(bits);
        }
        void stick(float x, float y) {
            float dx = (x - sx) / (13 * u), dy = (y - sy) / (13 * u), d = (float) Math.hypot(dx, dy);
            if (d > 1) { dx /= d; dy /= d; }
            kx = dx; ky = dy;
            if (d < .15f) dx = dy = 0;
            nativeStick(dx, dy);
        }
        void release() { stickId = -1; kx = ky = 0; holding.clear(); looking.clear(); nativeStick(0, 0); nativeHeld(0); }

        @Override public void onWindowFocusChanged(boolean focus) { if (!focus && ready) release(); }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (!ready) return true;
            int action = e.getActionMasked(), i = e.getActionIndex(), id = e.getPointerId(i);
            if (action == MotionEvent.ACTION_DOWN || action == MotionEvent.ACTION_POINTER_DOWN) {
                float x = e.getX(i), y = e.getY(i);
                for (Button b : all) if (shown(b) && Math.hypot(x - b.x, y - b.y) <= b.r * 1.15f) {
                    holding.put(id, b);
                    if (b == qualityButton) {
                        quality = (quality + 1) % 3; prefs.edit().putInt("quality", quality).apply();
                        nativeQuality(quality); layoutGame(getWidth(), getHeight());
                    } else if (b == aa) {
                        boolean on = !prefs.getBoolean("aa", false); prefs.edit().putBoolean("aa", on).apply();
                        android.widget.Toast.makeText(getContext(), "Anti-aliasing " + (on ? "on" : "off") + " from the next start", 1).show();
                    } else if (b == blur) {
                        boolean on = !prefs.getBoolean("blur", true); prefs.edit().putBoolean("blur", on).apply(); nativeBlur(on);
                    } else if (b == radioButton) radio.nextStation();
                    else if (b == addSongs) { songsMenu(); return true; }
                    else if (b.press != 0) nativePress(b.press);
                    sendHeld(); invalidate(); return true;
                }
                if ((state & 2) != 0) {
                    if (x >= gx && x <= gx + gw && y >= gy && y <= gy + gh) nativeMapTap((x - gx) * 960 / gw, (y - gy) * 540 / gh);
                } else if (Math.hypot(x - (gx + gw * .094f), y - (gy + gh * .178f)) <= gh * .13f) nativePress(32); // the radar, top left, opens the map
                else if ((state & 1) == 0 && Math.hypot(x - sx, y - sy) <= 24 * u && stickId < 0) { stickId = id; stick(x, y); }
                else looking.put(id, new float[]{x, y});
            } else if (action == MotionEvent.ACTION_MOVE) {
                for (int p = 0; p < e.getPointerCount(); p++) {
                    int pid = e.getPointerId(p);
                    if (pid == stickId) stick(e.getX(p), e.getY(p));
                    // A thumb can slide from one steering arrow to the other without lifting.
                    Button under = holding.get(pid);
                    if (under == steerLeft || under == steerRight) {
                        Button other = under == steerLeft ? steerRight : steerLeft;
                        if (Math.hypot(e.getX(p) - other.x, e.getY(p) - other.y) <= other.r * 1.15f) { holding.put(pid, other); sendHeld(); }
                    }
                    float[] last = looking.get(pid);
                    if (last != null) {
                        nativeLook((e.getX(p) - last[0]) * 960 / gw, (e.getY(p) - last[1]) * 540 / gh);
                        last[0] = e.getX(p); last[1] = e.getY(p);
                    }
                }
            } else if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
                release();
            } else if (action == MotionEvent.ACTION_POINTER_UP) {
                if (id == stickId) { stickId = -1; kx = ky = 0; nativeStick(0, 0); }
                holding.remove(id); looking.remove(id); sendHeld();
            }
            invalidate();
            return true;
        }
    }
}
