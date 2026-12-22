v01   /   LBX1000 experimental nozzle

All dimensions in mm. Edit tube.json for the test tube. +X points toward its
stud, Y runs across the tube, and +Z follows blower air in the nozzle. In the
rim gauge, +Z runs from the lip back along the tube. Use a new revision folder
and update the paths before saving a physical revision.

From the library root with .venv active (numpy, trimesh, manifold3d, shapely,
Pillow), run in this order:

python "EGO LBX1000 Nozzle/Source/build.py"
python "EGO LBX1000 Nozzle/Source/check_fit.py"
python "EGO LBX1000 Nozzle/Source/package_prints.py" --slice

build.py exports one STL per design. check_fit.py reads those exports and tests
the nominal oval tube and stud, pin shank, gauge marks and air passages. It is
a geometric interference check. An irregular tube, printed tolerance, flex,
hardware beyond the shank and airflow require separate evaluation.

package_prints.py reuses H2D settings and XML structure from the library's
Shark v03 project. Its optional offline check uses the installed Bambu Studio
CLI with temporary profiles. No printer connection or G-code is required to
open the resulting projects. The JSON reports identify the files by SHA-256.

For the illustrations, use Mitsuba 3.9.1 (scalar_rgb, drjit 1.5.0) in addition
to the packages above. The compositor uses macOS Avenir Next. Both scripts
share a temporary image folder. The independent print-at-scale guide uses
ReportLab. Recheck layout, labels and arrow positions after geometry changes.

python "EGO LBX1000 Nozzle/Source/render.py" --width 1620 --spp 84
python "EGO LBX1000 Nozzle/Source/preview.py"
python "EGO LBX1000 Nozzle/Source/paper_guide.py"
