"""Verify the public archive before extracting its manifest-listed files."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / 'kit.json').read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def install(archive, target):
    if digest(archive.read_bytes()) != LOCK['zip_sha256']:
        raise ValueError('ZIP SHA-256 mismatch')
    prefix = f"arquia-eval-001-{LOCK['revision']}/"
    with zipfile.ZipFile(archive) as package:
        manifest = package.read(prefix + 'CHECKSUMS.sha256')
        if digest(manifest) != LOCK['manifest_sha256']:
            raise ValueError('manifest SHA-256 mismatch')
        target.mkdir()
        for line in manifest.decode('utf-8').splitlines():
            sha, name = line.split('  ', 1)
            path = PurePosixPath(name)
            if (not re.fullmatch(r'[0-9a-f]{64}', sha) or path.is_absolute()
                    or '..' in path.parts or path.as_posix() != name or '\\' in name):
                raise ValueError('invalid manifest path')
            payload = package.read(prefix + name)
            if digest(payload) != sha:
                raise ValueError(f'checksum mismatch for {name}')
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as original:
                original.write(payload)
        (target / 'CHECKSUMS.sha256').write_bytes(manifest)


if __name__ == '__main__':
    install(Path(sys.argv[1]), Path(sys.argv[2]))
