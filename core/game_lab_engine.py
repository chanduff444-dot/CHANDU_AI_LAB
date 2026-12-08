"""
CK LABS — Game Lab Engine Core Data Model, Persistence, Prefabs, Assets & Events
================================================================================
Pure-Python engine core built on a GameObject + 22-Component architecture:
  - Project & multi-scene persistence (save / autosave / load / duplicate / rename / delete)
  - 22 attachable Components + ready-made Behavior Presets
  - Prefab library with cross-scene instance synchronization
  - "When -> If -> Do" Visual Event validator
  - Offline-first asset importer & missing-asset detector
  - Snapshot-based Undo / Redo stack
"""

from __future__ import annotations

import base64
import copy
import datetime
import json
import mimetypes
import re
import shutil
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


PROJECTS_ROOT = Path("data") / "game_projects"

OBJECT_TAGS: List[str] = [
    "Player",
    "Enemy",
    "Ground",
    "Collectible",
    "Hazard",
    "Goal",
    "Camera",
    "Light",
    "UI",
    "Trigger",
    "Checkpoint",
    "Door",
    "Projectile",
    "Default",
]

SCENE_LAYERS: List[str] = ["Background", "Gameplay", "Foreground", "UI"]

MESH_3D_MODELS: List[str] = [
    "box",
    "sphere",
    "cylinder",
    "cone",
    "pyramid",
    "torus",
    "character_mech",
    "car",
    "drone",
    "tree",
    "tower",
    "portal_3d",
]

# All 22 Engine Components with complete default properties
COMPONENT_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "Transform": {
        "enabled": True,
        "x": 100.0,
        "y": 100.0,
        "z": 0.0,
        "w": 64.0,
        "h": 48.0,
        "d": 64.0,
        "rotation": 0.0,
        "rot_x": 0.0,
        "rot_y": 0.0,
        "rot_z": 0.0,
        "scale_x": 1.0,
        "scale_y": 1.0,
        "pivot_x": 0.5,
        "pivot_y": 0.5,
    },
    "SpriteRenderer": {
        "enabled": True,
        "shape": "rect",  # rect | circle | diamond | spike | capsule | door | star
        "color": "#2563eb",
        "accent_color": "#60a5fa",
        "opacity": 1.0,
        "flip_x": False,
        "flip_y": False,
        "sorting_order": 0,
        "sprite_asset": "",
        "label_glyph": "",
    },
    "MeshRenderer": {
        "enabled": True,
        "model": "box",  # MESH_3D_MODELS or custom .obj
        "material": "architectural",
        "color": "#2563eb",
        "accent_color": "#93c5fd",
        "top_color": "#93c5fd",
        "emissive": 0.0,
        "wireframe": False,
        "depth_z": 24.0,
        "texture_asset": "",
        "custom_obj_asset": "",
    },
    "Camera": {
        "enabled": True,
        "fov": 60.0,
        "zoom": 1.0,
        "follow_target": "Player",
        "smooth": 0.14,
        "offset_x": 0.0,
        "offset_y": -30.0,
        "clamp_bounds": True,
        "minimap": False,
    },
    "Rigidbody": {
        "enabled": True,
        "mass": 1.0,
        "gravity_scale": 1.0,
        "vx": 0.0,
        "vy": 0.0,
        "drag": 0.04,
        "bounciness": 0.0,
        "is_kinematic": False,
        "is_static": True,
    },
    "Collider": {
        "enabled": True,
        "shape": "box",  # box | circle | capsule | polygon
        "is_trigger": False,
        "one_way": False,
        "layer_mask": "All",
    },
    "CharacterController": {
        "enabled": True,
        "mode": "platformer",  # platformer | topdown | runner | 3d_third_person | 3d_first_person | 3d_vehicle | 3d_tower_defense
        "camera_style": "third_person",
        "speed": 260.0,
        "turn_speed": 145.0,
        "run_multiplier": 1.35,
        "boost_mult": 1.6,
        "jump_force": 510.0,
        "gravity": 980.0,
        "double_jump": True,
        "dash_speed": 520.0,
        "can_shoot": True,
        "ground_check": True,
    },
    "EnemyController": {
        "enabled": True,
        "ai_mode": "patrol",  # idle | patrol | chase | flee | turret | boss
        "patrol_speed": 95.0,
        "patrol_range": 140.0,
        "chase_range": 260.0,
        "attack_damage": 1,
        "shoot_interval": 0.0,
        "flee_threshold": 0.35,
        "phase_two_mult": 1.45,
    },
    "Health": {
        "enabled": True,
        "current": 5,
        "maximum": 5,
        "invuln_sec": 0.75,
        "destroy_on_zero": False,
        "respawn_on_zero": True,
    },
    "Collectible": {
        "enabled": True,
        "score_value": 10,
        "heal_value": 0,
        "sound": "coin",
        "destroy_on_collect": True,
        "float_bob": True,
    },
    "Projectile": {
        "enabled": True,
        "speed": 460.0,
        "dir_x": 1.0,
        "dir_y": 0.0,
        "lifetime": 2.0,
        "damage": 1,
        "friendly": True,
    },
    "Spawner": {
        "enabled": True,
        "spawn_type": "enemy",  # enemy | coin | projectile | hazard
        "interval": 4.0,
        "max_count": 4,
        "area_w": 80.0,
        "area_h": 40.0,
    },
    "AudioSource": {
        "enabled": True,
        "clip": "coin",
        "clip_asset": "",
        "volume": 0.75,
        "pitch": 1.0,
        "loop": False,
        "play_on_start": False,
        "mixer_group": "SFX",
    },
    "Animator": {
        "enabled": True,
        "clips": ["idle", "move", "jump", "hurt"],
        "active_clip": "idle",
        "speed": 1.0,
        "loop": True,
        "bob_amp": 3.0,
        "spin_speed": 0.0,
    },
    "TextUI": {
        "enabled": True,
        "text": "Label",
        "font": "Space Grotesk",
        "size": 18,
        "color": "#0f172a",
        "align": "left",  # left | center | right
        "screen_space": False,
    },
    "ButtonUI": {
        "enabled": True,
        "label": "Action",
        "click_action": "show_message",
        "action_value": "Button clicked!",
        "bg_color": "#0b1528",
        "hover_color": "#2563eb",
        "text_color": "#ffffff",
    },
    "Light": {
        "enabled": True,
        "light_type": "point",  # ambient | directional | point | spot
        "color": "#fb8c6c",
        "intensity": 0.65,
        "range": 170.0,
    },
    "ParticleEffect": {
        "enabled": True,
        "preset": "sparkle",  # sparkle | fire | dust | explosion | smoke
        "emission_rate": 10.0,
        "lifetime": 0.9,
        "color": "#fb8c6c",
        "size": 4.0,
    },
    "Waypoint": {
        "enabled": True,
        "points": [[0.0, 0.0], [160.0, 0.0]],
        "loop": True,
        "move_speed": 80.0,
    },
    "TriggerZone": {
        "enabled": True,
        "target_tag": "Player",
        "event_action": "next_scene",  # next_scene | win_game | open_door | add_score | damage | teleport
        "action_value": "",
        "once": True,
    },
    "SavePoint": {
        "enabled": True,
        "save_slot": "checkpoint_1",
        "activated": False,
        "heal_on_touch": True,
    },
    "Script": {
        "enabled": True,
        "template": "None",
        "code": "// Runs every frame: api.x, api.y, api.dt, api.score, api.log(msg)\n",
        "vars": {"speed": 120},
    },
}


