"""Blender integration for the material pack contract."""
import re
from pathlib import Path
from functools import lru_cache

import bpy
from bpy.props import StringProperty, PointerProperty
from bpy_extras.io_utils import ImportHelper

from . import material_pack as pack

# Property, artist label, classic input, wrapper kind.
CHANNELS = (
    ('diffuse', 'HD colour', 'diffuse', 'image'),
    ('illumination', 'HD illumination', 'illumination', 'image'),
    ('roughness', 'Roughness', 'diffuse', 'roughness'),
)


class SFC_PackSettings(bpy.types.PropertyGroup):
    game_folder: StringProperty(name='Game folder', description='Folder under assets/models, e.g. fca. Leave blank to infer from classic image paths')
    pack_id: StringProperty(name='Pack ID', description='Folder under mods, e.g. federation-hd')
    version: StringProperty(name='Version', default='1')


class SFC_PackMaps(bpy.types.PropertyGroup):
    __annotations__ = {field: StringProperty(name=label, subtype='FILE_PATH')
                       for field, label, _, _ in CHANNELS}


def classic_images(mat):
    from . import find_material_shader, find_image
    shader = find_material_shader(mat)
    diffuse = find_image(shader.inputs['Base Color']) if shader else None
    glow = find_image(shader.inputs['Emission Color'], diffuse) if shader else None
    if not glow and shader and not mat.get('mod_record_hex'):
        glow = find_image(shader.inputs['Emission Color'])
    if not glow and mat.node_tree:
        glow = next((n.image for n in mat.node_tree.nodes
                     if n.type == 'TEX_IMAGE' and n.label == 'OP illumination map'), None)
    return {'diffuse': diffuse, 'illumination': glow}


def remember(mat, role, image, cache):
    """Remember installed identity without making classic import depend on pack support."""
    if not image or not image.filepath:
        return
    try:
        path = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
        if path not in cache:
            cache[path] = pack.digest(pack.read(path))
        mat['sfc_original_' + role] = [str(path), cache[path]]
    except (OSError, ValueError, RuntimeError):
        pass


def materials(context, active, kinds):
    from . import find_export_models
    choices = find_export_models(context, active)
    seen = set()
    for kind in kinds:
        if kind not in choices:
            continue
        collection, anchor = choices[kind]
        for obj in collection.objects:
            if obj.type != 'MESH':
                continue
            if not collection.get('mod_source_filename'):
                pattern = r'(.+)_brk_\d+' if kind == 'break' else r'(.+)_\d+'
                match = re.fullmatch(pattern, anchor.name, re.I)
                other = re.fullmatch(pattern, obj.name, re.I)
                if obj != anchor and not (match and other and match[1].casefold() == other[1].casefold()):
                    continue
            for slot in obj.material_slots:
                mat = slot.material
                if mat and mat not in seen:
                    seen.add(mat)
                    yield mat


def probe(path, gray):
    """Decode from disk in a temporary datablock, independent of cached Blender images."""
    import numpy as np
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        if not width or not height or width * height * 4 > pack.IMAGE_LIMIT:
            raise ValueError(f'Unreadable or oversized pack image: {path.name}')
        # The wrapper currently checks alpha on every decoded override.
        image.colorspace_settings.name = 'Non-Color'
        pixels = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        r, g, b, alpha = pixels.reshape(-1, 4).T
        if not np.all(alpha == 1):
            raise ValueError(f'The wrapper requires opaque images: {path.name}')
        if gray and not (np.array_equal(r, g) and np.array_equal(g, b)):
            raise ValueError(f'Roughness must be grayscale: {path.name}')
        return width, height
    finally:
        bpy.data.images.remove(image)


def bindings(context, active, kinds, manifest=None):
    @lru_cache(maxsize=None)
    def source_digest(path):
        return pack.digest(pack.read(path))

    settings = context.scene.sfc_pack
    for mat in materials(context, active, kinds):
        originals = classic_images(mat)
        for field, label, role, kind in CHANNELS:
            value = getattr(mat.sfc_pack, field)
            if manifest is None and not value:
                continue
            image = originals[role]
            saved = mat.get('sfc_original_' + role)
            if not image or not image.filepath:
                if manifest is not None:
                    continue
                raise ValueError(f'{mat.name}: assign a saved classic {role} image for {label}')
            current = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
            original = Path(saved[0]).resolve() if saved else current
            name = pack.target(original, settings.game_folder)
            key = name, kind
            if manifest is not None and key not in manifest:
                continue
            if current != original:
                raise ValueError(f'{mat.name}: restore classic {original.name} and select {label} in SFC Modernization')
            sha = source_digest(original)
            if saved and saved[1] != sha:
                raise ValueError(f'Classic source changed: {original.name}. Reimport the matching model.')
            if manifest is not None:
                expected, file = manifest[key]
                if expected != sha:
                    raise ValueError(f'Pack source mismatch: {name}')
            else:
                file = Path(bpy.path.abspath(value, library=mat.library)).resolve()
            yield mat, field, pack.Binding(name, original, kind, file, sha)


