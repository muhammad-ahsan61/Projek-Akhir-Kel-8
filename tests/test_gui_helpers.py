"""Tes GUI  (Anggota 3). Dilewati otomatis bila Tkinter tidak terpasang."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    import tkinter  # noqa: F401
    HAVE_TK = True
except ImportError:
    HAVE_TK = False


@unittest.skipUnless(HAVE_TK, "Tkinter tidak terpasang")
class GuiImportTests(unittest.TestCase):
    def test_gui_module_imports_and_uses_camera(self):
        import gui
        self.assertTrue(hasattr(gui, "App"))
        self.assertTrue(hasattr(gui, "Camera"))


if __name__ == "__main__":
    unittest.main()