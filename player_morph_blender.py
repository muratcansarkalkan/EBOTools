"""Blender UI for NBA Live player/coach base + multi-Geometry morph workflow."""

from __future__ import annotations

from pathlib import Path
import os
import tempfile

import bpy
from bpy.props import CollectionProperty, StringProperty
from bpy_extras.io_utils import ImportHelper, ExportHelper

from . import player_morph_core


BASE_ATTR="nba_live_morph_base_position"
MARKER="nba_live_player_morph_object"
SOURCE_BASE="nba_live_player_morph_base_ebo"
SOURCE_MORPH="nba_live_player_morph_source_ebo"
GEOMETRY_PROP="nba_live_player_morph_geometry"
LOGICAL_PROP="nba_live_player_morph_logical_vertices"
SOURCE_HAS_COORD="nba_live_player_morph_source_has_coord"
SOURCE_CODEC="nba_live_player_morph_source_codec"
LOADED_MORPH_POSITION_ATTR="nba_live_loaded_morph_position"
MORPH_MAPPING="nba_live_player_morph_mapping_available"
SOURCE_MORPH_PRESENT="nba_live_player_morph_source_present"
BATCH_MARKER="nba_live_player_morph_batch_object"
BATCH_SOURCE="nba_live_player_morph_batch_source"
BATCH_ROOT="NBA Morph Batch"


def _game_to_blender(position):
    x,y,z=map(float,position)
    return (x,-z,y)


def _morph_objects(context):
    return [
        obj for obj in context.scene.objects
        if obj.type=='MESH' and bool(obj.get(MARKER,False))
    ]


def _write_base_attribute(mesh,game_positions):
    attr=mesh.attributes.get(BASE_ATTR)
    if attr is not None:
        mesh.attributes.remove(attr)
    attr=mesh.attributes.new(BASE_ATTR,type='FLOAT_VECTOR',domain='POINT')
    for i,pos in enumerate(game_positions):
        attr.data[i].vector=_game_to_blender(pos)


def _read_base_attribute(mesh):
    attr=mesh.attributes.get(BASE_ATTR)
    if attr is None or attr.domain!='POINT':
        raise player_morph_core.PlayerMorphError(
            "Base position attribute is missing. Reload Base EBO."
        )
    return [tuple(item.vector) for item in attr.data]


def _write_loaded_morph_attribute(mesh):
    attr=mesh.attributes.get(LOADED_MORPH_POSITION_ATTR)
    if attr is not None:
        mesh.attributes.remove(attr)
    attr=mesh.attributes.new(
        LOADED_MORPH_POSITION_ATTR,type='FLOAT_VECTOR',domain='POINT'
    )
    for i,vertex in enumerate(mesh.vertices):
        attr.data[i].vector=tuple(vertex.co)


def _read_loaded_morph_attribute(mesh):
    attr=mesh.attributes.get(LOADED_MORPH_POSITION_ATTR)
    if attr is None or attr.domain!='POINT':
        return None
    return [tuple(item.vector) for item in attr.data]


def _object_edit_status(obj,epsilon=1e-6):
    reference=_read_loaded_morph_attribute(obj.data)
    if reference is None:
        reference=_read_base_attribute(obj.data)

    if len(reference)!=len(obj.data.vertices):
        return "TOPOLOGY CHANGED"

    max_delta2=0.0
    for vertex,ref in zip(obj.data.vertices,reference):
        dx=float(vertex.co.x-ref[0])
        dy=float(vertex.co.y-ref[1])
        dz=float(vertex.co.z-ref[2])
        max_delta2=max(max_delta2,dx*dx+dy*dy+dz*dz)

    return "EDITED" if max_delta2>(epsilon*epsilon) else "unchanged"


def _source_morph_status(obj):
    if bool(obj.get(SOURCE_HAS_COORD,False)):
        codec=str(obj.get(SOURCE_CODEC,"?"))
        if codec=="mapping unavailable":
            return "MORPH DATA PRESENT / mapping unavailable"
        return f"MODIFIED ({codec})"
    if bool(obj.get(SOURCE_MORPH_PRESENT,False)):
        return "MORPH EXPORT / no coord"
    return "NO MORPH EXPORT"