BEHAVIOR_PRESETS: Dict[str, Dict[str, Any]] = {
    "Player: Platformer + Double Jump": {
        "category": "Player",
        "description": "Arrow/WASD movement, jumping, double-jump, dash & shooting.",
        "tag": "Player",
        "components": {
            "Rigidbody": {"is_static": False, "is_kinematic": False, "gravity_scale": 1.0, "drag": 0.08},
            "Collider": {"shape": "box", "is_trigger": False},
            "CharacterController": {
                "mode": "platformer",
                "speed": 265.0,
                "jump_force": 520.0,
                "gravity": 980.0,
                "double_jump": True,
                "can_shoot": True,
            },
            "Health": {"current": 5, "maximum": 5, "respawn_on_zero": True},
        },
    },
    "Player: Top-Down 8-Way Shooter": {
        "category": "Player",
        "description": "Free 8-way top-down movement with zero gravity and projectile firing.",
        "tag": "Player",
        "components": {
            "Rigidbody": {"is_static": False, "gravity_scale": 0.0, "drag": 0.14},
            "Collider": {"shape": "circle", "is_trigger": False},
            "CharacterController": {
                "mode": "topdown",
                "speed": 250.0,
                "jump_force": 0.0,
                "gravity": 0.0,
                "double_jump": False,
                "can_shoot": True,
            },
            "Health": {"current": 6, "maximum": 6, "respawn_on_zero": True},
        },
    },
    "Player: Endless Runner Auto-Run": {
        "category": "Player",
        "description": "Automatic forward sprint with double-jump over obstacles.",
        "tag": "Player",
        "components": {
            "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "CharacterController": {
                "mode": "runner",
                "speed": 295.0,
                "jump_force": 530.0,
                "gravity": 1080.0,
                "double_jump": True,
                "can_shoot": False,
            },
            "Health": {"current": 3, "maximum": 3, "respawn_on_zero": True},
        },
    },
    "Enemy: Patrol & LOS Chase": {
        "category": "Enemy",
        "description": "Patrols horizontally and chases Player when within sight range.",
        "tag": "Enemy",
        "components": {
            "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "EnemyController": {
                "ai_mode": "chase",
                "patrol_speed": 95.0,
                "patrol_range": 140.0,
                "chase_range": 250.0,
                "attack_damage": 1,
            },
            "Health": {"current": 2, "maximum": 2, "destroy_on_zero": True, "respawn_on_zero": False},
        },
    },
    "Enemy: Turret Shooter": {
        "category": "Enemy",
        "description": "Stationary shooter firing projectiles toward Player at intervals.",
        "tag": "Enemy",
        "components": {
            "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "EnemyController": {
                "ai_mode": "turret",
                "patrol_speed": 0.0,
                "chase_range": 380.0,
                "attack_damage": 1,
                "shoot_interval": 1.9,
            },
            "Health": {"current": 3, "maximum": 3, "destroy_on_zero": True},
        },
    },
    "Enemy: Flee Low HP": {
        "category": "Enemy",
        "description": "Chases player initially, then flees rapidly below 35% health.",
        "tag": "Enemy",
        "components": {
            "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "EnemyController": {
                "ai_mode": "flee",
                "patrol_speed": 115.0,
                "chase_range": 240.0,
                "flee_threshold": 0.4,
            },
            "Health": {"current": 3, "maximum": 3, "destroy_on_zero": True},
        },
    },
    "Enemy: Boss Multi-Phase": {
        "category": "Enemy",
        "description": "High-HP Boss that speeds up and fires rapid bursts below 50% HP.",
        "tag": "Enemy",
        "components": {
            "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "EnemyController": {
                "ai_mode": "boss",
                "patrol_speed": 105.0,
                "chase_range": 420.0,
                "attack_damage": 2,
                "shoot_interval": 1.6,
                "phase_two_mult": 1.6,
            },
            "Health": {"current": 10, "maximum": 10, "destroy_on_zero": True},
        },
    },
    "Object: Moving Platform (Horizontal)": {
        "category": "Object",
        "description": "Kinematic platform sliding horizontally and carrying the Player.",
        "tag": "Ground",
        "components": {
            "Rigidbody": {"is_static": False, "is_kinematic": True, "gravity_scale": 0.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "Waypoint": {"points": [[0.0, 0.0], [180.0, 0.0]], "loop": True, "move_speed": 90.0},
        },
    },
    "Object: Moving Platform (Vertical)": {
        "category": "Object",
        "description": "Vertical elevator platform carrying the Player smoothly up/down.",
        "tag": "Ground",
        "components": {
            "Rigidbody": {"is_static": False, "is_kinematic": True, "gravity_scale": 0.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "Waypoint": {"points": [[0.0, 0.0], [0.0, -140.0]], "loop": True, "move_speed": 75.0},
        },
    },
    "Object: Floating Collectible (+10 Score)": {
        "category": "Object",
        "description": "Gentle floating bob animation, adds score and plays chime on pickup.",
        "tag": "Collectible",
        "components": {
            "Collider": {"shape": "circle", "is_trigger": True},
            "Collectible": {"score_value": 10, "sound": "coin", "destroy_on_collect": True, "float_bob": True},
            "Animator": {"active_clip": "idle", "bob_amp": 4.0, "loop": True},
        },
    },
    "Object: Rotating Hazard": {
        "category": "Object",
        "description": "Continuously spinning hazard dealing 1 damage on contact.",
        "tag": "Hazard",
        "components": {
            "Collider": {"shape": "box", "is_trigger": True},
            "Animator": {"spin_speed": 110.0, "loop": True},
        },
    },
    "Object: Checkpoint SavePoint": {
        "category": "Object",
        "description": "Updates respawn coordinates & heals 1 HP on touch.",
        "tag": "Checkpoint",
        "components": {
            "Collider": {"shape": "box", "is_trigger": True},
            "SavePoint": {"save_slot": "checkpoint_1", "heal_on_touch": True},
        },
    },
    "3D Player: Third-Person Explorer": {
        "category": "3D",
        "description": "3D Mech hero with orbit follow camera, jump, double-jump, and 3D bolt blaster.",
        "tag": "Player",
        "components": {
            "MeshRenderer": {"model": "character_mech", "color": "#2563eb", "accent_color": "#93c5fd"},
            "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "CharacterController": {"mode": "3d_third_person", "camera_style": "third_person", "speed": 240.0, "jump_force": 480.0, "double_jump": True, "can_shoot": True},
            "Health": {"current": 5, "maximum": 5, "respawn_on_zero": True},
        },
    },
    "3D Player: First-Person FPS": {
        "category": "3D",
        "description": "First-person camera + aiming reticle, strafe movement, and rapid laser fire.",
        "tag": "Player",
        "components": {
            "MeshRenderer": {"model": "character_mech", "color": "#0b1528", "accent_color": "#60a5fa"},
            "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "CharacterController": {"mode": "3d_first_person", "camera_style": "first_person", "speed": 250.0, "jump_force": 440.0, "can_shoot": True},
            "Health": {"current": 6, "maximum": 6, "respawn_on_zero": True},
        },
    },
    "3D Vehicle: Arcade Racer": {
        "category": "3D",
        "description": "3D racing car with steering physics, drift boost, and speedometer HUD.",
        "tag": "Player",
        "components": {
            "MeshRenderer": {"model": "car", "color": "#fb8c6c", "accent_color": "#0b1528"},
            "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "CharacterController": {"mode": "3d_vehicle", "camera_style": "vehicle", "speed": 380.0, "turn_speed": 155.0, "boost_mult": 1.55, "can_shoot": False},
            "Health": {"current": 5, "maximum": 5, "respawn_on_zero": True},
        },
    },
    "3D Enemy: Sentinel Drone": {
        "category": "3D",
        "description": "Hovering 3D drone that patrols and chases player in 3D space.",
        "tag": "Enemy",
        "components": {
            "MeshRenderer": {"model": "drone", "color": "#dc2626", "accent_color": "#fca5a5"},
            "Rigidbody": {"is_static": False, "gravity_scale": 0.0},
            "Collider": {"shape": "box", "is_trigger": False},
            "EnemyController": {"ai_mode": "chase", "patrol_speed": 100.0, "patrol_range": 180.0, "chase_range": 360.0},
            "Health": {"current": 3, "maximum": 3, "destroy_on_zero": True},
        },
    },
    "3D Defense: Auto-Turret": {
        "category": "3D",
        "description": "Automated 3D defense tower that locks onto nearby enemy drones and fires lasers.",
        "tag": "Door",
        "components": {
            "MeshRenderer": {"model": "tower", "color": "#0b1528", "accent_color": "#2563eb"},
            "Collider": {"shape": "box", "is_trigger": False},
            "EnemyController": {"ai_mode": "turret", "chase_range": 420.0, "shoot_interval": 1.15, "attack_damage": 1},
        },
    },
}


EVENT_TRIGGERS: List[str] = [
    "on_start",
    "on_update",
    "on_collision_enter",
    "on_trigger_enter",
    "on_button_click",
    "on_timer_complete",
    "on_object_destroyed",
]

EVENT_CONDITIONS: List[str] = [
    "always",
    "score_gte",
    "health_lte",
    "timer_lte",
    "var_eq",
    "var_gte",
    "remaining_coins_eq",
    "remaining_enemies_eq",
]

EVENT_ACTIONS: List[str] = [
    "add_score",
    "heal",
    "damage",
    "play_sound",
    "show_message",
    "destroy_target",
    "enable_object",
    "disable_object",
    "open_door",
    "set_var",
    "change_scene",
    "restart_level",
    "win_game",
    "lose_game",
]


SCRIPT_TEMPLATES: Dict[str, str] = {
    "Player Boost": (
        "// Double speed when Shift held\n"
        "if (api.keys['Shift']) { api.vx *= 1.05; }\n"
    ),
    "Enemy Patrol AI": (
        "// Sine wave hover motion\n"
        "api.y += Math.sin(api.time * 3.0) * 0.6;\n"
    ),
    "Coin Pickup": (
        "// Gentle spin effect\n"
        "api.rotation = (api.rotation + 90 * api.dt) % 360;\n"
    ),
    "Door Opener": (
        "// Slide door upward once opened flag is set\n"
        "if (api.vars.door_open) { api.y = Math.max(40, api.y - 120 * api.dt); }\n"
    ),
    "Camera Follow": (
        "// Smooth score milestone alert\n"
        "if (api.score >= 50 && !api.vars.notified) {\n"
        "  api.vars.notified = true;\n"
        "  api.showToast('50 Points Reached!');\n"
        "}\n"
    ),
}


def _now_iso() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", (name or "game_project").strip().lower()).strip("_")
    return cleaned or f"project_{uuid.uuid4().hex[:6]}"


def make_game_object(
    name: str,
    obj_type: str = "platform",
    x: float = 100.0,
    y: float = 100.0,
    w: Optional[float] = None,
    h: Optional[float] = None,
    z: float = 0.0,
    d: Optional[float] = None,
    **overrides: Any,
) -> Dict[str, Any]:
    """Create a GameObject dictionary with appropriate components attached."""
    oid = overrides.pop("id", f"obj_{uuid.uuid4().hex[:8]}")
    kind = (obj_type or "platform").lower().strip()

    defaults_map: Dict[str, Dict[str, Any]] = {
        "player": {
            "tag": "Player",
            "layer": "Gameplay",
            "w": 36.0,
            "h": 46.0,
            "color": "#2563eb",
            "accent": "#93c5fd",
            "shape": "capsule",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 5},
                "Rigidbody": {"is_static": False, "gravity_scale": 1.0, "drag": 0.08},
                "Collider": {"shape": "box", "is_trigger": False},
                "CharacterController": {},
                "Health": {"current": 5, "maximum": 5, "respawn_on_zero": True},
                "AudioSource": {"clip": "jump"},
                "Animator": {"active_clip": "idle", "bob_amp": 2.0},
            },
        },
        "enemy": {
            "tag": "Enemy",
            "layer": "Gameplay",
            "w": 38.0,
            "h": 42.0,
            "color": "#dc2626",
            "accent": "#fca5a5",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 4},
                "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
                "Collider": {"shape": "box", "is_trigger": False},
                "EnemyController": {"ai_mode": "patrol", "patrol_speed": 95.0, "patrol_range": 130.0},
                "Health": {"current": 2, "maximum": 2, "destroy_on_zero": True, "respawn_on_zero": False},
            },
        },
        "platform": {
            "tag": "Ground",
            "layer": "Gameplay",
            "w": 200.0,
            "h": 28.0,
            "color": "#0b1528",
            "accent": "#334155",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 1},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False, "one_way": False},
            },
        },
        "one_way_platform": {
            "tag": "Ground",
            "layer": "Gameplay",
            "w": 160.0,
            "h": 18.0,
            "color": "#475569",
            "accent": "#94a3b8",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 1},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False, "one_way": True},
            },
        },
        "moving_platform": {
            "tag": "Ground",
            "layer": "Gameplay",
            "w": 140.0,
            "h": 22.0,
            "color": "#1d4ed8",
            "accent": "#93c5fd",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 2},
                "Rigidbody": {"is_static": False, "is_kinematic": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
                "Waypoint": {"points": [[0.0, 0.0], [160.0, 0.0]], "loop": True, "move_speed": 85.0},
            },
        },
        "wall": {
            "tag": "Ground",
            "layer": "Gameplay",
            "w": 36.0,
            "h": 160.0,
            "color": "#1e293b",
            "accent": "#64748b",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 1},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
            },
        },
        "coin": {
            "tag": "Collectible",
            "layer": "Gameplay",
            "w": 26.0,
            "h": 26.0,
            "color": "#f59e0b",
            "accent": "#fef08a",
            "shape": "circle",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 3, "label_glyph": "★"},
                "Collider": {"shape": "circle", "is_trigger": True},
                "Collectible": {"score_value": 10, "sound": "coin", "destroy_on_collect": True, "float_bob": True},
                "Animator": {"bob_amp": 4.0},
            },
        },
        "medkit": {
            "tag": "Collectible",
            "layer": "Gameplay",
            "w": 28.0,
            "h": 28.0,
            "color": "#16a34a",
            "accent": "#bbf7d0",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 3, "label_glyph": "+"},
                "Collider": {"shape": "box", "is_trigger": True},
                "Collectible": {"score_value": 5, "heal_value": 2, "sound": "coin", "destroy_on_collect": True},
                "Animator": {"bob_amp": 3.0},
            },
        },
        "hazard": {
            "tag": "Hazard",
            "layer": "Gameplay",
            "w": 44.0,
            "h": 24.0,
            "color": "#ef4444",
            "accent": "#fecaca",
            "shape": "spike",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 3},
                "Collider": {"shape": "box", "is_trigger": True},
            },
        },
        "door": {
            "tag": "Door",
            "layer": "Gameplay",
            "w": 36.0,
            "h": 84.0,
            "color": "#4f46e5",
            "accent": "#c7d2fe",
            "shape": "door",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 2},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
            },
        },
        "goal": {
            "tag": "Goal",
            "layer": "Gameplay",
            "w": 46.0,
            "h": 68.0,
            "color": "#fb8c6c",
            "accent": "#fff4f0",
            "shape": "door",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 3, "label_glyph": "⚑"},
                "Collider": {"shape": "box", "is_trigger": True},
                "TriggerZone": {"target_tag": "Player", "event_action": "win_game", "once": True},
                "Light": {"color": "#fb8c6c", "intensity": 0.65, "range": 140.0},
            },
        },
        "checkpoint": {
            "tag": "Checkpoint",
            "layer": "Gameplay",
            "w": 30.0,
            "h": 54.0,
            "color": "#0ea5e9",
            "accent": "#bae6fd",
            "shape": "diamond",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 2, "label_glyph": "◈"},
                "Collider": {"shape": "box", "is_trigger": True},
                "SavePoint": {"save_slot": "cp_1", "heal_on_touch": True},
            },
        },
        "trigger": {
            "tag": "Trigger",
            "layer": "Gameplay",
            "w": 48.0,
            "h": 48.0,
            "color": "#8b5cf6",
            "accent": "#ddd6fe",
            "shape": "diamond",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 2, "opacity": 0.75, "label_glyph": "⚡"},
                "Collider": {"shape": "box", "is_trigger": True},
                "TriggerZone": {"target_tag": "Player", "event_action": "open_door", "once": True},
            },
        },
        "camera": {
            "tag": "Camera",
            "layer": "Foreground",
            "w": 40.0,
            "h": 30.0,
            "color": "#0f172a",
            "accent": "#38bdf8",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "Camera": {"follow_target": "Player", "zoom": 1.0, "smooth": 0.14},
            },
        },
        "light": {
            "tag": "Light",
            "layer": "Foreground",
            "w": 28.0,
            "h": 28.0,
            "color": "#fb8c6c",
            "accent": "#fde68a",
            "shape": "circle",
            "comps": {
                "Transform": {},
                "Light": {"light_type": "point", "color": "#fb8c6c", "intensity": 0.75, "range": 190.0},
            },
        },
        "particles": {
            "tag": "Default",
            "layer": "Foreground",
            "w": 28.0,
            "h": 28.0,
            "color": "#fb8c6c",
            "accent": "#fed7aa",
            "shape": "star",
            "comps": {
                "Transform": {},
                "ParticleEffect": {"preset": "sparkle", "emission_rate": 12.0, "color": "#fb8c6c"},
            },
        },
        "spawner": {
            "tag": "Default",
            "layer": "Gameplay",
            "w": 40.0,
            "h": 40.0,
            "color": "#7c3aed",
            "accent": "#ddd6fe",
            "shape": "diamond",
            "comps": {
                "Transform": {},
                "SpriteRenderer": {"sorting_order": 2, "label_glyph": "⊕"},
                "Spawner": {"spawn_type": "enemy", "interval": 5.0, "max_count": 3},
            },
        },
        "text": {
            "tag": "UI",
            "layer": "UI",
            "w": 240.0,
            "h": 32.0,
            "color": "#0f172a",
            "accent": "#2563eb",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "TextUI": {"text": "Welcome to CK Game Lab!", "size": 17, "color": "#0f172a"},
            },
        },
        "button": {
            "tag": "UI",
            "layer": "UI",
            "w": 130.0,
            "h": 38.0,
            "color": "#0b1528",
            "accent": "#2563eb",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "ButtonUI": {"label": "Boost +10", "click_action": "add_score", "action_value": "10"},
            },
        },
        # ── True 3D GameObject Presets ─────────────────────────────────────
        "player_3d": {
            "tag": "Player",
            "layer": "Gameplay",
            "w": 36.0,
            "h": 64.0,
            "d": 36.0,
            "color": "#2563eb",
            "accent": "#93c5fd",
            "shape": "capsule",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "character_mech", "color": "#2563eb", "accent_color": "#93c5fd"},
                "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
                "Collider": {"shape": "box", "is_trigger": False},
                "CharacterController": {"mode": "3d_third_person", "camera_style": "third_person", "speed": 240.0, "jump_force": 480.0, "double_jump": True, "can_shoot": True},
                "Health": {"current": 5, "maximum": 5, "respawn_on_zero": True},
            },
        },
        "car_3d": {
            "tag": "Player",
            "layer": "Gameplay",
            "w": 52.0,
            "h": 32.0,
            "d": 84.0,
            "color": "#fb8c6c",
            "accent": "#0b1528",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "car", "color": "#fb8c6c", "accent_color": "#0b1528"},
                "Rigidbody": {"is_static": False, "gravity_scale": 1.0},
                "Collider": {"shape": "box", "is_trigger": False},
                "CharacterController": {"mode": "3d_vehicle", "camera_style": "vehicle", "speed": 380.0, "turn_speed": 155.0, "boost_mult": 1.6, "can_shoot": False},
                "Health": {"current": 5, "maximum": 5, "respawn_on_zero": True},
            },
        },
        "enemy_3d": {
            "tag": "Enemy",
            "layer": "Gameplay",
            "w": 42.0,
            "h": 42.0,
            "d": 42.0,
            "color": "#dc2626",
            "accent": "#fca5a5",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "drone", "color": "#dc2626", "accent_color": "#fca5a5", "emissive": 0.15},
                "Rigidbody": {"is_static": False, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
                "EnemyController": {"ai_mode": "chase", "patrol_speed": 100.0, "patrol_range": 180.0, "chase_range": 360.0, "attack_damage": 1},
                "Health": {"current": 3, "maximum": 3, "destroy_on_zero": True},
            },
        },
        "tower_3d": {
            "tag": "Door",
            "layer": "Gameplay",
            "w": 48.0,
            "h": 88.0,
            "d": 48.0,
            "color": "#0b1528",
            "accent": "#2563eb",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "tower", "color": "#0b1528", "accent_color": "#2563eb"},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
                "EnemyController": {"ai_mode": "turret", "chase_range": 420.0, "shoot_interval": 1.15, "attack_damage": 1},
            },
        },
        "block_3d": {
            "tag": "Ground",
            "layer": "Gameplay",
            "w": 220.0,
            "h": 36.0,
            "d": 220.0,
            "color": "#1e293b",
            "accent": "#64748b",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "box", "color": "#1e293b", "accent_color": "#64748b", "top_color": "#cbd5e1"},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
            },
        },
        "pillar_3d": {
            "tag": "Ground",
            "layer": "Gameplay",
            "w": 56.0,
            "h": 140.0,
            "d": 56.0,
            "color": "#2563eb",
            "accent": "#93c5fd",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "cylinder", "color": "#2563eb", "accent_color": "#93c5fd"},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
            },
        },
        "tree_3d": {
            "tag": "Default",
            "layer": "Foreground",
            "w": 58.0,
            "h": 115.0,
            "d": 58.0,
            "color": "#16a34a",
            "accent": "#86efac",
            "shape": "circle",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "tree", "color": "#16a34a", "accent_color": "#86efac"},
            },
        },
        "sphere_3d": {
            "tag": "Default",
            "layer": "Gameplay",
            "w": 56.0,
            "h": 56.0,
            "d": 56.0,
            "color": "#3b82f6",
            "accent": "#dbeafe",
            "shape": "circle",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "sphere", "color": "#3b82f6", "accent_color": "#dbeafe"},
                "Collider": {"shape": "box", "is_trigger": False},
            },
        },
        "pyramid_3d": {
            "tag": "Ground",
            "layer": "Gameplay",
            "w": 84.0,
            "h": 84.0,
            "d": 84.0,
            "color": "#f59e0b",
            "accent": "#fde68a",
            "shape": "diamond",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "pyramid", "color": "#f59e0b", "accent_color": "#fde68a"},
                "Rigidbody": {"is_static": True, "gravity_scale": 0.0},
                "Collider": {"shape": "box", "is_trigger": False},
            },
        },
        "torus_3d": {
            "tag": "Default",
            "layer": "Gameplay",
            "w": 64.0,
            "h": 64.0,
            "d": 64.0,
            "color": "#8b5cf6",
            "accent": "#ddd6fe",
            "shape": "circle",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "torus", "color": "#8b5cf6", "accent_color": "#ddd6fe"},
                "Animator": {"spin_speed": 65.0},
            },
        },
        "coin_3d": {
            "tag": "Collectible",
            "layer": "Gameplay",
            "w": 32.0,
            "h": 32.0,
            "d": 32.0,
            "color": "#f59e0b",
            "accent": "#fef08a",
            "shape": "circle",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "torus", "color": "#f59e0b", "accent_color": "#fef08a", "emissive": 0.2},
                "Collider": {"shape": "circle", "is_trigger": True},
                "Collectible": {"score_value": 10, "sound": "coin", "destroy_on_collect": True, "float_bob": True},
                "Animator": {"spin_speed": 110.0, "bob_amp": 6.0},
            },
        },
        "portal_3d": {
            "tag": "Goal",
            "layer": "Gameplay",
            "w": 78.0,
            "h": 96.0,
            "d": 32.0,
            "color": "#fb8c6c",
            "accent": "#fff4f0",
            "shape": "door",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "portal_3d", "color": "#fb8c6c", "accent_color": "#fff4f0", "emissive": 0.25},
                "Collider": {"shape": "box", "is_trigger": True},
                "TriggerZone": {"target_tag": "Player", "event_action": "win_game", "once": True},
                "Light": {"color": "#fb8c6c", "intensity": 0.75, "range": 180.0},
            },
        },
        "checkpoint_3d": {
            "tag": "Checkpoint",
            "layer": "Gameplay",
            "w": 52.0,
            "h": 52.0,
            "d": 52.0,
            "color": "#0ea5e9",
            "accent": "#bae6fd",
            "shape": "diamond",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "torus", "color": "#0ea5e9", "accent_color": "#bae6fd"},
                "Collider": {"shape": "box", "is_trigger": True},
                "SavePoint": {"save_slot": "cp_1", "heal_on_touch": True},
                "Animator": {"spin_speed": 75.0},
            },
        },
        "pad_3d": {
            "tag": "Trigger",
            "layer": "Gameplay",
            "w": 64.0,
            "h": 14.0,
            "d": 64.0,
            "color": "#8b5cf6",
            "accent": "#ddd6fe",
            "shape": "rect",
            "comps": {
                "Transform": {},
                "MeshRenderer": {"model": "box", "color": "#8b5cf6", "accent_color": "#ddd6fe"},
                "Collider": {"shape": "box", "is_trigger": True},
                "TriggerZone": {"target_tag": "Player", "event_action": "build_tower", "action_value": "30", "once": True},
            },
        },
    }

    spec = defaults_map.get(kind, defaults_map["platform"])
    final_w = float(w if w is not None else spec["w"])
    final_h = float(h if h is not None else spec["h"])
    final_d = float(d if d is not None else spec.get("d", final_w))

    components: Dict[str, Dict[str, Any]] = {}
    for comp_name, comp_patch in spec["comps"].items():
        base = copy.deepcopy(COMPONENT_DEFAULTS[comp_name])
        base.update(comp_patch)
        components[comp_name] = base

    components["Transform"]["x"] = float(x)
    components["Transform"]["y"] = float(y)
    components["Transform"]["z"] = float(z)
    components["Transform"]["w"] = final_w
    components["Transform"]["h"] = final_h
    components["Transform"]["d"] = final_d

    if "SpriteRenderer" in components:
        components["SpriteRenderer"]["color"] = spec["color"]
        components["SpriteRenderer"]["accent_color"] = spec["accent"]
        components["SpriteRenderer"]["shape"] = spec["shape"]

    extra_components = overrides.pop("components", None)
    if isinstance(extra_components, dict):
        for cname, cvals in extra_components.items():
            if cname not in components and cname in COMPONENT_DEFAULTS:
                components[cname] = copy.deepcopy(COMPONENT_DEFAULTS[cname])
            if cname in components and isinstance(cvals, dict):
                components[cname].update(cvals)

    return {
        "id": oid,
        "name": name,
        "obj_type": kind,
        "tag": overrides.pop("tag", spec["tag"]),
        "layer": overrides.pop("layer", spec["layer"]),
        "parent_id": overrides.pop("parent_id", None),
        "prefab_id": overrides.pop("prefab_id", None),
        "active": bool(overrides.pop("active", True)),
        "visible": bool(overrides.pop("visible", True)),
        "locked": bool(overrides.pop("locked", False)),
        "components": components,
    }


