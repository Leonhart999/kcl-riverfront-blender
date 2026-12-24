# Temple / Essex Street · R259b

The Blender scene is a visual interpretation based on the R258 flight model. Building footprints and lantern locations come from the scene. New roof profiles are design decisions and have not been surveyed on site.

## Geometry

Six hip roofs rise to fit the original skylight footprints. These are 428744489 (Temple Brew House), 244884785 (The Edgar Wallace), 244884787, 244884789, 244884782 and 244884783. Existing mansards remain. Slate has metre-based UVs aligned with the slope. Tiles use surface maps. Hips, verges, gutters, kerbs, glazing and open chimney pots have mesh geometry.

The revision removes the R259 overlay of repeated standing seams and rectangular sheet joints. Existing building details outside that overlay are retained. The texture masks for dampness and mineral grains are procedural. UVs are anchored in the building meshes to prevent sliding.

## Texture sources

The 18 raster maps for this revision are packed into the Blender file. Each set contains base colour, roughness and OpenGL normals. Assets are from [Poly Haven](https://polyhaven.com/license) under CC0. Their colours and reflectance have been adjusted for the model.

- [roof_slates_03](https://polyhaven.com/a/roof_slates_03) — Pitched slate in two gauges
- [asphalt_03](https://polyhaven.com/a/asphalt_03) — Mineral finish on flat decks
- [concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) — Weathered coping and graphite-grey roofs
- [metal_plate_02](https://polyhaven.com/a/metal_plate_02) — Lead and zinc details
- [brick_4](https://polyhaven.com/a/brick_4) — Red stock brick
- [brick_wall_02](https://polyhaven.com/a/brick_wall_02) — Buff and soot-darkened brick

## Render and edit

Run in this folder with Blender 4.3.2, Shapely for Blender Python, FFmpeg and NumPy. The build expects the local project tree and the R258 master. Set KCL_SHAPELY if the local Python dependencies move. The packed scene is ready to open without the build step. For the shot ranges use 151–300 and 451–562 at 30 fps.

```powershell
blender -b --disable-autoexec ../../versions/KCL_Riverfront_dotR258_RoofFlights.blend --python-exit-code 1 -P build_b.py
$scene = '../../versions/KCL_Riverfront_dotR259b_Temple.blend'
blender -b --disable-autoexec $scene --python-exit-code 1 -P render_b.py -- --full
blender -b --disable-autoexec $scene --python-exit-code 1 -P render_b.py -- --anim
blender -b --disable-autoexec $scene --python-exit-code 1 -P next_b.py -- --anim
python -X utf8 edit_b.py
python -X utf8 edit_b.py --assemble
```

Video previews use 1280 × 720 at 30 fps with nine samples, reduced bounces, no motion blur and no volume layer. The full stills use 1920 × 1080 and up to 32 samples with motion blur. The edit replaces frames [450, 712) of the original minute with two shots. Other footage, title timings and soundtrack come from After Rain.

