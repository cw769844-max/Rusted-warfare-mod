#!/usr/bin/env python3
"""
Generate all unit folders, INI files, and placeholder PNGs for
Naruto Shippuden Warfare mod.

Run from the repository root:
    python3 generate_mod.py
"""

import os
import zlib
import struct

BASE = os.path.dirname(os.path.abspath(__file__))
UNITS_DIR = os.path.join(BASE, "units")

# ---------------------------------------------------------------------------
# PNG helper
# ---------------------------------------------------------------------------

def _make_png():
    """Returns bytes for a minimal valid 1x1 green PNG (no external deps)."""
    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\x00\xff\x00")
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat)
            + chunk(b"IEND", b""))


PNG_BYTES = _make_png()


def write_unit(uid, ini_text):
    folder = os.path.join(UNITS_DIR, uid)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f"{uid}.ini"), "w") as f:
        f.write(ini_text)
    for img in ("sprite_base.png", "sprite_base_destroyed.png"):
        with open(os.path.join(folder, img), "wb") as f:
            f.write(PNG_BYTES)


# ---------------------------------------------------------------------------
# INI template helpers
# ---------------------------------------------------------------------------

_GFX = """\
[graphics]
total_frames: 1
image: sprite_base.png
image_wreak: sprite_base_destroyed.png
image_shadow: NONE
"""


def building(name, hp, price, footprint="0,0,2,2",
             can_attack=False, turret_dmg=0, turret_spd=7.0, turret_life=240,
             heal_amount=0, heal_radius=0,
             income_rate=0, is_extractor=False):
    extras = ""
    if heal_amount:
        extras += f"healAmount: {heal_amount}\nhealRadius: {heal_radius}\n"
    if income_rate:
        extras += f"incomeAmountPerSecond: {income_rate}\n"
    if is_extractor:
        extras += "captureResources: true\n"

    if can_attack:
        atk = f"""\
[attack]
canAttack: true
canAttackLandUnits: true
canAttackFlyingUnits: true
turretTurnSpeed: 5

[turret_main]
turretOffsetX: 0
turretOffsetY: 0

[projectile_shot]
directDamage: {turret_dmg}
speed: {turret_spd}
life: {turret_life}
targetGroundSpread: 2
"""
    else:
        atk = "[attack]\ncanAttack: false\n"

    return f"""\
[core]
class: CustomUnitMetadata
name: {name}
displayLocaleKey: {name}
maxHp: {hp}
price: {price}
mass: 9000
radius: 28
isBuilding: true
footprint: {footprint}
constructionFootprint: {footprint}
{extras}
{_GFX}
[movement]
movementType: NONE

{atk}"""


def unit(name, hp, price, spd, tech=1,
         dmg=0, area_dmg=0, proj_spd=6.0, proj_life=180, spread=3,
         can_fly=False, move_type="LAND",
         heal_amount=0, heal_radius=0,
         build_speed=0, max_instances=0,
         sight=0, slow_effect=False):
    extras = ""
    if heal_amount:
        extras += f"healAmount: {heal_amount}\nhealRadius: {heal_radius}\n"
    if build_speed:
        extras += f"buildSpeed: {build_speed}\n"
    if max_instances:
        extras += f"maxInstances: {max_instances}\n"
    if sight:
        extras += f"sightRange: {sight}\n"

    if dmg == 0:
        atk = "[attack]\ncanAttack: false\n"
    else:
        area_line = f"areaDamage: {area_dmg}\n" if area_dmg else ""
        slow_line = "slowEffect: true\n" if slow_effect else ""
        atk = f"""\
[attack]
canAttack: true
canAttackLandUnits: true
canAttackFlyingUnits: {'true' if can_fly else 'false'}
turretTurnSpeed: 10

[turret_main]
turretOffsetX: 0
turretOffsetY: 0

[projectile_attack]
directDamage: {dmg}
{area_line}speed: {proj_spd}
life: {proj_life}
targetGroundSpread: {spread}
{slow_line}"""

    return f"""\
[core]
class: CustomUnitMetadata
name: {name}
displayLocaleKey: {name}
maxHp: {hp}
price: {price}
mass: 500
radius: 12
techLevel: {tech}
{extras}
{_GFX}
[movement]
movementType: {move_type}
moveSpeed: {spd}
moveAccelerationSpeed: 0.05
moveDecelerationSpeed: 0.05
maxTurnSpeed: 10

{atk}"""


