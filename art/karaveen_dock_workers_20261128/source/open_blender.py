import bpy
import addon_utils
addon_utils.enable('blender_mcp',default_set=False,persistent=False)
bpy.ops.blendermcp.start_server()
print('YARD_MULE_MCP_READY',bpy.app.version_string,flush=True)
