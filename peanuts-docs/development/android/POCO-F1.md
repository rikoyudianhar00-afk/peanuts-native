# Poco F1 (beryllium) fork: Android 10 / API 29 notes

Dokumen ini mencatat perubahan fork `poco-f1` untuk Xiaomi Poco F1 (Snapdragon 845, Adreno 630, Android 10 stok, API 29,
arm64, RAM 6-8 GB) dan apa yang belum bisa diverifikasi tanpa HP fisik.

## Status verifikasi

- Diverifikasi di lingkungan build: APK arm64-v8a ter-build dan tertandatangani debug key; `minSdkVersion 29`; label
  "Peanuts Native Poco F1"; berisi launcher, `libnxhost.so` (generic host), packer on-device, dan `libpeanuts_pack.so`.
- Rilis `0.2.3-pocof1` (tag `v-poco-f1`) dan `0.2.3-pocof1.1` (tag `v-poco-f1.1`) dilaporkan **force close saat dibuka di
  Poco F1 Android 10 stok** dengan `Resources$NotFoundException` untuk `color/pn_bg`. Perbaikan tuntasnya ada di
  `0.2.3-pocof1.2` (tag `v-poco-f1.2`). Lihat bagian "Perbaikan 0.2.3-pocof1.2" di bawah.
- Rilis `0.2.3-pocof1.2` juga masih force close setelah app tampil ~1 detik di HP yang sama:
  `java.lang.NoSuchMethodError: No virtual method getDeviceProductInfo()... at dev.peanuts.screens.Screens.productInfo(Screens.java:168)`
  (API 31 dipanggil langsung; `try/catch RuntimeException` tidak menangkap `Error`). Perbaikannya ada di `0.2.3-pocof1.3`
  (tag `v-poco-f1.3`). Lihat bagian "Perbaikan 0.2.3-pocof1.3" di bawah.
- Rilis `0.2.3-pocof1.3` sudah bisa jalan sampai tahap build/run game di Poco F1, tetapi crash native `SIGSEGV`
  (`SEGV_ACCERR`, pc di `base.apk`) di thread `nxreadiness` saat `nxhost_vk_readiness` memuat driver Vulkan kustom lewat
  `/memfd:/system/lib64/libvulkan.so`. Perbaikannya ada di `0.2.3-pocof1.4` (tag `v-poco-f1.4`). Lihat bagian
  "Perbaikan 0.2.3-pocof1.4" di bawah.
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

**Laporan setelah 0.2.3-pocof1.2:** APK tampil sekitar 1 detik lalu force close dengan
`java.lang.NoSuchMethodError: No virtual method getDeviceProductInfo()Landroid/hardware/display/DeviceProductInfo; in class Landroid/view/Display;`
di `dev.peanuts.screens.Screens.productInfo(Screens.java:168)` dari `describe` → `log` → `BottomScreen.listen/watch/home` →
`MainActivity.buildHome/build/onCreate`.

## Perbaikan 0.2.3-pocof1.3: getDeviceProductInfo dan semua panggilan API 30+

**Akar masalah:** `Screens.productInfo(Display)` memanggil `Display.getDeviceProductInfo()` (API 31) langsung (dulu juga melalui
`DeviceProductInfo` di signature). Di Android 10 metode itu tidak ada, sehingga JVM melempar `NoSuchMethodError`; `Error` bukan
`RuntimeException`, jadi `catch (RuntimeException)` di sekitarnya tidak menangkapnya. Audit lanjutan dengan `javac` terhadap
`android-29/android.jar` dan scan constant pool menunjukkan beberapa panggilan API 30+ lain yang belum dijaga atau guard-nya salah
(`getMaximumWindowMetrics`, `RenderEffect.createBlurEffect`/`setRenderEffect`, `ApplicationExitInfo`, `getHistoricalProcessExitReasons`,
`setStateDescription`, `getThermalHeadroom`, `StorageVolume.getDirectory`, `getSensorManager`, `getBatteryState`,
`isLowMemoryKillReportSupported`, `requestUnbufferedDispatch(int)`, `setPreferMinimalPostProcessing`, `setBackgroundBlurRadius`,
`isCrossWindowBlurEnabled`, `addOnModeChangedListener`, `canScheduleExactAlarms`, `setForegroundServiceBehavior` API 31 yang dulu
salah guard `>= 30`, `setRequireUserAction`, `Build.SOC_MANUFACTURER/SOC_MODEL`, `WindowInsets.CONSUMED`, `WindowInsetsController`,
`VibrationEffect.Composition`, `RoundedCorner`, `Environment.isExternalStorageManager`, `ACTION_MANAGE_*_ALL_FILES_ACCESS_PERMISSION`).

