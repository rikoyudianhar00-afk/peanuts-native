"""Android 10 (API 29): no app call reaches an API 30+ method, field or class without the Api29/ExitInfo shim or a Build.VERSION.SDK_INT guard.

0.2.3-pocof1.2 closed after a second on a Poco F1 (Android 10): Display.getDeviceProductInfo() (API 31) threw NoSuchMethodError in Screens.productInfo, and the
RuntimeException catch around it did not take an Error. This scans the app sources for the API 30+ calls found in the audit, so a new one cannot go out without a guard.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOTS = (REPO / 'app/src/main/java', REPO / 'app/src/ondevice/java')

# the shim and the holder: they name API 30+ classes inside their own SDK_INT guards (Api29) or nested Api30 holder (ExitInfo)
SHIM_FILES = {'Api29.java', 'ExitInfo.java'}

# name -> (regex in code, first API level)
SYMBOLS = {
    'getDeviceProductInfo': (r'\.getDeviceProductInfo\(', 31),
    'DeviceProductInfo': (r'\bDeviceProductInfo\b', 31),
    'getMaximumWindowMetrics': (r'\bgetMaximumWindowMetrics\b', 30),
    'getCurrentWindowMetrics': (r'\bgetCurrentWindowMetrics\b', 30),
    'getThermalHeadroom': (r'\bgetThermalHeadroom\b', 30),
    'getHistoricalProcessExitReasons': (r'\bgetHistoricalProcessExitReasons\b', 30),
    'ApplicationExitInfo': (r'\bApplicationExitInfo\b', 30),
    'setStateDescription': (r'\bsetStateDescription\b', 30),
    'isLowMemoryKillReportSupported': (r'\bisLowMemoryKillReportSupported\b', 30),
    'getBatteryState': (r'\bgetBatteryState\b', 31),
    'BatteryState': (r'\bBatteryState\b', 31),
    'getSensorManager': (r'\bgetSensorManager\b', 31),
    'StorageVolume.getDirectory': (r'\.getDirectory\(\)', 30),
    'requestUnbufferedDispatch': (r'\brequestUnbufferedDispatch\(', 30),
    'setPreferMinimalPostProcessing': (r'\bsetPreferMinimalPostProcessing\b', 30),
    'isMinimalPostProcessingSupported': (r'\bisMinimalPostProcessingSupported\b', 31),
    'setBackgroundBlurRadius': (r'\bsetBackgroundBlurRadius\b', 31),
    'isCrossWindowBlurEnabled': (r'\bisCrossWindowBlurEnabled\b', 31),
    'addOnModeChangedListener': (r'\baddOnModeChangedListener\b', 31),
    'removeOnModeChangedListener': (r'\bremoveOnModeChangedListener\b', 31),
    'areAllPrimitivesSupported': (r'\bareAllPrimitivesSupported\b', 30),
    'areAllEffectsSupported': (r'\bareAllEffectsSupported\b', 30),
    'areEffectsSupported': (r'\bareEffectsSupported\b', 30),
    'startComposition': (r'\bstartComposition\b', 30),
    'setRenderEffect': (r'\bsetRenderEffect\b', 31),
    'createBlurEffect': (r'\bcreateBlurEffect\b', 31),
    'createRuntimeShaderEffect': (r'\bcreateRuntimeShaderEffect\b', 33),
    'RenderEffect': (r'\bRenderEffect\b', 31),
    'RuntimeShader': (r'\bRuntimeShader\b', 33),
    'VibratorManager': (r'\bVibratorManager\b', 31),
    'getVibratorManager': (r'\bgetVibratorManager\b', 31),
    'VibrationAttributes': (r'\bVibrationAttributes\b', 30),
    'createForUsage': (r'\bcreateForUsage\b', 33),
    'RoundedCorner': (r'\bRoundedCorner\b', 31),
    'getRoundedCorner': (r'\bgetRoundedCorner\b', 31),
    'WindowInsets.CONSUMED': (r'\bWindowInsets\.CONSUMED\b', 30),
    'WindowInsetsController': (r'\bWindowInsetsController\b', 30),
    'getInsetsController': (r'\bgetInsetsController\b', 30),
    'setDecorFitsSystemWindows': (r'\bsetDecorFitsSystemWindows\b', 30),
    'WindowInsets.Type': (r'\bWindowInsets\.Type\b', 30),
    'setForegroundServiceBehavior': (r'\bsetForegroundServiceBehavior\b', 31),
    'setRequireUserAction': (r'\bsetRequireUserAction\b', 31),
    'SOC_MANUFACTURER': (r'\bSOC_MANUFACTURER\b', 31),
    'SOC_MODEL': (r'\bSOC_MODEL\b', 31),
    'SdkExtensions': (r'\bSdkExtensions\b', 30),
    'canScheduleExactAlarms': (r'\bcanScheduleExactAlarms\b', 31),
    'Context.getDisplay': (r'\.getDisplay\(\)', 30),
    'getParcelableExtra(Class)': (r'getParcelableExtra\([^;]*\.class\)', 33),
    'ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION': (r'\bACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION\b', 30),
    'ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION': (r'\bACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION\b', 30),
    'isExternalStorageManager': (r'\bisExternalStorageManager\b', 30),
    'FLAG_MUTABLE': (r'\bFLAG_MUTABLE\b', 31),
}

# Same-file symbols whose guard is further away than the look-back window (a nested class or a method that checks its own supported() first).
# Each entry lists the guards the file must keep for the allowance to stand.
ALLOWED = {
    ('Glass.java', 'RenderEffect'): [
        r'if \(Build\.VERSION\.SDK_INT >= 33 && !benderFailed\)',
        r'if \(Build\.VERSION\.SDK_INT >= 31\) return RenderEffect\.createBlurEffect',
    ],
    ('Glass.java', 'RuntimeShader'): [r'if \(Build\.VERSION\.SDK_INT >= 33 && !benderFailed\)'],
    ('Glass.java', 'createBlurEffect'): [r'if \(Build\.VERSION\.SDK_INT >= 31\) return RenderEffect\.createBlurEffect'],
    ('Glass.java', 'createRuntimeShaderEffect'): [r'if \(Build\.VERSION\.SDK_INT >= 33 && !benderFailed\)'],
    ('Glass.java', 'setRenderEffect'): [r'if \(Build\.VERSION\.SDK_INT < 31\) return false;'],
    ('CompanionCrt.java', 'RenderEffect'): [
        r'if \(!supported\(\) \|\| failed\) return;',
        r'public static boolean supported\(\) \{ return Build\.VERSION\.SDK_INT >= 33; \}',
    ],
    ('CompanionCrt.java', 'RuntimeShader'): [r'if \(!supported\(\) \|\| failed\) return;'],
    ('CompanionCrt.java', 'createRuntimeShaderEffect'): [r'if \(!supported\(\) \|\| failed\) return;'],
    ('CompanionCrt.java', 'setRenderEffect'): [r'if \(!supported\(\) \|\| failed\) return;'],
}

# the API 30+ calls are guarded on the same line or the few lines before it (if/else, method start, catch)
LOOK_BACK = 15


def sources():
    return sorted(p for root in ROOTS for p in root.rglob('*.java'))


def code_lines(path):
    """(line number, code part) for each line: imports, comments and the // tail are left out."""
    out = []
    for no, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        s = line.strip()
        if s.startswith('import ') or s.startswith('//') or s.startswith('*') or s.startswith('/*'):
            continue
        out.append((no, line.split('//')[0]))
    return out


