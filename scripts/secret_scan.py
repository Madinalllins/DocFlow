"""Pinned, checksum-verified Gitleaks on history and working source; redact output."""
import hashlib
import io
import os
from pathlib import Path
import platform
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

VERSION = '8.30.1'


def main():
    system = platform.system()
    if system not in ('Windows', 'Linux'):
        raise SystemExit('Use the pinned Gitleaks CLI directly on this OS.')
    name = f'gitleaks_{VERSION}_{"windows_x64.zip" if system == "Windows" else "linux_x64.tar.gz"}'
    base = f'https://github.com/gitleaks/gitleaks/releases/download/v{VERSION}/'
    payload = urlopen(base + name, timeout=60).read()
    checksums = urlopen(base + f'gitleaks_{VERSION}_checksums.txt', timeout=60).read().decode()
    expected = next(line.split()[0] for line in checksums.splitlines() if line.split()[-1] == name)
    if hashlib.sha256(payload).hexdigest() != expected:
        raise SystemExit('Gitleaks checksum mismatch')
    with tempfile.TemporaryDirectory(prefix='docflow-gitleaks-') as temp:
        target = Path(temp) / ('gitleaks.exe' if system == 'Windows' else 'gitleaks')
        if system == 'Windows':
            with ZipFile(io.BytesIO(payload)) as z:
                target.write_bytes(z.read('gitleaks.exe'))
        else:
            with tarfile.open(fileobj=io.BytesIO(payload), mode='r:gz') as t:
                target.write_bytes(t.extractfile('gitleaks').read())
            target.chmod(0o755)
        common = ['--redact', '--no-banner', '--config', '.gitleaks.toml']
        # Never include discovered values in project artifacts.
        subprocess.run([str(target), 'git', '--log-opts=--all', *common, '.'], check=True, env=os.environ)
        subprocess.run([str(target), 'dir', *common, '.'], check=True, env=os.environ)


if __name__ == '__main__':
    main()