def _reset_object(obj):
    base=_read_base_attribute(obj.data)
    if len(base)!=len(obj.data.vertices):
        raise player_morph_core.PlayerMorphError(
            f"{obj.name}: topology changed after base import."
        )
    for vertex,co in zip(obj.data.vertices,base):
        vertex.co=co
    attr=obj.data.attributes.get(LOADED_MORPH_POSITION_ATTR)
    if attr is not None:
        obj.data.attributes.remove(attr)
    obj.data.update()


def _find_base_record(base_records,geometry_name):
    for item in base_records:
        if item.geometry_name==geometry_name:
            return item
    return None


def _clear_old_objects(context):
    for obj in list(_morph_objects(context)):
        bpy.data.objects.remove(obj,do_unlink=True)


def _ensure_collection(context):
    name="NBA Morph Base"
    col=bpy.data.collections.get(name)
    if col is None:
        col=bpy.data.collections.new(name)
        context.scene.collection.children.link(col)
    return col


def _create_object(display,collection,source_path):
    vertices=[_game_to_blender(p) for p in display.positions]
    mesh=bpy.data.meshes.new(display.geometry_name)
    mesh.from_pydata(vertices,[],display.faces)
    mesh.update()

    obj=bpy.data.objects.new(display.geometry_name,mesh)
    collection.objects.link(obj)

    if len(display.uvs)==len(display.positions):
        uv=mesh.uv_layers.new(name="UVMap")
        for polygon in mesh.polygons:
            for li in polygon.loop_indices:
                vi=mesh.loops[li].vertex_index
                uu,vv=display.uvs[vi]
                uv.data[li].uv=(float(uu),1.0-float(vv))

    _write_base_attribute(mesh,display.positions)
    obj[MARKER]=True
    obj[SOURCE_BASE]=str(Path(source_path).resolve())
    obj[GEOMETRY_PROP]=display.geometry_name
    obj["nba_live_player_morph_rendered_vertices"]=display.rendered_vertex_count
    obj[MORPH_MAPPING]=display.morph_base is not None
    obj[SOURCE_HAS_COORD]=False
    obj[SOURCE_CODEC]=""
    obj[SOURCE_MORPH_PRESENT]=False

    if display.morph_base is not None:
        obj[LOGICAL_PROP]=display.morph_base.logical_vertex_count
    else:
        obj[LOGICAL_PROP]=0

    return obj


def _batch_collections(context):
    root=context.scene.collection.children.get(BATCH_ROOT)
    return [] if root is None else [c for c in root.children if c.get(BATCH_SOURCE)]


def _batch_objects(collection):
    return [obj for obj in collection.objects if obj.type=='MESH' and obj.get(BATCH_MARKER)]