**Perubahan:**

- `Screens.productInfo`: dibaca lewat refleksi (`Display.class.getMethod("getDeviceProductInfo")`, lalu
  `getManufacturerPnpId()`/`getName()`), hanya bila `Build.VERSION.SDK_INT >= 31`, menangkap
  `ReflectiveOperationException | RuntimeException | LinkageError`; import `DeviceProductInfo` dihapus. `describe`/`role` memakai
  `String[]` hasil refleksi.
- `Api29.java`: tambah shim `maxWindowBounds` (`getMaximumWindowMetrics`), `cutoutAlways` (cutout `ALWAYS` di 30+, `SHORT_EDGES`
  di 29), `unbufferedJoy` (`requestUnbufferedDispatch(SOURCE_CLASS_JOYSTICK)`), `soc()` (`Build.SOC_*` di 31+, `Build.HARDWARE` di
  29), `sensorManager(InputDevice)`, `deviceBatteryCapacity(InputDevice)`, `lowMemoryKillSupported`, `thermalHeadroom`,
  `storageDirectory`, `canScheduleExactAlarms` (false di 29), `addAudioModeListener`/`removeAudioModeListener` (no-op di 29).
- `ExitInfo.java` (baru): holder murni pengganti `ApplicationExitInfo` (field `processName`, `description`, `reason`, `status`,
  `importance`, `pss`, `rss`, `pid`, `timestamp`; `history`/`newest` kosong/null di <30; `trace()`), dengan kelas bersarang `Api30`.
  Dipakai `ExitWatch`, `PackService`, `BuildService`, `BuildLogShare`, `ReadinessActivity`.
- Guard `Build.VERSION.SDK_INT` ditambahkan/dikoreksi: `ui/Glass.java` (`RenderEffect`/`setRenderEffect`/`createBlurEffect` hanya
  >= 31, `Frost` di 29/30), `GameActivity` (audio mode listener >= 31, `RoundedCorner` >= 31), `PressHaptics`/`Haptics`
  (`VibrationEffect.Composition` >= 30), `CompanionScreen` (`requestUnbufferedDispatch` >= 30), `TvPicture`
  (`setPreferMinimalPostProcessing` >= 30), `Toasts` (blur >= 31), `LocalPage` (`WindowInsets.CONSUMED` >= 30, fallback
  `consumeSystemWindowInsets()`), `ReleaseView`/`Sheet`/`AccountPage`/`OverlayLook`/`Row`/`Ondevice` (`setStateDescription` >= 30),
  `TouchControls` (`setBlurBehindRadius` >= 31), `Prepare`/`RuntimeShaders`/`BuildLogShare`/`BuildService`/`BuildPipeline`
  (`ApplicationExitInfo`/`getHistoricalProcessExitReasons`/`canScheduleExactAlarms` >= 30/31), `PackService`
  (`setForegroundServiceBehavior` >= 31), `Install` (`setRequireUserAction` >= 31), `Updater`/`UsbPad` (`FLAG_MUTABLE` hanya
  >= 31), `MainActivity`/`LibrarySettings`/`ReadinessActivity`/`SetupPage`/`Library*`/`KitWork`/`PackImportUi` memakai
  `Api29.allFiles()`/`Api29.openAllFiles()`.
- `tests/test_api29.py` (baru): memindai `app/src/main/java` dan `app/src/ondevice/java` untuk pola panggilan API 30+ yang ditemukan
  audit; setiap kemunculan wajib berada dalam jendela guard `Build.VERSION.SDK_INT`/`Api29`/`Api30`/`Api31` atau shim (`Api29.java`,
  `ExitInfo.java`), dengan allow-list `Glass`/`CompanionCrt` yang mensyaratkan guard tetap ada. Tes juga memeriksa refleksi
  `getDeviceProductInfo`, isi shim `Api29`, `ExitInfo`, dan fallback kunci. Workflow fork menjalankan `tests.test_api29` bersama
  `tests.test_themes.Api29FrameworkResources`.
