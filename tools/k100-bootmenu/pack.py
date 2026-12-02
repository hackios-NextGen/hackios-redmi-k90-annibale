#!/usr/bin/env python3
"""Pack the K100 boot menu module into a zip that KernelSU, SukiSU or Magisk can install.

Line endings are forced to LF and service.sh keeps mode 0755, so the zip is the same
whether it is built on macOS, Linux or Windows.
"""
import argparse
import pathlib
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
FILES = {"module.prop": 0o644, "service.sh": 0o755}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--output", default="k100_bootmenu.zip", help="zip to write")
    out = pathlib.Path(ap.parse_args().output)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, mode in FILES.items():
            data = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
            info = zipfile.ZipInfo(name)
            info.external_attr = mode << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    print(out)


if __name__ == "__main__":
    main()
