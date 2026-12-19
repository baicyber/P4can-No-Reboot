import contextlib
import io
import unittest
from unittest.mock import patch

import pack_ota


class Esp32CorePreflightTest(unittest.TestCase):
    def run_preflight(self, version):
        output = f'ID          Installed    Latest   Name\nesp32:esp32 {version}       3.3.13   esp32\n'
        with patch.object(pack_ota, 'ACLI', pack_ota.SRC), patch.object(
            pack_ota, 'run', return_value=output
        ), contextlib.redirect_stdout(io.StringIO()):
            pack_ota.preflight()

    def test_rejects_core_with_unfixed_twai_driver(self):
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit):
                self.run_preflight('3.3.12')
        self.assertIn('3.3.13', errors.getvalue())

    def test_accepts_first_fixed_esp32_core(self):
        self.run_preflight('3.3.13')

    def test_accepts_later_stable_esp32_core(self):
        self.run_preflight('3.3.14')

    def test_rejects_unverified_prerelease(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                self.run_preflight('3.3.13-rc1')


if __name__ == '__main__':
    unittest.main()