def make_scene(
    name: str = "Level 1",
    width: int = 1280,
    height: int = 720,
    bg_top: str = "#f8fafc",
    bg_bottom: str = "#e2e8f0",
    gravity: float = 980.0,
    **overrides: Any,
) -> Dict[str, Any]:
    """Create a complete Scene structure with rules, variables, events, and GameObjects."""
    sid = overrides.pop("id", f"scene_{uuid.uuid4().hex[:8]}")
    rules = {
        "win_condition": "reach_goal",  # reach_goal | collect_all | eliminate_all | survive_timer
        "lose_condition": "zero_lives",  # zero_lives | timer_expired
        "time_limit": 90,
        "starting_health": 5,
        "starting_lives": 3,
        "target_score": 50,
        "bgm_enabled": True,
        "bgm_style": "arcade",
    }
    if isinstance(overrides.get("rules"), dict):
        rules.update(overrides.pop("rules"))

    return {
        "id": sid,
        "name": name,
        "mode": overrides.pop("mode", "2D"),  # 2D | 2.5D
        "width": int(width),
        "height": int(height),
        "gravity": float(gravity),
        "bg_top": bg_top,
        "bg_bottom": bg_bottom,
        "grid_size": int(overrides.pop("grid_size", 32)),
        "snap_to_grid": bool(overrides.pop("snap_to_grid", True)),
        "show_grid": bool(overrides.pop("show_grid", True)),
        "rules": rules,
        "variables": copy.deepcopy(overrides.pop("variables", {"door_open": False, "combo_bonus": 0})),
        "events": copy.deepcopy(overrides.pop("events", [])),
        "objects": copy.deepcopy(overrides.pop("objects", [])),
    }


