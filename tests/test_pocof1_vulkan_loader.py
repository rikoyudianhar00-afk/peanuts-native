"""Poco F1 (Android 10) custom Vulkan driver loading: the crash and the next readiness gate.

0.2.3-pocof1.3 reached the build/run stage and crashed native (SIGSEGV SEGV_ACCERR, pc in base.apk) during nxhost_vk_readiness.
libadrenotools loads its hook libraries into a private linker namespace; the APK was packaged with useLegacyPackaging=false /
extractNativeLibs=false, so the hooks came from base.apk!... and Android 10's Vulkan loader jumped into a non-executable mapping.
The hooks must be extracted files in nativeLibraryDir. Android 10's system loader also reports Vulkan 1.1 while a custom Turnip
driver can provide Vulkan 1.3 through it, so the replay/readiness must ask for a 1.3 instance when a custom driver is active and
report a clear error (not a native crash) when the picked driver cannot load or is below 1.3.
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GRADLE = REPO / 'app/build.gradle'
MANIFEST = REPO / 'app/src/main/AndroidManifest.xml'
VKA_DRIVER = REPO / 'engine/gfx/vk_android/vka_driver.c'
VKA_READINESS = REPO / 'engine/gfx/vk_android/vka_readiness.c'
VKA_DEV = REPO / 'engine/gfx/vk_android/vka_dev.c'
GPU_DRIVER = REPO / 'app/src/main/java/dev/peanuts/app/GpuDriver.java'
READINESS = REPO / 'app/src/main/java/dev/peanuts/app/Readiness.java'
GAME_ACTIVITY = REPO / 'app/src/main/java/dev/peanuts/app/GameActivity.java'


def read(path):
    return path.read_text(encoding='utf-8')


class VulkanLoaderPackaging(unittest.TestCase):
    def test_hook_libraries_are_extracted(self):
        gradle = read(GRADLE)
        self.assertIn('jniLibs { useLegacyPackaging true }', gradle)
        self.assertNotIn('jniLibs { useLegacyPackaging false }', gradle)
        manifest = read(MANIFEST)
        self.assertRegex(manifest, r'android:extractNativeLibs="true"')
        self.assertNotIn('android:extractNativeLibs="false"', manifest)

    def test_hook_dir_comes_from_native_library_dir(self):
        gpu = read(GPU_DRIVER)
        self.assertIn('String nativeDir = c.getApplicationInfo().nativeLibraryDir;', gpu)
        self.assertIn('env.add("DM_VK_HOOKDIR=" + nativeDir);', gpu)

    def test_hooks_inside_the_apk_are_refused_with_a_clear_error(self):
        src = read(VKA_DRIVER)
        self.assertIn('const char *vka_driver_error(void)', src)
        self.assertIn('if (strstr(hook, "!/") || strstr(hook, ".apk!"))', src)
        self.assertIn('hooks are inside the APK', src)
        self.assertIn('useLegacyPackaging=true / extractNativeLibs=true', src)
        self.assertIn('"%slibmain_hook.so"', src)
        self.assertIn('"%slibhook_impl.so"', src)
        self.assertIn('stat(hp, &st)', src)
        # refused / failed drivers fall back to the system driver with the error kept for readiness
        self.assertIn('driver_error(', src)

    def test_readiness_reports_driver_error_and_old_loader_with_custom_driver(self):
        src = read(VKA_READINESS)
        self.assertIn('put_str(&o, "driver.error", driver_err);', src)
        self.assertIn('put_ver(&o, "vk.loader", loader);', src)
        self.assertIn('if (vka_driver_tag() && api < VK_API_VERSION_1_3) api = VK_API_VERSION_1_3;', src)
        self.assertIn('.apiVersion = api >= VK_API_VERSION_1_4 ? VK_API_VERSION_1_4 : api >= VK_API_VERSION_1_3 ? VK_API_VERSION_1_3', src)

    def test_replay_accepts_a_13_instance_through_an_older_loader_with_a_custom_driver(self):
        src = read(VKA_DEV)
        self.assertIn('uint32_t loader = VK_API_VERSION_1_0; if (vk.vkEnumerateInstanceVersion) vk.vkEnumerateInstanceVersion(&loader);', src)
        self.assertIn('if (!vka_driver_tag())', src)
        self.assertIn('api = VK_API_VERSION_1_3;', src)
        self.assertIn('creating a 1.3 instance', src)

    def test_readiness_explains_the_fix_for_vulkan_13_and_driver_load_failures(self):
        readiness = read(READINESS)
        self.assertIn('"driver.error"', readiness)
        self.assertIn('GPU driver failed to load', readiness)
        self.assertIn('Install or pick a Vulkan 1.3 GPU driver for this phone (for example Turnip) in Settings \\u203a GPU driver', readiness)
        self.assertIn('can provide Vulkan 1.3 through Android\'s older loader', readiness)
        game = read(GAME_ACTIVITY)
        self.assertIn('Readiness.failed(fails, "vk.api") || Readiness.failed(fails, "vk.instance")', game)
        self.assertIn('The game needs a Vulkan 1.3 GPU driver. Open Settings \\u203a GPU driver'.replace('\\u203a', '›'), game)


if __name__ == '__main__':
    unittest.main()
