"""Optional offline integration check. Arguments: modernization root, Blender fixture directory."""
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
engine, fixture = map(Path, sys.argv[1:])
sys.path[:0] = [str(engine / part) for part in ('src/rendering/ue', 'src/transport',
                                                'src/assets', 'tools/model_inspector', 'src/runtime')]
import enhancement_store as store
import prepared_materials as assets
import appearance_profile

settings = appearance_profile.defaults()
settings['values'].update(shading='Lit', roughness_map_enabled=True)
for variant in ('standalone', '.', 'installed'):
    with tempfile.TemporaryDirectory() as tmp:
        game = Path(tmp)
        wrapper = game / 'SFCUE'
        shutil.copytree(fixture / variant / 'mods', wrapper / 'mods')
        library = store.Library(wrapper)
        target = 'assets/models/test/'
        (game / target).mkdir(parents=True)
        issues = []
        with library.build(['pilot']) as build:
            builder = assets.MaterialBuilder(build, game, settings, issues.append)
            for name in ('color.png', 'light.png'):
                shutil.copyfile(fixture / name, game / target / name)
                builder.add(target + name, primary=name == 'color.png')
            builder.verify()
            assert not issues, issues
            build.publish()
        reader = assets.open_selected(wrapper)
        for name in ('color.png', 'light.png'):
            sha = store.digest((fixture / name).read_bytes())
            raw, info = reader.image(target + name, sha)
            assert info['width'] == info['height'] == 8
            if name == 'color.png':
                from types import SimpleNamespace
                image = SimpleNamespace(filename=target+name, original_sha256=sha,
                                        decoded_sha256=store.digest(raw), width=8, height=8)
                desc, pixels = reader.roughness(image, settings['values'])
                assert desc['classification'] == 'AUTHORED_ROUGHNESS'
        assert reader.counts['override.image'] == 2 and reader.counts['override.roughness'] == 1
        print('PASS', variant, assets.MOD, reader.counts)
