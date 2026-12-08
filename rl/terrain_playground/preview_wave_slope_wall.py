"""Preview the standalone wave-slope-wall terrain inside Isaac Sim."""

from __future__ import annotations

import argparse
import os
import sys

from isaaclab.app import AppLauncher


parser = argparse.ArgumentParser(description="Preview a custom mixed terrain in Isaac Sim.")
parser.add_argument("--rows", type=int, default=8, help="Number of terrain rows.")
parser.add_argument("--cols", type=int, default=8, help="Number of terrain columns.")
parser.add_argument("--spacing", type=float, default=12.0, help="Spacing between terrain origins.")
AppLauncher.add_app_launcher_args(parser)
args_cli = parser.parse_args()

app_launcher = AppLauncher(args_cli)
simulation_app = app_launcher.app


PLAYGROUND_DIR = os.path.dirname(os.path.abspath(__file__))
if PLAYGROUND_DIR not in sys.path:
    sys.path.append(PLAYGROUND_DIR)

import isaaclab.sim as sim_utils
import isaaclab.terrains as terrain_gen
from isaaclab.sim import SimulationCfg, SimulationContext
from isaaclab.terrains.terrain_importer import TerrainImporter

from custom_terrains.wave_slope_wall_config import WAVE_SLOPE_WALL_TERRAINS_CFG


def main():
    sim = SimulationContext(SimulationCfg())
    sim.set_camera_view(eye=(18.0, 18.0, 14.0), target=(0.0, 0.0, 0.0))

    light_cfg = sim_utils.DistantLightCfg(intensity=3000.0, color=(0.95, 0.92, 0.85))
    light_cfg.func("/World/Light", light_cfg)
    sky_cfg = sim_utils.DomeLightCfg(intensity=1200.0, color=(0.75, 0.80, 0.90))
    sky_cfg.func("/World/SkyLight", sky_cfg)

    terrain_cfg = terrain_gen.TerrainImporterCfg(
        prim_path="/World/ground",
        terrain_type="generator",
        num_envs=args_cli.rows * args_cli.cols,
        env_spacing=args_cli.spacing,
        max_init_terrain_level=None,
        terrain_generator=WAVE_SLOPE_WALL_TERRAINS_CFG.replace(
            num_rows=args_cli.rows,
            num_cols=args_cli.cols,
            curriculum=False,
            color_scheme="height",
        ),
        debug_vis=False,
    )
    _ = TerrainImporter(terrain_cfg)

    sim.reset()

    while simulation_app.is_running():
        if sim.is_stopped():
            break
        sim.step()


if __name__ == "__main__":
    main()
    simulation_app.close()
