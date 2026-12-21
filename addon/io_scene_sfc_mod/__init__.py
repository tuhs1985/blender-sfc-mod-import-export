bl_info = {
    'name': 'Starfleet Command 1/2/OP/3 MOD Import/Export',
    'author': 'SFC MOD project',
    'version': (1, 0, 0),
    'blender': (4, 3, 0),
    'location': 'File > Import',
    'description': 'Import and export Starfleet Command: Orion Pirates MOD models',
    'category': 'Import-Export',
}

import math
import base64
import json
import os
import re
import struct
import shutil
import uuid
import zlib
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from bpy.props import BoolProperty, EnumProperty, StringProperty, FloatVectorProperty, IntProperty
from bpy_extras.io_utils import ImportHelper, ExportHelper
from . import quads, weld, export_review, editing, editing_mesh, smoothing
from .edition import WITH_PACK

if WITH_PACK:
    from . import pack_ui, material_pack
from .mod_format import inspect, parse_model, group_break_polygons, combine_break_geometry, rewrite_geometry, rewrite_records as rewrite_records, texture_stem_collisions, write_chunk, write_geometry, recalculate_normals, update_lod_distances


def from_mod_coordinates(position):
    x, y, z = position
    return (-z, -x, y)


def to_mod_coordinates(position):
    x, y, z = position
    return (-y, z, -x)


def import_rotation():
    return tuple(Matrix(((0., 0., -1.), (-1., 0., 0.), (0., 1., 0.))).to_euler())


def shader_defaults(shader):
    values = {}
    for socket in shader.inputs:
        if not hasattr(socket, 'default_value'):
            continue
        value = socket.default_value
        if isinstance(value, (int, float, bool, str)):
            values[socket.name] = value
        else:
            try:
                values[socket.name] = list(value)
            except TypeError:
                raise ValueError(f'Unsupported shader input: {socket.name}')
    return json.dumps(values, sort_keys=True)


def find_material_shader(material):
    """Find a connected Principled shader without relying on a node's name."""
    if not material or not material.use_nodes:
        return None
    nodes = material.node_tree.nodes
    outputs = [node for node in nodes if node.type == 'OUTPUT_MATERIAL' and node.is_active_output]
    seen = set()
    def trace(node):
        if node.as_pointer() in seen:
            return None
        seen.add(node.as_pointer())
        if node.type == 'BSDF_PRINCIPLED':
            return node
        for socket in node.inputs:
            for link in socket.links:
                result = trace(link.from_node)
                if result:
                    return result
        return None
    for output in outputs:
        result = trace(output)
        if result:
            return result
    return next((node for node in nodes if node.type == 'BSDF_PRINCIPLED'), None)


def find_image(socket, excluded=None, seen=None):
    seen = seen if seen is not None else set()
    for link in socket.links:
        node = link.from_node
        if node.as_pointer() in seen:
            continue
        seen.add(node.as_pointer())
        if node.type == 'TEX_IMAGE' and node.image and node.image != excluded:
            return node.image
        for child in node.inputs:
            found = find_image(child, excluded, seen)
            if found:
                return found
    return None


def mesh_has_faces(context, obj):
    """Check evaluated geometry so empty break objects can be ignored."""
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return bool(mesh.polygons)
    finally:
        evaluated.to_mesh_clear()


def point_group_kind(name):
    """Classify the documented hardpoint and damage-point naming conventions."""
    if re.fullmatch(r'hardpoint\d+', name, re.IGNORECASE):
        return 'HardPoints'
    if re.fullmatch(r'[a-f]\d+', name, re.IGNORECASE):
        return 'DamagePoints'
    return None


def is_point_group(collection):
    name = re.sub(r'\.\d{3}$', '', collection.name).casefold()
    return name in ('hardpoints', 'damagepoints')


def model_point_objects(collection):
    """Find direct and grouped points once, preserving imported point order."""
    objects = list(collection.objects)
    for child in collection.children:
        if is_point_group(child):
            objects.extend(child.objects)
    seen, points = set(), []
    for obj in objects:
        if obj.type == 'EMPTY' and obj.as_pointer() not in seen:
            seen.add(obj.as_pointer())
            points.append(obj)
    return sorted(points, key=lambda obj: (0, int(obj['mod_point_index'])) if 'mod_point_index' in obj else (1, 0))


def model_collection_for_object(context, obj):
    collections = [c for c in obj.users_collection if c != context.scene.collection]
    for collection in collections:
        if is_point_group(collection):
            parents = [c for c in [context.scene.collection, *bpy.data.collections]
                       if collection.name in c.children]
            if parents:
                return parents[0]
        else:
            return collection
    return context.scene.collection


def apply_imported_normals(mesh, faces, materials):
    """Restore MOD corner-normal directions for Blender shading without welding."""
    normals = [(0., 0., 0.)] * len(mesh.loops)
    edge_sides = {}
    for face, (_, corners) in zip(mesh.polygons, faces):
        flags = materials[face.material_index]['flags']
        face.use_smooth = not (flags & 0x04 and not flags & 0x02)
        loops = list(face.loop_indices)
        for loop_index, corner in zip(loops, corners):
            normal = struct.unpack_from('<3f', corner['raw'], 4)
            normals[loop_index] = normal if all(math.isfinite(value) for value in normal) else (0., 0., 0.)
        if face.use_smooth:
            for index, loop_index in enumerate(loops):
                next_index = loops[(index + 1) % len(loops)]
                loop, following = mesh.loops[loop_index], mesh.loops[next_index]
                edge_sides.setdefault(loop.edge_index, []).append({loop.vertex_index: Vector(normals[loop_index]),
                                                                   following.vertex_index: Vector(normals[next_index])})
    for index, sides in edge_sides.items():
        if len(sides) != 2:
            continue
        for vertex, first in sides[0].items():
            second = sides[1].get(vertex)
            if second is not None and first.length_squared > 1e-20 and second.length_squared > 1e-20:
                if (first.normalized() - second.normalized()).length_squared > 1e-10:
                    mesh.edges[index].use_edge_sharp = True
                    break
    if normals:
        mesh.normals_split_custom_set(normals)
        mesh['mod_imported_normals'] = True
    mesh.update()


