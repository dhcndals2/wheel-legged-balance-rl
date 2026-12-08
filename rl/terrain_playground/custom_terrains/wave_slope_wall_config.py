"""Custom mixed terrain with waves, slopes, and curbs."""

from __future__ import annotations

from dataclasses import MISSING

import numpy as np
import trimesh

import isaaclab.terrains as terrain_gen
from isaaclab.terrains import FlatPatchSamplingCfg, SubTerrainBaseCfg
from isaaclab.terrains.height_field.utils import convert_height_field_to_mesh
from isaaclab.terrains.terrain_generator_cfg import TerrainGeneratorCfg
from isaaclab.utils import configclass


def _make_ground(size: tuple[float, float], terrain_height: float = 1.0) -> trimesh.Trimesh:
    pos = (0.5 * size[0], 0.5 * size[1], -terrain_height / 2.0)
    dim = (size[0], size[1], terrain_height)
    return trimesh.creation.box(dim, trimesh.transformations.translation_matrix(pos))


@configclass
class MeshCurbTerrainCfg(SubTerrainBaseCfg):
    """Terrain with configurable low curb layouts."""

    function = lambda difficulty, cfg: curb_terrain(difficulty, cfg)

    curb_height_range: tuple[float, float] = MISSING
    curb_width: float = MISSING
    curb_length_ratio: float = 0.7
    num_curbs: int = 1
    spacing: float = 1.2
    layout: str = "line"
    grid_rows: int = 3
    grid_cols: int = 3
    tile_ratio: float = 0.55
    lane_thickness_ratio: float = 0.28


def curb_terrain(difficulty: float, cfg: MeshCurbTerrainCfg) -> tuple[list[trimesh.Trimesh], np.ndarray]:
    curb_height = cfg.curb_height_range[0] + difficulty * (cfg.curb_height_range[1] - cfg.curb_height_range[0])
    terrain_height = 1.0
    center_x = 0.5 * cfg.size[0]
    center_y = 0.5 * cfg.size[1]

    meshes = [_make_ground(cfg.size, terrain_height)]

    if cfg.layout == "checker":
        cell_x = cfg.size[0] / max(cfg.grid_rows, 1)
        cell_y = cfg.size[1] / max(cfg.grid_cols, 1)
        tile_x = cell_x * cfg.tile_ratio
        tile_y = cell_y * cfg.tile_ratio
        for row in range(cfg.grid_rows):
            for col in range(cfg.grid_cols):
                if (row + col) % 2 == 0:
                    pos_x = (row + 0.5) * cell_x
                    pos_y = (col + 0.5) * cell_y
                    dim = (tile_x, tile_y, terrain_height + curb_height)
                    pos = (pos_x, pos_y, (curb_height - terrain_height) / 2.0)
                    meshes.append(trimesh.creation.box(dim, trimesh.transformations.translation_matrix(pos)))
    elif cfg.layout == "grid":
        cell_x = cfg.size[0] / max(cfg.grid_rows, 1)
        cell_y = cfg.size[1] / max(cfg.grid_cols, 1)
        lane_x = cell_x * cfg.lane_thickness_ratio
        lane_y = cell_y * cfg.lane_thickness_ratio
        for row in range(1, cfg.grid_rows):
            pos_x = row * cell_x
            dim = (lane_x, cfg.size[1] * 0.92, terrain_height + curb_height)
            pos = (pos_x, center_y, (curb_height - terrain_height) / 2.0)
            meshes.append(trimesh.creation.box(dim, trimesh.transformations.translation_matrix(pos)))
        for col in range(1, cfg.grid_cols):
            pos_y = col * cell_y
            dim = (cfg.size[0] * 0.92, lane_y, terrain_height + curb_height)
            pos = (center_x, pos_y, (curb_height - terrain_height) / 2.0)
            meshes.append(trimesh.creation.box(dim, trimesh.transformations.translation_matrix(pos)))
    else:
        count = max(cfg.num_curbs, 1)
        total_span = cfg.spacing * (count - 1)
        start_offset = -0.5 * total_span
        for idx in range(count):
            y_offset = start_offset + idx * cfg.spacing
            dim = (cfg.size[0] * cfg.curb_length_ratio, cfg.curb_width, terrain_height + curb_height)
            pos = (center_x, center_y + y_offset, (curb_height - terrain_height) / 2.0)
            meshes.append(trimesh.creation.box(dim, trimesh.transformations.translation_matrix(pos)))

    origin = np.array([center_x, center_y, curb_height], dtype=np.float32)
    return meshes, origin


@configclass
class SmoothSlopeTerrainCfg(SubTerrainBaseCfg):
    """Terrain with a smooth cosine-shaped ramp or dip profile."""

    function = lambda difficulty, cfg: smooth_slope_terrain(difficulty, cfg)

    slope_height_range: tuple[float, float] = MISSING
    border_width: float = 0.3
    horizontal_scale: float = 0.1
    vertical_scale: float = 0.005
    slope_threshold: float | None = None
    flat_center_width: float = 1.2
    axis: str = "x"
    mode: str = "dip"


