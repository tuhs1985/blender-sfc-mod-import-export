"""Run with Python and the path to Blender. Uses a disposable user profile."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run():
    with tempfile.TemporaryDirectory() as tmp:
        env = os.environ.copy()
        for key in ('CONFIG', 'SCRIPTS', 'DATAFILES', 'EXTENSIONS'):
            folder = Path(tmp) / key
            folder.mkdir()
            env['BLENDER_USER_' + key] = str(folder)
        module = 'io_scene_sfc_mod'
        shutil.copytree(Path(__file__).resolve().parents[1] / 'addon' / module,
                        Path(tmp) / 'SCRIPTS' / 'addons' / module)
        for phase in ('configure', 'restart', 'reset'):
            subprocess.run([sys.argv[1], '-b', '--python-exit-code', '1', '--python',
                            str(Path(__file__).resolve()), '--', phase, tmp], env=env, check=True)


def check():
    import bpy
    from types import SimpleNamespace
    phase, tmp = sys.argv[-2:]
    root = Path(tmp)
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (root / 'CONFIG').resolve()
    if phase == 'configure':
        bpy.ops.preferences.addon_enable(module='io_scene_sfc_mod')
    import io_scene_sfc_mod as ad
    assert Path(ad.__file__).resolve().is_relative_to(root.resolve())
    ctx = bpy.context
    prefs = ctx.preferences.addons['io_scene_sfc_mod'].preferences
    def values():
        return (prefs.use_saved_settings, prefs.import_mode, prefs.restore_quads,
                prefs.export_mode, prefs.save_metadata)
    defaults = (True, 'AUTO', True, 'DIRECT', True)
    custom = (False, 'FLAT', False, 'SPLIT', False)
    assert values() == (custom if phase == 'restart' else defaults)
    path = root / 'cube.mod'
    if phase == 'configure':
        assert bpy.ops.export_scene.sfc_mod(filepath=str(path)) == {'FINISHED'}
    op = SimpleNamespace(filepath=str(path))
    check_file = ad.IMPORT_OT_sfc_mod.check
    check_file(op, ctx)
    assert (op.smoothing_mode, op.restore_quads) == (('FLAT', False) if phase == 'restart' else ('SAVED', True))
    op.smoothing_mode = 'ORIGINAL'
    check_file(op, ctx)
    assert op.smoothing_mode == 'ORIGINAL'
    op.filepath = str(root / 'legacy.mod')
    check_file(op, ctx)
    assert (op.smoothing_mode, op.restore_quads) == (prefs.import_mode, prefs.restore_quads)
    if phase == 'configure':
        prefs.use_saved_settings, prefs.import_mode, prefs.restore_quads, prefs.export_mode, prefs.save_metadata = custom
    elif phase == 'restart':
        other = root / 'other.mod'
        meta = other.with_suffix('.sfcmeta')
        meta.write_bytes(b'untouched')
        assert bpy.ops.export_scene.sfc_mod(filepath=str(other), save_metadata=False) == {'FINISHED'}
        assert other.exists() and meta.read_bytes() == b'untouched'
        assert values() == custom
        assert bpy.ops.sfc_mod.restore_defaults() == {'FINISHED'}
        assert values() == defaults
    if phase != 'reset':
        bpy.ops.wm.save_userpref()
    print('PASS', phase, values())


if __name__ == '__main__':
    if '--' in sys.argv:
        check()
    else:
        run()