class Api29Calls(unittest.TestCase):
    def test_no_unguarded_api_over_29(self):
        missing = []
        for path in sources():
            if path.name in SHIM_FILES:
                continue
            lines = path.read_text(encoding='utf-8').splitlines()
            codes = dict(code_lines(path))
            for name, (pattern, api) in SYMBOLS.items():
                rx = re.compile(pattern)
                for no, code in codes.items():
                    if not rx.search(code):
                        continue
                    if (path.name, name) in ALLOWED:
                        continue
                    window = '\n'.join(lines[max(0, no - 1 - LOOK_BACK):no])
                    if 'Build.VERSION.SDK_INT' in window or 'Api29' in window or 'Api30' in window or 'Api31' in window:
                        continue
                    missing.append(f'{path.relative_to(REPO)}:{no}: {name} (API {api}) has no SDK_INT guard or Api29 shim: {code.strip()}')
        self.assertEqual([], missing, 'API 30+ calls that Android 10 cannot link:\n' + '\n'.join(missing))

    def test_allowances_keep_their_guards(self):
        cache = {}
        for (file, name), guards in ALLOWED.items():
            self.assertIn(name, SYMBOLS)
            paths = [p for p in sources() if p.name == file]
            self.assertEqual(1, len(paths), file)
            text = cache.setdefault(file, paths[0].read_text(encoding='utf-8'))
            for guard in guards:
                self.assertRegex(text, guard, f'{file} may name {name} only with the guard {guard}')

    def test_product_info_is_read_by_reflection_and_catches_errors(self):
        # the crash of 0.2.3-pocof1.2: a direct Display.getDeviceProductInfo() call threw NoSuchMethodError, an Error the RuntimeException catch did not take
        screens = (REPO / 'app/src/main/java/dev/peanuts/screens/Screens.java').read_text(encoding='utf-8')
        start = screens.index('private static String[] productInfo(Display d)')
        method = screens[start:screens.index('\n    }', start)]
        self.assertIn('Build.VERSION.SDK_INT < 31', method)
        self.assertIn('Display.class.getMethod("getDeviceProductInfo")', method)
        self.assertIn('LinkageError', method)   # Error, besides ReflectiveOperationException and RuntimeException
        self.assertIsNone(re.search(r'\bDeviceProductInfo\b', method))   # no type of that API 31 class in the code: the method name is only a string
        self.assertNotIn('import android.hardware.display.DeviceProductInfo', screens)

    def test_api29_shim_holds_the_guards(self):
        api29 = (REPO / 'app/src/main/java/dev/peanuts/app/Api29.java').read_text(encoding='utf-8')
        for method in ('display', 'edgeToEdge', 'fitBars', 'hideBars', 'insets', 'maxWindowBounds', 'cutoutAlways', 'unbufferedJoy', 'soc',
                       'sensorManager', 'deviceBatteryCapacity', 'lowMemoryKillSupported', 'thermalHeadroom', 'storageDirectory',
                       'canScheduleExactAlarms', 'addAudioModeListener', 'removeAudioModeListener', 'allFiles', 'openAllFiles'):
            self.assertRegex(api29, rf'public static [\w<>\[\].]+ {method}\(', method)
        # every API 30+ class the shim names sits in its nested Api30/Api31 holder, which is only reached after SDK_INT
        for level in (30, 31):
            self.assertIn(f'class Api{level}', api29)
        self.assertIn('Build.VERSION.SDK_INT >= 31', api29)
        self.assertIn('Build.VERSION.SDK_INT >= 30', api29)
        self.assertNotIn('getDeviceProductInfo', api29)

    def test_exit_info_has_no_api30_type_in_its_own_signature(self):
        exit_info = (REPO / 'app/src/main/java/dev/peanuts/app/ExitInfo.java').read_text(encoding='utf-8')
        self.assertIn('Build.VERSION.SDK_INT < 30', exit_info)
        self.assertIn('private static final class Api30', exit_info)
        # the holders' own methods and fields use only the plain fields (no ApplicationExitInfo type outside Api30)
        marker = exit_info[:exit_info.index('private static final class Api30')].count('\n')   # lines before the holder
        outside = [code for no, code in code_lines(REPO / 'app/src/main/java/dev/peanuts/app/ExitInfo.java') if no < marker]
        self.assertEqual([], [c for c in outside if 'ApplicationExitInfo' in c])   # only Api30 names that class

    def test_android10_fallbacks_are_in_place(self):
        glass = (REPO / 'app/src/main/java/dev/peanuts/ui/Glass.java').read_text(encoding='utf-8')
        self.assertIn('if (Build.VERSION.SDK_INT < 31 || host == null || !c.isHardwareAccelerated() || !through(c, host, b)) { frost.draw(c); return; }', glass)
        self.assertIn('if (Build.VERSION.SDK_INT >= 31) return RenderEffect.createBlurEffect', glass)
        for name, guard in (
            ('app/src/main/java/dev/peanuts/build/BuildLogShare.java', 'if (Build.VERSION.SDK_INT < 30)'),
            ('app/src/main/java/dev/peanuts/build/Prepare.java', 'if (android.os.Build.VERSION.SDK_INT < 30) return 0;'),
            ('app/src/main/java/dev/peanuts/build/RuntimeShaders.java', 'if (Build.VERSION.SDK_INT < 30) return false;'),
            ('app/src/main/java/dev/peanuts/app/ExitWatch.java', 'android.os.Build.VERSION.SDK_INT < 30'),
            ('app/src/main/java/dev/peanuts/build/BuildService.java', 'android.os.Build.VERSION.SDK_INT < 30'),
        ):
            self.assertIn(guard, (REPO / name).read_text(encoding='utf-8'), name)


if __name__ == '__main__':
    unittest.main()
