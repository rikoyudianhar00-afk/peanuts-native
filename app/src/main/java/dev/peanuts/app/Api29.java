package dev.peanuts.app;

import android.app.Activity;
import android.app.Dialog;
import android.app.Presentation;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Insets;
import android.graphics.Rect;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.Vibrator;
import android.provider.Settings;
import android.view.Display;
import android.view.InputDevice;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowManager;

/**
 * Poco F1 fork: Android 10 (API 29) compatibility shims (minSdk 29). Every launcher call that is API 30+ goes through this class, so the
 * app installs and opens on Android 10: edge-to-edge windows, window insets, hidden system bars, vibrators, displays, window bounds and
 * All files access (the legacy storage permission on Android 10). On Android 11+ the platform call is used unchanged.
 */
public final class Api29 {
    private Api29() {}

    public static final int BARS = 1, CUTOUT = 2, IME = 4, STATUS = 8;
    private static final int HIDE_FLAGS = View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
    private static volatile Context APP;

    public static void init(Context c) { if (c != null) APP = c.getApplicationContext(); }

    // ---- displays ----
    public static Display display(Activity a) {
        if (a == null) return null;
        if (Build.VERSION.SDK_INT >= 30) return Api30.display(a);
        WindowManager wm = (WindowManager) a.getSystemService(Context.WINDOW_SERVICE);
        return wm == null ? null : wm.getDefaultDisplay();
    }
    public static Display display(Context c) {
        if (c == null) return null;
        if (c instanceof Activity) return display((Activity) c);
        if (Build.VERSION.SDK_INT >= 30) return Api30.display(c);
        Context a = c.getApplicationContext() == null ? c : c.getApplicationContext();
        WindowManager wm = (WindowManager) a.getSystemService(Context.WINDOW_SERVICE);
        return wm == null ? null : wm.getDefaultDisplay();
    }
    public static Display display(View v) { return v == null ? null : v.getDisplay(); }
    public static Display display(Presentation p) { return p == null ? null : p.getDisplay(); }
    public static Display display(Dialog d) {
        if (d == null) return null;
        Window w = d.getWindow();
        return w == null ? null : w.getDecorView().getDisplay();
    }
    public static Rect windowBounds(WindowManager wm) {
        if (wm == null) return new Rect();
        if (Build.VERSION.SDK_INT >= 30) return Api30.windowBounds(wm);
        Display d = wm.getDefaultDisplay();
        android.util.DisplayMetrics dm = new android.util.DisplayMetrics();
        if (d != null) d.getRealMetrics(dm);
        return new Rect(0, 0, dm.widthPixels, dm.heightPixels);
    }
    public static boolean minimalPostProcessing(Display d) {
        if (d == null || Build.VERSION.SDK_INT < 30) return false;
        return Api30.minimalPostProcessing(d);
    }

    // ---- windows and insets ----
    public static void edgeToEdge(Window w) {
        if (w == null) return;
        if (Build.VERSION.SDK_INT >= 30) { Api30.edgeToEdge(w); return; }
        w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        w.setStatusBarColor(0);
        w.setNavigationBarColor(0);
    }
    public static Insets insets(WindowInsets in, int mask) {
        if (in == null) return Insets.NONE;
        if (Build.VERSION.SDK_INT >= 30) return Api30.insets(in, mask);
        if (mask == IME) {
            int ime = in.getSystemWindowInsetBottom() - in.getStableInsetBottom();
            return Insets.of(0, 0, 0, Math.max(0, ime));
        }
        int l = in.getSystemWindowInsetLeft(), t = in.getSystemWindowInsetTop(), r = in.getSystemWindowInsetRight(), b = in.getSystemWindowInsetBottom();
        if ((mask & (BARS | CUTOUT | STATUS)) == 0) return Insets.of(l, 0, r, b);
        return Insets.of(l, t, r, b);
    }
    /** hide: hide the status and navigation bars (immersive); else show them */
    public static void fitBars(Window w, boolean hide) {
        if (w == null) return;
        if (Build.VERSION.SDK_INT >= 30) { Api30.fitBars(w, hide); return; }
        w.getDecorView().setSystemUiVisibility(hide ? HIDE_FLAGS : View.SYSTEM_UI_FLAG_VISIBLE);
    }
    public static void hideBars(Window w) { fitBars(w, true); }