def _clear_batch(context):
    for col in _batch_collections(context):
        for obj in list(col.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(col,do_unlink=True)
    context.scene.nba_live_player_morph_batch_active=""


def _show_batch(context,source):
    first=None
    for obj in _morph_objects(context):
        obj.hide_set(True)
        obj.select_set(False)
    for col in _batch_collections(context):
        visible=col.get(BATCH_SOURCE)==source
        for obj in _batch_objects(col):
            obj.hide_set(not visible)
            obj.select_set(visible)
            if visible and first is None:
                first=obj
    context.view_layer.objects.active=first
    context.scene.nba_live_player_morph_batch_active=source


def _show_single(context):
    for col in _batch_collections(context):
        for obj in _batch_objects(col):
            obj.hide_set(True)
            obj.select_set(False)
    for obj in _morph_objects(context):
        obj.hide_set(False)
    context.scene.nba_live_player_morph_batch_active=""


def _batch_deltas(collection,bases):
    deltas={}
    max_spread=0.0
    for obj in _batch_objects(collection):
        geometry=str(obj[GEOMETRY_PROP])
        status=_object_edit_status(obj)
        if status=="TOPOLOGY CHANGED":
            raise player_morph_core.PlayerMorphError(
                f"{collection.name}/{geometry}: topology changed; restore its original vertex count/order."
            )
        if status!="EDITED":
            continue
        base=bases.get(geometry)
        if base is None or not obj.get(SOURCE_HAS_COORD):
            raise player_morph_core.PlayerMorphError(
                f"{collection.name}/{geometry}: edited target has no supported coordinate morph."
            )
        delta,spread=player_morph_core.logical_delta_from_edited(
            base,[tuple(v.co) for v in obj.data.vertices]
        )
        deltas[geometry]=delta
        max_spread=max(max_spread,spread)
    return deltas,max_spread



class NBA_OT_player_morph_load_base(bpy.types.Operator,ImportHelper):
    bl_idname="nba_live.player_morph_load_base"
    bl_label="Load Base EBO"
    bl_description="Load all structurally morphable Geometry from a player/coach base EBO"
    bl_options={'REGISTER','UNDO'}
    filename_ext=".ebo"
    filter_glob:StringProperty(default="*.ebo",options={'HIDDEN'})

    def execute(self,context):
        try:
            displays=player_morph_core.load_all_base_geometry(self.filepath)
            if context.scene.nba_live_player_morph_base != str(Path(self.filepath).resolve()):
                _clear_batch(context)
            _clear_old_objects(context)
            col=_ensure_collection(context)

            created=[]
            for display in displays:
                created.append(_create_object(display,col,self.filepath))

            context.scene.nba_live_player_morph_base=str(Path(self.filepath).resolve())
            context.scene.nba_live_player_morph_source=""

            # Prefer the head as active; otherwise first morphable object.
            active=next((o for o in created if "head" in o.name.casefold()),created[0])
            for o in created:
                o.select_set(True)
            context.view_layer.objects.active=active
            _show_single(context)

        except (OSError,ValueError,player_morph_core.PlayerMorphError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}

        self.report(
            {'INFO'},
            f"Loaded {len(created)} Geometry object(s) from "
            f"{Path(self.filepath).name}."
        )
        return {'FINISHED'}


class NBA_OT_player_morph_export_base(bpy.types.Operator,ExportHelper):
    bl_idname="nba_live.player_morph_export_base"
    bl_label="Export Base EBO"
    bl_description="Save edited base XYZ positions without rebuilding skinning, mappings or materials"
    bl_options={'REGISTER'}
    filename_ext=".ebo"
    filter_glob:StringProperty(default="*.ebo",options={'HIDDEN'})

    def invoke(self,context,event):
        source=context.scene.nba_live_player_morph_base
        if source:
            path=Path(source)
            self.filepath=str(path.with_name(path.stem+"_edit.ebo"))
        return super().invoke(context,event)

    def execute(self,context):
        source=context.scene.nba_live_player_morph_base
        if not source:
            self.report({'ERROR'},"Load a Base EBO first.")
            return {'CANCELLED'}
        try:
            displays={d.geometry_name:d for d in
                      player_morph_core.load_all_base_geometry(source)}
            edited={}
            for obj in _morph_objects(context):
                geometry=str(obj.get(GEOMETRY_PROP,obj.name))
                if str(Path(obj.get(SOURCE_BASE,"")).resolve())!=str(Path(source).resolve()):
                    raise player_morph_core.PlayerMorphError(
                        f"{geometry}: source base changed; reload the Base EBO."
                    )
                display=displays.get(geometry)
                if display is None:
                    raise player_morph_core.PlayerMorphError(
                        f"{geometry}: missing from the current Base EBO."
                    )
                if len(obj.data.vertices)!=display.rendered_vertex_count or \
                   tuple(tuple(p.vertices) for p in obj.data.polygons)!=display.faces:
                    raise player_morph_core.PlayerMorphError(
                        f"{geometry}: topology or vertex order changed; reload the Base EBO."
                    )
                if _read_loaded_morph_attribute(obj.data) is not None:
                    raise player_morph_core.PlayerMorphError(
                        "Reset Morph before exporting the base; otherwise the morph would be baked into it."
                    )
                status=_object_edit_status(obj)
                if status=="TOPOLOGY CHANGED":
                    raise player_morph_core.PlayerMorphError(
                        f"{geometry}: vertex count changed; reload the Base EBO."
                    )
                if status!="EDITED":
                    continue
                if not bool(obj.get(MORPH_MAPPING,False)):
                    raise player_morph_core.PlayerMorphError(
                        f"{geometry}: base-only Geometry lacks a verified morph mapping; export stopped."
                    )
                edited[geometry]=[(float(v.co.x),float(v.co.z),-float(v.co.y))
                                  for v in obj.data.vertices]
            result=player_morph_core.export_base_positions(source,self.filepath,edited)
        except (OSError,ValueError,player_morph_core.PlayerMorphError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        self.report({'INFO'},
                    f"Saved {Path(self.filepath).name}: {len(result['changed'])} base Geometry positions edited.")
        return {'FINISHED'}


class NBA_OT_player_morph_load_morph(bpy.types.Operator,ImportHelper):
    bl_idname="nba_live.player_morph_load_morph"
    bl_label="Load Morph EBO"
    bl_description="Reset all loaded base objects and apply every matching Morph export"
    bl_options={'REGISTER','UNDO'}
    filename_ext=".ebo"
    filter_glob:StringProperty(default="*.ebo",options={'HIDDEN'})

    def execute(self,context):
        objs=_morph_objects(context)
        if not objs:
            self.report({'ERROR'},"Load Base EBO first.")
            return {'CANCELLED'}

        base_path=context.scene.nba_live_player_morph_base
        if not base_path:
            self.report({'ERROR'},"Base EBO path is missing.")
            return {'CANCELLED'}

        try:
            bases=player_morph_core.load_morphable_bases(base_path)
            data=Path(self.filepath).read_bytes()
            exports=player_morph_core._morph_exports(data)

            for obj in objs:
                _reset_object(obj)
                obj[SOURCE_HAS_COORD]=False
                obj[SOURCE_CODEC]=""
                obj[SOURCE_MORPH_PRESENT]=False
                if SOURCE_MORPH in obj:
                    del obj[SOURCE_MORPH]

            applied=[]
            skipped=[]
            for obj in objs:
                geometry=str(obj.get(GEOMETRY_PROP,obj.name))
                export_name=geometry+"_morphs"
                obj[SOURCE_MORPH_PRESENT]=export_name in exports

                base=_find_base_record(bases,geometry)
                if base is None:
                    # Full visual Geometry is loaded, but without a verified
                    # rendered->logical mapping we preserve its source morph
                    # byte-for-byte and do not pretend it is editable yet.
                    if export_name in exports:
                        _do,cs,ce=exports[export_name]
                        h=player_morph_core._coord_stream_in_chunk(data,cs,ce)
                        if h is not None:
                            obj[SOURCE_HAS_COORD]=True
                            obj[SOURCE_CODEC]="mapping unavailable"
                            skipped.append((geometry,"coord morph preserved; mapping unavailable"))
                        else:
                            skipped.append((geometry,"Morph export has no coord stream"))
                    else:
                        skipped.append((geometry,"no Morph export"))
                    continue

                delta,info=player_morph_core.decode_morph_geometry(
                    data,geometry,base.logical_vertex_count
                )
                if info is None:
                    skipped.append((geometry,"no Morph export"))
                    continue
                if delta is None:
                    skipped.append((geometry,"no coord morph"))
                    continue

                positions=player_morph_core.morphed_render_positions(base,delta)
                if len(positions)!=len(obj.data.vertices):
                    raise player_morph_core.PlayerMorphError(
                        f"{geometry}: rendered vertex count changed."
                    )
                for vertex,position in zip(obj.data.vertices,positions):
                    vertex.co=_game_to_blender(position)
                obj.data.update()
                obj[SOURCE_MORPH]=str(Path(self.filepath).resolve())
                obj[SOURCE_HAS_COORD]=True
                obj[SOURCE_CODEC]=str(info["codec"])
                _write_loaded_morph_attribute(obj.data)
                applied.append(geometry)

            context.scene.nba_live_player_morph_source=str(Path(self.filepath).resolve())
            _show_single(context)

        except (OSError,ValueError,player_morph_core.PlayerMorphError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}

        self.report(
            {'INFO'},
            f"Applied coord morph to {len(applied)} object(s); "
            f"{len(skipped)} object(s) preserved from base."
        )
        return {'FINISHED'}


class NBA_OT_player_morph_export(bpy.types.Operator,ExportHelper):
    bl_idname="nba_live.player_morph_export"
    bl_label="Export Morph EBO"
    bl_description="Export edits for every matching Morph Geometry in the loaded template"
    bl_options={'REGISTER'}
    filename_ext=".ebo"
    filter_glob:StringProperty(default="*.ebo",options={'HIDDEN'})

    def invoke(self,context,event):
        source=context.scene.nba_live_player_morph_source
        if source:
            src=Path(source)
            self.filepath=str(src.with_name(src.stem+"_edit.ebo"))
        return super().invoke(context,event)

    def execute(self,context):
        objs=_morph_objects(context)
        if not objs:
            self.report({'ERROR'},"Load Base EBO first.")
            return {'CANCELLED'}

        source=context.scene.nba_live_player_morph_source
        base_path=context.scene.nba_live_player_morph_base
        if not source:
            self.report({'ERROR'},"Load a Morph EBO first; it is the export template.")
            return {'CANCELLED'}

        try:
            bases=player_morph_core.load_morphable_bases(base_path)
            deltas={}
            max_spread=0.0
            edited_names=[]
            source_modified_names=[]
            preserved_names=[]

            for obj in objs:
                geometry=str(obj.get(GEOMETRY_PROP,obj.name))
                base=_find_base_record(bases,geometry)
                if base is None:
                    preserved_names.append(geometry)
                    continue

                if bool(obj.get(SOURCE_HAS_COORD,False)):
                    source_modified_names.append(geometry)

                status=_object_edit_status(obj)
                if status=="TOPOLOGY CHANGED":
                    raise player_morph_core.PlayerMorphError(
                        f"{geometry}: topology changed; morph export requires "
                        "the original vertex count/order."
                    )

                # Preserve the template exactly unless BOTH are true:
                #   1) the source morph already had a supported coord morph
                #   2) the user actually edited this object in Blender
                # We never create a new morph stream merely because the base
                # Geometry exists.
                if status!="EDITED":
                    preserved_names.append(geometry)
                    continue
                if not bool(obj.get(MORPH_MAPPING,False)):
                    preserved_names.append(geometry)
                    continue
                codec=str(obj.get(SOURCE_CODEC,""))
                if not bool(obj.get(SOURCE_HAS_COORD,False)) or codec=="mapping unavailable":
                    preserved_names.append(geometry)
                    continue

                blender_positions=[tuple(v.co) for v in obj.data.vertices]
                logical_delta,spread=player_morph_core.logical_delta_from_edited(
                    base,blender_positions
                )
                deltas[geometry]=logical_delta
                max_spread=max(max_spread,spread)
                edited_names.append(geometry)

            result=player_morph_core.export_multi_morph(
                source,self.filepath,deltas
            )

            context.scene.nba_live_player_morph_last_export=(
                "Edited: " + (", ".join(edited_names) if edited_names else "none") +
                " | Source morph coord: " +
                (", ".join(source_modified_names) if source_modified_names else "none") +
                " | Preserved/unchanged: " +
                (", ".join(preserved_names) if preserved_names else "none")
            )

        except (OSError,ValueError,player_morph_core.PlayerMorphError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}

        message=(
            f"Exported {Path(self.filepath).name}: "
            f"{len(edited_names)} Blender-edited object(s), "
            f"{len(result['changed'])} coord stream(s) written"
        )
        if result["skipped"]:
            message += f"; {len(result['skipped'])} template object(s) preserved"
        if max_spread > 0.001:
            self.report(
                {'WARNING'},
                message + f". UV-seam duplicate delta spread up to {max_spread:.6f}."
            )
        else:
            self.report({'INFO'},message)
        return {'FINISHED'}


class NBA_OT_player_morph_reset(bpy.types.Operator):
    bl_idname="nba_live.player_morph_reset"
    bl_label="Reset All to Base"
    bl_description="Restore every loaded morphable object to untouched base positions"
    bl_options={'REGISTER','UNDO'}

    def execute(self,context):
        objs=_morph_objects(context)
        if not objs:
            self.report({'ERROR'},"No loaded morph base objects found.")
            return {'CANCELLED'}
        try:
            for obj in objs:
                _reset_object(obj)
                if SOURCE_MORPH in obj:
                    del obj[SOURCE_MORPH]
                obj[SOURCE_HAS_COORD]=False
                obj[SOURCE_CODEC]=""
                obj[SOURCE_MORPH_PRESENT]=False
            context.scene.nba_live_player_morph_source=""
            context.scene.nba_live_player_morph_last_export=""
            _show_single(context)
        except player_morph_core.PlayerMorphError as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        self.report({'INFO'},f"Restored {len(objs)} object(s) to base.")
        return {'FINISHED'}


class NBA_OT_player_morph_load_batch(bpy.types.Operator,ImportHelper):
    bl_idname="nba_live.player_morph_load_batch"
    bl_label="Load Multiple Morph EBOs"
    bl_description="Select several morph EBOs; create independent editable objects for each source file"
    bl_options={'REGISTER','UNDO'}
    filename_ext=".ebo"
    filter_glob:StringProperty(default="*.ebo",options={'HIDDEN'})
    files:CollectionProperty(type=bpy.types.OperatorFileListElement)
    directory:StringProperty(subtype='DIR_PATH')

    def execute(self,context):
        base_path=context.scene.nba_live_player_morph_base
        if not base_path:
            self.report({'ERROR'},"Load Base EBO first.")
            return {'CANCELLED'}
        paths=[Path(self.directory,item.name).resolve() for item in self.files]
        if not paths and self.filepath:
            paths=[Path(self.filepath).resolve()]
        paths=list(dict.fromkeys(paths))
        if not paths:
            self.report({'ERROR'},"Select at least one morph EBO.")
            return {'CANCELLED'}

        try:
            displays=player_morph_core.load_all_base_geometry(base_path)
            # Decode everything before removing any previously loaded batch.
            prepared=[]
            for path in paths:
                data=path.read_bytes()
                if data[:4]!=b"EBO\0":
                    raise player_morph_core.PlayerMorphError(f"{path.name}: not an EBO file.")
                entries=[]
                for display in displays:
                    base=display.morph_base
                    if base is None:
                        continue
                    delta,info=player_morph_core.decode_morph_geometry(
                        data,display.geometry_name,base.logical_vertex_count
                    )
                    if delta is not None:
                        positions=player_morph_core.morphed_render_positions(base,delta)
                        if len(positions)!=len(display.positions):
                            raise player_morph_core.PlayerMorphError(
                                f"{path.name}/{display.geometry_name}: rendered vertex count changed."
                            )
                        entries.append((display,positions,info))
                prepared.append((path,entries))

            root=context.scene.collection.children.get(BATCH_ROOT)
            if root is None:
                root=bpy.data.collections.new(BATCH_ROOT)
                context.scene.collection.children.link(root)
            _clear_batch(context)

            for path,entries in prepared:
                col=bpy.data.collections.new(path.name)
                root.children.link(col)
                col[BATCH_SOURCE]=str(path)
                for display,positions,info in entries:
                    obj=_create_object(display,col,base_path)
                    obj[MARKER]=False  # Keep the single-file workflow independent.
                    obj[BATCH_MARKER]=True
                    obj[SOURCE_MORPH]=str(path)
                    obj[SOURCE_HAS_COORD]=True
                    obj[SOURCE_CODEC]=str(info["codec"])
                    obj[SOURCE_MORPH_PRESENT]=True
                    for vertex,position in zip(obj.data.vertices,positions):
                        vertex.co=_game_to_blender(position)
                    obj.data.update()
                    _write_loaded_morph_attribute(obj.data)
            _show_batch(context,str(prepared[0][0]))
        except (OSError,ValueError,player_morph_core.PlayerMorphError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}

        count=sum(len(entries) for _path,entries in prepared)
        no_coords=sum(not entries for _path,entries in prepared)
        message=f"Loaded {len(prepared)} morph EBO(s), {count} editable Geometry object(s)."
        if no_coords:
            self.report({'WARNING'},message+f" {no_coords} file(s) have no supported coord targets.")
        else:
            self.report({'INFO'},message)
        return {'FINISHED'}


class NBA_OT_player_morph_select_batch(bpy.types.Operator):
    bl_idname="nba_live.player_morph_select_batch"
    bl_label="Show Morph File"
    bl_description="Show this morph file's objects and hide the other imported morphs"
    bl_options={'REGISTER','UNDO'}
    source:StringProperty()

    def execute(self,context):
        if not any(col.get(BATCH_SOURCE)==self.source for col in _batch_collections(context)):
            self.report({'ERROR'},"Morph file is no longer loaded.")
            return {'CANCELLED'}
        _show_batch(context,self.source)
        return {'FINISHED'}


class NBA_OT_player_morph_show_single(bpy.types.Operator):
    bl_idname="nba_live.player_morph_show_single"
    bl_label="Show Base / Single Morph"
    bl_description="Show the base or single-file morph and hide all batch body morphs"
    bl_options={'REGISTER','UNDO'}

    def execute(self,context):
        _show_single(context)
        return {'FINISHED'}


class NBA_OT_player_morph_export_batch(bpy.types.Operator,ImportHelper):
    bl_idname="nba_live.player_morph_export_batch"
    bl_label="Export Multiple Morph EBOs"
    bl_description="Write one EBO per source file into an output folder, preserving unrelated source data"
    bl_options={'REGISTER'}
    filter_glob:StringProperty(default="*",options={'HIDDEN'})
    directory:StringProperty(subtype='DIR_PATH')

    def invoke(self,context,event):
        collections=_batch_collections(context)
        if collections:
            self.directory=str(Path(collections[0][BATCH_SOURCE]).parent/"edited")
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self,context):
        collections=_batch_collections(context)
        if not collections:
            self.report({'ERROR'},"Load multiple Morph EBOs first.")
            return {'CANCELLED'}
        destination=Path(self.directory).resolve()
        if not self.directory:
            self.report({'ERROR'},"Choose an output folder.")
            return {'CANCELLED'}

        try:
            base_path=context.scene.nba_live_player_morph_base
            if not base_path:
                raise player_morph_core.PlayerMorphError("Base EBO path is missing.")
            bases={b.geometry_name:b for b in player_morph_core.load_morphable_bases(base_path)}
            jobs=[]
            seen=set()
            max_spread=0.0
            for col in collections:
                source=Path(col[BATCH_SOURCE]).resolve()
                output=destination/source.name
                if output==source:
                    raise player_morph_core.PlayerMorphError(
                        f"Output would overwrite {source.name}. Choose a different folder."
                    )
                if output in seen:
                    raise player_morph_core.PlayerMorphError(
                        f"Two source files are named {source.name}; use distinct filenames."
                    )
                seen.add(output)
                deltas,spread=_batch_deltas(col,bases)
                max_spread=max(max_spread,spread)
                jobs.append((source,output,deltas))

            destination.mkdir(parents=True,exist_ok=True)
            # Build and verify every file before replacing any prior batch outputs.
            with tempfile.TemporaryDirectory(prefix=".morph_stage_",dir=destination) as temp:
                results=[]
                for source,output,deltas in jobs:
                    stage=Path(temp)/output.name
                    result=player_morph_core.export_multi_morph(source,stage,deltas)
                    results.append((stage,output,result))
                for stage,output,_result in results:
                    os.replace(stage,output)
        except (OSError,ValueError,player_morph_core.PlayerMorphError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}

        changed=sum(len(result["changed"]) for _stage,_out,result in results)
        context.scene.nba_live_player_morph_last_export=(
            f"Batch: {len(results)} EBO(s), {changed} edited coord stream(s) -> {destination}"
        )
        message=f"Exported {len(results)} EBO(s), {changed} edited coord stream(s)."
        if max_spread>0.001:
            self.report({'WARNING'},message+f" UV-seam delta spread up to {max_spread:.6f}.")
        else:
            self.report({'INFO'},message)
        return {'FINISHED'}


class NBA_PT_player_morph(bpy.types.Panel):
    bl_label="Player / Coach Morph EBO"
    bl_options = {'DEFAULT_CLOSED'}
    bl_idname="NBA_PT_player_morph"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='NBA Live'

    def draw(self,context):
        layout=self.layout
        objs=_morph_objects(context)

        base=layout.box()
        base.label(text="Base Model")
        base.operator(NBA_OT_player_morph_load_base.bl_idname,icon='FILE_FOLDER')
        if objs:
            base.operator(NBA_OT_player_morph_export_base.bl_idname,icon='EXPORT')
            morphable=sum(1 for o in objs if bool(o.get(MORPH_MAPPING,False)))
            base.label(text=f"Geometry: {len(objs)} total / {morphable} mapped")
            for obj in objs[:14]:
                if bool(obj.get(MORPH_MAPPING,False)):
                    detail=f"{obj.get(LOGICAL_PROP,'?')} logical"
                else:
                    detail="visual/base only"
                base.label(
                    text=f"{obj.name}: {len(obj.data.vertices)} rendered / {detail}"
                )
            if len(objs)>14:
                base.label(text=f"... +{len(objs)-14} more")


        morph=layout.box()
        morph.label(text="Morph")
        morph.operator(NBA_OT_player_morph_load_morph.bl_idname,icon='SHAPEKEY_DATA')
        morph.operator(NBA_OT_player_morph_reset.bl_idname)

        source=context.scene.nba_live_player_morph_source
        if source:
            morph.label(text=Path(source).name)
            morph.operator(NBA_OT_player_morph_export.bl_idname,icon='EXPORT')

            contents=layout.box()
            contents.label(text="Source Morph Contents")
            for obj in objs:
                contents.label(text=f"{obj.name}: {_source_morph_status(obj)}")

            edits=layout.box()
            edits.label(text="Current Blender Edits")
            for obj in objs:
                edits.label(text=f"{obj.name}: {_object_edit_status(obj)}")

        batch=layout.box()
        batch.label(text="Multiple Morph EBOs")
        batch.operator(NBA_OT_player_morph_load_batch.bl_idname,icon='FILE_FOLDER')
        groups=_batch_collections(context)
        if groups:
            batch.label(text=f"{len(groups)} source files; click to show one:")
            batch.operator(NBA_OT_player_morph_show_single.bl_idname,text="Show Base / Single Morph")
            active=context.scene.nba_live_player_morph_batch_active
            for col in groups:
                source=col[BATCH_SOURCE]
                row=batch.row()
                op=row.operator(
                    NBA_OT_player_morph_select_batch.bl_idname,
                    text=f"{Path(source).name} ({len(_batch_objects(col))} editable)",
                    depress=(source==active),
                )
                op.source=source
                if source==active:
                    for obj in _batch_objects(col):
                        batch.label(text=f"  {obj.get(GEOMETRY_PROP,obj.name)}: {_object_edit_status(obj)}")
            batch.operator(NBA_OT_player_morph_export_batch.bl_idname,icon='EXPORT')

        export_summary=getattr(context.scene,"nba_live_player_morph_last_export","")
        if export_summary:
            summary=layout.box()
            summary.label(text="Last Export")
            for section in export_summary.split(" | "):
                summary.label(text=section)

        edit=layout.box()
        edit.label(text="Direct vertex editing")
        edit.label(text="MODIFIED = source morph changes this Geometry.")
        edit.label(text="EDITED = Blender differs from loaded morph state.")
        edit.label(text="Keep topology and vertex order unchanged.")


CLASSES=(
    NBA_OT_player_morph_load_base,
    NBA_OT_player_morph_export_base,
    NBA_OT_player_morph_load_morph,
    NBA_OT_player_morph_export,
    NBA_OT_player_morph_reset,
    NBA_OT_player_morph_load_batch,
    NBA_OT_player_morph_select_batch,
    NBA_OT_player_morph_show_single,
    NBA_OT_player_morph_export_batch,
    NBA_PT_player_morph,
)


def register():
    bpy.types.Scene.nba_live_player_morph_base=StringProperty(
        name="Player Morph Base EBO",subtype='FILE_PATH',default=""
    )
    bpy.types.Scene.nba_live_player_morph_source=StringProperty(
        name="Player Morph EBO",subtype='FILE_PATH',default=""
    )
    bpy.types.Scene.nba_live_player_morph_last_export=StringProperty(
        name="Player Morph Last Export",default=""
    )
    bpy.types.Scene.nba_live_player_morph_batch_active=StringProperty(
        name="Player Morph Batch Active Source",default=""
    )
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    for name in (
        "nba_live_player_morph_base",
        "nba_live_player_morph_source",
        "nba_live_player_morph_last_export",
        "nba_live_player_morph_batch_active",
    ):
        if hasattr(bpy.types.Scene,name):
            delattr(bpy.types.Scene,name)
