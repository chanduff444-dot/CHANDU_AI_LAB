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
    "3D Cyber Parkour": {
        "mode": "3D",
        "genre": "3D Third-Person Platformer",
        "description": "True 3D modelled world with articulated 3D Mech Hero, stepped floating monoliths, patrolling Sentinel Drones, spinning 3D rings, and Coral Portal.",
        "tags": ["True 3D", "Third-Person Cam", "Double Jump", "3D Drones", "Blaster"],
    },
    "3D Apex Racing": {
        "mode": "3D",
        "genre": "3D Arcade Car Racer",
        "description": "Drive a 3D racing car around a walled circuit with steering physics, Shift nitro boost, live KM/H speedometer, boost rings, and finish portal.",
        "tags": ["True 3D", "3D Vehicle", "Nitro Boost", "Speedometer", "Racing"],
    },
    "3D Mech Arena FPS": {
        "mode": "3D",
        "genre": "3D First-Person Shooter",
        "description": "First-person perspective inside an architectural 3D columned arena with aiming reticle, rapid 3D laser fire, and hostile drone waves.",
        "tags": ["True 3D", "First-Person FPS", "Reticle Aim", "Eliminate All"],
    },
    "3D Bastion Defense": {
        "mode": "3D",
        "genre": "3D Strategy / Tower Defense",
        "description": "Command a tactical 3D arena! Click purple Build Pads to construct auto-aiming 3D laser defense turrets and repel incoming drone waves.",
        "tags": ["True 3D", "Tower Defense", "Build Pads", "Auto-Turrets", "Waves"],
    },
    "Blank 3D World": {
        "mode": "3D",
        "genre": "Blank 3D Sandbox",
        "description": "Clean 3D ground stage with 3D Hero, starter block, ring, and portal — drop any of 12 3D models or import .OBJ meshes.",
        "tags": ["True 3D", ".OBJ Ready", "Orbit Editor", "Custom"],
    },
    "Skyline Platformer": {
        "mode": "2D",
        "genre": "2D Platformer (2 Levels)",
        "description": "Jump, double-jump, dash & shoot across rooftops, moving elevators, enemies, checkpoints, and coins.",
        "tags": ["2D Engine", "Double Jump", "Moving Platforms", "Checkpoints", "Multi-Scene"],
    },
    "Neon Top-Down Shooter": {
        "mode": "2D",
        "genre": "2D Top-Down Arena Shooter",
        "description": "Free 8-way arena combat with player projectiles, chasing bots, turret shooters, spawner, and medkits.",
        "tags": ["2D Engine", "8-Way Movement", "Projectiles", "Spawner", "Eliminate All"],
    },
    "Dungeon Maze Quest": {
        "mode": "2D",
        "genre": "2D Maze & Switch Adventure",
        "description": "Navigate torch-lit dungeon corridors, unlock the sealed exit door via pressure switch, and evade guards.",
        "tags": ["2D Engine", "Key Trigger", "Locked Door", "Guard AI"],
    },
    "Hyper Endless Runner": {
        "mode": "2D",
        "genre": "2D Auto-Runner",
        "description": "Sprint automatically across rooftops, double-jump over hazards, grab coin arcs, and beat the clock.",
        "tags": ["2D Engine", "Auto-Run", "Timer Challenge", "Double Jump"],
    },
    "Crate & Switch Puzzle": {
        "mode": "2D",
        "genre": "2D Logic & Platform Puzzle",
        "description": "Activate switches to open security doors, ride vertical elevators, and collect every crystal to win.",
        "tags": ["2D Engine", "Collect All", "Switches", "Elevators"],
    },
    "2.5D Isometric Explorer": {
        "mode": "2.5D",
        "genre": "2.5D Extruded World",
        "description": "Architectural extruded 2.5D monoliths, dynamic warm lighting, elevated bridges, and sentinel drones.",
        "tags": ["2.5D", "MeshRenderer", "Lighting", "Particles"],
    },
    "Empty Sandbox": {
        "mode": "2D",
        "genre": "Blank 2D Level",
        "description": "Minimal floor, Player, Camera, Coin, and Goal so you can build your own 2D world from scratch.",
        "tags": ["2D Engine", "Starter", "Minimal"],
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


def _build_3d_parkour(project_name: str) -> Dict[str, Any]:
    hero = make_game_object("Mech Hero", "player_3d", x=0, y=42, z=-260)
    objs = [
        hero,
        make_game_object("Start Plaza", "block_3d", x=0, y=0, z=-240, w=280, h=40, d=220),
        make_game_object("Terrace Step 1", "block_3d", x=0, y=38, z=-30, w=210, h=42, d=150),
        make_game_object("Terrace Step 2", "block_3d", x=180, y=78, z=140, w=210, h=44, d=160),
        make_game_object("Summit Citadel", "block_3d", x=-20, y=118, z=330, w=260, h=42, d=200),
        make_game_object("Cobalt Pillar L", "pillar_3d", x=-210, y=0, z=40, w=54, h=170, d=54),
        make_game_object("Cobalt Pillar R", "pillar_3d", x=270, y=0, z=-40, w=54, h=150, d=54),
        make_game_object("Pine Tree 1", "tree_3d", x=-230, y=0, z=-210),
        make_game_object("Pine Tree 2", "tree_3d", x=240, y=0, z=310),
        make_game_object("Patrol Drone", "enemy_3d", x=0, y=96, z=-30),
        make_game_object("Summit Sentinel", "enemy_3d", x=-20, y=172, z=300),
        make_game_object("Gold Ring 1", "coin_3d", x=0, y=102, z=-30),
        make_game_object("Gold Ring 2", "coin_3d", x=180, y=144, z=140),
        make_game_object("Gold Ring 3", "coin_3d", x=60, y=178, z=250),
        make_game_object("Sky Checkpoint", "checkpoint_3d", x=180, y=126, z=190),
        make_game_object("Coral Victory Portal", "portal_3d", x=-20, y=160, z=390),
    ]
    sc = make_scene(
        "3D Cyber Skyline",
        width=1600,
        height=1600,
        bg_top="#eef4ff",
        bg_bottom="#dbeafe",
        gravity=980.0,
        mode="3D",
        objects=objs,
        rules={"win_condition": "reach_goal", "lose_condition": "zero_lives", "time_limit": 120, "starting_health": 5, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="3D",
        template="3D Cyber Parkour",
        scenes=[sc],
        tutorial="Drag objects in 3D XZ or Height Y mode, right-drag sky to orbit 3D camera, and press ▶ Play 3D (WASD Move, Q/E Orbit, Space Double-Jump, F Shoot)!",
    )


def _build_3d_racing(project_name: str) -> Dict[str, Any]:
    car = make_game_object("Apex GT", "car_3d", x=-200, y=2, z=-280)
    objs = [
        car,
        # Outer Circuit Walls
        make_game_object("North Barrier", "block_3d", x=0, y=0, z=520, w=960, h=46, d=44),
        make_game_object("South Barrier", "block_3d", x=0, y=0, z=-520, w=960, h=46, d=44),
        make_game_object("West Barrier", "block_3d", x=-480, y=0, z=0, w=44, h=46, d=1040),
        make_game_object("East Barrier", "block_3d", x=480, y=0, z=0, w=44, h=46, d=1040),
        # Central Track Island & Monuments
        make_game_object("Center Island", "block_3d", x=0, y=0, z=0, w=220, h=52, d=420),
        make_game_object("Apex Pyramid", "pyramid_3d", x=0, y=52, z=0, w=110, h=120, d=110),
        make_game_object("Track Tree NW", "tree_3d", x=-340, y=0, z=360),
        make_game_object("Track Tree NE", "tree_3d", x=340, y=0, z=360),
        make_game_object("Track Tree SE", "tree_3d", x=340, y=0, z=-340),
        make_game_object("Speed Ring 1", "coin_3d", x=-200, y=16, z=0),
        make_game_object("Speed Ring 2", "coin_3d", x=0, y=16, z=360),
        make_game_object("Speed Ring 3", "coin_3d", x=220, y=16, z=80),
        make_game_object("Speed Ring 4", "coin_3d", x=220, y=16, z=-280),
        make_game_object("Pit Checkpoint", "checkpoint_3d", x=220, y=12, z=320),
        make_game_object("Finish Arch Portal", "portal_3d", x=-200, y=0, z=360),
    ]
    sc = make_scene(
        "Apex 3D Circuit",
        width=1400,
        height=1400,
        bg_top="#fff7ed",
        bg_bottom="#dbeafe",
        gravity=980.0,
        mode="3D",
        objects=objs,
        rules={"win_condition": "reach_goal", "lose_condition": "timer_expired", "time_limit": 75, "starting_health": 5, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="3D",
        template="3D Apex Racing",
        scenes=[sc],
        tutorial="Drive with W/S (or Up/Down) and steer with A/D (or Left/Right). Hold Shift for Nitro Boost! Hit the Finish Portal around the circuit.",
    )


def _build_3d_fps(project_name: str) -> Dict[str, Any]:
    fps_player = make_game_object("Mech Striker", "player_3d", x=0, y=2, z=-300)
    apply_behavior_preset(fps_player, "3D Player: First-Person FPS")
    d1 = make_game_object("Target Drone 1", "enemy_3d", x=-180, y=42, z=80)
    d2 = make_game_object("Target Drone 2", "enemy_3d", x=180, y=42, z=120)
    d3 = make_game_object("Boss Drone", "enemy_3d", x=0, y=58, z=280, w=58, h=58, d=58)
    d3["components"]["Health"] = {"enabled": True, "current": 6, "maximum": 6, "destroy_on_zero": True}
    d3["components"]["EnemyController"]["shoot_interval"] = 1.6

    objs = [
        fps_player,
        make_game_object("Arena Wall N", "block_3d", x=0, y=0, z=440, w=880, h=96, d=40),
        make_game_object("Arena Wall S", "block_3d", x=0, y=0, z=-440, w=880, h=96, d=40),
        make_game_object("Arena Wall W", "block_3d", x=-440, y=0, z=0, w=40, h=96, d=880),
        make_game_object("Arena Wall E", "block_3d", x=440, y=0, z=0, w=40, h=96, d=880),
        make_game_object("Cover Pillar NW", "pillar_3d", x=-160, y=0, z=-80),
        make_game_object("Cover Pillar NE", "pillar_3d", x=160, y=0, z=-80),
        make_game_object("Tactical Cube", "block_3d", x=0, y=0, z=120, w=120, h=70, d=90),
        d1,
        d2,
        d3,
        make_game_object("Energy Orb", "coin_3d", x=0, y=30, z=-100),
    ]
    sc = make_scene(
        "Mech 3D Arena",
        width=1200,
        height=1200,
        bg_top="#0b1528",
        bg_bottom="#1e293b",
        gravity=980.0,
        mode="3D",
        objects=objs,
        rules={"win_condition": "eliminate_all", "lose_condition": "zero_lives", "time_limit": 120, "starting_health": 6, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="3D",
        template="3D Mech Arena FPS",
        scenes=[sc],
        tutorial="First-Person 3D Shooter! Use WASD to strafe/move, Q/E or drag mouse to turn aim, and Click or press F to blast all 3D drones.",
    )


def _build_3d_tower_defense(project_name: str) -> Dict[str, Any]:
    commander = make_game_object("TD Commander", "player_3d", x=0, y=2, z=200)
    commander["components"]["CharacterController"] = {
        "enabled": True,
        "mode": "3d_tower_defense",
        "camera_style": "tower_defense",
        "speed": 220.0,
        "jump_force": 0.0,
        "gravity": 980.0,
        "double_jump": False,
        "can_shoot": True,
    }
    spawner = make_game_object("Drone Portal Spawner", "spawner", x=0, y=10, z=-340)
    spawner["components"]["MeshRenderer"] = {"model": "pyramid", "color": "#7c3aed", "accent_color": "#ddd6fe"}
    spawner["components"]["Spawner"] = {"enabled": True, "spawn_type": "enemy", "interval": 4.2, "max_count": 7}

    objs = [
        commander,
        make_game_object("Left Defense Tower", "tower_3d", x=-140, y=0, z=40),
        make_game_object("Right Defense Tower", "tower_3d", x=140, y=0, z=-110),
        make_game_object("Build Pad 1", "pad_3d", x=-140, y=0, z=-140),
        make_game_object("Build Pad 2", "pad_3d", x=140, y=0, z=60),
        make_game_object("Build Pad 3", "pad_3d", x=-140, y=0, z=180),
        make_game_object("Build Pad 4", "pad_3d", x=140, y=0, z=200),
        make_game_object("Lane Marker 1", "block_3d", x=0, y=0, z=-160, w=120, h=8, d=220),
        make_game_object("Lane Marker 2", "block_3d", x=0, y=0, z=100, w=120, h=8, d=220),
        spawner,
        make_game_object("Scout Drone 1", "enemy_3d", x=0, y=30, z=-260),
        make_game_object("Scout Drone 2", "enemy_3d", x=30, y=30, z=-180),
        make_game_object("Citadel Core", "portal_3d", x=0, y=0, z=320),
    ]
    sc = make_scene(
        "Bastion 3D Defense",
        width=1200,
        height=1200,
        bg_top="#eff6ff",
        bg_bottom="#c7d2fe",
        gravity=980.0,
        mode="3D",
        objects=objs,
        rules={"win_condition": "survive_timer", "lose_condition": "zero_lives", "time_limit": 70, "starting_health": 5, "starting_lives": 3, "bgm_enabled": True},
    )
    return make_project(
        project_name,
        mode="3D",
        template="3D Bastion Defense",
        scenes=[sc],
        tutorial="Your 3D Defense Towers automatically rotate & fire at incoming drone waves! Click any purple Build Pad (costs 30 Score) to construct extra turrets.",
    )


def _build_blank_3d_world(project_name: str) -> Dict[str, Any]:
    objs = [
        make_game_object("Hero", "player_3d", x=0, y=2, z=-160),
        make_game_object("Starter Deck", "block_3d", x=0, y=0, z=-120, w=260, h=30, d=220),
        make_game_object("Cobalt Pillar", "pillar_3d", x=160, y=0, z=40),
        make_game_object("Gold Ring", "coin_3d", x=0, y=64, z=40),
        make_game_object("Exit Portal", "portal_3d", x=0, y=0, z=240),
    ]
    sc = make_scene("3D Sandbox", width=1400, height=1400, mode="3D", objects=objs)
    return make_project(
        project_name,
        mode="3D",
        template="Blank 3D World",
        scenes=[sc],
        tutorial="Drop 3D primitives, Cars, Trees, Defense Towers, or custom .OBJ models from Tab 4 to craft any 3D game!",
    )


def build_template_project(template_name: str, project_name: Optional[str] = None) -> Dict[str, Any]:
    """Instantiate a full playable 3D or 2D project from any of the 12 multi-genre templates."""
    builders = {
        "3D Cyber Parkour": _build_3d_parkour,
        "3D Apex Racing": _build_3d_racing,
        "3D Mech Arena FPS": _build_3d_fps,
        "3D Bastion Defense": _build_3d_tower_defense,
        "Blank 3D World": _build_blank_3d_world,
        "Skyline Platformer": _build_platformer,
        "Neon Top-Down Shooter": _build_topdown_shooter,
        "Dungeon Maze Quest": _build_maze,
        "Hyper Endless Runner": _build_runner,
        "Crate & Switch Puzzle": _build_puzzle,
        "2.5D Isometric Explorer": _build_isometric_25d,
        "Empty Sandbox": _build_empty_sandbox,
    }
    fn = builders.get(template_name, _build_3d_parkour)
    title = (project_name or template_name).strip()
    return fn(title)