    // ---- vibrators ----
    public static Vibrator vibrator(Context c) {
        if (c == null) return null;
        Context a = c.getApplicationContext() == null ? c : c.getApplicationContext();
        if (Build.VERSION.SDK_INT >= 31) return Api31.vibrator(a);
        return (Vibrator) a.getSystemService(Context.VIBRATOR_SERVICE);
    }
    public static Vibrator vibrator(InputDevice d) {
        if (d == null) return null;
        if (Build.VERSION.SDK_INT >= 31) return Api31.vibrator(d);
        return d.getVibrator();
    }

    // ---- storage access ----
    /** All files access on Android 11+; on Android 10 the legacy storage permission (WRITE_EXTERNAL_STORAGE, requestLegacyExternalStorage) */
    public static boolean allFiles() {
        if (Build.VERSION.SDK_INT >= 30) return Api30.allFiles();
        Context c = APP;
        return c != null && c.checkSelfPermission("android.permission.WRITE_EXTERNAL_STORAGE") == PackageManager.PERMISSION_GRANTED;
    }
    /** Opens the All files access page (Android 11+), or asks for the storage permission on Android 10 */
    public static void openAllFiles(Activity a) {
        if (a == null) return;
        if (Build.VERSION.SDK_INT >= 30) { Api30.openAllFiles(a); return; }
        try {
            a.requestPermissions(new String[] {"android.permission.WRITE_EXTERNAL_STORAGE", "android.permission.READ_EXTERNAL_STORAGE"}, 2901);
        } catch (RuntimeException e) {
            try { a.startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + a.getPackageName()))); } catch (RuntimeException ignored) { }
        }
    }

    private static final class Api30 {
        static Display display(Context c) { return c.getDisplay(); }
        static Rect windowBounds(WindowManager wm) { return wm.getCurrentWindowMetrics().getBounds(); }
        static boolean minimalPostProcessing(Display d) { return d.isMinimalPostProcessingSupported(); }
        static void edgeToEdge(Window w) { w.setDecorFitsSystemWindows(false); }
        static Insets insets(WindowInsets in, int mask) {
            int t = 0;
            if ((mask & BARS) != 0) t |= WindowInsets.Type.systemBars();
            if ((mask & CUTOUT) != 0) t |= WindowInsets.Type.displayCutout();
            if ((mask & IME) != 0) t |= WindowInsets.Type.ime();
            if ((mask & STATUS) != 0) t |= WindowInsets.Type.statusBars();
            return in.getInsets(t);
        }
        static void fitBars(Window w, boolean hide) {
            android.view.WindowInsetsController c = w.getInsetsController();
            if (c == null) return;
            if (hide) {
                c.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                c.hide(WindowInsets.Type.systemBars());
            } else c.show(WindowInsets.Type.systemBars());
        }
        static boolean allFiles() { return Environment.isExternalStorageManager(); }
        static void openAllFiles(Activity a) {
            try { a.startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + a.getPackageName()))); }
            catch (RuntimeException e) {
                try { a.startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION)); }
                catch (RuntimeException e2) { a.startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + a.getPackageName()))); }
            }
        }
    }

    private static final class Api31 {
        static Vibrator vibrator(Context c) {
            android.os.VibratorManager m = (android.os.VibratorManager) c.getSystemService(Context.VIBRATOR_MANAGER_SERVICE);
            return m == null ? null : m.getDefaultVibrator();
        }
        static Vibrator vibrator(InputDevice d) {
            android.os.VibratorManager m = d.getVibratorManager();
            return m == null ? null : m.getDefaultVibrator();
        }
    }
}
