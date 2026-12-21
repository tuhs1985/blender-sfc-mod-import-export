"""Build and test both distributions in isolated Blender profiles. Pass the Blender executable."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    root = Path(__file__).resolve().parents[1]
    archives = subprocess.check_output(
        [sys.executable, str(root / 'tools/package_addon.py')], text=True).splitlines()
    assert len(archives) == 2
    for archive, edition in zip(archives, ('Standard', 'Full')):
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            for key in ('CONFIG', 'SCRIPTS', 'DATAFILES', 'EXTENSIONS'):
                folder = Path(tmp) / key
                folder.mkdir()
                env['BLENDER_USER_' + key] = str(folder)
            subprocess.run([sys.argv[1], '-b', '--factory-startup', '--python-exit-code', '1',
                            '--python', str(root / 'tests/blender_package.py'), '--',
                            archive, edition], env=env, check=True)


if __name__ == '__main__':
    main()
