package dev.peanuts.app;

import android.app.ActivityManager;
import android.content.Context;
import android.os.Build;

import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Poco F1 fork: one record of how an app process ended, copied out of Android's ApplicationExitInfo (API 30) so the rest of the app never names that class.
 * On Android 10 (API 29) {@link #history} returns an empty list and the callers fall back to their own exit record and logs.
 */
public final class ExitInfo {
    /** ApplicationExitInfo.REASON_* values, mirrored so callers need not name that API 30 class */
    public static final int REASON_LOW_MEMORY = 3, REASON_CRASH_NATIVE = 5, REASON_ANR = 6;
    public final String processName, description;
    public final int reason, status, importance, pid;
    public final long pss, rss, timestamp;
    private final Object raw;   // the ApplicationExitInfo on API 30+, null on API 29

    private ExitInfo(String processName, String description, int reason, int status, int importance, long pss, long rss, int pid, long timestamp, Object raw) {
        this.processName = processName;
        this.description = description;
        this.reason = reason;
        this.status = status;
        this.importance = importance;
        this.pss = pss;
        this.rss = rss;
        this.pid = pid;
        this.timestamp = timestamp;
        this.raw = raw;
    }

    /** Android's exit records (getHistoricalProcessExitReasons, API 30); an empty list on API 29 or when Android has none */
    public static List<ExitInfo> history(Context c, String packageName, int pid, int max) {
        if (c == null || Build.VERSION.SDK_INT < 30) return Collections.emptyList();
        ActivityManager am = c.getSystemService(ActivityManager.class);
        if (am == null) return Collections.emptyList();
        try {
            return Api30.history(am, packageName, pid, max);
        } catch (RuntimeException e) {
            return Collections.emptyList();
        }
    }

    /** The newest exit of this process since the wall-clock time start, or null when there is none (API 29: always null) */
    public static ExitInfo newest(Context c, String process, int pid, long start) {
        if (start <= 0 || Build.VERSION.SDK_INT < 30) return null;
        for (ExitInfo e : history(c, c.getPackageName(), pid, 0)) {
            if (e.timestamp < start) break;   // Android returns the newest exit first
            if (process.equals(e.processName)) return e;
        }
        return null;
    }

    /** The ANR/native trace Android keeps with the record, or null when it has none (API 29: null) */
    public InputStream trace() {
        if (raw == null || Build.VERSION.SDK_INT < 30) return null;
        return Api30.trace(raw);
    }

    private static final class Api30 {
        static List<ExitInfo> history(ActivityManager am, String packageName, int pid, int max) {
            if (Build.VERSION.SDK_INT < 30) return Collections.emptyList();
            List<android.app.ApplicationExitInfo> list = am.getHistoricalProcessExitReasons(packageName, pid, max);
            List<ExitInfo> out = new ArrayList<>();
            if (list == null) return out;
            for (android.app.ApplicationExitInfo e : list) {
                out.add(new ExitInfo(e.getProcessName(), e.getDescription(), e.getReason(), e.getStatus(), e.getImportance(),
                        e.getPss(), e.getRss(), e.getPid(), e.getTimestamp(), e));
            }
            return out;
        }
        static InputStream trace(Object raw) {
            if (Build.VERSION.SDK_INT < 30 || !(raw instanceof android.app.ApplicationExitInfo)) return null;
            try {
                return ((android.app.ApplicationExitInfo) raw).getTraceInputStream();
            } catch (IOException | RuntimeException e) {
                return null;
            }
        }
    }
}