# ---------------------------------------------------------------------------
# Unit roster
# ---------------------------------------------------------------------------
# Layout per faction:
#   5 buildings: HQ, extractor, turret, repair depot, tech lab
#   8 units:     builder, taijutsu genin, ninjutsu genin, elite,
#                healer, buffer, debuffer, scout
#   3 heroes:    each maxInstances: 1
# Total: 16 per faction × 6 factions = 96 entries

UNITS = []

# ============================================================
# HIDDEN LEAF  (Konoha) — best healing
# ============================================================
UNITS += [
    # --- buildings ---
    ("konoha_academy",
     building("konoha_academy", 1800, 700)),

    ("konoha_extractor",
     building("konoha_extractor", 600, 300, "0,0,1,1",
               income_rate=3, is_extractor=True)),

    ("konoha_turret",
     building("konoha_turret", 500, 250, "0,0,1,1",
               can_attack=True, turret_dmg=35, turret_spd=7.0, turret_life=240)),

    # BEST healing depot in the mod
    ("konoha_repair_depot",
     building("konoha_repair_depot", 800, 400,
               heal_amount=8, heal_radius=90)),

    ("konoha_tech_lab",
     building("konoha_tech_lab", 1200, 500)),

    # --- units ---
    ("konoha_builder",
     unit("konoha_builder", 100, 100, 2.0, build_speed=50)),

    # close range — taijutsu (short proj_life = melee sim)
    ("konoha_taijutsu_genin",
     unit("konoha_taijutsu_genin", 80, 75, 2.0,
          dmg=22, proj_spd=8.0, proj_life=55, spread=1)),

    # long range — shuriken / basic jutsu
    ("konoha_ninjutsu_genin",
     unit("konoha_ninjutsu_genin", 80, 75, 2.2,
          dmg=15, proj_spd=6.5, proj_life=200, spread=3)),

    ("konoha_jonin",
     unit("konoha_jonin", 220, 260, 2.8, tech=2,
          dmg=35, proj_spd=6.5, proj_life=180, spread=2)),

    # BEST healer — medical ninjutsu
    ("konoha_sakura",
     unit("konoha_sakura", 160, 320, 2.5, tech=2,
          dmg=20, proj_spd=8.0, proj_life=55, spread=1,
          heal_amount=8, heal_radius=70)),

    # buffer — Eight Gates speed/melee aura
    ("konoha_might_guy",
     unit("konoha_might_guy", 200, 300, 3.2, tech=2,
          dmg=32, proj_spd=9.0, proj_life=50, spread=1,
          heal_amount=3, heal_radius=55)),

    # debuffer — Shadow Bind slow
    ("konoha_shikamaru",
     unit("konoha_shikamaru", 140, 260, 2.2, tech=2,
          dmg=10, proj_spd=4.5, proj_life=160, spread=2,
          slow_effect=True)),

    # BEST scout — Byakugan (highest sightRange in mod)
    ("konoha_hinata",
     unit("konoha_hinata", 130, 220, 2.5, tech=2,
          dmg=15, proj_spd=8.0, proj_life=75, spread=1,
          sight=210)),

    # --- heroes (maxInstances: 1) ---
    ("konoha_naruto",
     unit("konoha_naruto", 520, 950, 3.8, tech=3,
          dmg=70, area_dmg=50, proj_spd=5.0, proj_life=120, spread=1,
          can_fly=True, max_instances=1)),

    ("konoha_sasuke",
     unit("konoha_sasuke", 440, 880, 3.5, tech=3,
          dmg=80, proj_spd=7.5, proj_life=100, spread=1,
          max_instances=1)),

    ("konoha_kakashi",
     unit("konoha_kakashi", 420, 850, 3.2, tech=3,
          dmg=65, area_dmg=30, proj_spd=6.5, proj_life=120, spread=1,
          max_instances=1)),
]