def make_project(
    name: str = "My CK Game",
    mode: str = "2D",
    template: str = "Skyline Platformer",
    scenes: Optional[List[Dict[str, Any]]] = None,
    tutorial: str = "",
) -> Dict[str, Any]:
    """Create a full Game Lab Engine project envelope."""
    scene_list = scenes if scenes else [make_scene("Level 1")]
    now = _now_iso()
    return {
        "id": f"proj_{uuid.uuid4().hex[:8]}",
        "slug": slugify(name),
        "name": name,
        "mode": mode,
        "template": template,
        "created_at": now,
        "updated_at": now,
        "active_scene_id": scene_list[0]["id"],
        "settings": {
            "resolution_w": 960,
            "resolution_h": 540,
            "orientation": "landscape",
            "gravity": 980.0,
            "layers": list(SCENE_LAYERS),
            "audio_music_vol": 0.45,
            "audio_sfx_vol": 0.75,
            "input_preset": "PC Keyboard",
            "keybindings": {
                "left": "ArrowLeft / A",
                "right": "ArrowRight / D",
                "jump": "Space / W / ArrowUp",
                "dash": "Shift",
                "shoot": "F / Click",
                "pause": "Escape / P",
            },
        },
        "scenes": scene_list,
        "prefabs": {},
        "assets": [],
        "save_slots": {},
        "tutorial": tutorial,
    }


