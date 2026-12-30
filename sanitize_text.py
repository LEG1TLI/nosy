"""Convert one UTF-8 text file without exposing raw terminal controls."""

import argparse
import os
import stat
import sys
import unicodedata


MAX_INPUT_BYTES = 1024 * 1024
OUTPUT_NAME = "sanitized.txt"


def sanitize_text(text):
    return "".join(
        f"\\u{ord(char):04x}" if unicodedata.category(char) in ("Cc", "Cf", "Cs")
        and char not in "\t\n" else char
        for char in text
    )


def convert(input_dir, output_dir, name):
    if (
        not name
        or name in (".", "..")
        or "/" in name
        or "\\" in name
        or "\0" in name
        or not name.lower().endswith(".txt")
    ):
        raise ValueError("input must be a top-level .txt filename")

    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
    input_fd = os.open(input_dir, directory_flags)
    try:
        file_fd = os.open(
            name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
            dir_fd=input_fd,
        )
        with os.fdopen(file_fd, "rb") as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("input must be a regular file")
            if info.st_size > MAX_INPUT_BYTES:
                raise ValueError("input exceeds the size limit")
            data = source.read(MAX_INPUT_BYTES + 1)
            if len(data) > MAX_INPUT_BYTES:
                raise ValueError("input exceeds the size limit")
    finally:
        os.close(input_fd)

    text = data.decode("utf-8-sig", errors="strict")
    result = sanitize_text(text).encode("utf-8")
    output_fd = os.open(output_dir, directory_flags)
    try:
        file_fd = os.open(
            OUTPUT_NAME,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
            dir_fd=output_fd,
        )
        try:
            with os.fdopen(file_fd, "wb") as target:
                target.write(result)
        except OSError:
            os.unlink(OUTPUT_NAME, dir_fd=output_fd)
            raise
    finally:
        os.close(output_fd)


def main():
    parser = argparse.ArgumentParser(description="Convert one UTF-8 text file.")
    parser.add_argument("filename", help="top-level .txt filename in /input")
    args = parser.parse_args()
    try:
        convert("/input", "/output", args.filename)
    except UnicodeDecodeError:
        print("Conversion failed: input is not valid UTF-8.", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Conversion failed: {exc}.", file=sys.stderr)
        return 1
    except OSError:
        print("Conversion failed: input or output access error.", file=sys.stderr)
        return 1
    print("Created /output/sanitized.txt. The output remains untrusted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