# ============================================================
# AKATSUKI — best debuffing
# ============================================================
UNITS += [
    ("akatsuki_hideout",
     building("akatsuki_hideout", 1800, 700)),

    ("akatsuki_extractor",
     building("akatsuki_extractor", 600, 300, "0,0,1,1",
               income_rate=3, is_extractor=True)),

    ("akatsuki_turret",
     building("akatsuki_turret", 500, 250, "0,0,1,1",
               can_attack=True, turret_dmg=35, turret_spd=7.0, turret_life=240)),

    ("akatsuki_repair_depot",
     building("akatsuki_repair_depot", 700, 380,
               heal_amount=4, heal_radius=70)),

    ("akatsuki_tech_lab",
     building("akatsuki_tech_lab", 1200, 500)),

    ("akatsuki_agent",
     unit("akatsuki_agent", 100, 100, 2.0, build_speed=50)),

    # close range — kunai / taijutsu
    ("akatsuki_operative",
     unit("akatsuki_operative", 80, 75, 2.2,
          dmg=23, proj_spd=8.5, proj_life=55, spread=1)),

    # long range — chakra blast
    ("akatsuki_member",
     unit("akatsuki_member", 80, 75, 2.0,
          dmg=16, proj_spd=6.0, proj_life=200, spread=3)),

    # elite — Deidara clay bomb artillery (long range, area)
    ("akatsuki_deidara",
     unit("akatsuki_deidara", 200, 300, 1.8, tech=2,
          dmg=45, area_dmg=60, proj_spd=4.5, proj_life=300, spread=4)),

    # healer — Zetsu nature absorption
    ("akatsuki_zetsu",
     unit("akatsuki_zetsu", 150, 280, 2.0, tech=2,
          dmg=10, proj_spd=5.0, proj_life=60, spread=1,
          heal_amount=4, heal_radius=60)),

    # buffer — Sasori puppet enhancement aura
    ("akatsuki_sasori",
     unit("akatsuki_sasori", 170, 290, 2.2, tech=2,
          dmg=28, proj_spd=5.5, proj_life=220, spread=3,
          heal_amount=3, heal_radius=50)),

    # BEST debuffer — Konan paper storm (widest slow field)
    ("akatsuki_konan",
     unit("akatsuki_konan", 150, 290, 2.5, tech=2,
          dmg=8, area_dmg=5, proj_spd=5.0, proj_life=200, spread=5,
          slow_effect=True)),

    # scout — White Zetsu clone spy
    ("akatsuki_white_zetsu",
     unit("akatsuki_white_zetsu", 120, 210, 2.8, tech=2,
          dmg=12, proj_spd=5.5, proj_life=150, spread=2,
          sight=185)),

    ("akatsuki_pain",
     unit("akatsuki_pain", 500, 980, 3.0, tech=3,
          dmg=65, area_dmg=70, proj_spd=4.0, proj_life=130, spread=1,
          max_instances=1)),

    ("akatsuki_itachi",
     unit("akatsuki_itachi", 420, 900, 3.2, tech=3,
          dmg=78, proj_spd=7.5, proj_life=100, spread=1,
          max_instances=1)),

    ("akatsuki_kisame",
     unit("akatsuki_kisame", 470, 920, 3.0, tech=3,
          dmg=68, area_dmg=35, proj_spd=5.5, proj_life=150, spread=2,
          max_instances=1)),
]