def import_model(context, filepath, import_smoothing=True, restore_quads=False, smoothing_mode=None, report=None):
    path = Path(filepath)
    is_break = path.stem.casefold().endswith('_brk')
    source_bytes = path.read_bytes()
    model = parse_model(source_bytes)
    if is_break and len(model['meshes']) != 1:
        raise ValueError('Break model must contain one geometry chunk')
    groups = group_break_polygons(model['meshes'][0]) if is_break else None
    mode = smoothing_mode or ('ORIGINAL' if import_smoothing else 'FLAT')
    if mode not in {'AUTO', 'SAVED', 'RECONSTRUCT', 'ORIGINAL', 'FLAT'}:
        raise ValueError('Unknown import smoothing choice')
    saved = None
    warnings = []
    if restore_quads or mode in {'AUTO', 'SAVED'}:
        try:
            saved = editing.read(path, source_bytes, is_break, editing_mesh.parts(model, is_break))
        except (OSError, ValueError) as exc:
            if mode == 'SAVED':
                raise ValueError(f'Cannot restore saved smoothing. {exc}') from exc
            warnings.append(f'Ignored {editing.companion(path).name}. {exc}')
    if mode == 'SAVED' and saved is None:
        raise ValueError(f'Missing {editing.companion(path).name}. Choose Automatic or another smoothing mode.')
    if mode == 'AUTO':
        mode = 'SAVED' if saved is not None else 'RECONSTRUCT'
    pivots = {}
    if is_break:
        for point in model['points']:
            match = re.search(r'(\d+)pivot$', point['name'], re.IGNORECASE)
            if match:
                key = int(match.group(1)) - 1
                if key in pivots:
                    raise ValueError('Duplicate numbered break pivot')
                pivots[key] = point
    available = [p for p in path.parent.iterdir() if p.is_file()]
    collection = bpy.data.collections.new(f'SFC MOD: {path.stem}')
    collection['mod_smoothing'] = mode
    collection['mod_saved_quads'] = restore_quads and saved is not None
    collection['mod_import_id'] = uuid.uuid4().hex
    context.scene.collection.children.link(collection)
    collection['mod_source_zlib_base64'] = base64.b64encode(zlib.compress(source_bytes)).decode('ascii')
    collection['mod_source_filename'] = path.name
    materials = []
    original_hashes = {}
    def texture(reference):
        filename = reference.replace('\\', '/').rsplit('/', 1)[-1]
        exact = [p for p in available if p.name.casefold() == filename.casefold()]
        candidates = exact if exact else [p for p in available if p.stem.casefold() == filename.casefold() and p.suffix.casefold() in bpy.path.extensions_image]
        if len(candidates) != 1:
            warnings.append(f'{"Ambiguous" if candidates else "Missing"} texture: {reference}')
            return None
        try:
            return bpy.data.images.load(str(candidates[0]), check_existing=True)
        except (RuntimeError, OSError) as exc:
            warnings.append(f'Could not load texture {reference}: {exc}')
            return None
    try:
        for index, source in enumerate(model['materials']):
            mat = bpy.data.materials.new(f'{path.stem} Material {index:02d}')
            materials.append(mat)
            mat['mod_flags'] = source['flags']
            mat['mod_record_hex'] = source['raw'].hex()
            mat.use_nodes = True
            shader = mat.node_tree.nodes.get('Principled BSDF')
            diffuse = None
            if source['diffuse']:
                mat['mod_diffuse_stem'] = source['diffuse']
                image = texture(source['diffuse'])
                if WITH_PACK:
                    pack_ui.remember(mat, 'diffuse', image, original_hashes)
                mat['mod_diffuse_loaded'] = bool(image)
                if image:
                    diffuse = mat.node_tree.nodes.new('ShaderNodeTexImage')
                    diffuse.label = 'MOD diffuse map'
                    diffuse.image = image
                    mat.node_tree.links.new(diffuse.outputs['Color'], shader.inputs['Base Color'])
            if source['illumination']:
                mat['mod_illumination_stem'] = source['illumination']
                image = texture(source['illumination'])
                if WITH_PACK:
                    pack_ui.remember(mat, 'illumination', image, original_hashes)
                mat['mod_illumination_loaded'] = bool(image)
                if image:
                    image.colorspace_settings.name = 'Non-Color'
                    node = mat.node_tree.nodes.new('ShaderNodeTexImage')
                    node.label = 'OP illumination map'
                    node.image = image
                    if diffuse:
                        mix = mat.node_tree.nodes.new('ShaderNodeMixRGB')
                        mix.blend_type = 'MULTIPLY'
                        mix.inputs[0].default_value = 1.0
                        mat.node_tree.links.new(diffuse.outputs['Color'], mix.inputs[1])
                        mat.node_tree.links.new(node.outputs['Color'], mix.inputs[2])
                        mat.node_tree.links.new(mix.outputs['Color'], shader.inputs['Emission Color'])
                        shader.inputs['Emission Strength'].default_value = 1.0
            mat['mod_shader_defaults'] = shader_defaults(shader)
        if is_break:
            source = model['meshes'][0]
            parts = [(group + 1, {'vertices': source['vertices'], 'polygons': polys}, pivots.get(group))
                     for group, polys in sorted(groups.items())]
        else:
            parts = [(number, source, None) for number, source in enumerate(model['meshes'], 1)]
        collection['mod_source_numbers'] = [n - 1 for n, _, _ in parts]
        collection['mod_source_counts'] = [len(m['vertices']) for m in model['meshes']]
        for number, source, pivot in parts:
            name = f'{path.stem}_{number}'
            mesh = bpy.data.meshes.new(name)
            mesh['mod_import_id'] = collection['mod_import_id']
            mesh['mod_polygon_records'] = json.dumps([
                (p['raw_header'] + b''.join(c['raw'] for c in p['corners'])).hex()
                for p in source['polygons']
            ])
            used = sorted({c['index'] for p in source['polygons'] for c in p['corners']}) if is_break else list(range(len(source['vertices'])))
            remap = {old: new for new, old in enumerate(used)}
            origin = Vector(pivot['position']) if pivot else Vector((0, 0, 0))
            rows = saved[number-1] if saved is not None else None
            if mode == 'SAVED':
                original_count = len(used)
                used, remap = editing_mesh.saved_vertices(rows, source['polygons'], used)
                if len(used) != original_count:
                    mesh['mod_welded'] = True
            pairs = []
            if restore_quads:
                pairs = ([(i, row.partner) for i, row in enumerate(rows) if row.partner > i]
                         if rows is not None else quads.find_pairs(source['vertices'], source['polygons']))
            if pairs or any(len(p['corners']) == 4 for p in source['polygons']):
                mesh['mod_quad_pairs'] = json.dumps(pairs)
            layout = list(quads.layout(source['polygons'], pairs))
            # Blender's custom-normal builder can crash on a self-edge. Give
            # repeated corners separate local indices without moving the face.
            faces = []
            repeats = []
            for _, corners in layout:
                face = []
                for corner in corners:
                    index = remap[corner['index']]
                    if index in face:
                        repeats.append(corner['index'])
                        index = len(used)
                        used.append(corner['index'])
                    face.append(index)
                faces.append(face)
            if repeats:
                mesh['mod_repeated_vertices'] = repeats
                mesh['mod_quad_pairs'] = json.dumps(pairs)
            vertices = [Vector(source['vertices'][i]) - origin for i in used]
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            uv = mesh.uv_layers.new(name='MOD UV')
            for mat in materials:
                mesh.materials.append(mat)
            for face, (ids, corners) in zip(mesh.polygons, layout):
                face.material_index = source['polygons'][ids[0]]['material']
                for loop, corner in zip(face.loop_indices, corners):
                    uv.data[loop].uv = corner['uv']
            if mode == 'SAVED':
                editing_mesh.restore(mesh, rows, source['polygons'], layout)
            elif mode in {'ORIGINAL', 'RECONSTRUCT'}:
                apply_imported_normals(mesh, layout, model['materials'])
            else:
                for face in mesh.polygons:
                    face.use_smooth = False
            if mode == 'RECONSTRUCT':
                rebuilt = smoothing.reconstruct(mesh, source, used)
                if rebuilt != mesh:
                    bpy.data.meshes.remove(mesh)
                    mesh = rebuilt
                    mesh.name = name
            obj = bpy.data.objects.new(mesh.name, mesh)
            collection.objects.link(obj)
            obj.rotation_euler = import_rotation()
            obj.location = from_mod_coordinates(origin)
            if is_break:
                obj['mod_piece_id'] = number - 1
                obj['mod_vertex_indices'] = used
                if pivot:
                    obj['mod_pivot_name'] = pivot['name']
                    obj['mod_pivot_position'] = pivot['position']
            else:
                obj['mod_lod_index'] = number - 1
                obj.hide_set(number != 1)
            export_review.remember(obj, number - 1)
        point_groups = {}
        for point_index, point in enumerate(model['points']):
            obj = bpy.data.objects.new(point['name'], None)
            group_name = point_group_kind(point['name'])
            if group_name:
                if group_name not in point_groups:
                    point_groups[group_name] = bpy.data.collections.new(group_name)
                    collection.children.link(point_groups[group_name])
                point_groups[group_name].objects.link(obj)
            else:
                collection.objects.link(obj)
            obj.location = from_mod_coordinates(point['position'])
            obj.empty_display_type = 'SPHERE'
            obj.empty_display_size = 0.15
            obj['mod_name'] = point['name']
            obj['mod_point_index'] = point_index
            obj['mod_initial_blender_name'] = obj.name
            obj['mod_position'] = point['position']
            obj['mod_string_offset'] = point['name_offset']
    except Exception:
        for obj in list(collection.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for child in list(collection.children):
            bpy.data.collections.remove(child)
        bpy.data.collections.remove(collection)
        raise
    if report:
        message = {'RECONSTRUCT': 'Reconstructed smoothing. Estimated edges may need manual correction.',
                   'SAVED': 'Restored saved smoothing.', 'FLAT': 'Imported flat faces.',
                   'ORIGINAL': 'Preserved original MOD normals.'}[mode]
        if restore_quads:
            message += ' Used saved quad pairs.' if saved is not None else ' Estimated quad pairs.'
        report(message)
    return warnings


def prepare_standard_export(collection, destination, split_angle=None, direct_normals=False, capture=None):
    return prepare_imported_export(bpy.context, collection, destination, break_mode=False, split_angle=split_angle, direct_normals=direct_normals, capture=capture)


IMPORT_MODES = (
    ('AUTO', 'Automatic', 'Use saved smoothing when valid, otherwise reconstruct'),
    ('SAVED', 'Restore Saved Smoothing', 'Restore saved edges, face shading and custom normals'),
    ('RECONSTRUCT', 'Reconstruct Smoothing', 'Weld safe seams and recover editable sharp edges'),
    ('ORIGINAL', 'Preserve Original Normals', 'Use shading stored in the MOD'),
    ('FLAT', 'Flat', 'Shade each face separately'),
)


EXPORT_MODES = (
    ('DIRECT', 'Blender Normals', 'Write evaluated corner normals without splitting vertices'),
    ('SPLIT', 'Split Surfaces', 'Detach shading boundaries and regenerate normals'),
    ('KEEP', 'Preserve Original', 'Keep compatible imported shading and triangle records'),
)


def preferences(context):
    addon = context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


class SFC_MOD_OT_restore_defaults(bpy.types.Operator):
    bl_idname = 'sfc_mod.restore_defaults'
    bl_label = 'Restore Defaults'
    bl_description = 'Reset only the five SFC MOD import and export defaults'

    def execute(self, context):
        prefs = preferences(context)
        for key in ('use_saved_settings', 'import_mode', 'restore_quads', 'export_mode', 'save_metadata'):
            prefs.property_unset(key)
        context.preferences.is_dirty = True
        return {'FINISHED'}


class SFC_MOD_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__
    use_saved_settings: BoolProperty(
        name='Use Saved Settings when available', default=True,
        description='Select saved smoothing and quads together for a matching .sfcmeta file',
    )
    import_mode: EnumProperty(name='Import Smoothing', items=IMPORT_MODES, default='AUTO')
    restore_quads: BoolProperty(name='Restore Quads', default=True,
                                description='Attempt to restore original model quads')
    export_mode: EnumProperty(name='Export Smoothing', items=EXPORT_MODES, default='DIRECT')
    save_metadata: BoolProperty(name='Save .sfcmeta', default=True,
                                description='Save editing data beside each exported model')

    def draw(self, context):
        col = self.layout.column()
        col.label(text='Full Edition' if WITH_PACK else 'Standard Edition')
        col.label(text='Import')
        col.prop(self, 'use_saved_settings')
        col.label(text='A match selects saved smoothing and quads together.')
        col.prop(self, 'import_mode')
        col.prop(self, 'restore_quads')
        col.separator()
        col.label(text='Export')
        col.prop(self, 'export_mode')
        col.prop(self, 'save_metadata')
        col.separator()
        col.operator('sfc_mod.restore_defaults', icon='LOOP_BACK')


def saved_settings_enabled(settings):
    return settings.saved_available and settings.smoothing_mode == 'SAVED' and settings.restore_quads


def set_saved_settings(settings, enabled):
    if settings.saved_available:
        settings.smoothing_mode = 'SAVED' if enabled else 'RECONSTRUCT'
        settings.restore_quads = enabled


def companion_status(path):
    """Use the import validator without creating Blender data or loading textures."""
    companion = editing.companion(path)
    try:
        if not companion.is_file():
            return False, 'No matching .sfcmeta file.'
        data = path.read_bytes()
        model = parse_model(data)
        brk = path.stem.casefold().endswith('_brk')
        if brk and len(model['meshes']) != 1:
            raise ValueError('Invalid break model')
        if editing.read(path, data, brk, editing_mesh.parts(model, brk)) is not None:
            return True, companion.name
    except (OSError, ValueError, IndexError, struct.error, OverflowError):
        pass
    return False, f'Cannot use {companion.name}. Check the file pair.'


class IMPORT_OT_sfc_mod(bpy.types.Operator, ImportHelper):
    bl_idname = 'import_scene.sfc_mod'
    bl_label = 'Import SFC MOD'
    filename_ext = '.mod'
    filter_glob: StringProperty(default='*.mod;*.MOD', options={'HIDDEN'})
    smoothing_mode: EnumProperty(name='Smoothing', items=IMPORT_MODES, default='AUTO', options={'SKIP_SAVE'})
    # Explicit calls from older scripts still request MOD normals or flat shading.
    import_smoothing: BoolProperty(default=True, options={'HIDDEN', 'SKIP_SAVE'})
    restore_quads: BoolProperty(
        name='Restore Quads', default=False, options={'SKIP_SAVE'},
        description='Attempt to restore original model quads',
    )

    saved_available: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    use_saved_settings: BoolProperty(
        name='Use Saved Settings', get=saved_settings_enabled, set=set_saved_settings,
        description='Restore saved smoothing and quads. Clear to reconstruct smoothing and keep triangles',
        options={'SKIP_SAVE'},
    )

    def check(self, context):
        # Blender calls check on option changes too. Never reapply a preset
        # over an artist's manual edits while the same file is selected.
        if getattr(self, '_checked_path', None) == self.filepath:
            return False
        prefs = preferences(context)
        self._checked_path = self.filepath
        path = Path(self.filepath)
        if path.suffix.lower() == '.mod':
            self.saved_available, self._saved_note = companion_status(path)
        else:
            self.saved_available, self._saved_note = False, 'Select a MOD to check for saved settings.'
        if self.saved_available and (not prefs or prefs.use_saved_settings):
            set_saved_settings(self, True)
        else:
            self.smoothing_mode = prefs.import_mode if prefs else 'AUTO'
            self.restore_quads = prefs.restore_quads if prefs else True
        return True

    def invoke(self, context, event):
        self.check(context)
        return super().invoke(context, event)

    def draw(self, context):
        box = options_box(self.layout)
        box.label(text='SFC Import Options')
        row = box.row()
        row.enabled = self.saved_available
        row.prop(self, 'use_saved_settings')
        note = getattr(self, '_saved_note', 'Select a MOD to check for saved settings.')
        option_note(box, context, ('Matched ' if self.saved_available else '') + note)
        if self.saved_available:
            option_note(box, context, 'Restores smoothing and quad pairs together.')
        box.separator(factor=.4)
        box.prop(self, 'smoothing_mode', text='')
        for _, name, hint in IMPORT_MODES:
            option_note(box, context, '- ' + name)
            option_note(box, context, hint + '.')
        if self.smoothing_mode in {'AUTO', 'RECONSTRUCT'}:
            box.separator(factor=.4)
            option_note(box, context, 'Estimated edges may need manual correction.')
        box = options_box(self.layout)
        box.prop(self, 'restore_quads')
        option_note(box, context, '- Attempt to restore original model quads.')
        if self.restore_quads:
            if self.saved_available:
                option_note(box, context, 'Only saved quad pairs will be joined.')
            else:
                option_note(box, context, 'Estimates may join intended triangles.')
                option_note(box, context, 'Edits can change diagonals.')

    def execute(self, context):
        try:
            mode = self.smoothing_mode
            if (self.properties.is_property_set('import_smoothing')
                    and not self.properties.is_property_set('smoothing_mode')):
                mode = 'ORIGINAL' if self.import_smoothing else 'FLAT'
            status = []
            warnings = import_model(context, self.filepath, smoothing_mode=mode,
                                    restore_quads=self.restore_quads, report=status.append)
        except Exception as exc:
            self.report({'ERROR'}, f'MOD import failed: {exc}')
            return {'CANCELLED'}
        if warnings:
            self.report({'WARNING'}, f'{status[0]}  {len(warnings)} import warning(s). {warnings[0]}')
        else:
            self.report({'INFO'}, status[0])
        return {'FINISHED'}


def authored_meshes(context, obj, break_mode):
    match = re.fullmatch(r'(.+)_(\d+)', obj.name)
    candidates = [c for c in obj.users_collection if c != context.scene.collection]
    collection = candidates[0] if candidates else context.scene.collection
    meshes = [obj]
    skipped_empty = []
    if break_mode:
        selected_name = re.fullmatch(r'(.+)_brk_\d+', obj.name, re.IGNORECASE)
        prefix = selected_name.group(1).casefold() if selected_name else None
        meshes = []
        for candidate in collection.objects:
            name = re.fullmatch(r'(.+)_brk_\d+', candidate.name, re.IGNORECASE)
            if candidate.type == 'MESH' and name and name.group(1).casefold() == prefix:
                if mesh_has_faces(context, candidate):
                    meshes.append(candidate)
                else:
                    skipped_empty.append(candidate.name)
        if not meshes:
            raise ValueError('No named break pieces found in model collection')
    elif match:
        prefix = match.group(1).casefold()
        named = []
        for candidate in collection.objects:
            other = re.fullmatch(r'(.+)_(\d+)', candidate.name)
            if candidate.type == 'MESH' and other and other.group(1).casefold() == prefix:
                named.append((int(other.group(2)), candidate))
        meshes = [candidate for _, candidate in sorted(named, key=lambda item: item[0])]
    return collection, meshes, skipped_empty


def prepare_new_mesh_export(context, obj, destination, break_mode=False, split_angle=None, direct_normals=False, capture=None):
    """Build a MOD from a selected authored mesh and its model collection."""
    collection, meshes, skipped_empty = authored_meshes(context, obj, break_mode)
    points = model_point_objects(collection)
    strings = bytearray(b'\0')
    material_records = []
    material_lookup = {}
    warnings = [f'Skipped empty break piece: {name}' for name in skipped_empty]
    geometries = []
    radius = 0.0

    def string_offset(value):
        offset = len(strings)
        strings.extend(value.encode('ascii') + b'\0')
        return offset

    def image_offset(image):
        if not image:
            return None
        if not image.filepath:
            warnings.append(f'Texture {image.name} has no file path and cannot be referenced')
            return None
        path = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
        if os.path.normcase(str(path.parent)) != os.path.normcase(str(Path(destination).resolve().parent)):
            warnings.append(f'Texture is outside save directory: {path}')
        return string_offset(path.stem)

    def material_index(mat):
        key = mat.as_pointer() if mat else None
        if key in material_lookup:
            return material_lookup[key]
        diffuse = illumination = None
        if mat and mat.use_nodes:
            shader = find_material_shader(mat)
            if shader:
                diffuse = find_image(shader.inputs['Base Color'])
                illumination = find_image(shader.inputs['Emission Color'], excluded=diffuse)
                if illumination is None:
                    illumination = find_image(shader.inputs['Emission Color'])
        diffuse_offset = image_offset(diffuse)
        illumination_offset = image_offset(illumination)
        flags = (1 if diffuse_offset is not None else 0) | (0x20 if illumination_offset is not None else 0)
        raw = struct.pack('<II2fIII', flags, 0x00ffffff, 1., 1., 0, 0, diffuse_offset or 0)
        if illumination_offset is not None:
            raw += struct.pack('<II', 0, illumination_offset)
        material_lookup[key] = len(material_records)
        material_records.append(raw)
        return material_lookup[key]

    for mesh_obj in meshes:
        geometry = authored_geometry(context, mesh_obj, material_index, split_angle=split_angle, direct_normals=direct_normals, capture=capture)
        if break_mode:
            name_match = re.fullmatch(r'.+_brk_(\d+)', mesh_obj.name, re.IGNORECASE)
            piece_id = int(mesh_obj['mod_piece_id']) if 'mod_piece_id' in mesh_obj else int(name_match.group(1)) - 1
            geometries.append((piece_id, geometry))
        else:
            geometries.append(geometry)
        radius = max(radius, max((math.sqrt(sum(v*v for v in p)) for p in geometry['vertices']), default=0.0))
    if break_mode:
        geometries = [combine_break_geometry(sorted(geometries, key=lambda item: item[0]))]
    point_data = bytearray()
    for point in points:
        p = point.matrix_world.translation
        point_data.extend(struct.pack('<3fI', *to_mod_coordinates(p), string_offset(point.name)))
    header = struct.pack('<IfI6f', 0x200, radius, len(geometries), 5., 0., 100., 200., 300., 400.)
    body = header + write_chunk(b'STRS', strings) + write_chunk(b'PNTS', point_data) + write_chunk(b'MATS', b''.join(material_records))
    body += b''.join(write_chunk(b'MOD0', write_geometry(geometry)) for geometry in geometries)
    return b'MDLS' + struct.pack('<I', len(body)) + body, list(dict.fromkeys(warnings))


def prepare_break_export(context, collection, destination, split_angle=None, direct_normals=False, capture=None):
    return prepare_imported_export(context, collection, destination, break_mode=True, split_angle=split_angle, direct_normals=direct_normals, capture=capture)


def export_triangles(mesh):
    """Use the Max fan diagonal on quads, retaining Blender's n-gon tessellation."""
    tessellation = {}
    if any(face.loop_total > 4 for face in mesh.polygons):
        mesh.calc_loop_triangles()
        for tri in mesh.loop_triangles:
            if mesh.polygons[tri.polygon_index].loop_total > 4:
                tessellation.setdefault(tri.polygon_index, []).append(tuple(tri.loops))
    for face in mesh.polygons:
        if face.loop_total > 4:
            for loops in tessellation.get(face.index, ()):
                yield loops, face.material_index
        elif face.loop_total == 4:
            # Reverse the import layout (0,3,2,1). The writer swaps the
            # first two slots, producing Max MOD order (1,2,0), (2,3,0).
            a, b, c, d = face.loop_indices
            yield (c, d, a), face.material_index
            yield (b, c, a), face.material_index
        else:
            yield tuple(face.loop_indices), face.material_index


def replay_quads(mesh, polygons, indices, material_index):
    """Only replay recorded triangles when every face still has its expected loops."""
    try:
        pairs = json.loads(mesh['mod_quad_pairs'])
        layout = list(quads.layout(polygons, pairs))
    except (ValueError, TypeError, IndexError, StopIteration, RuntimeError):
        return False
    if len(layout) != len(mesh.polygons):
        return False
    for face, (ids, corners) in zip(mesh.polygons, layout):
        actual = [indices[v] for v in face.vertices]
        expected = [c['index'] for c in corners]
        if actual != expected:
            # Pre-0.6.2 pairs may start one corner earlier. Align UV loops too.
            if len(ids) != 2 or actual != expected[-1:] + expected[:-1]:
                return False
            corners[:] = corners[-1:] + corners[:-1]
    uv = mesh.uv_layers.active
    slots = list(mesh.materials) or [None]
    for face, (ids, corners) in zip(mesh.polygons, layout):
        if len(ids) == 1:
            # Distinct loops may share a source index but carry different UVs.
            polygons[ids[0]]['material'] = material_index(slots[face.material_index])
            for corner, loop in zip(corners, face.loop_indices):
                corner['uv'] = tuple(uv.data[loop].uv) if uv else (0., 0.)
            continue
        coords = {corner['index']: tuple(uv.data[loop].uv) if uv else (0., 0.)
                  for corner, loop in zip(corners, face.loop_indices)}
        for i in ids:
            polygons[i]['material'] = material_index(slots[face.material_index])
            for corner in polygons[i]['corners']:
                corner['uv'] = coords[corner['index']]
    return True


def retained_break_geometry(original, numbered, material_index):
    """Preserve original order and float records when import-local geometry still matches."""
    groups = group_break_polygons(original)
    if set(groups) != {number for number, _, _ in numbered}:
        return None
    for number, obj, source_index in numbered:
        mesh = obj.data
        pivot = Vector(obj.get('mod_pivot_position', (0., 0., 0.)))
        if (source_index != number or obj.parent or obj.constraints or obj.modifiers or mesh.shape_keys
                or obj.rotation_mode != 'XYZ' or tuple(obj.rotation_euler) != import_rotation()
                or tuple(obj.location) != from_mod_coordinates(pivot)
                or tuple(obj.scale) != (1., 1., 1.) or tuple(obj.delta_scale) != (1., 1., 1.)
                or any(obj.delta_location) or any(obj.delta_rotation_euler)):
            return None
        polygons = groups[number]
        indices = sorted({corner['index'] for poly in polygons for corner in poly['corners']})
        repeats = list(mesh.get('mod_repeated_vertices', ()))
        if any(i < 0 or i >= len(original['vertices']) for i in repeats):
            return None
        indices.extend(repeats)
        if len(mesh.vertices) != len(indices):
            return None
        # Mirror the import subtraction exactly. A world-space rotation and translation
        # can round even untouched coordinates and cause an unwanted radius rewrite.
        for vertex, index in zip(mesh.vertices, indices):
            if tuple(vertex.co) != tuple(Vector(original['vertices'][index]) - pivot):
                return None
        if 'mod_quad_pairs' in mesh:
            if not replay_quads(mesh, polygons, indices, material_index):
                return None
            continue
        if len(mesh.polygons) != len(polygons):
            return None
        slots = list(mesh.materials) or [None]
        uv = mesh.uv_layers.active
        for face, poly in zip(mesh.polygons, polygons):
            if len(face.vertices) != 3 or any(indices[v] != poly['corners'][i]['index']
                                              for v, i in zip(face.vertices, (1, 0, 2))):
                return None
            poly['material'] = material_index(slots[face.material_index])
            for loop, i in zip(face.loop_indices, (1, 0, 2)):
                poly['corners'][i]['uv'] = tuple(uv.data[loop].uv) if uv else (0., 0.)
    return original


def imported_meshes(context, collection, break_mode):
    key = 'mod_piece_id' if break_mode else 'mod_lod_index'
    stem = Path(collection.get('mod_source_filename', '')).stem
    pattern = re.compile(re.escape(stem) + r'_(\d+)$', re.IGNORECASE)
    numbered = []
    used = set()
    skipped_empty = []
    id_counts = {}
    for obj in collection.objects:
        if obj.type == 'MESH' and key in obj and (not break_mode or mesh_has_faces(context, obj)):
            number = int(obj[key])
            id_counts[number] = id_counts.get(number, 0) + 1
    for obj in collection.objects:
        if obj.type != 'MESH':
            continue
        match = pattern.fullmatch(obj.name)
        if key not in obj and not match:
            continue
        if break_mode and not mesh_has_faces(context, obj):
            skipped_empty.append(obj.name)
            continue
        index = int(obj[key]) if key in obj else int(match.group(1)) - 1
        source_index = int(obj[key]) if key in obj else None
        if match and source_index is not None and id_counts[source_index] > 1 and int(match.group(1)) - 1 != source_index:
            index = int(match.group(1)) - 1
            source_index = None
        if index in used and match:
            index = int(match.group(1)) - 1
            source_index = None
        if index in used or index < 0:
            raise ValueError(f'Duplicate or invalid model number: {obj.name}')
        used.add(index)
        numbered.append((index, obj, source_index))
    numbered.sort(key=lambda item: item[0])
    if not numbered:
        raise ValueError('No imported model meshes found')
    return numbered, skipped_empty


def prepare_imported_export(context, collection, destination, break_mode, split_angle=None, direct_normals=False, capture=None):
    """Write current imported geometry, materials, textures and point empties."""
    numbered, skipped_empty = imported_meshes(context, collection, break_mode)
    pieces = [item[1] for item in numbered]
    source = zlib.decompress(base64.b64decode(collection['mod_source_zlib_base64'], validate=True))
    model = parse_model(source)
    context.view_layer.update()
    chunks = inspect(source)
    strings_chunk = next((source[o + 8:o + 8 + n] for tag, o, n in chunks if tag == b'STRS'), b'')
    strings = bytearray(strings_chunk)
    materials = []
    for piece in pieces:
        for material in (list(piece.data.materials) or [None]):
            if not any(existing == material for existing in materials):
                materials.append(material)
    warnings = [f'Skipped empty break piece: {name}' for name in skipped_empty]
    image_paths = []
    def add_string(value):
        offset = len(strings)
        strings.extend(value.encode('ascii') + b'\0')
        return offset

    def string_matches(offset, value):
        if offset is None or not 0 <= offset < len(strings_chunk):
            return False
        end = strings_chunk.find(b'\0', offset)
        return end >= 0 and strings_chunk[offset:end] == value.encode('ascii')

    material_data = bytearray()
    for mat in materials:
        old_raw = bytes.fromhex(mat.get('mod_record_hex', '')) if mat else b''
        raw = bytearray(old_raw[:28] if len(old_raw) >= 28 else struct.pack('<II2fIII', 0, 0x00ffffff, 1., 1., 0, 0, 0))
        old_flags = struct.unpack_from('<I', raw)[0]
        flags = old_flags & ~0x21
        shader = find_material_shader(mat)
        if shader and mat.get('mod_shader_defaults') and mat.get('mod_shader_defaults') != shader_defaults(shader):
            warnings.append(f'Some shader settings in {mat.name} are not encoded')
        diffuse = find_image(shader.inputs['Base Color']) if shader else None
        illum = find_image(shader.inputs['Emission Color'], diffuse) if shader else None
        if illum is None and shader and not old_raw:
            illum = find_image(shader.inputs['Emission Color'])
        if mat and mat.use_nodes and illum is None:
            illum_node = next((n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.label == 'OP illumination map'), None)
            illum = illum_node.image if illum_node else None
        refs = []
        for field, image, flag, offset in (('diffuse', diffuse, 1, 24), ('illumination', illum, 0x20, 32)):
            old_stem = mat.get('mod_' + field + '_stem') if mat else None
            loaded = mat.get('mod_' + field + '_loaded', False) if mat else False
            if image and not image.filepath:
                warnings.append(f'Texture {image.name} has no file path and cannot be referenced')
                stem = old_stem
            elif image and image.filepath:
                image_path = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
                image_paths.append(str(image_path))
                stem = image_path.stem
                if old_stem and stem.casefold() == old_stem.casefold():
                    stem = old_stem
                if os.path.normcase(str(image_path.parent)) != os.path.normcase(str(Path(destination).resolve().parent)):
                    warnings.append(f'Texture is outside save directory: {image_path}')
            else:
                stem = old_stem if old_stem and not loaded else None
            if stem is not None:
                flags |= flag
                old_offset = struct.unpack_from('<I', old_raw, offset)[0] if old_flags & flag and len(old_raw) >= offset + 4 else None
                if old_stem == stem and string_matches(old_offset, stem):
                    refs.append(old_offset)
                else:
                    refs.append(add_string(stem))
            else:
                refs.append(0)
        struct.pack_into('<I', raw, 0, flags)
        struct.pack_into('<I', raw, 24, refs[0])
        if flags & 0x20:
            raw.extend(old_raw[28:36] if len(old_raw) >= 36 else bytes(8))
            struct.pack_into('<I', raw, 32, refs[1])
        material_data.extend(raw)
    collisions = texture_stem_collisions(image_paths)
    if collisions:
        warnings.append('Different images share a MOD texture stem: ' + ', '.join(sorted(collisions)))
    def material_index(mat):
        for index, candidate in enumerate(materials):
            if candidate == mat or (candidate and mat and candidate.original == mat.original):
                return index
        raise ValueError('Mesh uses a material outside its slots')
    if break_mode:
        retained = None
        # A break model has one shared normal table. Rebuild all pieces
        # together when a weld has invalidated its original vertex indices.
        if split_angle is None and any(obj.data.get('mod_welded') or obj.data.get('mod_reconstructed') for _, obj, _ in numbered):
            direct_normals = True
        if split_angle is None and not direct_normals:
            retained = retained_break_geometry(model['meshes'][0], numbered, material_index)
        if retained is None:
            evaluated = [(number, authored_geometry(context, obj, material_index,
                                                     split_angle=split_angle, direct_normals=direct_normals, capture=capture))
                         for number, obj, _ in numbered]
            retained = combine_break_geometry(evaluated)
            if direct_normals:
                retained['_normals_supplied'] = True
        geometries = [retained]
    else:
        geometries = []
        for _, obj, source_index in numbered:
            mesh = obj.data
            use_normals = direct_normals or (split_angle is None and bool(mesh.get('mod_welded') or mesh.get('mod_reconstructed')))
            if split_angle != 'BLENDER' and not use_normals and not mesh.get('mod_imported_normals') and (mesh.has_custom_normals or any(edge.use_edge_sharp for edge in mesh.edges) or any(face.use_smooth for face in mesh.polygons)):
                warnings.append(f'Blender smoothing settings on {obj.name} are not encoded')
            expected_rotation = import_rotation()
            evaluated = (use_normals or split_angle is not None or source_index is None or source_index >= len(model['meshes']) or obj.parent or obj.constraints or obj.modifiers or mesh.shape_keys or
                    obj.rotation_mode != 'XYZ' or tuple(obj.location) != (0.0, 0.0, 0.0) or
                    tuple(obj.rotation_euler) != expected_rotation or tuple(obj.scale) != (1.0, 1.0, 1.0) or
                    tuple(obj.delta_location) != (0.0, 0.0, 0.0) or tuple(obj.delta_rotation_euler) != (0.0, 0.0, 0.0) or
                    tuple(obj.delta_scale) != (1.0, 1.0, 1.0))
            if evaluated:
                geometry = authored_geometry(context, obj, material_index, split_angle=split_angle, direct_normals=use_normals, capture=capture)
                geometry['_source_index'] = source_index if source_index is not None and source_index < len(model['meshes']) else None
                geometries.append(geometry)
                continue
            export_review.check_limit(len(mesh.vertices), obj.name)
            original = model['meshes'][source_index]
            original['_source_index'] = source_index
            geometries.append(original)
            positions = [tuple(vertex.co) for vertex in mesh.vertices]
            if 'mod_quad_pairs' in mesh:
                indices = list(range(len(original['vertices'])))
                indices.extend(mesh.get('mod_repeated_vertices', ()))
                if (len(indices) == len(positions)
                        and all(0 <= i < len(original['vertices']) and pos == original['vertices'][i]
                                for pos, i in zip(positions, indices))
                        and replay_quads(mesh, original['polygons'], indices, material_index)):
                    continue
            original['vertices'] = positions
            changed = (len(mesh.polygons) != len(original['polygons']) or
                       any(len(face.vertices) != 3 or tuple(face.vertices) != tuple(poly['corners'][i]['index'] for i in (1, 0, 2))
                           for face, poly in zip(mesh.polygons, original['polygons'])))
            local_mats = list(mesh.materials) or [None]
            if changed:
                polygons = []
                for loops, slot in export_triangles(mesh):
                    corners = []
                    for loop in (loops[1], loops[0], loops[2]):
                        index = mesh.loops[loop].vertex_index
                        uv = tuple(mesh.uv_layers.active.data[loop].uv) if mesh.uv_layers.active else (0., 0.)
                        raw = struct.pack('<I3f2fI', index, 0., 0., 0., *uv, 0)
                        corners.append({'index': index, 'uv': uv, 'raw': raw})
                    index = material_index(local_mats[slot])
                    polygons.append({'material': index, 'raw_header': struct.pack('<II3f', 3, index, 0., 0., 0.), 'corners': corners})
                original['polygons'] = polygons
            else:
                for face, polygon in zip(mesh.polygons, original['polygons']):
                    polygon['material'] = material_index(local_mats[face.material_index])
                    for loop, corner_index in zip(face.loop_indices, (1, 0, 2)):
                        polygon['corners'][corner_index]['uv'] = tuple(mesh.uv_layers.active.data[loop].uv) if mesh.uv_layers.active else (0., 0.)
    point_data = bytearray()
    for obj in model_point_objects(collection):
        position = obj.matrix_world.translation
        name = obj.get('mod_name', obj.name) if obj.name == obj.get('mod_initial_blender_name') else obj.name
        offset = obj.get('mod_string_offset') if name == obj.get('mod_name') else None
        if not string_matches(offset, name):
            offset = add_string(name)
        point_data.extend(struct.pack('<3fI', *to_mod_coordinates(position), offset))
    if capture is not None and not direct_normals and split_angle is None:
        groups = group_break_polygons(geometries[0]) if break_mode else None
        for k, (number, obj, _) in enumerate(numbered):
            polygons = groups[number] if break_mode else geometries[k]['polygons']
            loops = editing_mesh.replay_loops(obj.data, polygons)
            capture[obj.name] = editing_mesh.capture(obj.data, loops)
    geometry_data = rewrite_geometry(source, geometries)
    replacements = {b'STRS': bytes(strings), b'PNTS': bytes(point_data), b'MATS': bytes(material_data)}
    body = bytearray(geometry_data[8:44])
    seen = set()
    source_has_points = any(tag == b'PNTS' for tag, _, _ in inspect(geometry_data))
    for tag, offset, size in inspect(geometry_data):
        end = offset + 8 + size
        if tag == b'MATS' and not source_has_points and point_data:
            body.extend(write_chunk(b'PNTS', point_data))
            seen.add(b'PNTS')
        if tag in replacements:
            body.extend(write_chunk(tag, replacements[tag]))
            seen.add(tag)
        else:
            body.extend(geometry_data[offset:(end + 3) & ~3])
    if b'PNTS' not in seen and point_data:
        body.extend(write_chunk(b'PNTS', point_data))
    return b'MDLS' + struct.pack('<I', len(body)) + body, list(dict.fromkeys(warnings))


def authored_geometry(context, obj, material_index, split_angle=None, direct_normals=False, capture=None):
    """Convert one evaluated Blender mesh to an SFC geometry record."""
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    emitted = []
    split_indices = []
    try:
        # Triangulate the original evaluated loops even if BMesh has reordered
        # a temporary face. Splitting changes only the exported vertex indices.
        if split_angle is not None:
            with export_review.split_geometry(mesh, split_angle, split_indices) as bm:
                export_review.check_limit(len(bm.verts), obj.name)
                vertices = [to_mod_coordinates(evaluated.matrix_world @ v.co) for v in bm.verts]
        else:
            export_review.check_limit(len(mesh.vertices), obj.name)
            vertices = [to_mod_coordinates(evaluated.matrix_world @ v.co) for v in mesh.vertices]
        material_indices = [material_index(mat) for mat in (list(mesh.materials) or [None])]
        polygons = []
        normal_matrix = evaluated.matrix_world.to_3x3().inverted_safe().transposed() if direct_normals else None
        corner_normals = mesh.corner_normals if direct_normals else None
        supplied_normals = []
        mirrored = evaluated.matrix_world.to_3x3().determinant() < 0.0
        uv = mesh.uv_layers.active
        for loops, slot in export_triangles(mesh):
            corners = []
            face_normals = []
            ordered_loops = (loops[0], loops[1], loops[2]) if mirrored else (loops[1], loops[0], loops[2])
            if capture is not None:
                emitted.append(ordered_loops)
            for loop_id in ordered_loops:
                index = split_indices[loop_id] if split_indices else mesh.loops[loop_id].vertex_index
                coords = tuple(uv.data[loop_id].uv) if uv else (0., 0.)
                raw = struct.pack('<I3f2fI', index, 0., 0., 0., *coords, 0)
                corners.append({'index': index, 'uv': coords, 'raw': raw})
                if direct_normals:
                    normal = normal_matrix @ corner_normals[loop_id].vector
                    if normal.length_squared:
                        normal.normalize()
                    face_normals.append(to_mod_coordinates(normal))
            index = material_indices[slot]
            polygons.append({'material': index, 'raw_header': struct.pack('<II3f', 3, index, 0., 0., 0.), 'corners': corners})
            if direct_normals:
                supplied_normals.append(face_normals)
        geometry = {'vertices': vertices, 'polygons': polygons, 'unknown': []}
        recalculate_normals(geometry)
        if direct_normals:
            for polygon, normals in zip(polygons, supplied_normals):
                for corner, normal in zip(polygon['corners'], normals):
                    raw = bytearray(corner['raw'])
                    struct.pack_into('<3f', raw, 4, *normal)
                    corner['raw'] = bytes(raw)
            geometry['_normals_supplied'] = True
        if capture is not None:
            normal_matrix = evaluated.matrix_world.to_3x3().inverted_safe().transposed()
            def transform(normal):
                return to_mod_coordinates((normal_matrix @ normal).normalized())
            capture[obj.name] = editing_mesh.capture(mesh, emitted, transform)
        return geometry
    finally:
        evaluated.to_mesh_clear()


def open_export_temp(directory):
    """Create an exclusive temporary output without retrying access errors."""
    for _ in range(10):
        path = Path(directory) / ('.sfc-mod-' + uuid.uuid4().hex)
        try:
            return path, open(path, 'xb')
        except FileExistsError:
            continue
    raise FileExistsError('Could not find an available temporary output name')


def output_paths(path, mode, has_standard, has_break):
    """Determine distinct standard and break destinations before writing."""
    path = Path(path)
    stem = path.stem[:-4] if path.stem.casefold().endswith('_brk') else path.stem
    outputs = {}
    if mode in ('AUTO', 'STANDARD') and has_standard:
        outputs['standard'] = path.with_name(stem + '.mod')
    if mode in ('AUTO', 'BREAK') and has_break:
        outputs['break'] = path.with_name(stem + '_brk.mod')
    if not outputs:
        raise ValueError('No model objects found for the chosen export mode')
    return outputs


def find_export_models(context, active):
    """Find standard and break objects belonging to the selected ship."""
    if not active:
        raise ValueError('Select a model object to export')
    collection = model_collection_for_object(context, active)
    source_name = collection.get('mod_source_filename', '')
    choices = {}
    if source_name:
        stem = Path(source_name).stem
        base = stem[:-4] if stem.casefold().endswith('_brk') else stem
        for candidate in bpy.data.collections:
            filename = candidate.get('mod_source_filename', '')
            if not filename:
                continue
            part = Path(filename).stem
            kind = 'break' if part.casefold().endswith('_brk') else 'standard'
            prefix = part[:-4] if kind == 'break' else part
            if prefix.casefold() != base.casefold():
                continue
            objects = [o for o in candidate.objects if o.type == 'MESH']
            if kind == 'break':
                present = []
                for obj in objects:
                    if mesh_has_faces(context, obj):
                        present.append(obj)
                    else:
                        choices.setdefault('_skipped_break', []).append(obj.name)
                objects = present
            if objects:
                if kind in choices and choices[kind][0] != candidate:
                    raise ValueError(f'Multiple imported {kind} collections match {base}')
                choices[kind] = (candidate, objects[0])
        return choices
    if active.type == 'EMPTY':
        meshes = [obj for obj in collection.objects if obj.type == 'MESH']
        bases = {m.group(1).casefold() for obj in meshes
                 if (m := re.fullmatch(r'(.+?)(?:_brk)?_\d+', obj.name, re.IGNORECASE))}
        if len(bases) == 1:
            active = next(obj for obj in meshes if re.fullmatch(r'(.+?)(?:_brk)?_\d+', obj.name, re.IGNORECASE))
        elif len(meshes) == 1:
            active = meshes[0]
        else:
            raise ValueError('Select a model mesh to identify which model to export')
    match = re.fullmatch(r'(.+?)(?:_brk)?_\d+', active.name, re.IGNORECASE)
    base = match.group(1).casefold() if match else active.name.casefold()
    for obj in collection.objects:
        if obj.type != 'MESH':
            continue
        break_match = re.fullmatch(r'(.+)_brk_\d+', obj.name, re.IGNORECASE)
        lod_match = re.fullmatch(r'(.+)_\d+', obj.name, re.IGNORECASE)
        if break_match and break_match.group(1).casefold() == base:
            if mesh_has_faces(context, obj):
                choices.setdefault('break', (collection, obj))
            else:
                choices.setdefault('_skipped_break', []).append(obj.name)
        elif lod_match and lod_match.group(1).casefold() == base:
            choices.setdefault('standard', (collection, obj))
    if not match and active.type == 'MESH':
        choices['standard'] = (collection, active)
    return choices


def destination_snapshot(path):
    try:
        stat = Path(path).stat()
        return [stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns]
    except FileNotFoundError:
        return None


def write_export_outputs(outputs, snapshots):
    """Stage a batch, then undo published files on a later failure if still safe."""
    staged, backups, written = {}, {}, {}
    def verify(path):
        if destination_snapshot(path) != snapshots[str(path)]:
            raise ValueError(f'Output changed since confirmation: {path}')

    try:
        for path in outputs:
            verify(path)
        for path, data in outputs.items():
            temp_path, stream = open_export_temp(path.parent)
            staged[path] = temp_path
            with stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if snapshots[str(path)] is not None:
                backup, stream = open_export_temp(path.parent)
                backups[path] = backup
                with stream, path.open('rb') as previous:
                    shutil.copyfileobj(previous, stream)
                shutil.copystat(path, backup)
        for path, temp_path in staged.items():
            current = destination_snapshot(temp_path)
            verify(path)
            if snapshots[str(path)] is not None:
                os.replace(temp_path, path)
            elif os.name == 'nt':
                os.rename(temp_path, path)
            else:
                os.link(temp_path, path)
            written[path] = current
    except Exception as exc:
        failed = []
        for path, current in reversed(written.items()):
            try:
                if destination_snapshot(path) != current:
                    raise OSError('destination changed again')
                if path in backups:
                    os.replace(backups[path], path)
                else:
                    path.unlink()
            except OSError as error:
                backup = backups.pop(path, None)
                detail = f' (prior file saved at {backup})' if backup else ''
                failed.append(f'{path}: {error}{detail}')
        if failed:
            raise ValueError(f'{exc}. Partial export. Check ' + ', '.join(failed)) from exc
        raise
    finally:
        for temp_path in (*staged.values(), *backups.values()):
            temp_path.unlink(missing_ok=True)


def export_destinations(kind, path, save_metadata=True):
    return (path,) if kind == 'pack' or not save_metadata else (path, editing.companion(path))


def selected_meshes(context, collection, obj, is_break):
    if collection.get('mod_source_zlib_base64'):
        return [(i, ob) for i, ob, _ in imported_meshes(context, collection, is_break)[0]]
    meshes = authored_meshes(context, obj, is_break)[1]
    if is_break:
        return [(int(item.get('mod_piece_id', int(item.name.rsplit('_', 1)[1])-1)), item)
                for item in meshes]
    return list(enumerate(meshes))


def preservation_issue(collection, numbered, is_break):
    if not collection.get('mod_source_zlib_base64'):
        return 'Model was not imported'
    if [i for i, _ in numbered] != list(collection.get('mod_source_numbers', ())):
        return 'No matching source layout'
    for number, obj in numbered:
        if obj.data.get('mod_import_id') != collection.get('mod_import_id'):
            return 'Mesh belongs to a different import'
        reason = export_review.preserve_issue(obj, number)
        if reason:
            return f'{obj.name}: {reason}'
    return None


def geometry_preview(context, active, mode, smoothing):
    choices = find_export_models(context, active)
    paths = output_paths('preview.mod', mode, 'standard' in choices, 'break' in choices)
    rows = []
    reason = None
    for kind in paths:
        collection, obj = choices[kind]
        brk = kind == 'break'
        numbered = selected_meshes(context, collection, obj, brk)
        if smoothing == 'KEEP':
            reason = reason or preservation_issue(collection, numbered, brk)
        counts = [export_review.counts(context, item, smoothing == 'SPLIT') for _, item in numbered]
        if brk:
            counts = [tuple(map(sum, zip(*counts)))]
        for i, (before, after, triangles) in enumerate(counts):
            if smoothing == 'KEEP' and not reason:
                after = collection['mod_source_counts'][i]
            rows.append(('Break' if brk else f'LOD {i + 1}', before, after, triangles))
    return rows, reason


def prepare_selected_outputs(context, active, paths, include_empty_break_warnings=False, split_angle=None, direct_normals=False, preserve=False, records=None):
    choices = find_export_models(context, active)
    outputs, warnings = {}, []
    if include_empty_break_warnings and 'break' not in choices:
        warnings.extend(f'Skipped empty break piece: {name}' for name in choices.get('_skipped_break', []))
    for kind, path in paths.items():
        if kind not in choices:
            raise ValueError(f'The selected model no longer contains a {kind} model')
        collection, obj = choices[kind]
        capture = {} if records is not None else None
        if preserve:
            numbered = selected_meshes(context, collection, obj, kind == 'break')
            reason = preservation_issue(collection, numbered, kind == 'break')
            if reason:
                raise ValueError(f'Preserve Original unavailable. {reason}. Choose Blender Normals.')
        if collection.get('mod_source_zlib_base64'):
            data, notes = (prepare_break_export(context, collection, path, split_angle=split_angle, direct_normals=direct_normals, capture=capture) if kind == 'break'
                           else prepare_standard_export(collection, path, split_angle=split_angle, direct_normals=direct_normals, capture=capture))
        else:
            data, notes = prepare_new_mesh_export(context, obj, path, break_mode=(kind == 'break'), split_angle=split_angle, direct_normals=direct_normals, capture=capture)
        if records is not None:
            brk = kind == 'break'
            ordered = selected_meshes(context, collection, obj, brk)
            records[path] = {i if brk else k: capture[item.name] for k, (i, item) in enumerate(ordered)}
        outputs[path] = data
        warnings.extend(notes)
    return outputs, list(dict.fromkeys(warnings))


def report_export_warnings(operator, warnings):
    if warnings:
        detail = bpy.data.texts.new('SFC MOD Export Warnings')
        detail.write('\n'.join(warnings))
        skipped = [warning for warning in warnings if warning.startswith('Skipped empty break piece:')]
        if len(skipped) == 1:
            message = skipped[0]
            if len(warnings) > 1:
                message += f'; see Text Editor: {detail.name}'
        elif skipped:
            message = f'Skipped {len(skipped)} empty break pieces. See Text Editor: {detail.name}'
        else:
            message = f'{len(warnings)} export warning(s). See Text Editor: {detail.name}'
        operator.report({'WARNING'}, message)


def initial_lod_settings(context, active):
    """Read the distances that would be exported before opening the file browser."""
    choices = find_export_models(context, active)
    if 'standard' not in choices:
        return 0, (0., 100., 200., 300., 400.)
    collection, obj = choices['standard']
    count = len(selected_meshes(context, collection, obj, False))
    if not collection.get('mod_source_zlib_base64'):
        return count, (0., 100., 200., 300., 400.)
    original = zlib.decompress(base64.b64decode(collection['mod_source_zlib_base64'], validate=True))
    standard = update_lod_distances(original, struct.unpack_from('<I', original, 16)[0], count)
    return count, struct.unpack_from('<5f', standard, 24)


def request_export(operator, context, paths, pack_root=None):
    active = context.active_object
    if not active:
        raise ValueError('Select a ship to export')
    if pack_root is not None:
        if not WITH_PACK:
            raise ValueError("Material packs require the Full edition")
        folder = material_pack.pack_folder(pack_root, context.scene.sfc_pack.pack_id)
        paths['pack'] = material_pack.safe(folder / 'mod.json')
    save_metadata = getattr(operator, 'save_metadata', True)
    state = {'active': active.name, 'save_metadata': save_metadata, 'paths': {k: str(v) for k, v in paths.items()},
             'snapshots': {str(p): destination_snapshot(p) for kind, path in paths.items()
                           for p in export_destinations(kind, path, save_metadata)}}
    if hasattr(operator, 'output_mode'):
        state.update(include_empty_break_warnings=operator.output_mode != 'STANDARD',
                     smoothing_mode=operator.smoothing_mode,
                     has_distances=operator.properties.is_property_set('distances'),
                     distances=list(operator.distances))
    if any(snap is not None for snap in state['snapshots'].values()):
        if bpy.app.background:
            raise ValueError('Overwrite confirmation requires an interactive Blender session')
        result = bpy.ops.export_scene.sfc_mod_confirm('INVOKE_DEFAULT', payload=json.dumps(state))
        return {'CANCELLED'} if 'CANCELLED' in result else {'FINISHED'}
    return finish_export(operator, context, state)


def finish_export(operator, context, state):
    active = bpy.data.objects.get(state['active'])
    snapshots = state['snapshots']
    paths = {}
    for kind, name in state['paths'].items():
        destinations = export_destinations(kind, Path(name), state.get('save_metadata', True))
        existing = [snapshots.setdefault(str(p), None) is not None for p in destinations]
        if not any(existing) or getattr(operator, 'overwrite_' + kind):
            paths[kind] = Path(name)
    manifest = paths.pop('pack', None)
    standalone = set(state['paths']) == {'pack'}
    if not paths and not (manifest and standalone):
        operator.report({'INFO'}, 'No files selected for export')
        return {'CANCELLED'}
    outputs, warnings = {}, []
    if paths:
        smoothing = state.get('smoothing_mode', 'DIRECT')
        records = {} if state.get('save_metadata', True) else None
        outputs, warnings = prepare_selected_outputs(
            context, active, paths, state.get('include_empty_break_warnings', False),
            split_angle='BLENDER' if smoothing == 'SPLIT' else None, direct_normals=smoothing == 'DIRECT', preserve=smoothing == 'KEEP', records=records)
        if state.get('has_distances') and 'standard' in paths:
            path = paths['standard']
            outputs[path] = update_lod_distances(outputs[path], distances=state['distances'])
        if records is not None:
            for kind, path in paths.items():
                outputs[editing.companion(path)] = editing_mesh.checked_bytes(
                    outputs[path], kind == 'break', records[path])
    if manifest:
        if not WITH_PACK:
            raise ValueError('Material packs require the Full edition')
        kinds = ('standard', 'break') if standalone else tuple(paths)
        assets = pack_ui.prepare(context, active, kinds, manifest.parent)
        for path in assets:
            snapshots.setdefault(str(path), None)
        material_pack.safe(manifest.parent).mkdir(parents=True, exist_ok=True)
        outputs.update(assets)
    write_export_outputs(outputs, snapshots)
    report_export_warnings(operator, warnings)
    return {'FINISHED'}


class EXPORT_OT_sfc_mod_confirm(bpy.types.Operator):
    bl_idname = 'export_scene.sfc_mod_confirm'
    bl_label = 'Confirm SFC Overwrite'
    payload: StringProperty(options={'HIDDEN'})
    overwrite_pack: BoolProperty(name='Overwrite pack manifest', default=True)
    overwrite_standard: BoolProperty(name='Overwrite standard model', default=True)
    overwrite_break: BoolProperty(name='Overwrite break model', default=True)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=480)

    def draw(self, context):
        state = json.loads(self.payload)
        self.layout.label(text='Select existing files to overwrite:')
        for kind, name in state['paths'].items():
            targets = export_destinations(kind, Path(name), state.get('save_metadata', True))
            if any(state['snapshots'][str(p)] is not None for p in targets):
                label = (str(Path(name).relative_to(Path(name).parent.parent)) if kind == 'pack'
                         else ' + '.join(p.name for p in targets))
                self.layout.prop(self, 'overwrite_' + kind, text='Overwrite ' + label)

    def execute(self, context):
        try:
            state = json.loads(self.payload)
            return finish_export(self, context, state)
        except Exception as exc:
            self.report({'ERROR'}, f'MOD export failed: {exc}')
            return {'CANCELLED'}


