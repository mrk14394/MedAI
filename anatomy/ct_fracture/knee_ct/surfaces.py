"""Export reviewed label maps as physical meshes and local AR assets."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import SimpleITK as sitk
from skimage.measure import marching_cubes
import trimesh


COLORS = [(224, 189, 140, 255), (107, 183, 173, 255), (212, 129, 108, 255), (152, 166, 217, 255)]


def load_labels(ct, path):
    labels = sitk.ReadImage(str(path))
    if (
        labels.GetDimension() != 3 or labels.GetNumberOfComponentsPerPixel() != 1
        or labels.GetSize() != ct.GetSize()
        or not np.allclose(labels.GetOrigin(), ct.GetOrigin(), atol=0.001, rtol=0)
        or not np.allclose(labels.GetSpacing(), ct.GetSpacing(), atol=0.0001, rtol=0)
        or not np.allclose(labels.GetDirection(), ct.GetDirection(), atol=0.0001, rtol=0)
    ):
        raise ValueError("Export a label map on the exact CT grid, including spacing, direction, and origin.")
    array = sitk.GetArrayFromImage(labels)
    if array.dtype.kind not in "ui" or array.min() < 0 or not np.any(array):
        raise ValueError("Labels must be nonnegative integers with at least one foreground label.")
    return array


def export_meshes(ct, labels, output, *, make_usdz):
    scene = trimesh.Scene()
    meshes = []
    report = []
    direction = np.asarray(ct.GetDirection()).reshape(3, 3)
    ids = np.unique(labels[labels > 0])
    if len(ids) > 64:
        raise ValueError("Expected an integer label map with one ID per fragment, up to 64.")
    for index, label in enumerate(ids):
        mask = labels == label
        if any(np.any(np.take(mask, [0, -1], axis=axis)) for axis in range(3)):
            raise ValueError(f"Label {label} touches the CT boundary. Review coverage before exporting a closed mesh.")
        vertices_zyx, faces, _, _ = marching_cubes(mask.astype(np.uint8), level=0.5, allow_degenerate=False)
        xyz = vertices_zyx[:, ::-1] * np.asarray(ct.GetSpacing())
        lps = xyz @ direction.T + np.asarray(ct.GetOrigin())
        mesh = trimesh.Trimesh(vertices=lps, faces=faces, process=False)
        mesh.fix_normals(multibody=True)
        if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
            raise ValueError(f"Label {label} could not be exported as a closed, consistently oriented surface.")
        meshes.append((str(label), mesh))
        report.append({
            "label": int(label), "triangles": len(mesh.faces),
            "bounds_lps_mm": mesh.bounds.tolist(),
            "connected_components": int(len(mesh.split(only_watertight=False))),
        })
    combined = trimesh.util.concatenate([mesh for _, mesh in meshes])
    origin = combined.bounds[0]
    combined.apply_translation(-origin)
    combined.export(output / "fracture-print-mm.stl")
    for index, (label, mesh) in enumerate(meshes):
        printable = mesh.copy()
        printable.apply_translation(-origin)
        printable.export(output / f"fragment-{label}-mm.stl")
        # LPS to right-handed glTF axes (right, superior, posterior), in meters.
        ar = mesh.copy()
        ar.vertices = ar.vertices[:, (0, 2, 1)] * (-0.001, 0.001, 0.001)
        ar.visual = trimesh.visual.ColorVisuals(ar, vertex_colors=COLORS[index % len(COLORS)])
        scene.add_geometry(ar, node_name=f"fragment-{label}", geom_name=f"fragment-{label}")
    center = scene.bounds.mean(axis=0)
    center[1] = scene.bounds[0, 1]
    scene.apply_translation(-center)
    (output / "fracture-ar.glb").write_bytes(scene.export(file_type="glb"))
    if make_usdz:
        export_usdz(scene, output / "fracture-ar.usdz")
    return {
        "labels": report,
        "print_units": "millimeter",
        "print_origin_lps_mm": origin.tolist(),
        "print_extents_mm": combined.extents.tolist(),
        "ar_units": "meter",
        "ar_origin_right_superior_posterior_m": center.tolist(),
        "ios_usdz": make_usdz,
    }


def export_usdz(scene, path):
    from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdUtils

    with TemporaryDirectory(dir=path.parent) as temp:
        source = str(Path(temp) / "fracture.usdc")
        stage = Usd.Stage.CreateNew(source)
        UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
        UsdGeom.SetStageMetersPerUnit(stage, 1)
        root = UsdGeom.Xform.Define(stage, "/Fracture")
        stage.SetDefaultPrim(root.GetPrim())
        for index, mesh in enumerate(scene.dump()):
            obj = UsdGeom.Mesh.Define(stage, f"/Fracture/Fragment_{index}")
            obj.CreatePointsAttr(mesh.vertices.tolist())
            obj.CreateFaceVertexCountsAttr([3] * len(mesh.faces))
            obj.CreateFaceVertexIndicesAttr(mesh.faces.ravel().tolist())
            obj.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
            material = UsdShade.Material.Define(stage, f"/Fracture/Material_{index}")
            shader = UsdShade.Shader.Define(stage, f"/Fracture/Material_{index}/Surface")
            shader.CreateIdAttr("UsdPreviewSurface")
            rgb = tuple(channel / 255 for channel in COLORS[index % len(COLORS)][:3])
            shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
            shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.8)
            material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
            UsdShade.MaterialBindingAPI.Apply(obj.GetPrim()).Bind(material)
        stage.GetRootLayer().Save()
        if not UsdUtils.CreateNewARKitUsdzPackage(Sdf.AssetPath(source), str(path)):
            raise ValueError("USDZ export failed.")
