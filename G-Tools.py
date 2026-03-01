bl_info = {
    "name": "G-Tools",
    "author": "Francesco Gamba",
    "version": (0, 5),
    "blender": (5, 0, 0),
    "location": "View3D > Sidebar > G-Tools",
    "description": "A collection of game dev tools for blender. - Additive multi-slot vertex color management with non-destructive master merging.",
    "warning": "",
    "doc_url": "",
    "category": "Mesh",
}

import bpy
import bmesh

class MESH_OT_assign_layer_generic(bpy.types.Operator):
    """Assign color to a specific layer based on UI input"""
    bl_idname = "mesh.assign_layer_generic"
    bl_label = "Apply"
    bl_options = {'REGISTER', 'UNDO'}

    slot_index: bpy.props.IntProperty()

    def execute(self, context):
        obj = context.edit_object
        if not obj or obj.type != 'MESH':
            self.report({'WARNING'}, "Active object must be a Mesh in Edit Mode")
            return {'CANCELLED'}

        scene = context.scene
        attr_name = getattr(scene, f"layer_name_{self.slot_index}")
        target_color = getattr(scene, f"layer_color_{self.slot_index}")

        me = obj.data
        bm = bmesh.from_edit_mesh(me)
        
        color_layer = bm.loops.layers.color.get(attr_name)
        if not color_layer:
            color_layer = bm.loops.layers.color.new(attr_name)
            for face in bm.faces:
                for loop in face.loops:
                    loop[color_layer] = (0.0, 0.0, 0.0, 0.0)

        for face in bm.faces:
            if face.select:
                for loop in face.loops:
                    loop[color_layer] = target_color

        bmesh.update_edit_mesh(me)
        return {'FINISHED'}

class MESH_OT_clear_layer_generic(bpy.types.Operator):
    """Reset selection to Black/0 for a specific layer"""
    bl_idname = "mesh.clear_layer_generic"
    bl_label = "Clear"
    bl_options = {'REGISTER', 'UNDO'}

    slot_index: bpy.props.IntProperty()

    def execute(self, context):
        obj = context.edit_object
        if not obj: return {'CANCELLED'}
        
        scene = context.scene
        attr_name = getattr(scene, f"layer_name_{self.slot_index}")
        
        me = obj.data
        bm = bmesh.from_edit_mesh(me)
        
        color_layer = bm.loops.layers.color.get(attr_name)
        if color_layer:
            for face in bm.faces:
                if face.select:
                    for loop in face.loops:
                        loop[color_layer] = (0.0, 0.0, 0.0, 0.0)
            bmesh.update_edit_mesh(me)
        return {'FINISHED'}

class MESH_OT_select_by_layer_color(bpy.types.Operator):
    """Select faces on this layer that are not pure black"""
    bl_idname = "mesh.select_by_layer_color"
    bl_label = "Select"
    bl_options = {'REGISTER', 'UNDO'}

    slot_index: bpy.props.IntProperty()

    def execute(self, context):
        obj = context.edit_object
        scene = context.scene
        attr_name = getattr(scene, f"layer_name_{self.slot_index}")
        
        me = obj.data
        bm = bmesh.from_edit_mesh(me)
        
        color_layer = bm.loops.layers.color.get(attr_name)
        if not color_layer:
            self.report({'INFO'}, f"Layer '{attr_name}' doesn't exist.")
            return {'CANCELLED'}
            
        for face in bm.faces:
            is_colored = False
            for loop in face.loops:
                col = loop[color_layer]
                if col[0] > 0 or col[1] > 0 or col[2] > 0 or col[3] > 0:
                    is_colored = True
                    break
            face.select = is_colored

        bmesh.update_edit_mesh(me)
        return {'FINISHED'}

class MESH_OT_merge_layers(bpy.types.Operator):
    """Merge all slots into a single 'Master_Layer'"""
    bl_idname = "mesh.merge_layers"
    bl_label = "Merge to Master"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.edit_object
        if not obj: return {'CANCELLED'}
        
        me = obj.data
        bm = bmesh.from_edit_mesh(me)
        scene = context.scene
        
        master_name = "Master_Layer"
        
        old_master = bm.loops.layers.color.get(master_name)
        if old_master:
            bm.loops.layers.color.remove(old_master)
        
        master_layer = bm.loops.layers.color.new(master_name)
        
        source_layers = []
        for i in range(1, 5):
            name = getattr(scene, f"layer_name_{i}")
            layer = bm.loops.layers.color.get(name)
            if layer:
                source_layers.append(layer)

        for face in bm.faces:
            for loop in face.loops:
                r, g, b, a = 0.0, 0.0, 0.0, 0.0
                for src in source_layers:
                    col = loop[src]
                    r += col[0]
                    g += col[1]
                    b += col[2]
                    a += col[3]
                loop[master_layer] = (min(r, 1.0), min(g, 1.0), min(b, 1.0), min(a, 1.0))

        bmesh.update_edit_mesh(me)
        return {'FINISHED'}