def options_box(layout):
    column = layout.box().column(align=True)
    column.scale_y = .9
    return column


def option_note(layout, context, text):
    """Wrap descriptions against the file browser's actual options region."""
    import textwrap
    area = getattr(context, 'area', None)
    region = next((r for r in area.regions if r.type == 'TOOL_PROPS'), None) if area else None
    scale = context.preferences.system.ui_scale if region else 1
    width = max(14, int((region.width / scale - 36) / 6.4)) if region else 48
    for line in textwrap.wrap(text, width=width, subsequent_indent='  '):
        layout.label(text=line)


class EXPORT_OT_sfc_mod(bpy.types.Operator, ExportHelper):
    bl_idname = 'export_scene.sfc_mod'
    bl_label = 'Export SFC MOD'
    filename_ext = '.mod'
    filter_glob: StringProperty(default='*.mod', options={'HIDDEN'})
    check_existing: BoolProperty(default=False, options={'HIDDEN'})
    if WITH_PACK:
        include_pack: BoolProperty(name='Include modernization pack', default=False, options={'SKIP_SAVE'})
    output_mode: EnumProperty(name='Output', items=[('AUTO', 'Auto', ''), ('STANDARD', 'Standard Model Only', ''), ('BREAK', 'Break Model Only', '')], default='AUTO')
    smoothing_mode: EnumProperty(name='Export Smoothing', items=EXPORT_MODES, default='DIRECT', options={'SKIP_SAVE'})
    save_metadata: BoolProperty(name='Save .sfcmeta', default=True, options={'SKIP_SAVE'},
                                description='Save editing data beside each exported model')
    distances: FloatVectorProperty(name='LOD distances', size=5, default=(0., 100., 200., 300., 400.))
    lod_count: IntProperty(default=1, options={'HIDDEN'})

    def invoke(self, context, event):
        prefs = preferences(context)
        if not self.properties.is_property_set('smoothing_mode'):
            self.smoothing_mode = prefs.export_mode if prefs else 'DIRECT'
        if not self.properties.is_property_set('save_metadata'):
            self.save_metadata = prefs.save_metadata if prefs else True
        try:
            export_review._preview.clear()
            self.lod_count, self.distances = initial_lod_settings(context, context.active_object)
        except Exception:
            # Keep the file browser available; execute reports any export error.
            pass
        return super().invoke(context, event)

    def draw(self, context):
        box = options_box(self.layout)
        box.label(text='Model Type')
        box.prop(self, 'output_mode', text='')
        option_note(box, context, '- Auto: Both when available')
        option_note(box, context, '- Standard: Ship and LODs')
        option_note(box, context, '- Break: Debris pieces')
        box = options_box(self.layout)
        box.prop(self, 'save_metadata')
        if not self.save_metadata:
            option_note(box, context, 'Existing editing files will stay untouched.')
        box.label(text='Export Smoothing')
        box.prop(self, 'smoothing_mode', text='')
        option_note(box, context, '- Blender Normals: As displayed')
        option_note(box, context, '- Split Surfaces: Detach edges')
        option_note(box, context, '- Preserve Original: MOD shading')
        box = options_box(self.layout)
        box.label(text='Geometry  |  65,536 vertices max')
        try:
            rows, reason = export_review.preview(context, self.output_mode, self.smoothing_mode, geometry_preview)
        except (ValueError, RuntimeError, AttributeError) as error:
            box.label(text=str(error), icon='ERROR')
        else:
            if reason:
                box.label(text='Preserve Original unavailable', icon='ERROR')
                option_note(box, context, reason)
                option_note(box, context, 'Choose Blender Normals or Split Surfaces')
            else:
                for label, before, after, triangles in rows:
                    box.label(text=f'{label}    {triangles:,} triangles')
                    option_note(box, context, f'Vertices: {before:,} in / {after:,} out')
                    remaining = export_review.LIMIT - after
                    if after >= export_review.NEAR_LIMIT:
                        box.label(text=f'{remaining:,} free' if remaining >= 0 else f'{-remaining:,} over limit',
                                  icon='ERROR')
                        if remaining < 0:
                            box.label(text='Reduce geometry or avoid splitting')
        if self.output_mode != 'BREAK' and self.lod_count > 1:
            box = options_box(self.layout)
            box.label(text='LOD Switching Distances')
            for index in range(1, min(self.lod_count, 5)):
                box.prop(self, 'distances', index=index, text=f'LOD {index + 1} distance')
        if WITH_PACK:
            box = options_box(self.layout)
            box.prop(self, 'include_pack', text='Modernization Material Pack')
            if self.include_pack:
                pack_ui.draw_settings(box, context)

    def execute(self, context):
        try:
            active = context.active_object
            choices = find_export_models(context, active)
            if self.output_mode != 'STANDARD' and 'break' not in choices and choices.get('_skipped_break') and (self.output_mode == 'BREAK' or 'standard' not in choices):
                report_export_warnings(self, [f'Skipped empty break piece: {name}' for name in choices['_skipped_break']])
                return {'CANCELLED'}
            paths = output_paths(self.filepath, self.output_mode, 'standard' in choices, 'break' in choices)
            return request_export(self, context, paths, Path(self.filepath).parent if WITH_PACK and self.include_pack else None)
        except Exception as exc:
            message = (f'Cannot write to {Path(self.filepath).parent}; choose a folder where you can save files'
                       if isinstance(exc, PermissionError) else str(exc))
            self.report({'ERROR'}, f'MOD export failed: {message}')
            return {'CANCELLED'}


