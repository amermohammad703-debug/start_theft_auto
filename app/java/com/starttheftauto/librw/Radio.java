package com.starttheftauto.librw;

import android.app.Activity;
import android.content.SharedPreferences;
import android.content.res.AssetFileDescriptor;
import android.database.Cursor;
import android.media.MediaPlayer;
import android.net.Uri;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Arrays;

/** The car radio: five built-in stations of one song each, the player's own songs, or off. Nothing is streamed. */
final class Radio {
    static final String[] NAMES = {"RADIO OFF", "SALT CITY 88.3", "BOULEVARD 91.7", "BROAD STREET 96.2",
        "CROWN FM 104.5", "HUSTLE 101.9", "MY SONGS"};
    private static final String[] FILES = {null, "show", "riding", "yourself", "winners", "goals", null};
    private static final String[] TITLES = {null, "Showtime", "Riding Music", "Be Yourself", "Winners", "Goals", null};
    private static final int MINE = 6;

    private final Activity activity;
    private final SharedPreferences prefs;
    private final File folder;
    private MediaPlayer player, hiss;
    private final int[] at = new int[NAMES.length]; // where each built-in station was left
    private int station;
    private int track;
    private String title = "";
    private boolean wanted, failed;

    Radio(Activity a, SharedPreferences p) {
        activity = a; prefs = p; folder = new File(a.getFilesDir(), "music");
        station = Math.max(0, Math.min(MINE, p.getInt("station2", 1)));
    }

    File[] songs() {
        File[] found = folder.listFiles((d, n) -> !n.endsWith(".part"));
        if (found == null) return new File[0];
        Arrays.sort(found);
        return found;
    }

    String station() { return NAMES[station]; }

    /** The line beside the button. */
    String nowPlaying() {
        if (station == MINE && songs().length == 0) return "No songs yet, tap ADD SONGS";
        if (station == 0) return "";
        if (station != MINE) return title.isEmpty() ? "" : title + " - J Mano (CC BY-SA 4.0)";
        return failed ? "These files cannot be played, add others" : title;
    }

    void nextStation() {
        boolean on = wanted;
        wanted = false; tune((station + 1) % NAMES.length); wanted = on;
        crackle();
    }

    /** Tuning noise between stations; the next station starts when it ends. */
    private void crackle() {
        if (!wanted) return;
        MediaPlayer noise = new MediaPlayer();
        try (AssetFileDescriptor fd = activity.getAssets().openFd("radio/static.m4a")) {
            noise.setDataSource(fd.getFileDescriptor(), fd.getStartOffset(), fd.getLength());
            noise.prepare();
            noise.setVolume(.6f, .6f);
            noise.setOnCompletionListener(done -> { quiet(); play(wanted); });
            noise.start();
            hiss = noise;
        } catch (IOException | RuntimeException e) {
            noise.release();
            play(wanted);
        }
    }

    private void quiet() {
        if (hiss != null) hiss.release();
        hiss = null;
    }

    void tune(int to) {
        quiet(); stop(); station = to; failed = false;
        prefs.edit().putInt("station2", to).apply();
        play(wanted);
    }

    /** Called while the screen redraws: true only when the player sits in a car that has a radio. */
    void play(boolean on) {
        wanted = on;
        if (!on) quiet();
        if (hiss != null) return;
        if (!on || station == 0) {
            if (player != null && player.isPlaying()) player.pause();
            return;
        }
        if (player != null) { if (!player.isPlaying()) player.start(); return; }
        if (!failed) start();
    }

    private void start() {
        if (station != MINE) { broadcast(); return; }
        File[] mine = songs();
        for (int tries = 0; tries < mine.length; tries++) {
            File song = mine[track % mine.length];
            MediaPlayer next = new MediaPlayer();
            try {
                next.setDataSource(song.getAbsolutePath());
                next.prepare();
                next.setVolume(.7f, .7f); // the engine stays audible
                next.setOnCompletionListener(done -> { stop(); track++; play(wanted); });
                next.start();
                player = next; title = song.getName().replaceFirst("\\.[^.]*$", "");
                return;
            } catch (IOException | RuntimeException e) {
                next.release(); track++;
            }
        }
        title = ""; failed = mine.length > 0; // an empty list is retried once songs arrive
    }

    /** A built-in station: its one song, full length, round and round, picked up where it was left. */
    private void broadcast() {
        MediaPlayer next = new MediaPlayer();
        try (AssetFileDescriptor fd = activity.getAssets().openFd("radio/" + FILES[station] + ".m4a")) {
            next.setDataSource(fd.getFileDescriptor(), fd.getStartOffset(), fd.getLength());
            next.prepare();
            next.setVolume(.7f, .7f);
            next.setLooping(true);
            if (at[station] > 0) next.seekTo(at[station]);
            next.start();
            player = next; title = TITLES[station];
        } catch (IOException | RuntimeException e) {
            next.release(); failed = true;
        }
    }

    private void stop() {
        if (player != null && station != 0 && station != MINE) at[station] = player.getCurrentPosition();
        if (player != null) player.release();
        player = null; title = "";
    }

    void release() { wanted = false; quiet(); stop(); }

    void removeAll() {
        stop();
        for (File f : songs()) f.delete();
        failed = false;
    }

    /** Copies one picked file into the game's own folder, so it plays later with no network and no permission. */
    boolean add(Uri uri) {
        String name = null;
        try (Cursor c = activity.getContentResolver().query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) name = c.getString(0);
        } catch (RuntimeException ignored) { }
        if (name == null || name.trim().isEmpty()) name = "song " + System.currentTimeMillis();
        name = name.replace('/', '_');
        if (name.length() > 80) name = name.substring(name.length() - 80);
        folder.mkdirs();
        File part = new File(folder, name + ".part"), out = new File(folder, name);
        try (InputStream in = activity.getContentResolver().openInputStream(uri); OutputStream o = new FileOutputStream(part)) {
            byte[] buffer = new byte[1 << 16];
            for (int n; (n = in.read(buffer)) > 0; ) o.write(buffer, 0, n);
        } catch (IOException | RuntimeException e) {
            part.delete();
            return false;
        }
        return part.renameTo(out);
    }

    /** After adding, the list is read again from the first new state. */
    void added() { failed = false; tune(MINE); }
}