# ═══════════════════════════════════════════════════════════════════════════
# Project & Workspace Persistence
# ═══════════════════════════════════════════════════════════════════════════

def list_projects(root_dir: Path = PROJECTS_ROOT) -> List[Dict[str, Any]]:
    """Return metadata summaries of all saved projects in root_dir."""
    root = Path(root_dir)
    if not root.exists():
        return []
    out: List[Dict[str, Any]] = []
    for pdir in sorted(root.iterdir()):
        if not pdir.is_dir():
            continue
        pjson = pdir / "project.json"
        if not pjson.exists():
            continue
        try:
            data = json.loads(pjson.read_text(encoding="utf-8"))
            out.append(
                {
                    "slug": data.get("slug", pdir.name),
                    "name": data.get("name", pdir.name),
                    "mode": data.get("mode", "2D"),
                    "template": data.get("template", "Custom"),
                    "scenes": len(data.get("scenes", [])),
                    "updated_at": data.get("updated_at", ""),
                    "has_autosave": (pdir / "autosave.json").exists(),
                }
            )
        except Exception:
            continue
    out.sort(key=lambda r: r.get("updated_at", ""), reverse=True)
    return out


def save_project(
    project: Dict[str, Any],
    root_dir: Path = PROJECTS_ROOT,
    autosave: bool = False,
) -> Path:
    """Persist project JSON (or autosave.json) cleanly to disk."""
    root = Path(root_dir)
    slug = project.get("slug") or slugify(project.get("name", "game"))
    project["slug"] = slug
    project["updated_at"] = _now_iso()
    pdir = root / slug
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "assets").mkdir(exist_ok=True)
    target = pdir / ("autosave.json" if autosave else "project.json")
    target.write_text(json.dumps(project, indent=2), encoding="utf-8")
    return target


