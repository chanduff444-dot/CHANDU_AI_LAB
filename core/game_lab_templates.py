"""
CK LABS — Playable Game Lab Engine Starter Templates
====================================================
7 ready-to-play templates (with prefabs, visual When->If->Do rules, and tutorials):
  1. Skyline Platformer (2 levels, moving/one-way platforms, enemies, checkpoints, coins)
  2. Neon Top-Down Shooter (8-way movement, shooting, spawner, enemy chase + turret)
  3. Dungeon Maze Quest (maze corridors, key switch opening door, patrolling guards)
  4. Hyper Endless Runner (auto-run, double-jump, obstacles, coin arcs)
  5. Crate & Switch Puzzle (pressure triggers, elevator platform, collect-all gems)
  6. 2.5D Isometric Explorer (extruded MeshRenderer blocks, warm lighting, crystals)
  7. Empty Sandbox (clean minimal starter level)
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from core.game_lab_engine import (
    apply_behavior_preset,
    create_prefab,
    make_game_object,
    make_project,
    make_scene,
)


TEMPLATE_CATALOG: Dict[str, Dict[str, Any]] = {
    "Skyline Platformer": {
        "mode": "2D",
        "genre": "2D Platformer (2 Levels)",
        "description": "Jump, double-jump, dash & shoot across rooftops, moving elevators, enemies, checkpoints, and coins.",
        "tags": ["Double Jump", "Moving Platforms", "Checkpoints", "Multi-Scene", "Coins"],
    },
    "Neon Top-Down Shooter": {
        "mode": "2D",
        "genre": "Top-Down Arena Shooter",
        "description": "Free 8-way arena combat with player projectiles, chasing bots, turret shooters, spawner, and medkits.",
        "tags": ["8-Way Movement", "Projectiles", "Spawner", "Eliminate All", "Lights"],
    },
    "Dungeon Maze Quest": {
        "mode": "2D",
        "genre": "Maze & Switch Adventure",
        "description": "Navigate torch-lit dungeon corridors, unlock the sealed exit door via pressure switch, and evade guards.",
        "tags": ["Key Trigger", "Locked Door", "Guard AI", "Line of Sight"],
    },
    "Hyper Endless Runner": {
        "mode": "2D",
        "genre": "Auto-Runner",
        "description": "Sprint automatically across rooftops, double-jump over hazards, grab coin arcs, and beat the clock.",
        "tags": ["Auto-Run", "Timer Challenge", "Double Jump", "High Speed"],
    },
    "Crate & Switch Puzzle": {
        "mode": "2D",
        "genre": "Logic & Platform Puzzle",
        "description": "Activate switches to open security doors, ride vertical elevators, and collect every crystal to win.",
        "tags": ["Collect All", "Switches", "Elevators", "When-If-Do"],
    },
    "2.5D Isometric Explorer": {
        "mode": "2.5D",
        "genre": "2.5D Extruded World",
        "description": "Architectural extruded 3D-style monoliths, dynamic warm lighting, elevated bridges, and sentinel drones.",
        "tags": ["MeshRenderer", "2.5D Extrusion", "Lighting", "Particles"],
    },
    "Empty Sandbox": {
        "mode": "2D",
        "genre": "Blank Level",
        "description": "Minimal floor, Player, Camera, Coin, and Goal so you can build your own world from scratch.",
        "tags": ["Starter", "Minimal", "Custom"],
    },
}


def _ev(
    name: str,
    trigger: str,
    subject_tag: str = "Player",
    target_tag: str = "Collectible",
    cond_type: str = "always",
    cond_val: Any = 0,
    actions: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    return {
        "id": f"ev_{uuid.uuid4().hex[:6]}",
        "name": name,
        "enabled": True,
        "group": "Gameplay",
        "when": {"trigger": trigger, "subject_tag": subject_tag, "target_tag": target_tag},
        "if_cond": {"type": cond_type, "value": cond_val},
        "do": actions or [{"action": "show_message", "target": "", "value": name}],
    }


def _build_platformer(project_name: str) -> Dict[str, Any]:
    # ── Scene 1: Level 1 - Rooftops ─────────────────────────────────────────
    p1 = make_game_object("Hero", "player", x=72, y=420)
    cam1 = make_game_object("Main Camera", "camera", x=72, y=380)

    objs1 = [
        cam1,
        p1,
        # Ground segments with hazard gap
        make_game_object("Floor Start", "platform", x=0, y=540, w=480, h=48),
        make_game_object("Floor Mid", "platform", x=560, y=540, w=440, h=48),
        make_game_object("Floor End", "platform", x=1060, y=540, w=380, h=48),
        # Step ledges & one-way platform
        make_game_object("Step Ledge A", "platform", x=250, y=430, w=150, h=24),
        make_game_object("One-Way Cloud", "one_way_platform", x=450, y=350, w=150, h=18),
        make_game_object("Moving Shuttle", "moving_platform", x=640, y=380, w=130, h=22),
        make_game_object("High Balcony", "platform", x=920, y=300, w=200, h=24),
        # Enemies
        make_game_object("Rooftop Drone", "enemy", x=660, y=496),
        make_game_object("Citadel Guard", "enemy", x=1120, y=496),
        # Hazards
        make_game_object("Pit Spikes", "hazard", x=492, y=548, w=60, h=28),
        make_game_object("Roof Spikes", "hazard", x=840, y=516, w=48, h=24),
        # Collectibles
        make_game_object("Coin 1", "coin", x=290, y=390),
        make_game_object("Coin 2", "coin", x=350, y=390),
        make_game_object("Coin 3", "coin", x=510, y=310),
        make_game_object("Coin 4", "coin", x=720, y=335),
        make_game_object("Coin 5", "coin", x=980, y=258),
        make_game_object("Medkit", "medkit", x=1040, y=256),
        # Checkpoint & Next Level Goal
        make_game_object("Checkpoint 1", "checkpoint", x=600, y=486),
        make_game_object(
            "Level 2 Portal",
            "goal",
            x=1330,
            y=472,
            components={"TriggerZone": {"target_tag": "Player", "event_action": "next_scene", "action_value": "Level 2 - Citadel"}},
        ),
        # Lighting & Particles & Text UI
        make_game_object("Sun Orb Light", "light", x=1330, y=440),
        make_game_object("Goal Sparkles", "particles", x=1345, y=490),
        make_game_object(
            "Title Banner",
            "text",
            x=28,
            y=40,
            components={"TextUI": {"text": "LEVEL 1: SKYLINE ROOFTOPS — Reach the Coral Portal!", "size": 16, "color": "#0f172a"}},
        ),
    ]
    apply_behavior_preset(objs1[9], "Enemy: Patrol & LOS Chase")

    sc1 = make_scene(
        "Level 1 - Rooftops",
        width=1440,
        height=640,
        bg_top="#f8fafc",
        bg_bottom="#dbeafe",
        gravity=980.0,
        objects=objs1,
        rules={
            "win_condition": "reach_goal",
            "lose_condition": "zero_lives",
            "time_limit": 90,
            "starting_health": 5,
            "starting_lives": 3,
            "bgm_enabled": True,
            "bgm_style": "arcade",
        },
        events=[
            _ev(
                "Coin Bonus Feedback",
                "on_trigger_enter",
                subject_tag="Player",
                target_tag="Collectible",
                cond_type="score_gte",
                cond_val=50,
                actions=[{"action": "show_message", "target": "", "value": "50+ Points Bonus Streak!"}],
            )
        ],
    )

    # ── Scene 2: Level 2 - Citadel ─────────────────────────────────────────
    p2 = make_game_object("Hero", "player", x=64, y=440)
    elev = make_game_object(
        "Sky Elevator",
        "moving_platform",
        x=320,
        y=460,
        w=130,
        h=22,
        components={"Waypoint": {"points": [[0.0, 0.0], [0.0, -170.0]], "loop": True, "move_speed": 80.0}},
    )
    turret = make_game_object("Laser Turret", "enemy", x=860, y=318)
    apply_behavior_preset(turret, "Enemy: Turret Shooter")

    objs2 = [
        make_game_object("Main Camera", "camera", x=64, y=400),
        p2,
        make_game_object("Citadel Base", "platform", x=0, y=540, w=1400, h=50),
        elev,
        make_game_object("Upper Bridge", "platform", x=510, y=300, w=280, h=24),
        make_game_object("Turret Deck", "platform", x=820, y=360, w=220, h=24),
        make_game_object("Final Crown Ledge", "platform", x=1120, y=260, w=240, h=26),
        turret,
        make_game_object("Guard Patrol", "enemy", x=600, y=256),
        make_game_object("Spike Trap", "hazard", x=520, y=516, w=180, h=24),
        make_game_object("Star Gem 1", "coin", x=375, y=270),
        make_game_object("Star Gem 2", "coin", x=620, y=250),
        make_game_object("Star Gem 3", "coin", x=920, y=310),
        make_game_object("Citadel Goal", "goal", x=1260, y=192),
        make_game_object(
            "Level 2 Banner",
            "text",
            x=28,
            y=40,
            components={"TextUI": {"text": "LEVEL 2: COBALT CITADEL — Ride the Elevator to Victory!", "size": 16, "color": "#0f172a"}},
        ),
    ]
    sc2 = make_scene(
        "Level 2 - Citadel",
        width=1400,
        height=640,
        bg_top="#eff6ff",
        bg_bottom="#c7d2fe",
        gravity=980.0,
        objects=objs2,
        rules={"win_condition": "reach_goal", "lose_condition": "zero_lives", "time_limit": 90, "starting_health": 5, "starting_lives": 3, "bgm_enabled": True},
    )

    tutorial = (
        "1. Press ▶ Play inside the viewport (or Arrow/WASD + Space).\n"
        "2. Collect coins (+10), grab the Checkpoint (cyan diamond), avoid red spikes, and jump onto the moving platform.\n"
        "3. Enter the Coral Portal to advance to Level 2 - Citadel.\n"
        "4. Stop playback and drag any platform, enemy, or coin directly on the canvas — then inspect its 22 components below!"
    )
    proj = make_project(project_name, mode="2D", template="Skyline Platformer", scenes=[sc1, sc2], tutorial=tutorial)
    create_prefab(proj, objs1[12], "Gold Coin Prefab")
    return proj


def _build_topdown_shooter(project_name: str) -> Dict[str, Any]:
    player = make_game_object("Striker", "player", x=480, y=320)
    apply_behavior_preset(player, "Player: Top-Down 8-Way Shooter")

    enemies = []
    for idx, (ex, ey, preset) in enumerate(
        [
            (160, 140, "Enemy: Patrol & LOS Chase"),
            (860, 150, "Enemy: Turret Shooter"),
            (180, 500, "Enemy: Patrol & LOS Chase"),
            (840, 490, "Enemy: Boss Multi-Phase"),
        ],
        start=1,
    ):
        e = make_game_object(f"Arena Bot {idx}", "enemy", x=ex, y=ey)
        apply_behavior_preset(e, preset)
        e["components"]["Rigidbody"]["gravity_scale"] = 0.0
        enemies.append(e)

    objs = [
        make_game_object("Main Camera", "camera", x=480, y=320),
        player,
        # Arena perimeter walls
        make_game_object("Top Wall", "platform", x=0, y=0, w=1040, h=28),
        make_game_object("Bottom Wall", "platform", x=0, y=612, w=1040, h=28),
        make_game_object("Left Wall", "wall", x=0, y=28, w=28, h=584),
        make_game_object("Right Wall", "wall", x=1012, y=28, w=28, h=584),
        # Interior tactical cover pillars
        make_game_object("Pillar NW", "platform", x=280, y=210, w=96, h=48),
        make_game_object("Pillar NE", "platform", x=660, y=210, w=96, h=48),
        make_game_object("Pillar SW", "platform", x=280, y=400, w=96, h=48),
        make_game_object("Pillar SE", "platform", x=660, y=400, w=96, h=48),
        *enemies,
        make_game_object("Bot Spawner", "spawner", x=500, y=90),
        make_game_object("Medkit", "medkit", x=500, y=520),
        make_game_object("Energy Core 1", "coin", x=500, y=200),
        make_game_object("Energy Core 2", "coin", x=140, y=320),
        make_game_object("Energy Core 3", "coin", x=880, y=320),
        make_game_object("Arena Light", "light", x=500, y=320),
        make_game_object(
            "Shooter HUD Text",
            "text",
            x=44,
            y=44,
            components={"TextUI": {"text": "NEON ARENA: WASD Move · F / Click to Fire · Eliminate All Bots!", "size": 15, "color": "#e2e8f0"}},
        ),
    ]
    sc = make_scene(
        "Neon Arena",
        width=1040,
        height=640,
        bg_top="#0b1528",
        bg_bottom="#1e293b",
        gravity=0.0,
        objects=objs,
        rules={"win_condition": "eliminate_all", "lose_condition": "zero_lives", "time_limit": 120, "starting_health": 6, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="2D",
        template="Neon Top-Down Shooter",
        scenes=[sc],
        tutorial="Move with WASD/Arrows in 8 directions and press F or click anywhere on the canvas to fire projectiles and eliminate all Arena Bots.",
    )


def _build_maze(project_name: str) -> Dict[str, Any]:
    player = make_game_object("Explorer", "player", x=60, y=64)
    apply_behavior_preset(player, "Player: Top-Down 8-Way Shooter")
    player["components"]["CharacterController"]["speed"] = 225.0

    guard1 = make_game_object("Maze Guard 1", "enemy", x=450, y=240)
    apply_behavior_preset(guard1, "Enemy: Patrol & LOS Chase")
    guard1["components"]["Rigidbody"]["gravity_scale"] = 0.0

    guard2 = make_game_object("Maze Guard 2", "enemy", x=680, y=470)
    apply_behavior_preset(guard2, "Enemy: Patrol & LOS Chase")
    guard2["components"]["Rigidbody"]["gravity_scale"] = 0.0

    locked_door = make_game_object("Vault Door", "door", x=840, y=450, w=32, h=140)
    key_switch = make_game_object(
        "Golden Key Switch",
        "trigger",
        x=180,
        y=500,
        components={"TriggerZone": {"target_tag": "Player", "event_action": "open_door", "action_value": "Vault Door", "once": True}},
    )

    objs = [
        make_game_object("Main Camera", "camera", x=300, y=300),
        player,
        make_game_object("Wall North", "platform", x=0, y=0, w=1040, h=28),
        make_game_object("Wall South", "platform", x=0, y=612, w=1040, h=28),
        make_game_object("Wall West", "wall", x=0, y=28, w=28, h=584),
        make_game_object("Wall East", "wall", x=1012, y=28, w=28, h=584),
        make_game_object("Maze Divider 1", "wall", x=240, y=28, w=28, h=380),
        make_game_object("Maze Divider 2", "platform", x=268, y=160, w=340, h=28),
        make_game_object("Maze Divider 3", "wall", x=600, y=160, w=28, h=310),
        make_game_object("Maze Divider 4", "platform", x=120, y=408, w=320, h=28),
        make_game_object("Vault Wall Top", "wall", x=840, y=28, w=32, h=422),
        locked_door,
        key_switch,
        guard1,
        guard2,
        make_game_object("Relic 1", "coin", x=430, y=88),
        make_game_object("Relic 2", "coin", x=440, y=500),
        make_game_object("Exit Portal", "goal", x=930, y=505),
        make_game_object("Torch Light", "light", x=190, y=500),
        make_game_object(
            "Maze Clue",
            "text",
            x=44,
            y=40,
            components={"TextUI": {"text": "MAZE QUEST: Grab the Purple Key Switch (bottom-left) to open the Vault Door!", "size": 15, "color": "#0f172a"}},
        ),
    ]
    sc = make_scene(
        "Dungeon Maze",
        width=1040,
        height=640,
        bg_top="#f8fafc",
        bg_bottom="#e2e8f0",
        gravity=0.0,
        objects=objs,
        rules={"win_condition": "reach_goal", "lose_condition": "zero_lives", "time_limit": 100, "starting_health": 4, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="2D",
        template="Dungeon Maze Quest",
        scenes=[sc],
        tutorial="Explore the maze with WASD/Arrows, touch the Purple Key Switch at bottom-left to unlock the Vault Door, and reach the Coral Exit Portal.",
    )


def _build_runner(project_name: str) -> Dict[str, Any]:
    player = make_game_object("Sprinter", "player", x=90, y=440)
    apply_behavior_preset(player, "Player: Endless Runner Auto-Run")

    objs = [
        make_game_object("Main Camera", "camera", x=90, y=400),
        player,
        make_game_object("Track Floor", "platform", x=0, y=530, w=2400, h=60),
        make_game_object("High Rail 1", "one_way_platform", x=440, y=410, w=180, h=18),
        make_game_object("High Rail 2", "one_way_platform", x=1020, y=380, w=210, h=18),
        make_game_object("High Rail 3", "one_way_platform", x=1620, y=395, w=210, h=18),
        make_game_object("Hurdle 1", "hazard", x=360, y=504, w=40, h=26),
        make_game_object("Hurdle 2", "hazard", x=740, y=504, w=54, h=26),
        make_game_object("Hurdle 3", "hazard", x=1320, y=504, w=54, h=26),
        make_game_object("Hurdle 4", "hazard", x=1920, y=504, w=54, h=26),
        make_game_object("Air Drone", "enemy", x=1480, y=474),
        make_game_object("Coin Arc 1", "coin", x=470, y=365),
        make_game_object("Coin Arc 2", "coin", x=530, y=365),
        make_game_object("Coin Arc 3", "coin", x=1080, y=335),
        make_game_object("Coin Arc 4", "coin", x=1140, y=335),
        make_game_object("Coin Arc 5", "coin", x=1690, y=350),
        make_game_object("Finish Line", "goal", x=2240, y=462),
        make_game_object(
            "Runner Prompt",
            "text",
            x=40,
            y=40,
            components={"TextUI": {"text": "AUTO-RUNNER: Press Space / W / Up to Jump & Double-Jump!", "size": 16, "color": "#0f172a"}},
        ),
    ]
    sc = make_scene(
        "Hyper Track",
        width=2400,
        height=640,
        bg_top="#fff7ed",
        bg_bottom="#fed7aa",
        gravity=1080.0,
        objects=objs,
        rules={"win_condition": "reach_goal", "lose_condition": "zero_lives", "time_limit": 45, "starting_health": 3, "starting_lives": 2, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="2D",
        template="Hyper Endless Runner",
        scenes=[sc],
        tutorial="Your character runs forward automatically! Time your Space/Up jumps and mid-air double-jumps to clear spikes and reach the Finish Line before time runs out.",
    )


def _build_puzzle(project_name: str) -> Dict[str, Any]:
    player = make_game_object("Solver", "player", x=80, y=450)
    elev = make_game_object(
        "Puzzle Elevator",
        "moving_platform",
        x=350,
        y=460,
        w=130,
        h=20,
        components={"Waypoint": {"points": [[0.0, 0.0], [0.0, -210.0]], "loop": True, "move_speed": 75.0}},
    )
    gate = make_game_object("Gem Gate", "door", x=760, y=140, w=28, h=140)
    switch = make_game_object(
        "Gate Switch",
        "trigger",
        x=160,
        y=230,
        components={"TriggerZone": {"target_tag": "Player", "event_action": "open_door", "action_value": "Gem Gate", "once": True}},
    )

    objs = [
        make_game_object("Main Camera", "camera", x=480, y=320),
        player,
        make_game_object("Base Floor", "platform", x=0, y=530, w=960, h=50),
        make_game_object("Upper Left Ledge", "platform", x=80, y=280, w=220, h=22),
        make_game_object("Upper Right Ledge", "platform", x=530, y=280, w=380, h=22),
        make_game_object("Roof", "platform", x=740, y=110, w=180, h=28),
        elev,
        gate,
        switch,
        make_game_object("Crystal 1", "coin", x=220, y=485),
        make_game_object("Crystal 2", "coin", x=110, y=240),
        make_game_object("Crystal 3", "coin", x=620, y=236),
        make_game_object("Crystal 4", "coin", x=840, y=236),
        make_game_object("Puzzle Goal", "goal", x=860, y=212),
        make_game_object(
            "Puzzle Text",
            "text",
            x=30,
            y=38,
            components={"TextUI": {"text": "CRATE & SWITCH PUZZLE: Flip the Switch, Unlock the Gate & Collect ALL 4 Crystals!", "size": 15, "color": "#0f172a"}},
        ),
    ]
    sc = make_scene(
        "Logic Chamber",
        width=960,
        height=600,
        bg_top="#f0fdf4",
        bg_bottom="#dcfce7",
        gravity=980.0,
        objects=objs,
        rules={"win_condition": "collect_all", "lose_condition": "zero_lives", "time_limit": 90, "starting_health": 5, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="2D",
        template="Crate & Switch Puzzle",
        scenes=[sc],
        tutorial="Ride the vertical elevator, step onto the Purple Gate Switch on the upper left ledge to open the Gem Gate, and collect every single crystal to win!",
    )


def _build_isometric_25d(project_name: str) -> Dict[str, Any]:
    player = make_game_object("Voyager", "player", x=80, y=430)
    player["components"]["MeshRenderer"] = {"enabled": True, "model": "pillar", "material": "architectural", "color": "#2563eb", "top_color": "#93c5fd", "depth_z": 26.0, "texture_asset": ""}

    def _plat_25d(name: str, x: float, y: float, w: float, h: float, col: str = "#0b1528", top: str = "#475569"):
        o = make_game_object(name, "platform", x=x, y=y, w=w, h=h)
        o["components"]["SpriteRenderer"]["color"] = col
        o["components"]["MeshRenderer"] = {"enabled": True, "model": "box", "material": "architectural", "color": col, "top_color": top, "depth_z": 28.0, "texture_asset": ""}
        return o

    objs = [
        make_game_object("Main Camera", "camera", x=480, y=320),
        player,
        _plat_25d("Monolith Base", 0, 520, 1200, 60, "#0b1528", "#334155"),
        _plat_25d("Arch Terrace A", 230, 410, 190, 28, "#1d4ed8", "#60a5fa"),
        _plat_25d("Arch Terrace B", 490, 320, 210, 28, "#0b1528", "#475569"),
        _plat_25d("Coral Citadel Deck", 780, 240, 260, 28, "#ea580c", "#fb8c6c"),
        make_game_object("Orbital Sentinel", "enemy", x=550, y=274),
        make_game_object("Prism 1", "coin", x=310, y=365),
        make_game_object("Prism 2", "coin", x=580, y=275),
        make_game_object("Prism 3", "coin", x=840, y=195),
        make_game_object("Sun Light", "light", x=880, y=180),
        make_game_object("Arch Sparkles", "particles", x=960, y=190),
        make_game_object("Isometric Beacon", "goal", x=960, y=172),
        make_game_object(
            "2.5D Banner",
            "text",
            x=32,
            y=38,
            components={"TextUI": {"text": "2.5D ARCHITECTURAL WORLD — Extruded MeshRenderer Depth Active", "size": 16, "color": "#0f172a"}},
        ),
    ]
    sc = make_scene(
        "Architectural 2.5D",
        width=1200,
        height=620,
        bg_top="#f8f9fb",
        bg_bottom="#e0e7ff",
        gravity=980.0,
        mode="2.5D",
        objects=objs,
        rules={"win_condition": "reach_goal", "lose_condition": "zero_lives", "time_limit": 90, "starting_health": 5, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="2.5D",
        template="2.5D Isometric Explorer",
        scenes=[sc],
        tutorial="Switch objects to MeshRenderer and adjust Depth Z to build extruded 2.5D architectural levels with point lights and particle emitters.",
    )


def _build_empty_sandbox(project_name: str) -> Dict[str, Any]:
    objs = [
        make_game_object("Main Camera", "camera", x=480, y=320),
        make_game_object("Player", "player", x=100, y=440),
        make_game_object("Ground Floor", "platform", x=0, y=520, w=960, h=60),
        make_game_object("Starter Coin", "coin", x=440, y=460),
        make_game_object("Goal Flag", "goal", x=840, y=452),
    ]
    sc = make_scene("Sandbox Level", width=960, height=580, objects=objs)
    return make_project(
        project_name,
        mode="2D",
        template="Empty Sandbox",
        scenes=[sc],
        tutorial="Use the canvas toolbar or Tab 1 Hierarchy to drop Platforms, Enemies, Lights, and Trigger Zones into your custom sandbox.",
    )


def build_template_project(template_name: str, project_name: Optional[str] = None) -> Dict[str, Any]:
    """Instantiate a full playable project from one of the 7 starter templates."""
    builders = {
        "Skyline Platformer": _build_platformer,
        "Neon Top-Down Shooter": _build_topdown_shooter,
        "Dungeon Maze Quest": _build_maze,
        "Hyper Endless Runner": _build_runner,
        "Crate & Switch Puzzle": _build_puzzle,
        "2.5D Isometric Explorer": _build_isometric_25d,
        "Empty Sandbox": _build_empty_sandbox,
    }
    fn = builders.get(template_name, _build_platformer)
    title = (project_name or template_name).strip()
    return fn(title)
