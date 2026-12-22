"""Build one upright H2D project per revision STL. Optional --slice checks it offline.

Run with the library .venv (numpy, trimesh and Pillow). Only the Shark project's
printer settings, XML packaging and plate layout are reused. No printer connection.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import uuid
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image, ImageDraw
import trimesh

ROOT = Path(__file__).resolve().parents[1]
REVISION = ROOT / "Revisions/v01-venturi"
TEMPLATE = ROOT.parent / (
    "Shark Accessory Mount/Revisions/v03-clear-petg-right/"
    "Shark_Accessory_Mount_v03_One_Piece_Clear_PETG_Right_TEST_FIT.3mf")
BAMBU = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
ET.register_namespace("", CORE[1:-1])


def thumbnail(mesh):
    """Orthographic thumbnail from the input facets. Color is illustrative."""
    size = 1536
    eye = np.array([1., -1.55, 1.15])
    eye /= np.linalg.norm(eye)
    right = np.cross([0, 0, 1], eye)
    right /= np.linalg.norm(right)
    projected = mesh.vertices @ np.column_stack([right, np.cross(right, eye), eye])
    xy = projected[:, :2]
    xy -= (xy.max(0) + xy.min(0)) / 2
    xy *= .88 * size / np.ptp(xy, axis=0).max()
    xy += size / 2
    faces = mesh.faces
    front = np.flatnonzero(mesh.face_normals @ eye > 0)
    order = front[np.argsort(projected[faces[front], 2].mean(axis=1))]
    brightness = .42 + .46 * np.maximum(0, mesh.face_normals @ [-.38, -.61, .69])
    brightness += .14 * np.maximum(0, mesh.face_normals @ [.92, .25, .29])
    colors = np.clip(brightness[:, None] * [175, 210, 222], 0, 255).astype(int)
    im = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(im)
    for idx in order:
        draw.polygon(xy[faces[idx]].ravel().tolist(), fill=tuple(colors[idx].tolist()))
    return im


def packaged(stl):
    mesh = trimesh.load_mesh(stl)
    if not mesh.is_volume or mesh.body_count != 1:
        raise ValueError(f"{stl.name} must be one closed solid with consistent winding")
    if abs(mesh.bounds[0, 2]) > .001 or np.any(mesh.extents > [290, 300, 325]):
        raise ValueError(f"Unexpected build coordinates or size for {stl.name}")
    name = stl.stem
    with ZipFile(TEMPLATE) as z:
        entries = {n: z.read(n) for n in ("[Content_Types].xml", "_rels/.rels")}
        settings = json.loads(z.read("Metadata/project_settings.config"))
        config = ET.fromstring(z.read("Metadata/model_settings.config"))
    settings.update(wall_loops="4", layer_height="0.2", initial_layer_print_height="0.2",
                    brim_type="outer_only", brim_width="3", enable_support="0",
                    enable_prime_tower="0")
    assert settings["printer_model"] == "Bambu Lab H2D"
    assert settings["filament_map"] == ["2"] and settings["filament_ids"] == ["GFG01"]
    assert settings["filament_colour"] == ["#FFFFFF00"]
    entries["Metadata/project_settings.config"] = json.dumps(settings, indent=2).encode()
    for item in config.findall(".//metadata[@key='name']"):
        item.set("value", name)
    config.find("plate/metadata[@key='plater_name']").set("value", name)
    assert config.find("plate/metadata[@key='filament_maps']").get("value") == "2"
    config.find("object/part").set("uuid", str(uuid.uuid5(uuid.NAMESPACE_URL, stl.name)))
    for item in config.findall(".//*[@face_count]"):
        item.set("face_count", str(len(mesh.faces)))
    entries["Metadata/model_settings.config"] = ET.tostring(config, encoding="utf-8", xml_declaration=True)
    model = ET.Element(CORE+"model", unit="millimeter")
    metadata = {"Application": "BambuStudio-02.08.02.61", "BambuStudio:3mfVersion": "1",
                "CreationDate": "2026-12-22", "Title": name, "Origin": "original",
                "Description": "LBX1000 experimental nozzle. Unverified static fit prototype. "
                               "Remove the battery for fit checks. Not approved for powered use.",
                "ProfileTitle": "H2D clear PETG, right nozzle | 0.20 mm | 4 walls | outer brim"}
    for key, value in metadata.items():
        ET.SubElement(model, CORE+"metadata", name=key).text = value
    resources = ET.SubElement(model, CORE+"resources")
    obj = ET.SubElement(resources, CORE+"object", id="1", type="model", name=name)
    body = ET.SubElement(obj, CORE+"mesh")
    verts = ET.SubElement(body, CORE+"vertices")
    for x, y, z in mesh.vertices:
        ET.SubElement(verts, CORE+"vertex", x=f"{x:.10g}", y=f"{y:.10g}", z=f"{z:.10g}")
    faces = ET.SubElement(body, CORE+"triangles")
    for a, b, c in mesh.faces:
        ET.SubElement(faces, CORE+"triangle", v1=str(a), v2=str(b), v3=str(c))
    x, y = np.array([175., 160.]) - mesh.bounds.mean(0)[:2]
    build = ET.SubElement(model, CORE+"build")
    ET.SubElement(build, CORE+"item", objectid="1", printable="1",
                  transform=f"1 0 0 0 1 0 0 0 1 {x:.10g} {y:.10g} {-mesh.bounds[0,2]:.10g}")
    entries["3D/3dmodel.model"] = ET.tostring(model, encoding="utf-8", xml_declaration=True)
    picture = thumbnail(mesh)
    for path in ("Metadata/plate_1.png", "Metadata/plate_no_light_1.png",
                 "Metadata/plate_1_small.png", "Auxiliaries/.thumbnails/thumbnail_3mf.png"):
        side = 128 if "small" in path else 512
        buffer = io.BytesIO()
        picture.resize((side, side), Image.Resampling.LANCZOS).save(buffer, "PNG")
        entries[path] = buffer.getvalue()
    project = stl.with_suffix(".3mf")
    with ZipFile(project, "w", ZIP_DEFLATED) as out:
        for path, data in entries.items():
            out.writestr(path, data)
    with ZipFile(project) as out:
        assert out.testzip() is None
    print(f"Packaged {project.name}", flush=True)
    return project


def check(project, bambu):
    with tempfile.TemporaryDirectory(prefix="lbx1000-") as tmp:
        target = Path(tmp)
        command = [bambu, "--datadir", str(target/"profile"), "--debug", "1",
                   "--arrange", "0", "--orient", "0", "--slice", "1",
                   "--export-3mf", "sliced.3mf", "--outputdir", str(target), str(project)]
        proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode:
            raise RuntimeError(proc.stdout.decode(errors="replace")[-3000:])
        result = json.loads((target/"result.json").read_text())
        assert result["return_code"] == 0 and result["wall_loops"] == 4
        assert abs(result["layer_height"] - .2) < 1e-5
        plate, = result["sliced_plates"]
        filament, = plate["filaments"]
        assert filament["filament_id"] == "GFG01" and len(plate["objects"]) == 1
        with ZipFile(target/"sliced.3mf") as z:
            info = ET.fromstring(z.read("Metadata/slice_info.config"))
            nozzle, = info.findall("plate/nozzle")
            assert nozzle.get("extruder_id") == "2"
            assert info.find("plate/filament").get("type") == "PETG"
            assert info.find("plate/metadata[@key='outside']").get("value") == "false"
            gc = z.read(next(n for n in z.namelist() if n.endswith(".gcode")))
            assert b"; FEATURE: Support" not in gc
        version = info.find("header/header_item[@key='X-BBL-Client-Version']")
        report = dict(project=project.name, sha256=hashlib.sha256(project.read_bytes()).hexdigest(),
                      slicer_version=version.get("value"), printer="Bambu Lab H2D",
                      material="Bambu PETG Translucent, clear", nozzle="right / 2",
                      layer_height_mm=.2, walls=4, outer_brim_mm=3, support_toolpaths=False,
                      seconds=round(plate["total_predication"]), grams=round(filament["total_used_g"], 2),
                      warnings=plate["warning_message"], status="Offline slice only. Static fit unverified.")
        dest = project.parent/"Validation"
        dest.mkdir(exist_ok=True)
        (dest/(project.stem+"_slice.json")).write_text(json.dumps(report, indent=2)+"\n")
        print(json.dumps(report), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", type=Path, default=REVISION)
    parser.add_argument("--bambu", default=BAMBU)
    parser.add_argument("--slice", action="store_true")
    args = parser.parse_args()
    files = sorted(args.revision.resolve().glob("*.stl"))
    if not files:
        parser.error("No STL files in revision directory")
    for file in files:
        output = packaged(file)
        if args.slice:
            check(output, args.bambu)