# ============================================================
# HIDDEN SAND  (Suna) — best sand-armor buffing, 2nd best healing
# ============================================================
UNITS += [
    ("suna_gate",
     building("suna_gate", 1800, 700)),

    ("suna_extractor",
     building("suna_extractor", 600, 300, "0,0,1,1",
               income_rate=3, is_extractor=True)),

    ("suna_turret",
     building("suna_turret", 500, 250, "0,0,1,1",
               can_attack=True, turret_dmg=35, turret_spd=7.0, turret_life=240)),

    # 2nd-best healing depot
    ("suna_repair_depot",
     building("suna_repair_depot", 800, 400,
               heal_amount=7, heal_radius=85)),

    ("suna_tech_lab",
     building("suna_tech_lab", 1200, 500)),

    ("suna_builder",
     unit("suna_builder", 100, 100, 2.0, build_speed=50)),

    ("suna_taijutsu_genin",
     unit("suna_taijutsu_genin", 80, 75, 2.0,
          dmg=22, proj_spd=8.0, proj_life=55, spread=1)),

    ("suna_ninjutsu_genin",
     unit("suna_ninjutsu_genin", 80, 75, 2.2,
          dmg=14, proj_spd=6.0, proj_life=210, spread=4)),

    # elite — puppet master long range
    ("suna_puppet_master",
     unit("suna_puppet_master", 220, 280, 2.0, tech=2,
          dmg=38, proj_spd=5.5, proj_life=250, spread=3)),

    # healer — Chiyo medical puppet
    ("suna_chiyo",
     unit("suna_chiyo", 155, 310, 2.3, tech=2,
          dmg=15, proj_spd=6.0, proj_life=80, spread=1,
          heal_amount=7, heal_radius=65)),

    # BEST buffer — sand armor (high HP, wide aura)
    ("suna_sand_armor_user",
     unit("suna_sand_armor_user", 240, 340, 1.8, tech=2,
          dmg=20, proj_spd=5.0, proj_life=80, spread=1,
          heal_amount=5, heal_radius=55)),

    # debuffer — wind cutter slow
    ("suna_wind_cutter",
     unit("suna_wind_cutter", 140, 260, 2.5, tech=2,
          dmg=8, proj_spd=6.0, proj_life=220, spread=5,
          slow_effect=True)),

    # scout — sand vibration sensor
    ("suna_sand_sensor",
     unit("suna_sand_sensor", 120, 210, 2.5, tech=2,
          dmg=12, proj_spd=5.5, proj_life=150, spread=2,
          sight=165)),

    ("suna_gaara",
     unit("suna_gaara", 640, 1020, 2.8, tech=3,
          dmg=55, area_dmg=40, proj_spd=4.5, proj_life=130, spread=1,
          max_instances=1)),

    ("suna_temari",
     unit("suna_temari", 390, 840, 2.8, tech=3,
          dmg=65, area_dmg=55, proj_spd=5.0, proj_life=280, spread=3,
          max_instances=1)),

    ("suna_kankuro",
     unit("suna_kankuro", 420, 860, 2.5, tech=3,
          dmg=52, area_dmg=35, proj_spd=5.5, proj_life=200, spread=3,
          max_instances=1)),
]

# ============================================================
# HIDDEN MIST  (Kiri) — best scouting, good buffing
# ============================================================
UNITS += [
    ("kiri_compound",
     building("kiri_compound", 1800, 700)),

    ("kiri_extractor",
     building("kiri_extractor", 600, 300, "0,0,1,1",
               income_rate=3, is_extractor=True)),

    ("kiri_turret",
     building("kiri_turret", 500, 250, "0,0,1,1",
               can_attack=True, turret_dmg=35, turret_spd=7.0, turret_life=240)),

    ("kiri_repair_depot",
     building("kiri_repair_depot", 700, 380,
               heal_amount=4, heal_radius=70)),

    ("kiri_tech_lab",
     building("kiri_tech_lab", 1200, 500)),

    ("kiri_builder",
     unit("kiri_builder", 100, 100, 2.0, build_speed=50)),

    # close range — Seven Swordsmen style
    ("kiri_swordsman",
     unit("kiri_swordsman", 88, 80, 2.2,
          dmg=26, proj_spd=9.0, proj_life=50, spread=1)),

    # long range — water shuriken
    ("kiri_water_genin",
     unit("kiri_water_genin", 80, 75, 2.2,
          dmg=15, proj_spd=6.0, proj_life=200, spread=3)),

    # elite — heavy swordsman
    ("kiri_elite_swordsman",
     unit("kiri_elite_swordsman", 240, 275, 2.5, tech=2,
          dmg=48, proj_spd=9.0, proj_life=65, spread=1)),

    # healer — mist medic
    ("kiri_mist_medic",
     unit("kiri_mist_medic", 150, 285, 2.3, tech=2,
          dmg=12, proj_spd=6.0, proj_life=80, spread=1,
          heal_amount=4, heal_radius=60)),

    # buffer — Suigetsu water body damage reduction aura
    ("kiri_suigetsu",
     unit("kiri_suigetsu", 210, 320, 2.5, tech=2,
          dmg=30, proj_spd=7.5, proj_life=65, spread=1,
          heal_amount=4, heal_radius=50)),

    # debuffer — mist concealment slow
    ("kiri_mist_ninja",
     unit("kiri_mist_ninja", 140, 265, 2.5, tech=2,
          dmg=8, proj_spd=5.5, proj_life=200, spread=5,
          slow_effect=True)),

    # BEST scout — silent killing sensor (highest sight in mod)
    ("kiri_sensor_nin",
     unit("kiri_sensor_nin", 110, 225, 3.0, tech=2,
          dmg=10, proj_spd=5.5, proj_life=150, spread=2,
          sight=215)),

    ("kiri_zabuza",
     unit("kiri_zabuza", 450, 900, 3.3, tech=3,
          dmg=85, proj_spd=9.5, proj_life=75, spread=1,
          max_instances=1)),

    # dual-element AoE
    ("kiri_mei_terumi",
     unit("kiri_mei_terumi", 430, 910, 3.0, tech=3,
          dmg=68, area_dmg=48, proj_spd=5.5, proj_life=150, spread=2,
          max_instances=1)),

    # long-range sniper / sensor — longest base attack range
    ("kiri_ao",
     unit("kiri_ao", 390, 840, 2.8, tech=3,
          dmg=58, proj_spd=7.0, proj_life=350, spread=1,
          sight=225, max_instances=1)),
]

