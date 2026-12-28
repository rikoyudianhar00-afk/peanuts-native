# Poco F1 (beryllium) fork: Android 10 / API 29 notes

Dokumen ini mencatat perubahan fork `poco-f1` untuk Xiaomi Poco F1 (Snapdragon 845, Adreno 630, Android 10 stok, API 29,
arm64, RAM 6-8 GB) dan apa yang belum bisa diverifikasi tanpa HP fisik.

## Status verifikasi

- Diverifikasi di lingkungan build: APK arm64-v8a ter-build dan tertandatangani debug key; `minSdkVersion 29`; label
  "Peanuts Native Poco F1"; berisi launcher, `libnxhost.so` (generic host), packer on-device, dan `libpeanuts_pack.so`.
- Rilis `0.2.3-pocof1` (tag `v-poco-f1`) dan `0.2.3-pocof1.1` (tag `v-poco-f1.1`) dilaporkan **force close saat dibuka di
  Poco F1 Android 10 stok** dengan `Resources$NotFoundException` untuk `color/pn_bg`. Perbaikan tuntasnya ada di
  `0.2.3-pocof1.2` (tag `v-poco-f1.2`). Lihat bagian "Perbaikan 0.2.3-pocof1.2" di bawah.
- **Tidak diverifikasi**: menjalankan APK di Android 10 (API 29) sungguhan; membuka launcher, library, settings, importer,
  save; men-build game di perangkat; menjalankan game di Adreno 630 dengan driver sistem maupun Turnip; performa dan suhu.
  Lingkungan build tidak punya emulator, HP, dump game, keys, atau firmware.

## Perbaikan 0.2.3-pocof1.1: crash start di API 29 (window background)

**Gejala:** APK `0.2.3-pocof1` langsung force close di Poco F1 Android 10 (`MainActivity.onCreate` → `setContentView`):
`android.content.res.Resources$NotFoundException: Drawable dev.nxnative.android.peanuts:color/pn_bg` dengan penyebab
`StateListDrawable.inflateChildElements`: `<item> tag requires a 'drawable' attribute or child tag defining a drawable`.

**Akar masalah:** `Theme.Peanuts` (`res/values/peanuts_theme.xml` dan `res/values-night/peanuts_theme.xml`) memakai
`android:windowBackground = @color/pn_bg`. Di fork ini `res/color/pn_bg.xml` (dan `res/color-night/pn_bg.xml`) adalah color
state list berisi `<item android:color="?attr/pnBg" />` (penanda tema agar tema aplikasi bisa diganti saat runtime). Di
Android 10 (API 29), referensi `@color` yang dipakai sebagai `windowBackground` di-inflate sebagai drawable lewat
`StateListDrawable`, dan `StateListDrawable` menolak `<item>` yang hanya berisi `android:color` (butuh `android:drawable`).
Di Android yang lebih baru jalur ColorStateList sebagai drawable ini ditangani; di API 29 tidak.

**Perubahan:**

- `res/drawable/pn_window_bg.xml` (baru): `<shape>` solid dengan `<solid android:color="?attr/pnBg" />`. Atribut tema di
dalam `GradientDrawable` di-resolve dengan tema activity (yang sudah dipasang `PeanutsColors` oleh `ThemeStart`), jadi warna
latar jendela tetap mengikuti tema pilihan dan aman di API 29.
- `res/values/peanuts_theme.xml` dan `res/values-night/peanuts_theme.xml`: `android:windowBackground` diubah dari
`@color/pn_bg` ke `@drawable/pn_window_bg`.
- `res/color/pn_*.xml` tidak diubah: nilainya tetap color state list dengan `?attr/pn*` supaya tema runtime
(`Classic`, `Aurora`, `Paper`, `Lens`, dst.) tetap berlaku. Pemakaian di Java (`Ui.col`, `PUi.col`, `c.getColor(R.color.pn_*)`,
`ThemePage` dengan `getColor(id, theme)`) membaca lewat `ColorStateList` dengan tema (`Context.getColor` →
`Resources.getColorStateList(id, theme)`), bukan lewat `Drawable`/`StateListDrawable`, sehingga referensi tema di-resolve di
API 29. `Theme.Peanuts.Dialog` sudah memakai drawable (`@drawable/pn_dialog_bg`, `@drawable/pn_parts_dialog`) yang warnanya
`<solid android:color="@color/pn_*" />` dan dibaca sebagai `ColorStateList`, bukan `StateListDrawable`.
- Tidak ada `windowBackground` lain di resource yang memakai `@color/pn_*` (sudah dicek dengan pencarian `@color/pn_`).

