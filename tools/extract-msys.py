import lzma
import shutil
import subprocess
import sys

archive, destination = sys.argv[1:]
with lzma.open(archive) as source, subprocess.Popen(
    ["tar.exe", "-xf", "-", "-C", destination], stdin=subprocess.PIPE
) as tar:
    with tar.stdin:
        shutil.copyfileobj(source, tar.stdin)
    sys.exit(tar.wait())
