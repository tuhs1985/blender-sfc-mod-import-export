"""Build an installable legacy Blender add-on ZIP from the source version."""
import ast
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'addon/io_scene_sfc_mod'


def build(edition):
    if edition not in {"Standard", "Full"}:
        raise ValueError(edition)
    tree = ast.parse((PACKAGE / '__init__.py').read_text(encoding='utf-8'))
    info = next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'bl_info')
    version = '.'.join(map(str, info['version']))
    archive = ROOT / 'output' / f'{PACKAGE.name}-{edition}-v{version}.zip'
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, 'w', ZIP_DEFLATED) as out:
        for file in sorted(PACKAGE.glob('*.py')):
            if edition == 'Standard' and file.name in {'pack_ui.py', 'material_pack.py'}:
                continue
            name = f'{PACKAGE.name}/{file.name}'
            if file.name == 'edition.py':
                out.writestr(name, f"WITH_PACK = {edition == 'Full'}\n")
            else:
                out.write(file, name)
        out.write(ROOT / 'docs/user-guide.md', f'{PACKAGE.name}/USER_GUIDE.md')
    return archive


if __name__ == '__main__':
    for edition in ('Standard', 'Full'):
        print(build(edition))
