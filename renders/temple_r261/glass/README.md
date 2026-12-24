# R261 Golden · Reflective glass

[Interactive inspection](compare.html) · [Saved blend](../../../versions/KCL_Riverfront_dotR261_Golden_Glass.blend)

This is a lighting and glass variant of R261 Golden. Camera animation, geometry, sun, HDRI, clouds and compositor grading are unchanged. The upper tracery backing of the principal window now uses a separate recessed glazing material. No other arch, opening or stone mesh was changed.

A Fresnel-weighted glossy surface traces the scene over the existing chamber interiors and coloured glass. Stable UV or diamond-cell variation changes polish and surface orientation. To help read darker vertical glass from the high camera, the camera also sees a small directional contribution from the same HDR panorama. This is a look-development approximation with a boosted Fresnel curve. The skylights use the traced reflection and retain dust roughness. The rose has a lower reflection weight. The two stills demonstrate individual frames only.

The original Goldens are in the adjacent golden folder. The new final renders are [5.0 seconds](final/R261_Glass_5.0s.png) and [8.7 seconds](final/R261_Glass_8.7s.png). In the comparison page, keys 1–3 show the original, comparison and new glass. Z toggles a closer view. The early proof folder contains the first low-sample study. The final blend was made with glass.py using the original Golden blend as input. The script guards against replacing the saved blend. Blender used the RTX 4090 Laptop in OptiX and idle process priority, four CPU worker threads, fixed 32 samples and OIDN. Run verify.py from this folder with Python, Pillow, Playwright and Edge to check the images and comparison controls.