**Belum terverifikasi:** perilaku di HP Poco F1 fisik (crash berikutnya setelah window background lolos, pemilihan tema di
Android 10, dialog, dsb.). Lingkungan build hanya memverifikasi kompilasi resource dan isi APK.

**Laporan setelah 0.2.3-pocof1.1:** APK `0.2.3-pocof1.1` masih force close di HP yang sama, tetapi baris
`PhoneWindow.generateLayout` berubah (2594, sebelumnya 2566), dan file yang gagal tetap `res/color-night-v8/pn_bg.xml`
(`StateListDrawable.inflateChildElements`). Artinya `windowBackground` yang baru sudah lolos, tetapi `PhoneWindow` (khususnya build
MIUI) masih memuat `color/pn_bg` sebagai drawable dari atribut tema lain. Tersangka utamanya `android:colorBackground` dan
`android:colorPrimaryDark` yang masih memakai `@color/pn_bg`, ditambah `@color/pn_*` di drawable dialog dan style.

## Perbaikan 0.2.3-pocof1.2: semua warna tema aman di API 29

**Akar masalah:** di Android 10 (API 29), `res/color/pn_*.xml` adalah color state list berisi `<item android:color="?attr/pn*"/>`.
Selain gagal saat di-inflate sebagai `StateListDrawable`, `ResourcesImpl` versi API 29 memuat color selector lewat
`loadColorStateList(..., theme = null)`; referensi `?attr` tanpa tema gagal lalu jatuh ke `StateListDrawable`. Akibatnya **setiap**
tempat framework memanggil `getDrawable()`/membaca warna tanpa tema ke `@color/pn_*` bisa crash: `windowBackground`,
`colorBackground`, `colorPrimaryDark`, `windowBackground` dialog, dan drawable yang `solid`/`stroke`-nya `@color/pn_*`.

**Perubahan:**

- `res/values/peanuts_theme.xml` dan `res/values-night/peanuts_theme.xml`: `android:colorBackground` dan
  `android:colorPrimaryDark` diganti dari `@color/pn_bg` ke warna polos `@color/pn_classic_bg` (punya varian day & night);
  `android:colorPrimary`, `colorAccent`, `colorControlActivated`, `textColorPrimary`, `textColorSecondary` memakai
  `?attr/pn*`; `android:windowBackground` tetap `@drawable/pn_window_bg`.
- `res/values/themes.xml` dan `res/values-night/themes.xml` (`Theme.Peanuts.Dialog`): `android:colorBackground` →
  `@color/pn_classic_card`; `colorAccent`, `colorControlActivated`, `textColor*` → `?attr/pn*`; `windowBackground` tetap
  `@drawable/pn_dialog_bg`.
- `res/values/peanuts_icons.xml` dan `res/values/peanuts_parts.xml`: semua `@color/pn_*` di style (ikon, switch, checkbox,
  radio, edit text, dialog) diganti `?attr/pn*`.
- Drawable: `pn_dialog_bg.xml` (`?attr/pnCard`, `?attr/pnCardStroke`), `pn_parts_dialog.xml` (`?attr/pnCard`), dan
  `pn_parts_check.xml`, `pn_parts_radio.xml`, `pn_parts_seek.xml`, `pn_parts_field.xml` (`?attr/pnTint`). `pn_window_bg.xml` sudah
  `?attr/pnBg`. Efek visual kecil: kontrol Frost/Glass dan panel dialog tidak lagi memakai alpha 0.72/0.86 karena alpha itu dulu
  lewat selector; warna dasar tetap ikut tema.
