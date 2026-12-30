package com.starttheftauto.librw;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;

/** Game files changed since the full install travel inside the small update and are copied over once. */
final class DataPatch {
    interface Source { InputStream open(String name) throws IOException; }

    static void apply(Source assets, File filesDir, File root, String mark) throws IOException {
        InputStream index;
        try { index = assets.open("patch/files.txt"); } catch (FileNotFoundException e) { return; }
        File done = new File(filesDir, mark);
        boolean missing = false;
        java.util.List<String> names = new java.util.ArrayList<>();
        try (BufferedReader list = new BufferedReader(new InputStreamReader(index))) {
            for (String name; (name = list.readLine()) != null; ) {
                names.add(name);
                missing |= !new File(root, name).exists();
            }
        }
        if (done.exists() && !missing) return;
        byte[] buffer = new byte[1 << 16];
        for (String name : names) {
            File out = new File(root, name), part = new File(root, name + ".part");
            out.getParentFile().mkdirs();
            try (InputStream in = assets.open("patch/" + name); OutputStream o = new FileOutputStream(part)) {
                for (int n; (n = in.read(buffer)) > 0; ) o.write(buffer, 0, n);
            }
            if (!part.renameTo(out)) throw new IOException("Could not replace " + name);
        }
        done.createNewFile();
    }
}