- Tes upstream yang mengecek potongan source diperbarui agar memeriksa bentuk ber-guard: `test_android_audiofocus`, `test_builds_page`,
  `test_tv_screens`, `test_companion_screen`, `test_access_row`, `test_setup_steps`.

**Verifikasi di lingkungan build:** kompilasi penuh `javac` terhadap `android-36/android.jar` sukses; daftar error `javac` terhadap
`android-29/android.jar` dan scan constant pool class (85 referensi API >29 di 30 kelas) menunjukkan semua referensi tersisa hanya di
`Api29`/`ExitInfo` atau di dalam guard `SDK_INT`. Unit test `tests.test_api29`, `tests.test_themes`, `packer.tests.test_android_api31`,
`packer.tests.test_android_audiofocus`, dan tes terkait lain lulus.

**Belum terverifikasi:** menjalankan `0.2.3-pocof1.3` di HP Poco F1 fisik (start, Home, library, settings, build, run game).
Lingkungan build tidak punya emulator/HP Android 10.

## Perbaikan 0.2.3-pocof1.4: crash native saat readiness memuat driver Vulkan

**Laporan setelah 0.2.3-pocof1.3:** APK sekarang bisa jalan sampai build/run game, lalu crash native `SIGSEGV` (code 2,
`SEGV_ACCERR`, `pc` = `fault addr` di `base.apk`) di thread `nxreadiness`: `GameActivity.lambda$readinessHold$20` →
`Native.readiness` → `nxhost_vk_readiness` → `libvulkan.so` dari `/memfd:/system/lib64/libvulkan.so` → lompat ke alamat
`base.apk` + `0x130`.

**Akar masalah:**

1. `0.2.3-pocof1.3` dikemas dengan `useLegacyPackaging=false` dan `extractNativeLibs=false` (semua `.so` dipetakan langsung
dari dalam APK). Saat driver kustom dipilih, `vka_driver.c` memberi `DM_VK_HOOKDIR` = folder `libnxhost.so` di dalam APK
(`.../base.apk!/lib/arm64-v8a/`), lalu libadrenotools memuat `libmain_hook.so`/`libhook_impl.so` dari situ ke linker
namespace privat. Itu bertentangan dengan syarat libadrenotools (hook harus file hasil ekstraksi di `nativeLibraryDir`). Di
Android 10, panggilan hook dari loader Vulkan berakhir sebagai lompatan ke mapping yang tidak bisa dieksekusi di `base.apk`
(`SEGV_ACCERR`), bukan `dlopen` gagal yang bisa dilaporkan. Ini bukan masalah `memfd` untuk `libvulkan.so` itu sendiri;
memfd memang dipakai libadrenotools di Android 10+, tetapi hook-nya harus berasal dari folder native lib yang diekstrak.
2. Setelah hook benar, loader Vulkan bawaan Android 10 melaporkan versi 1.1 (`vkEnumerateInstanceVersion`), walaupun driver
   Turnip di belakangnya menyediakan Vulkan 1.3. Kode lama menolak `vk.instance < 1.3` di `vka_dev.c` dan readiness, sehingga
   driver kustom yang valid pun akan dianggap gagal. Loader Android 10 menerima instance `apiVersion` 1.3 dan meneruskan
   perintah baru ke driver.

**Perubahan:**

- `app/build.gradle`: `jniLibs { useLegacyPackaging true }`; `AndroidManifest.xml`: `android:extractNativeLibs="true"`.
  Semua library arm64 diekstrak ke `nativeLibraryDir` saat instal; ELF tetap 16 KB aligned.
- `GpuDriver.env`: menambahkan `DM_VK_HOOKDIR=<nativeLibraryDir>` saat driver kustom dipakai (readiness dan start game).
- `vka_driver.c` + `vka.h`: `vka_driver_error()` menyimpan alasan driver gagal dimuat; folder hook di dalam APK (`!/` atau
  `.apk!`) atau hook yang tidak ada ditolak dengan pesan jelas dan fallback ke driver sistem, bukan crash. `driver_open`
  memeriksa `libmain_hook.so` dan `libhook_impl.so` ada sebagai file biasa.
- `vka_readiness.c`: menulis `vk.loader=<versi loader>`, `driver.error=<alasan>` bila ada; bila driver kustom aktif dan loader
  < 1.3, instance diminta dengan `apiVersion` 1.3 dan `vk.instance` melaporkan 1.3 (versi driver tetap di `vk.api`).
