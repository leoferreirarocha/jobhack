"""Write the file details Windows shows for JobHack.exe: python binary_info.py target.txt"""

import sys
from pathlib import Path

from jobpilot.version import VERSION, parts

TEXT = """VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=0x3F, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable("040904B0", [
      StringStruct("CompanyName", "JobHack"),
      StringStruct("FileDescription", "JobHack"),
      StringStruct("FileVersion", "{version}"),
      StringStruct("InternalName", "JobHack"),
      StringStruct("LegalCopyright", "GNU General Public License, version 3"),
      StringStruct("OriginalFilename", "JobHack.exe"),
      StringStruct("ProductName", "JobHack"),
      StringStruct("ProductVersion", "{version}"),
    ])]),
    VarFileInfo([VarStruct("Translation", [1033, 1200])]),
  ],
)
"""


def text():
    return TEXT.format(numbers=(*parts(VERSION), 0), version=VERSION)


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text(), encoding="utf-8")