def load_project(slug: str, root_dir: Path = PROJECTS_ROOT, prefer_autosave: bool = False) -> Dict[str, Any]:
    """Load a project by slug from disk."""
    pdir = Path(root_dir) / slug
    target = pdir / ("autosave.json" if prefer_autosave and (pdir / "autosave.json").exists() else "project.json")
    if not target.exists():
        raise FileNotFoundError(f"Game Lab project not found: {slug}")
    return json.loads(target.read_text(encoding="utf-8"))


def duplicate_project(slug: str, new_name: str, root_dir: Path = PROJECTS_ROOT) -> Dict[str, Any]:
    """Clone an existing project (including assets) under a new name/slug."""
    src_dir = Path(root_dir) / slug
    data = load_project(slug, root_dir=root_dir)
    new_slug = slugify(new_name)
    dest_dir = Path(root_dir) / new_slug
    if dest_dir.exists():
        new_slug = f"{new_slug}_{uuid.uuid4().hex[:4]}"
        dest_dir = Path(root_dir) / new_slug
    if (src_dir / "assets").exists():
        shutil.copytree(src_dir / "assets", dest_dir / "assets", dirs_exist_ok=True)
    data["id"] = f"proj_{uuid.uuid4().hex[:8]}"
    data["name"] = new_name.strip() or new_slug
    data["slug"] = new_slug
    data["created_at"] = _now_iso()
    save_project(data, root_dir=root_dir)
    return data


def rename_project(slug: str, new_name: str, root_dir: Path = PROJECTS_ROOT) -> Dict[str, Any]:
    """Rename a project and update its directory slug cleanly."""
    data = load_project(slug, root_dir=root_dir)
    new_slug = slugify(new_name)
    old_dir = Path(root_dir) / slug
    new_dir = Path(root_dir) / new_slug
    if new_slug != slug:
        if new_dir.exists():
            new_slug = f"{new_slug}_{uuid.uuid4().hex[:4]}"
            new_dir = Path(root_dir) / new_slug
        if old_dir.exists():
            shutil.move(str(old_dir), str(new_dir))
    data["name"] = new_name.strip() or new_slug
    data["slug"] = new_slug
    save_project(data, root_dir=root_dir)
    return data


def delete_project(slug: str, root_dir: Path = PROJECTS_ROOT) -> bool:
    """Delete a saved project folder from disk."""
    pdir = Path(root_dir) / slug
    if pdir.exists() and pdir.is_dir():
        shutil.rmtree(pdir)
        return True
    return False


# ═══════════════════════════════════════════════════════════════════════════
# Scene, GameObject, Component, Behavior & Prefab Operations
# ═══════════════════════════════════════════════════════════════════════════

def get_active_scene(project: Dict[str, Any]) -> Dict[str, Any]:
    """Return active scene dict, falling back to first scene."""
    scenes = project.get("scenes", [])
    if not scenes:
        sc = make_scene("Level 1")
        project["scenes"] = [sc]
        project["active_scene_id"] = sc["id"]
        return sc
    active_id = project.get("active_scene_id")
    for sc in scenes:
        if sc.get("id") == active_id:
            return sc
    project["active_scene_id"] = scenes[0]["id"]
    return scenes[0]


def add_object_to_scene(scene: Dict[str, Any], obj: Dict[str, Any]) -> Dict[str, Any]:
    scene.setdefault("objects", []).append(obj)
    return obj