- `vka_dev.c`: menerima loader < 1.3 hanya bila driver kustom aktif (`vka_driver_tag()`), membuat instance 1.3; tanpa driver
  kustom tetap menolak dengan pesan untuk memasang driver Vulkan 1.3 di Settings › GPU driver.
- `Readiness.java` + `GameActivity.java`: pemeriksaan `driver.error` (FAIL bila fallback sistem < 1.3, WARNING bila
  fallback sudah 1.3); kegagalan `vk.api`/`vk.instance` kini menyebut langkah perbaikan: buka Settings › GPU driver dan
  pasang/pilih driver Vulkan 1.3 (misalnya Turnip). Tidak ada crash native; pengguna mendapat dialog "Not ready for this game"
  dengan tombol Try anyway/Back/Details.
- `ReadinessJvmTest.java`: kasus Android 10 loader 1.1 + driver kustom 1.3 lolos, driver sistem 1.1 gagal dengan pesan
  Settings › GPU driver, `driver.error` FAIL saat fallback 1.1 dan WARNING saat fallback 1.3.
- `tests/test_pocof1_vulkan_loader.py` (baru): memeriksa packaging ekstrak, `DM_VK_HOOKDIR` dari `nativeLibraryDir`, validasi
  hook di `vka_driver.c`, `driver.error`/`vk.loader`/instance 1.3 di readiness, penerimaan loader lama di replay, dan pesan
  error di Java. Workflow fork menjalankan tes ini bersama `tests.test_api29` dan `tests.test_themes.Api29FrameworkResources`.
- `README.md` dan dokumen ini diperbarui untuk `0.2.3-pocof1.4`.

**Verifikasi di lingkungan build:** APK dan rilis dibangun lewat GitHub Actions; `aapt2`/`apksigner`/sha256 diperiksa;
unit test statis dan JVM lulus. Lihat laporan rilis `v-poco-f1.4`.

**Belum terverifikasi:** menjalankan `0.2.3-pocof1.4` di HP Poco F1 fisik: readiness dengan Turnip terpasang, start game,
render, dan performa. Lingkungan build tidak punya emulator/HP Android 10, driver Turnip, dump game, keys, atau firmware.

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
7. `PackService.java`: `setForegroundServiceBehavior` (API 31) dijaga dengan `SDK_INT >= 31`; `ApplicationExitInfo` lewat `ExitInfo`.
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
- `useLegacyPackaging=true`/`extractNativeLibs=true` membuat library native diekstrak saat instal (ukuran penyimpanan
  bertambah dan APK tidak lagi memetakan `.so` langsung dari APK). Ini syarat libadrenotools agar hook driver kustom berupa
  file biasa di `nativeLibraryDir`; tanpa itu driver kustom crash di Android 10.
- Panggilan API 30+ sudah diaudit dengan `javac` terhadap `android-29/android.jar`, scan constant pool, dan tes statis
  `tests/test_api29.py` (dijalankan di workflow fork), tetapi tidak ada emulator/HP Android 10 di lingkungan build yang menjalankan
  semua jalur kode. Bila masih ada crash `NoSuchMethodError`/`NoClassDefFoundError` di HP, kirim stack trace-nya.
- Game tetap membutuhkan Vulkan 1.3 (timeline semaphore, dynamic rendering, placed memory maps). Driver sistem Android 10 untuk
  Adreno 630 kemungkinan tidak memenuhi ini. **Turnip tidak dibundel.** Aplikasi hanya menyediakan tombol unduh dari rilis GitHub
  (`DriverFetch`); ketersediaan build Turnip untuk Adreno 630 (a630) dan kestabilannya di Android 10 tidak diverifikasi.
- Driver sistem tetap menjadi pilihan default (fallback). Bila Turnip dipasang dan bermasalah, pilih kembali "System" di
  Settings › GPU driver.
- Packer on-device (`packer/android/build.sh` / stage) tidak diubah untuk Android 10. Packer berjalan di proses :pack memakai
  Python 3.14, translator .NET NativeAOT, dan SPIRV-Tools arm64; semua instruksi CPU-nya ARMv8-A dan API yang dipakai (NDK
  android-33) tetap jalan di Android 10 selama tidak memakai API 34+ secara langsung.