# ============================================================
# HIDDEN CLOUD  (Kumo) — best speed buffing
# ============================================================
UNITS += [
    ("kumo_fortress",
     building("kumo_fortress", 1800, 700)),

    ("kumo_extractor",
     building("kumo_extractor", 600, 300, "0,0,1,1",
               income_rate=3, is_extractor=True)),

    ("kumo_turret",
     building("kumo_turret", 500, 250, "0,0,1,1",
               can_attack=True, turret_dmg=35, turret_spd=7.0, turret_life=240)),

    ("kumo_repair_depot",
     building("kumo_repair_depot", 720, 395,
               heal_amount=5, heal_radius=75)),

    ("kumo_tech_lab",
     building("kumo_tech_lab", 1200, 500)),

    ("kumo_builder",
     unit("kumo_builder", 100, 100, 2.0, build_speed=50)),

    # close range — lightning-enhanced taijutsu (fastest basic)
    ("kumo_lightning_taijutsu",
     unit("kumo_lightning_taijutsu", 88, 80, 2.6,
          dmg=25, proj_spd=9.0, proj_life=52, spread=1)),

    # long range — lightning shuriken
    ("kumo_genin",
     unit("kumo_genin", 80, 75, 2.4,
          dmg=16, proj_spd=7.0, proj_life=195, spread=3)),

    # elite — Raikiri close combat
    ("kumo_lightning_warrior",
     unit("kumo_lightning_warrior", 235, 285, 3.0, tech=2,
          dmg=44, proj_spd=8.5, proj_life=80, spread=1)),

    # healer — cloud medic
    ("kumo_cloud_medic",
     unit("kumo_cloud_medic", 150, 285, 2.5, tech=2,
          dmg=15, proj_spd=7.0, proj_life=80, spread=1,
          heal_amount=5, heal_radius=65)),

    # BEST buffer — Samui lightning speed aura (fastest move_speed support)
    ("kumo_samui",
     unit("kumo_samui", 165, 330, 3.5, tech=2,
          dmg=22, proj_spd=8.0, proj_life=80, spread=1,
          heal_amount=6, heal_radius=60)),

    # debuffer — thunder stun slow
    ("kumo_thunder_debuffer",
     unit("kumo_thunder_debuffer", 140, 265, 2.5, tech=2,
          dmg=10, proj_spd=6.0, proj_life=180, spread=4,
          slow_effect=True)),

    # scout
    ("kumo_sensor",
     unit("kumo_sensor", 120, 215, 2.8, tech=2,
          dmg=12, proj_spd=6.0, proj_life=160, spread=2,
          sight=172)),

    ("kumo_killer_bee",
     unit("kumo_killer_bee", 490, 960, 3.2, tech=3,
          dmg=78, area_dmg=42, proj_spd=8.0, proj_life=100, spread=1,
          max_instances=1)),

    # fastest hero in the mod
    ("kumo_raikage",
     unit("kumo_raikage", 460, 940, 4.5, tech=3,
          dmg=88, proj_spd=10.0, proj_life=65, spread=1,
          max_instances=1)),

    ("kumo_darui",
     unit("kumo_darui", 415, 880, 3.3, tech=3,
          dmg=72, area_dmg=42, proj_spd=7.0, proj_life=120, spread=2,
          max_instances=1)),
]