- `res/color/pn_parts_sheet.xml` dan `res/color/pn_parts_frost.xml` dihapus (tidak dipakai lagi).
- `res/color/pn_*.xml` yang tersisa **tidak diubah**: tetap selector `?attr/pn*` dan hanya dipakai Java lewat
  `Context.getColor(id)` → `Resources.getColorStateList(id, theme)` (`ColorStateList.createFromXml` di API 29 menerima
  `Resources.Theme`), jadi ganti tema runtime (Classic, Black, Aurora, Paper, Lens, dst.) tetap berjalan. Tidak ada resource di
  `res/` di luar folder `color/`/`color-night/` yang masih merujuk `@color/pn_*` (kecuali `@color/pn_classic_*` yang berupa warna polos).
- `tests/test_themes.py`: kelas baru `Api29FrameworkResources` memeriksa (a) tidak ada tema/style/drawable yang merujuk
  `@color/pn_*` selain `pn_classic_*`, (b) `colorBackground`/`colorPrimaryDark` tema dan dialog berupa warna polos,
  `windowBackground` berupa drawable, (c) drawable dialog/kontrol memakai `?attr/pn*`, dan (d) `pn_parts_sheet`/`pn_parts_frost`
  sudah tidak ada.

**Belum terverifikasi:** menjalankan `0.2.3-pocof1.2` di HP Poco F1 fisik (start, ganti tema, dialog, kontrol Frost/Glass).
Lingkungan build hanya memverifikasi kompilasi resource, unit test tema, dan isi APK.

## Yang diubah (ringkas)

1. `app/build.gradle`
   - `nxMinSdk` default 29 (rentang 29..33).
   - Label default "Peanuts Native Poco F1" (`app_name`).
2. `app/src/main/AndroidManifest.xml`
   - `READ_EXTERNAL_STORAGE` (maxSdk 32) dan `WRITE_EXTERNAL_STORAGE` (maxSdk 29), `requestLegacyExternalStorage="true"`.
3. `app/src/main/java/dev/peanuts/app/Api29.java` (baru) dan pemanggilnya
   - `Api29.edgeToEdge(Window)`: `setDecorFitsSystemWindows(false)` di API 30+; flag `SYSTEM_UI_FLAG_LAYOUT_*` di API 29.
   - `Api29.insets(WindowInsets, mask)`: `WindowInsets.Type` + `getInsets` di API 30+; `getSystemWindowInset*` /
     `getStableInsetBottom` di API 29. Konstanta `BARS`, `CUTOUT`, `IME`, `STATUS` menggantikan `WindowInsets.Type.*`.
   - `Api29.fitBars` / `hideBars`: `WindowInsetsController` di API 30+; flag immersive di API 29.
   - `Api29.display(...)`: `Activity/Context/Dialog.getDisplay()` (API 30) → `WindowManager.getDefaultDisplay()` di API 29;
     overload untuk `View` dan `Presentation` tetap memakai `getDisplay()` lama (API 17).
   - `Api29.windowBounds(WindowManager)`: `getCurrentWindowMetrics()` (API 30) → `Display.getRealMetrics` di API 29.
   - `Api29.vibrator(Context/InputDevice)`: `VibratorManager` (API 31) → `Vibrator` biasa / `InputDevice.getVibrator()` di API 29.
   - `Api29.minimalPostProcessing(Display)`: `isMinimalPostProcessingSupported()` hanya di API 30+; false di API 29.
   - `Api29.allFiles()`: `Environment.isExternalStorageManager()` (API 30) → cek izin `WRITE_EXTERNAL_STORAGE` di API 29.
   - `Api29.openAllFiles(Activity)`: halaman All files access di API 30+; `requestPermissions` storage di API 29.
   - Panggilan platform API 30+ hanya ada di kelas bersarang `Api29.Api30` / `Api29.Api31`, sehingga tidak dieksekusi di API 29.
