# NOSY

NOSY (Non-Executing Observer for Storage Yields) is an experimental tool for
inspecting untrusted storage. **It does not make an unknown USB device or its
contents safe.**

## Current status

The original `nosy.py` is incomplete and does not currently run. Do not use
its mounting, terminal browsing, or network server code as a security boundary.
The first replacement is a **text-only** conversion tool; image and PDF
conversion, device discovery, mounting, VM setup, and safe browsing are not
implemented.

## Recommended isolation

Use a dedicated, expendable machine, such as a Raspberry Pi, rather than your
main computer. Disable host automount before connecting the device. A hardware
write blocker can help protect the source from writes, but it does not protect
against malicious USB firmware or electrical attacks such as a USB killer.

Where supported, pass the device to a disposable, offline VM and mount the
filesystem read-only **inside the VM**. Use `noexec,nosuid,nodev` and the
appropriate filesystem-specific options to prevent journal replay or other
writes. A normal read-only mount alone is not a hardware write blocker.
Disconnect shared folders, clipboard integration, and other unnecessary
bridges. USB passthrough still exposes parts of the host USB stack, so a VM
does not eliminate the need for a dedicated host.

Run converters in a restricted container inside the VM. Give the container a
read-only directory containing the mounted files, not the raw device, and a
separate writable output directory. Do not use `--privileged`, grant device
access, expose the Docker socket, or run the converter with network access.
Containers share the VM's kernel and are not a substitute for the VM.

## Text conversion

The initial converter accepts one regular `.txt` file in the top level of the
input directory, up to 1 MiB, encoded as UTF-8. It rejects symlinks, special
files, invalid UTF-8, nested paths, and other extensions. It writes a new
`sanitized.txt`, escaping Unicode control and formatting characters except
tabs and newlines (including escaping carriage returns). It never overwrites
an existing output file.

Prepare Docker and the base image from a trusted source before taking the VM
offline. Review and update the base image as needed. With the base image
already available locally, build the converter image:

```sh
docker build --network none -t nosy-text:local .
```

Replace the example paths and filename below. The input must already be
mounted read-only inside the VM; use an empty output directory on separate
storage, controlled by the operator. The container runs as UID/GID 65532:
ensure that user can read the input and write to the output without making
either directory world-writable; rootless Docker may map these IDs differently.
Do not put output on the source drive or place other mounts under the input
directory.

```sh
docker run --rm --network none --read-only \
  --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 64 --memory 256m --cpus 1 \
  --mount type=bind,src=/path/to/read-only-input,dst=/input,readonly \
  --mount type=bind,src=/path/to/separate-output,dst=/output \
  nosy-text:local -- example.txt
```

The command fails if the output already exists. Use a fresh output directory
for each file. Keep the output directory inaccessible to untrusted writers;
the container limits above do not enforce a disk quota. Output files are owned
by the container's mapped UID and are not world-readable.

## Limitations

Conversion reduces some risks; it does not guarantee safety. Text may still
contain deceptive content or instructions, and other programs may interpret
it in unsafe ways. Never execute commands from a drive. Conversion can alter
content, and the output remains untrusted. Review it in an isolated
environment before transferring it, and retain the original separately if
needed. Treat converter errors as failures, not evidence that a file is safe.

Future support for images and documents should decode and reconstruct
allowlisted formats in isolated workers, remove unnecessary metadata, bound
resources and output size, and reject unsupported formats by default.