# ============================================================
# HIDDEN STONE  (Iwa) — best physical debuffing
# ============================================================
UNITS += [
    ("iwa_stronghold",
     building("iwa_stronghold", 1800, 700)),

    ("iwa_extractor",
     building("iwa_extractor", 600, 300, "0,0,1,1",
               income_rate=3, is_extractor=True)),

    ("iwa_turret",
     building("iwa_turret", 500, 250, "0,0,1,1",
               can_attack=True, turret_dmg=35, turret_spd=7.0, turret_life=240)),

    ("iwa_repair_depot",
     building("iwa_repair_depot", 700, 380,
               heal_amount=4, heal_radius=70)),

    ("iwa_tech_lab",
     building("iwa_tech_lab", 1200, 500)),

    # slowest builder — heavy earth style
    ("iwa_builder",
     unit("iwa_builder", 100, 100, 1.8, build_speed=50)),

    # close range — earth-armored taijutsu (highest HP of basic melee)
    ("iwa_earth_taijutsu",
     unit("iwa_earth_taijutsu", 105, 80, 1.8,
          dmg=27, proj_spd=7.0, proj_life=52, spread=1)),

    # long range — earth shuriken
    ("iwa_genin",
     unit("iwa_genin", 80, 75, 2.0,
          dmg=15, proj_spd=6.0, proj_life=195, spread=3)),

    # elite — heaviest tank in the mod (most HP of all elites)
    ("iwa_earth_warrior",
     unit("iwa_earth_warrior", 290, 295, 1.8, tech=2,
          dmg=46, proj_spd=7.0, proj_life=80, spread=1)),

    # healer
    ("iwa_earth_medic",
     unit("iwa_earth_medic", 150, 285, 2.0, tech=2,
          dmg=15, proj_spd=6.0, proj_life=80, spread=1,
          heal_amount=4, heal_radius=60)),

    # buffer — rock armor aura (tankiest buffer)
    ("iwa_earth_buffer",
     unit("iwa_earth_buffer", 210, 300, 1.8, tech=2,
          dmg=22, proj_spd=6.0, proj_life=80, spread=1,
          heal_amount=3, heal_radius=50)),

    # BEST debuffer — Kurotsuchi quicklime (largest slow AoE in mod)
    ("iwa_kurotsuchi",
     unit("iwa_kurotsuchi", 150, 295, 2.3, tech=2,
          dmg=8, area_dmg=5, proj_spd=4.5, proj_life=200, spread=5,
          slow_effect=True)),

    # scout
    ("iwa_sensor",
     unit("iwa_sensor", 120, 205, 2.2, tech=2,
          dmg=12, proj_spd=5.5, proj_life=160, spread=2,
          sight=162)),

    # flying hero — Onoki HOVER (only flying hero in Iwa)
    ("iwa_onoki",
     unit("iwa_onoki", 460, 960, 3.0, tech=3,
          dmg=72, area_dmg=62, proj_spd=5.5, proj_life=150, spread=1,
          move_type="HOVER", can_fly=True, max_instances=1)),

    # heaviest hitter single-target
    ("iwa_han",
     unit("iwa_han", 570, 960, 2.5, tech=3,
          dmg=82, proj_spd=7.5, proj_life=100, spread=1,
          max_instances=1)),

    ("iwa_roshi",
     unit("iwa_roshi", 490, 910, 2.8, tech=3,
          dmg=68, area_dmg=52, proj_spd=5.0, proj_life=160, spread=2,
          max_instances=1)),
]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    os.makedirs(UNITS_DIR, exist_ok=True)
    print(f"Generating {len(UNITS)} unit folders under {UNITS_DIR}/")
    for uid, ini_text in UNITS:
        write_unit(uid, ini_text)
        print(f"  {uid}")
    print(f"\nDone — {len(UNITS)} folders created.")
