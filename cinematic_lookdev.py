"""Cinema-grade lookdev, practical lighting, and London city-life orchestrator."""

import importlib
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

m_mat = importlib.import_module("upgrades.materials_upgrade")
m_win = importlib.import_module("upgrades." + "windows_practicals_upgrade")
m_wat = importlib.import_module("upgrades.color_water_upgrade")
m_cit = importlib.import_module("upgrades." + "city_life_and_fixes")

def apply_all_cinematic_upgrades(scene):
    res_mat = m_mat.apply_material_upgrades(scene)
    res_win = m_win.apply_windows_and_practicals(scene)
    res_wat = m_wat.upgrade_thames_water_cinematic(scene)
    res_cit = m_cit.apply_city_life_and_fixes(scene)
    print(f"CINEMA_ALL_UPGRADES_OK: mat={res_mat} | win={res_win} | water={res_wat} | city={res_cit}", flush=True)
    return {"materials": res_mat, "windows_practicals": res_win, "water": res_wat, "city_life": res_cit}

def _cli_main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    save_path = None
    i = 0
    while i < len(argv):
        if argv[i] == "--save" and i + 1 < len(argv):
            save_path = Path(argv[i + 1]).resolve()
            i += 2
        else:
            i += 1
    scene = bpy.context.scene
    apply_all_cinematic_upgrades(scene)
    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        getattr(bpy.ops.wm, "save_as_mainfile")(filepath=str(save_path))
        print(f"SAVED_BLEND: {save_path}", flush=True)

if __name__ == "__main__":
    _cli_main()
