"""Re-export any manual edits saved in blender/technovation_centre.blend straight to exports/technovation_centre.glb."""
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
GLB_OUT = ROOT / "exports" / "technovation_centre.glb"

bpy.ops.export_scene.gltf(
    filepath=str(GLB_OUT),
    export_format='GLB',
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_lights=False,
    export_cameras=False,
    export_yup=True,
)
print(f"[✓] Exported updated VR model -> {GLB_OUT} ({GLB_OUT.stat().st_size / (1024*1024):.2f} MB)")

