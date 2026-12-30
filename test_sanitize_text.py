import os
from pathlib import Path
import tempfile
import unittest

from sanitize_text import MAX_INPUT_BYTES, convert


class ConvertTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source = root / "input"
        self.output = root / "output"
        self.source.mkdir()
        self.output.mkdir()

    def test_converts_text_and_escapes_controls(self):
        (self.source / "sample.txt").write_bytes(
            b"\xef\xbb\xbfhello\x1b[31m\tworld\r\n" + "\u202eevil".encode()
        )
        convert(self.source, self.output, "sample.txt")
        self.assertEqual(
            (self.output / "sanitized.txt").read_text(),
            "hello\\u001b[31m\tworld\\u000d\n\\u202eevil",
        )

    def test_rejects_invalid_or_oversized_input_without_output(self):
        for data in (b"\xff", b"x" * (MAX_INPUT_BYTES + 1)):
            with self.subTest(size=len(data)):
                (self.source / "sample.txt").write_bytes(data)
                with self.assertRaises((UnicodeDecodeError, ValueError)):
                    convert(self.source, self.output, "sample.txt")
                self.assertFalse((self.output / "sanitized.txt").exists())

    def test_rejects_nested_paths_and_other_extensions(self):
        for name in ("../sample.txt", "dir/sample.txt", "dir\\sample.txt", "sample.pdf"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                convert(self.source, self.output, name)

    def test_rejects_symlinks_and_special_files(self):
        (self.source / "link.txt").symlink_to("/etc/passwd")
        os.mkfifo(self.source / "pipe.txt")
        for name in ("link.txt", "pipe.txt"):
            with self.subTest(name=name), self.assertRaises((OSError, ValueError)):
                convert(self.source, self.output, name)
        self.assertFalse((self.output / "sanitized.txt").exists())

    def test_does_not_overwrite_existing_output(self):
        (self.source / "sample.txt").write_text("new")
        target = self.output / "sanitized.txt"
        target.write_text("existing")
        with self.assertRaises(FileExistsError):
            convert(self.source, self.output, "sample.txt")
        self.assertEqual(target.read_text(), "existing")

    def test_does_not_follow_output_symlink(self):
        (self.source / "sample.txt").write_text("new")
        target = self.output / "sanitized.txt"
        target.symlink_to(self.source / "sample.txt")
        with self.assertRaises(FileExistsError):
            convert(self.source, self.output, "sample.txt")
        self.assertEqual((self.source / "sample.txt").read_text(), "new")


if __name__ == "__main__":
    unittest.main()
