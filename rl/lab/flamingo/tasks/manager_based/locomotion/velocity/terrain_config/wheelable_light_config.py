# Copyright (c) 2022-2024, The Isaac Lab Project Developers.
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""Wheel-friendly terrains for Flamingo Light rough driving."""

import isaaclab.terrains as terrain_gen

from isaaclab.terrains import FlatPatchSamplingCfg
from isaaclab.terrains.terrain_generator_cfg import TerrainGeneratorCfg


ROUGH_TERRAINS_CFG = TerrainGeneratorCfg(
    seed=42,
    size=(10.0, 10.0),
    border_width=10.0,
    num_rows=13,
    num_cols=13,
    horizontal_scale=0.1,
    vertical_scale=0.005,
    slope_threshold=0.75,
    use_cache=True,
    # Keep mixed terrains visible from the beginning (no flat-only start phase).
    curriculum=False,
    # Curriculum can now progress up to full configured slope difficulty.
    difficulty_range=(0.0, 1.0),
    sub_terrains={
        # 1) Flat
        "flat": terrain_gen.MeshPlaneTerrainCfg(
            proportion=0.40,
            flat_patch_sampling={
                # Safe spawn patches: centered, flat, and deterministic-friendly.
                "init_pos": FlatPatchSamplingCfg(
                    num_patches=1,
                    patch_radius=0.30,
                    x_range=(-0.1, 0.1),
                    y_range=(-0.1, 0.1),
                    z_range=(-1.0, 1.0),
                    max_height_diff=0.002,
                ),
            },
        ),
        # 2) Constant-slope uphill/downhill style terrain
        "hf_pyramid_slope": terrain_gen.HfPyramidSlopedTerrainCfg(
            proportion=0.30,
            slope_range=(0.06, 0.30),
            # Increase platform to reduce spawn instability.
            platform_width=2.0,
            border_width=0.35,
            flat_patch_sampling={
                # Force spawn near the central flat platform.
                "init_pos": FlatPatchSamplingCfg(
                    num_patches=1,
                    patch_radius=0.25,
                    x_range=(-0.15, 0.15),
                    y_range=(-0.15, 0.15),
                    z_range=(-1.0, 1.0),
                    max_height_diff=0.005,
                ),
            },
        ),
        # 3) Repeated curved up/down (lying-S-like profile)
        "hf_wave": terrain_gen.HfWaveTerrainCfg(
            proportion=0.30,
            amplitude_range=(0.02, 0.08),
            num_waves=2,
            border_width=0.35,
        ),
    },
)
