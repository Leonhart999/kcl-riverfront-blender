# R261 · After the shower

[Compare the five views](R261_compare.html) · [Scene](../../versions/KCL_Riverfront_dotR261_Courts.blend) · [Final images](final/)

The comparison page reads the two local final folders. Keys 1, 2 and 3 select R260, split and R261. Use Z for the detail view and arrow keys to move between frames.

| Time | Scene frame | Inspection |
| --- | --- | --- |
| [5.0 s](final/R261_5.0s.png) | 451 | Lapped roof slates and gallery rooflights |
| [6.0 s](final/R261_6.0s.png) | 481 | Surface drying, brick chimneys and drainage |
| [7.0 s](final/R261_7.0s.png) | 511 | Courtyard gables and planting |
| [7.8 s](final/R261_7.8s.png) | 535 | Chambers, lanterns, reflected light |
| [8.7 s](final/R261_8.7s.png) | 562 | Rose window, limestone and skyline |

## Scene notes

R260 remains the archived input. This shot retains its camera path and shift animation. R261 contains a cut opening in the front gable, recessed decorative glazing, procedural parallax chambers, selected sash geometry, shader bevels and weather masks driven by projection shelter. The near roofs have clipped, overlapping solid slates. Distant Victorian terraces, newer offices, four belfries, layered trees, lamps and bicycles are artistic additions. Their positions and details have not been surveyed. Window interiors and light sources use shader approximations. Frame statistics are in [changes.json](changes.json).

The new sky is [Qwantani Sunset (Pure Sky)](https://polyhaven.com/a/qwantani_sunset_puresky), Greg Zaal and Jarod Guest, Poly Haven, CC0. The original 2K HDR file is packed into the scene. Its sun direction is mapped to the existing key light and the bright solar disc is limited to avoid doubling the directional key. Existing volumetric cloud layers and light shafts are retained. [Earlier surface texture credits](../temple_r259/sources.md).

## Rendering

Blender 4.3.2, Cycles OptiX, RTX 4090 Laptop GPU, fixed 32 samples, 1920 × 1080, 16-bit RGB PNG, OIDN denoising and full compositor. The five deliveries used GPU path tracing with CPU denoising, seven Blender worker threads and five requested OIDN threads. They took 311.6 seconds of rendering in total. No full animation was rendered. See [checked.json](checked.json) and [final.log](final.log). The preview directory contains earlier drafts.

The current render.py script uses Windows idle CPU priority on the background job and requests five Blender threads and four OIDN threads. GPU load can still affect other graphics applications. No global priority setting or scheduled task is installed. From this folder the following commands regenerate the five PNGs and check their integrity. Existing output files with the same names are replaced.

```powershell
blender -b --disable-autoexec "../../versions/KCL_Riverfront_dotR261_Courts.blend" -t 5 --python-exit-code 1 -P render.py -- final 150 180 210 234 261
python verify.py
```

Only run build.py against the archived R260 scene when a complete regeneration of the R261 blend is desired. It overwrites the R261 scene. The final blend can be opened directly. The review folder contains smaller JPEG previews.