def menu_import(self, context):
    self.layout.operator(IMPORT_OT_sfc_mod.bl_idname, text='Starfleet Command 1/2/OP/3 (.mod)')
    if WITH_PACK:
        self.layout.operator(pack_ui.IMPORT_OT_sfc_material_pack.bl_idname, text='SFC Modernization Material Pack')


def menu_export(self, context):
    self.layout.operator(EXPORT_OT_sfc_mod.bl_idname, text='Starfleet Command 1/2/OP/3 (.mod)')
    if WITH_PACK:
        self.layout.operator(pack_ui.EXPORT_OT_sfc_material_pack.bl_idname, text='SFC Modernization Material Pack')


def register():
    bpy.app.handlers.depsgraph_update_post.append(export_review.invalidate)
    bpy.utils.register_class(SFC_MOD_OT_restore_defaults)
    bpy.utils.register_class(SFC_MOD_Preferences)
    if WITH_PACK:
        pack_ui.register()
    bpy.utils.register_class(weld.OBJECT_OT_sfc_weld)
    bpy.types.VIEW3D_MT_object.append(weld.menu)
    bpy.utils.register_class(IMPORT_OT_sfc_mod)
    bpy.utils.register_class(EXPORT_OT_sfc_mod_confirm)
    bpy.utils.register_class(EXPORT_OT_sfc_mod)
    bpy.types.TOPBAR_MT_file_import.append(menu_import)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.app.handlers.depsgraph_update_post.remove(export_review.invalidate)
    bpy.types.VIEW3D_MT_object.remove(weld.menu)
    bpy.utils.unregister_class(weld.OBJECT_OT_sfc_weld)
    if WITH_PACK:
        pack_ui.unregister()
    bpy.utils.unregister_class(SFC_MOD_Preferences)
    bpy.utils.unregister_class(SFC_MOD_OT_restore_defaults)
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    bpy.types.TOPBAR_MT_file_import.remove(menu_import)
    bpy.utils.unregister_class(EXPORT_OT_sfc_mod)
    bpy.utils.unregister_class(EXPORT_OT_sfc_mod_confirm)
    bpy.utils.unregister_class(IMPORT_OT_sfc_mod)