def smooth_slope_terrain(difficulty: float, cfg: SmoothSlopeTerrainCfg) -> tuple[list[trimesh.Trimesh], np.ndarray]:
    height = cfg.slope_height_range[0] + difficulty * (cfg.slope_height_range[1] - cfg.slope_height_range[0])

    width_pixels = int(cfg.size[0] / cfg.horizontal_scale)
    length_pixels = int(cfg.size[1] / cfg.horizontal_scale)
    border_pixels = int(cfg.border_width / cfg.horizontal_scale)
    center_flat_pixels = max(1, int(cfg.flat_center_width / cfg.horizontal_scale))

    hf = np.zeros((width_pixels, length_pixels), dtype=np.int16)

    if cfg.axis == "y":
        axis_len = length_pixels - 2 * border_pixels
    else:
        axis_len = width_pixels - 2 * border_pixels

    coords = np.linspace(-1.0, 1.0, max(axis_len, 2))
    if cfg.mode == "dip":
        profile = -0.5 * (1.0 + np.cos(np.pi * coords))
        origin_height = -height
    else:
        profile = 0.5 * (1.0 - np.cos(np.pi * (coords + 1.0) * 0.5))
        profile = (profile - profile.min()) / max(profile.max() - profile.min(), 1e-6)
        origin_height = height * 0.5

    center_start = max(0, axis_len // 2 - center_flat_pixels // 2)
    center_end = min(axis_len, center_start + center_flat_pixels)
    if center_end > center_start:
        profile[center_start:center_end] = profile[center_start:center_end].mean()

    scaled_profile = np.round((height / cfg.vertical_scale) * profile)
    if cfg.axis == "y":
        hf[:, border_pixels : border_pixels + axis_len] = scaled_profile[None, :]
    else:
        hf[border_pixels : border_pixels + axis_len, :] = scaled_profile[:, None]

    vertices, triangles = convert_height_field_to_mesh(
        hf, cfg.horizontal_scale, cfg.vertical_scale, cfg.slope_threshold
    )
    mesh = trimesh.Trimesh(vertices=vertices, faces=triangles)
    origin = np.array([0.5 * cfg.size[0], 0.5 * cfg.size[1], origin_height], dtype=np.float32)
    return [mesh], origin

WAVE_SLOPE_WALL_TERRAINS_CFG = TerrainGeneratorCfg(
    seed=42,
    size=(10.0, 10.0),
    border_width=8.0,
    num_rows=8,
    num_cols=8,
    color_scheme="height",
    horizontal_scale=0.1,
    vertical_scale=0.005,
    slope_threshold=0.75,
    curriculum=False,
    difficulty_range=(0.1, 0.9),
    use_cache=True,
    sub_terrains={
        "flat_spawn": terrain_gen.MeshPlaneTerrainCfg(
            proportion=0.10,
            flat_patch_sampling={
                "init_pos": FlatPatchSamplingCfg(
                    num_patches=1,
                    patch_radius=0.35,
                    x_range=(-0.2, 0.2),
                    y_range=(-0.2, 0.2),
                    z_range=(-1.0, 1.0),
                    max_height_diff=0.002,
                ),
            },
        ),
        "wave": terrain_gen.HfWaveTerrainCfg(
            proportion=0.24,
            amplitude_range=(0.05, 0.16),
            num_waves=3,
            border_width=0.3,
            flat_patch_sampling={
                "init_pos": FlatPatchSamplingCfg(
                    num_patches=1,
                    patch_radius=0.12,
                    x_range=(-4.7, -4.1),
                    y_range=(-0.4, 0.4),
                    z_range=(-1.0, 1.0),
                    max_height_diff=0.01,
                ),
            },
        ),
        "smooth_dip": SmoothSlopeTerrainCfg(
            proportion=0.28,
            slope_height_range=(0.16, 0.55),
            border_width=0.4,
            horizontal_scale=0.1,
            vertical_scale=0.005,
            slope_threshold=0.75,
            flat_center_width=1.8,
            axis="x",
            mode="dip",
            flat_patch_sampling={
                "init_pos": FlatPatchSamplingCfg(
                    num_patches=1,
                    patch_radius=0.28,
                    x_range=(-4.5, -3.6),
                    y_range=(-0.3, 0.3),
                    z_range=(-1.0, 1.0),
                    max_height_diff=0.01,
                ),
            },
        ),
        "single_curb": MeshCurbTerrainCfg(
            proportion=0.12,
            curb_height_range=(0.03, 0.10),
            curb_width=0.22,
            curb_length_ratio=0.65,
            num_curbs=1,
            spacing=1.0,
            layout="line",
            flat_patch_sampling={
                "init_pos": FlatPatchSamplingCfg(
                    num_patches=1,
                    patch_radius=0.3,
                    x_range=(-1.5, -0.8),
                    y_range=(-0.6, 0.6),
                    z_range=(-1.0, 1.0),
                    max_height_diff=0.002,
                ),
            },
        ),
        "grid_curbs": MeshCurbTerrainCfg(
            proportion=0.16,
            curb_height_range=(0.025, 0.08),
            curb_width=0.22,
            layout="grid",
            grid_rows=4,
            grid_cols=4,
            lane_thickness_ratio=0.18,
            flat_patch_sampling={
                "init_pos": FlatPatchSamplingCfg(
                    num_patches=1,
                    patch_radius=0.18,
                    x_range=(-4.6, -4.0),
                    y_range=(-4.6, -4.0),
                    z_range=(-1.0, 1.0),
                    max_height_diff=0.002,
                ),
            },
        ),
    },
)