def prepare(context, active, kinds, folder):
    rows = [row for _, _, row in bindings(context, active, kinds)]
    return pack.build(folder, context.scene.sfc_pack.version, rows, probe)


def draw_settings(layout, context):
    settings = context.scene.sfc_pack
    layout.prop(settings, 'pack_id')
    layout.prop(settings, 'version')
    layout.label(text='Game folder')
    layout.prop(settings, 'game_folder', text='')
    layout.label(text='- Relative to assets/models')
    layout.label(text='- Blank uses classic image paths')
    layout.label(text='- Writes mods/<pack ID>/mod.json')


class MATERIAL_PT_sfc_pack(bpy.types.Panel):
    bl_label = 'SFC Modernization'
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'material'

    @classmethod
    def poll(cls, context):
        return isinstance(context.material, bpy.types.Material)

    def draw(self, context):
        mat = context.material
        layout = self.layout
        layout.label(text='Classic images from material nodes')
        for role, image in classic_images(mat).items():
            layout.label(text=f'{role.title()}: {Path(image.filepath).name if image else "None"}')
        layout.label(text='Replacements affect every use of a texture')
        layout.label(text='Pack replacements for this material')
        for field, label, _, _ in CHANNELS:
            row = layout.split(factor=0.4)
            row.label(text=label)
            row.prop(mat.sfc_pack, field, text='')
        layout.label(text='Scene pack settings')
        draw_settings(layout, context)


class IMPORT_OT_sfc_material_pack(bpy.types.Operator, ImportHelper):
    bl_idname = 'import_scene.sfc_material_pack'
    bl_label = 'Load SFC Pack'
    bl_options = {'UNDO'}
    filename_ext = '.json'
    filter_glob: StringProperty(default='mod.json', options={'HIDDEN'})

    def draw(self, context):
        self.layout.label(text='Game folder')
        self.layout.prop(context.scene.sfc_pack, 'game_folder', text='')
        self.layout.label(text='- Applies to the active ship')

    def execute(self, context):
        try:
            path = Path(self.filepath)
            manifest = pack.read_manifest(path)
            matches = list(bindings(context, context.active_object, ('standard', 'break'), manifest))
            if not matches:
                raise ValueError('No matches for this ship. Check Game folder and classic images.')
            # Validate the complete selection before changing any material.
            pack.validate_images([row for _, _, row in matches], probe)
            for mat, field, row in matches:
                role = next(role for prop, _, role, _ in CHANNELS if prop == field)
                mat['sfc_original_' + role] = [str(row.original), row.expected_source]
                setattr(mat.sfc_pack, field, str(row.replacement))
            self.report({'INFO'}, f'Loaded {len(matches)} map assignments')
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, f'Pack load failed: {exc}')
            return {'CANCELLED'}


class EXPORT_OT_sfc_material_pack(bpy.types.Operator):
    bl_idname = 'export_scene.sfc_material_pack'
    bl_label = 'Export SFC Pack'
    directory: StringProperty(subtype='DIR_PATH')
    filter_folder: bpy.props.BoolProperty(default=True, options={'HIDDEN'})

    def draw(self, context):
        draw_settings(self.layout, context)

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        from . import request_export
        try:
            if not self.directory:
                raise ValueError('Select a destination folder')
            return request_export(self, context, {}, Path(self.directory))
        except Exception as exc:
            self.report({'ERROR'}, f'Pack export failed: {exc}')
            return {'CANCELLED'}


CLASSES = (SFC_PackSettings, SFC_PackMaps, MATERIAL_PT_sfc_pack,
           IMPORT_OT_sfc_material_pack, EXPORT_OT_sfc_material_pack)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.sfc_pack = PointerProperty(type=SFC_PackSettings)
    bpy.types.Material.sfc_pack = PointerProperty(type=SFC_PackMaps)


def unregister():
    del bpy.types.Material.sfc_pack
    del bpy.types.Scene.sfc_pack
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