class MESH_OT_clean_all_except_master(bpy.types.Operator):
    """Delete all color attributes except 'Master_Layer'"""
    bl_idname = "mesh.clean_all_except_master"
    bl_label = "Purge Source Layers"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != 'MESH':
            self.report({'WARNING'}, "No mesh object selected.")
            return {'CANCELLED'}
        
        master_name = "Master_Layer"
        me = obj.data

        if obj.mode == 'EDIT':
            bm = bmesh.from_edit_mesh(me)
            to_remove = [l for l in bm.loops.layers.color.keys() if l != master_name]
            for layer_name in to_remove:
                layer = bm.loops.layers.color.get(layer_name)
                bm.loops.layers.color.remove(layer)
            bmesh.update_edit_mesh(me)
        else:
            to_remove = [attr.name for attr in me.color_attributes if attr.name != master_name]
            for attr_name in to_remove:
                me.color_attributes.remove(me.color_attributes[attr_name])
            me.update()

        self.report({'INFO'}, f"Purged {len(to_remove)} layers.")
        return {'FINISHED'}

class MESH_OT_delete_master_layer(bpy.types.Operator):
    """Remove the Master_Layer attribute"""
    bl_idname = "mesh.delete_master_layer"
    bl_label = "Delete Master Layer"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.active_object
        if not obj: return {'CANCELLED'}
        
        me = obj.data
        master_name = "Master_Layer"
        
        if obj.mode == 'EDIT':
            bm = bmesh.from_edit_mesh(me)
            layer = bm.loops.layers.color.get(master_name)
            if layer:
                bm.loops.layers.color.remove(layer)
                bmesh.update_edit_mesh(me)
        else:
            attr = me.color_attributes.get(master_name)
            if attr:
                me.color_attributes.remove(attr)
                me.update()
                
        return {'FINISHED'}

class VIEW3D_PT_multi_layer_tools(bpy.types.Panel):
    bl_label = "Multi Layer vertex painting"
    bl_idname = "VIEW3D_PT_multi_layer_tools"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'G-Tools'

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        for i in range(1, 5):
            box = layout.box()
            row = box.row(align=True)
            row.prop(scene, f"layer_name_{i}", text="")
            row.prop(scene, f"layer_color_{i}", text="")
            
            sub_row = box.row(align=True)
            sub_row.operator("mesh.assign_layer_generic", text=f"Apply").slot_index = i
            sub_row.operator("mesh.select_by_layer_color", text="Select").slot_index = i
            sub_row.operator("mesh.clear_layer_generic", text="Clear").slot_index = i

        layout.separator()
        layout.label(text="Master Management:")
        layout.operator("mesh.merge_layers", text="Merge to Master")
        layout.operator("mesh.delete_master_layer", text="Delete Master")
        
        layout.separator()
        col = layout.column()
        col.scale_y = 1.2
        col.operator("mesh.clean_all_except_master", text="Purge Source Layers")
        
        # Bottom info section
        layout.separator()
        row = layout.row()
        row.alignment = 'CENTER'
        row.label(text="G-Tools | v0.5", icon='NONE')

# --- Registration ---

def register():
    bpy.utils.register_class(MESH_OT_assign_layer_generic)
    bpy.utils.register_class(MESH_OT_clear_layer_generic)
    bpy.utils.register_class(MESH_OT_select_by_layer_color)
    bpy.utils.register_class(MESH_OT_merge_layers)
    bpy.utils.register_class(MESH_OT_delete_master_layer)
    bpy.utils.register_class(MESH_OT_clean_all_except_master)
    bpy.utils.register_class(VIEW3D_PT_multi_layer_tools)
    
    defaults = {
        1: ("R - Layer 1", (1.0, 0.0, 0.0, 0.0)),
        2: ("G - Layer 2", (0.0, 1.0, 0.0, 0.0)),
        3: ("B - Layer 3", (0.0, 0.0, 1.0, 0.0)),
        4: ("A - Layer 4", (0.0, 0.0, 0.0, 1.0))
    }

    for i in range(1, 5):
        name_def, color_def = defaults[i]
        setattr(bpy.types.Scene, f"layer_name_{i}", bpy.props.StringProperty(name="Name", default=name_def))
        setattr(bpy.types.Scene, f"layer_color_{i}", bpy.props.FloatVectorProperty(name="Color", subtype='COLOR', size=4, default=color_def, min=0.0, max=1.0))

def unregister():
    bpy.utils.unregister_class(MESH_OT_assign_layer_generic)
    bpy.utils.unregister_class(MESH_OT_clear_layer_generic)
    bpy.utils.unregister_class(MESH_OT_select_by_layer_color)
    bpy.utils.unregister_class(MESH_OT_merge_layers)
    bpy.utils.unregister_class(MESH_OT_delete_master_layer)
    bpy.utils.unregister_class(MESH_OT_clean_all_except_master)
    bpy.utils.unregister_class(VIEW3D_PT_multi_layer_tools)
    for i in range(1, 5):
        delattr(bpy.types.Scene, f"layer_name_{i}")
        delattr(bpy.types.Scene, f"layer_color_{i}")

if __name__ == "__main__":
    register()