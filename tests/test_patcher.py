import importlib.util
from pathlib import Path
import struct
import unittest

spec = importlib.util.spec_from_file_location('patcher', Path(__file__).resolve().parents[1] / 'patcher.py')
patcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patcher)


def fixture(copies=1, padding=0, patched=False):
    code = bytearray(struct.pack('<' + 'I' * len(patcher.SIGNATURE['words']), *patcher.SIGNATURE['words']))
    if patched:
        code[:8] = patcher.PATCH
    text = b'\0' * padding + bytes(code) * copies
    offset = 32 + 72 + 80
    header = struct.pack('<IIIIIIII', 0xfeedfacf, 0x100000c, 0, 2, 1, 152, 0, 0)
    segment = struct.pack('<II16sQQQQIIII', 0x19, 152, b'__TEXT', 0x100000000, offset + len(text), 0, offset + len(text), 7, 5, 1, 0)
    section = struct.pack('<16s16sQQIIIIIIII', b'__text', b'__TEXT', 0x100000000 + offset, len(text), offset, 2, 0, 0, 0, 0, 0, 0)
    return header + segment + section + text, offset + padding


class ScannerTests(unittest.TestCase):
    def test_original_and_shifted_function(self):
        for padding in (0, 4096):
            data, offset = fixture(padding=padding)
            self.assertEqual(patcher.locate(data), (offset, False))

    def test_already_patched(self):
        data, offset = fixture(patched=True)
        self.assertEqual(patcher.locate(data), (offset, True))

    def test_relocated_call(self):
        data, offset = fixture()
        data = bytearray(data)
        struct.pack_into('<I', data, offset + 4, 0x94001234)
        self.assertEqual(patcher.locate(data), (offset, False))

    def test_unknown_instruction_rejected(self):
        data, offset = fixture()
        data = bytearray(data)
        data[offset + 20:offset + 24] = b'\0' * 4
        with self.assertRaises(RuntimeError):
            patcher.locate(data)

    def test_ambiguous_match_rejected(self):
        data, _ = fixture(copies=2)
        with self.assertRaises(RuntimeError):
            patcher.locate(data)

    def test_truncated_headers_and_sections_rejected(self):
        data, _ = fixture()
        for length in (0, 31, 50, 190):
            with self.subTest(length=length), self.assertRaises(RuntimeError):
                patcher.locate(data[:length])

    def test_wrong_architecture_rejected(self):
        data, _ = fixture()
        data = bytearray(data)
        struct.pack_into('<I', data, 4, 0x1000007)
        with self.assertRaises(RuntimeError):
            patcher.locate(data)

    def test_korean_and_english_messages(self):
        try:
            patcher.LANG = 'ko'
            with self.assertRaisesRegex(RuntimeError, '너무 짧습니다'):
                patcher.locate(b'')
            patcher.LANG = 'en'
            with self.assertRaisesRegex(RuntimeError, 'truncated'):
                patcher.locate(b'')
        finally:
            patcher.LANG = 'en'


if __name__ == '__main__':
    unittest.main()