4. `Readiness.java`: baris `android.sdk` minimal 29; di Android 10-12 hasilnya WARNING ("Present, untested"), bukan FAIL.
5. `GameActivity.java`: di Android 10-12, bila hanya ada peringatan, dialog "Ready, with limits" muncul sekali dengan tombol
   Continue/Details/Back dan "Don't show this again". `android12Note` menyebut Android 10-12.
6. Default grafis SD845 (bisa diubah pemain):
   - Jendela 1280x720 (`Prefs.WINDOW_DEFAULT`), Resolution scale 0.5x (`ResScale.DEFAULT_QUARTERS = 2`).
   - Frame cap default 30 fps (`Prefs.fpsCap` / `Prefs.paceCap`).
   - `DM_VK_TEX_SOFT=1`, `DM_VK_TEX_SOFT_LEVELS=1`, `DM_VK_VEGETATION=0` (vegetasi penuh default off).
   - `DM_VK_PCACHE=<files>/vk_pipelines-poco-f1.bin` (cache pipeline persisten di folder file aplikasi), `DM_VK_PREWARM=2`.
   - `DM_NVN_SHDUMP` hanya bila toggle debug "Shader dump (debug)" di Game settings › Advanced dinyalakan (default mati).
7. `PackService.java`: `setForegroundServiceBehavior` (API 30) dijaga dengan `SDK_INT >= 30`.
8. `res/drawable/pn_window_bg.xml`, `values/peanuts_theme.xml`, `values-night/peanuts_theme.xml`: perbaikan crash
   `windowBackground` di API 29 (lihat bagian "Perbaikan 0.2.3-pocof1.1").
9. Semua `@color/pn_*` di tema, style, dan drawable diganti `?attr/pn*` atau warna polos `@color/pn_classic_*` (lihat bagian
   "Perbaikan 0.2.3-pocof1.2").

## Yang berisiko / belum terverifikasi di Android 10

- Semua fallback API 29 di `Api29` baru diuji dengan kompilasi, belum dijalankan. Perbedaan perilaku inset/edge-to-edge di
  Android 10 bisa membuat tata letak bergeser (misalnya status bar atau navigation bar tidak transparan di beberapa layar).
- Izin storage legacy di Android 10 (`targetSdk 35` + `requestLegacyExternalStorage="true"`): Android 10 masih menghormati flag
  ini, tetapi pengguna harus memberi izin Storage saat diminta. Bila izin ditolak, kartu "Allow file access" tetap muncul.
- `android:foregroundServiceType="dataSync"` dan `mediaPlayback` adalah API 29 (ada di Android 10). Perilaku pembatasan
  foreground service Android 12+ tidak berlaku di Android 10.
- Kode Java lain yang memakai API 30+ tanpa guard akan gagal dengan `NoSuchMethodError` saat dijalankan. Pencarian statis telah
  dilakukan untuk pola yang diketahui (lihat daftar di atas), tetapi tidak ada emulator/CI lint API 29 yang memverifikasi semuanya.
- Game tetap membutuhkan Vulkan 1.3 (timeline semaphore, dynamic rendering, placed memory maps). Driver sistem Android 10 untuk
  Adreno 630 kemungkinan tidak memenuhi ini. **Turnip tidak dibundel.** Aplikasi hanya menyediakan tombol unduh dari rilis GitHub
  (`DriverFetch`); ketersediaan build Turnip untuk Adreno 630 (a630) dan kestabilannya di Android 10 tidak diverifikasi.
- Driver sistem tetap menjadi pilihan default (fallback). Bila Turnip dipasang dan bermasalah, pilih kembali "System" di
  Settings › GPU driver.
- Packer on-device (`packer/android/build.sh` / stage) tidak diubah untuk Android 10. Packer berjalan di proses :pack memakai
  Python 3.14, translator .NET NativeAOT, dan SPIRV-Tools arm64; semua instruksi CPU-nya ARMv8-A dan API yang dipakai (NDK
  android-33) tetap jalan di Android 10 selama tidak memakai API 34+ secara langsung.