def duplicate_object_in_scene(scene: Dict[str, Any], obj_id: str, offset: float = 28.0) -> Optional[Dict[str, Any]]:
    for o in scene.get("objects", []):
        if o.get("id") == obj_id:
            clone = copy.deepcopy(o)
            clone["id"] = f"obj_{uuid.uuid4().hex[:8]}"
            clone["name"] = f"{o.get('name', 'Object')} Copy"
            tr = clone.get("components", {}).get("Transform")
            if isinstance(tr, dict):
                tr["x"] = float(tr.get("x", 0.0)) + offset
                tr["y"] = float(tr.get("y", 0.0)) + offset
            scene["objects"].append(clone)
            return clone
    return None


def delete_object_from_scene(scene: Dict[str, Any], obj_id: str) -> bool:
    objs = scene.get("objects", [])
    before = len(objs)
    scene["objects"] = [o for o in objs if o.get("id") != obj_id]
    # Detach orphaned children
    for o in scene["objects"]:
        if o.get("parent_id") == obj_id:
            o["parent_id"] = None
    return len(scene["objects"]) < before


def find_objects(
    scene: Dict[str, Any],
    query: str = "",
    tag: Optional[str] = None,
    layer: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Filter scene GameObjects by name/type substring, tag, and/or layer."""
    q = (query or "").strip().lower()
    results = []
    for o in scene.get("objects", []):
        if tag and tag != "All" and o.get("tag") != tag:
            continue
        if layer and layer != "All" and o.get("layer") != layer:
            continue
        if q:
            hay = f"{o.get('name', '')} {o.get('tag', '')} {o.get('obj_type', '')}".lower()
            if q not in hay:
                continue
        results.append(o)
    return results


def add_component(obj: Dict[str, Any], comp_name: str) -> Dict[str, Any]:
    if comp_name not in COMPONENT_DEFAULTS:
        raise ValueError(f"Unknown component: {comp_name}")
    comps = obj.setdefault("components", {})
    if comp_name not in comps:
        comps[comp_name] = copy.deepcopy(COMPONENT_DEFAULTS[comp_name])
    return comps[comp_name]


def remove_component(obj: Dict[str, Any], comp_name: str) -> bool:
    if comp_name == "Transform":
        return False
    comps = obj.get("components", {})
    if comp_name in comps:
        del comps[comp_name]
        return True
    return False


def apply_behavior_preset(obj: Dict[str, Any], preset_name: str) -> Dict[str, Any]:
    """Attach and configure a ready-made behavior bundle on a GameObject."""
    preset = BEHAVIOR_PRESETS.get(preset_name)
    if not preset:
        raise ValueError(f"Unknown behavior preset: {preset_name}")
    if preset.get("tag"):
        obj["tag"] = preset["tag"]
    comps = obj.setdefault("components", {})
    for cname, patch in preset.get("components", {}).items():
        if cname not in comps:
            comps[cname] = copy.deepcopy(COMPONENT_DEFAULTS[cname])
        comps[cname].update(copy.deepcopy(patch))
    return obj


def create_prefab(project: Dict[str, Any], obj: Dict[str, Any], prefab_name: Optional[str] = None) -> Dict[str, Any]:
    """Save a reusable Prefab template from an existing GameObject."""
    pid = f"prefab_{uuid.uuid4().hex[:8]}"
    pname = (prefab_name or obj.get("name") or "Prefab").strip()
    blueprint = copy.deepcopy(obj)
    blueprint["prefab_id"] = pid
    prefab = {
        "id": pid,
        "name": pname,
        "blueprint": blueprint,
        "updated_at": _now_iso(),
    }
    project.setdefault("prefabs", {})[pid] = prefab
    obj["prefab_id"] = pid
    return prefab


def instantiate_prefab(
    project: Dict[str, Any],
    scene: Dict[str, Any],
    prefab_id: str,
    x: float = 180.0,
    y: float = 180.0,
) -> Dict[str, Any]:
    """Instantiate a linked prefab copy into the given scene."""
    prefab = project.get("prefabs", {}).get(prefab_id)
    if not prefab:
        raise KeyError(f"Prefab not found: {prefab_id}")
    inst = copy.deepcopy(prefab["blueprint"])
    inst["id"] = f"obj_{uuid.uuid4().hex[:8]}"
    inst["prefab_id"] = prefab_id
    tr = inst.setdefault("components", {}).setdefault("Transform", copy.deepcopy(COMPONENT_DEFAULTS["Transform"]))
    tr["x"] = float(x)
    tr["y"] = float(y)
    scene.setdefault("objects", []).append(inst)
    return inst


def update_prefab_and_sync_instances(
    project: Dict[str, Any],
    prefab_id: str,
    updated_components: Dict[str, Dict[str, Any]],
) -> int:
    """Update a Prefab and push changes to all linked instances across all scenes, preserving instance X/Y."""
    prefab = project.get("prefabs", {}).get(prefab_id)
    if not prefab:
        raise KeyError(f"Prefab not found: {prefab_id}")
    bp = prefab["blueprint"]
    for cname, vals in updated_components.items():
        if cname in bp["components"]:
            bp["components"][cname].update(copy.deepcopy(vals))
        elif cname in COMPONENT_DEFAULTS:
            base = copy.deepcopy(COMPONENT_DEFAULTS[cname])
            base.update(copy.deepcopy(vals))
            bp["components"][cname] = base
    prefab["updated_at"] = _now_iso()

    synced = 0
    for sc in project.get("scenes", []):
        for obj in sc.get("objects", []):
            if obj.get("prefab_id") != prefab_id:
                continue
            orig_tr = copy.deepcopy(obj.get("components", {}).get("Transform", {}))
            orig_x = orig_tr.get("x", 0.0)
            orig_y = orig_tr.get("y", 0.0)
            obj["components"] = copy.deepcopy(bp["components"])
            obj["components"].setdefault("Transform", copy.deepcopy(COMPONENT_DEFAULTS["Transform"]))
            obj["components"]["Transform"]["x"] = orig_x
            obj["components"]["Transform"]["y"] = orig_y
            synced += 1
    return synced


# ═══════════════════════════════════════════════════════════════════════════
# Visual Event ("When -> If -> Do") Validator
# ═══════════════════════════════════════════════════════════════════════════

def validate_events(scene: Dict[str, Any]) -> List[Dict[str, str]]:
    """Validate visual event rules for missing triggers, unknown conditions, or empty actions."""
    issues: List[Dict[str, str]] = []
    for ev in scene.get("events", []):
        eid = str(ev.get("id", "?"))
        name = ev.get("name", eid)
        when = ev.get("when") or {}
        trig = when.get("trigger", "")
        if trig not in EVENT_TRIGGERS:
            issues.append(
                {
                    "event_id": eid,
                    "severity": "error",
                    "message": f"Rule '{name}': unknown or missing trigger '{trig}'.",
                }
            )
        if trig in ("on_collision_enter", "on_trigger_enter") and not when.get("target_tag"):
            issues.append(
                {
                    "event_id": eid,
                    "severity": "warning",
                    "message": f"Rule '{name}': collision/trigger event should specify a target_tag.",
                }
            )
        cond = ev.get("if_cond") or {}
        ctype = cond.get("type", "always")
        if ctype not in EVENT_CONDITIONS:
            issues.append(
                {
                    "event_id": eid,
                    "severity": "error",
                    "message": f"Rule '{name}': invalid condition '{ctype}'.",
                }
            )
        actions = ev.get("do") or []
        if not actions:
            issues.append(
                {
                    "event_id": eid,
                    "severity": "error",
                    "message": f"Rule '{name}': 'Do' action list is empty.",
                }
            )
        for act in actions:
            atype = act.get("action", "")
            if atype not in EVENT_ACTIONS:
                issues.append(
                    {
                        "event_id": eid,
                        "severity": "error",
                        "message": f"Rule '{name}': unsupported action '{atype}'.",
                    }
                )
    return issues


# ═══════════════════════════════════════════════════════════════════════════
# Asset Import & Missing Asset Detection
# ═══════════════════════════════════════════════════════════════════════════

def parse_obj_mesh(raw_bytes: bytes, max_faces: int = 800) -> Dict[str, Any]:
    """Parse a Wavefront .OBJ file into normalized [-0.5, 0.5] vertices & triangular faces."""
    text = raw_bytes.decode("utf-8", errors="ignore")
    raw_verts: List[List[float]] = []
    faces: List[List[int]] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if parts[0] == "v" and len(parts) >= 4:
            try:
                raw_verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
            except ValueError:
                continue
        elif parts[0] == "f" and len(parts) >= 4:
            idxs: List[int] = []
            for tok in parts[1:]:
                vtok = tok.split("/")[0]
                if not vtok:
                    continue
                try:
                    vi = int(vtok)
                    idx = vi - 1 if vi > 0 else len(raw_verts) + vi
                    if 0 <= idx < len(raw_verts):
                        idxs.append(idx)
                except ValueError:
                    continue
            for i in range(1, len(idxs) - 1):
                faces.append([idxs[0], idxs[i], idxs[i + 1]])
                if len(faces) >= max_faces:
                    break
        if len(faces) >= max_faces:
            break

    if not raw_verts:
        return {"vertices": [], "faces": [], "vertex_count": 0, "face_count": 0}

    xs = [v[0] for v in raw_verts]
    ys = [v[1] for v in raw_verts]
    zs = [v[2] for v in raw_verts]
    cx = (min(xs) + max(xs)) * 0.5
    cy = (min(ys) + max(ys)) * 0.5
    cz = (min(zs) + max(zs)) * 0.5
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1e-6)
    norm_verts = [
        [round((v[0] - cx) / span, 4), round((v[1] - cy) / span, 4), round((v[2] - cz) / span, 4)]
        for v in raw_verts
    ]
    return {
        "vertices": norm_verts,
        "faces": faces,
        "vertex_count": len(norm_verts),
        "face_count": len(faces),
    }


def _classify_asset(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}:
        return "image"
    if ext in {".mp3", ".wav", ".ogg", ".m4a"}:
        return "audio"
    if ext in {".ttf", ".otf", ".woff", ".woff2"}:
        return "font"
    if ext == ".obj":
        return "model3d"
    return "data"


def import_asset(
    project: Dict[str, Any],
    filename: str,
    raw_bytes: bytes,
    tags: Optional[List[str]] = None,
    root_dir: Path = PROJECTS_ROOT,
) -> Dict[str, Any]:
    """Store an uploaded asset in the project's assets/ directory and attach metadata."""
    slug = project.get("slug") or slugify(project.get("name", "game"))
    safe_name = Path(filename).name
    asset_dir = Path(root_dir) / slug / "assets"
    asset_dir.mkdir(parents=True, exist_ok=True)
    out_path = asset_dir / safe_name
    out_path.write_bytes(raw_bytes)

    mime, _ = mimetypes.guess_type(safe_name)
    mime = mime or "application/octet-stream"
    cat = _classify_asset(safe_name)
    data_uri = ""
    if len(raw_bytes) <= 2_000_000 and cat in ("image", "audio"):
        b64 = base64.b64encode(raw_bytes).decode("ascii")
        data_uri = f"data:{mime};base64,{b64}"

    asset: Dict[str, Any] = {
        "id": f"asset_{uuid.uuid4().hex[:8]}",
        "name": safe_name,
        "category": cat,
        "mime": mime,
        "size_bytes": len(raw_bytes),
        "tags": list(tags or [cat]),
        "rel_path": f"assets/{safe_name}",
        "data_uri": data_uri,
        "added_at": _now_iso(),
    }
    if cat == "model3d":
        asset["mesh_data"] = parse_obj_mesh(raw_bytes)
    assets = project.setdefault("assets", [])
    # Replace existing asset entry with same filename if re-imported
    project["assets"] = [a for a in assets if a.get("name") != safe_name]
    project["assets"].append(asset)
    return asset


def delete_asset(project: Dict[str, Any], asset_id: str, root_dir: Path = PROJECTS_ROOT) -> bool:
    slug = project.get("slug") or slugify(project.get("name", "game"))
    remaining = []
    removed = False
    for a in project.get("assets", []):
        if a.get("id") == asset_id:
            removed = True
            fpath = Path(root_dir) / slug / a.get("rel_path", "")
            if fpath.exists():
                fpath.unlink(missing_ok=True)
        else:
            remaining.append(a)
    project["assets"] = remaining
    return removed


def detect_missing_assets(project: Dict[str, Any], root_dir: Path = PROJECTS_ROOT) -> List[str]:
    """Detect asset files missing from disk or referenced by components without an imported asset."""
    slug = project.get("slug") or slugify(project.get("name", "game"))
    pdir = Path(root_dir) / slug
    known_names = set()
    missing: List[str] = []

    for a in project.get("assets", []):
        name = a.get("name", "")
        known_names.add(name)
        rel = a.get("rel_path", "")
        if rel and not (pdir / rel).exists():
            missing.append(f"Missing asset file on disk: {rel}")

    for sc in project.get("scenes", []):
        for obj in sc.get("objects", []):
            sr = obj.get("components", {}).get("SpriteRenderer", {})
            sa = (sr.get("sprite_asset") or "").strip()
            if sa and sa not in known_names:
                missing.append(f"Object '{obj.get('name')}' references missing sprite '{sa}'")
            aus = obj.get("components", {}).get("AudioSource", {})
            ca = (aus.get("clip_asset") or "").strip()
            if ca and ca not in known_names:
                missing.append(f"Object '{obj.get('name')}' references missing audio '{ca}'")
            mr = obj.get("components", {}).get("MeshRenderer", {})
            ma = (mr.get("custom_obj_asset") or "").strip()
            if ma and ma not in known_names:
                missing.append(f"Object '{obj.get('name')}' references missing 3D model '{ma}'")
    return missing


# ═══════════════════════════════════════════════════════════════════════════
# Undo / Redo Snapshot Manager
# ═══════════════════════════════════════════════════════════════════════════

class UndoRedoStack:
    """Snapshot stack for editor Undo / Redo actions."""

    def __init__(self, max_depth: int = 40):
        self.max_depth = max_depth
        self._undo: List[Dict[str, Any]] = []
        self._redo: List[Dict[str, Any]] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def push(self, state: Dict[str, Any]) -> None:
        self._undo.append(copy.deepcopy(state))
        if len(self._undo) > self.max_depth:
            self._undo.pop(0)
        self._redo.clear()

    def undo(self, current: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self._undo:
            return None
        self._redo.append(copy.deepcopy(current))
        return self._undo.pop()

    def redo(self, current: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self._redo:
            return None
        self._undo.append(copy.deepcopy(current))
        return self._redo.pop()
