"""
Заречный-7: длинный коридор в эстетике Bad Parenting.
Каждый элемент коридора привязан к одной из 4 световых зон.
Возвращает: lamps, tv_screen, tv_pos, switches, zone_env.
"""
from config import E, color, Entity, random


def build_world():
    SEG_LEN = 6.0
    Z_START = -36.0
    SEGMENTS = 12
    WALL_X = 2.6

    wall_papers = [
        (64, 74, 46),
        (56, 66, 40),
        (70, 78, 50),
        (52, 62, 38),
    ]
    floor_tiles = [
        (46, 35, 26),
        (40, 30, 22),
        (50, 38, 28),
    ]

    lamps = []
    zone_env = [[], [], [], []]

    def add_env(zone_idx, ent):
        zone_env[max(0, min(3, zone_idx))].append(ent)
        return ent

    for i in range(SEGMENTS):
        cz = Z_START + i * SEG_LEN + SEG_LEN / 2.0
        zone = min(3, i // 3)

        # --- ПОЛ ---
        add_env(zone, E(floor_tiles[i % len(floor_tiles)],
                        (0, -0.1, cz), (5.2, 0.2, SEG_LEN), collider='box'))
        add_env(zone, E((22, 16, 12), (0, 0.008, cz - SEG_LEN / 2 + 0.05),
                        (5.0, 0.02, 0.05)))
        add_env(zone, E((22, 16, 12), (0, 0.008, cz + SEG_LEN / 2 - 0.05),
                        (5.0, 0.02, 0.05)))
        add_env(zone, E((22, 16, 12), (0, 0.008, cz), (0.05, 0.02, SEG_LEN)))
        add_env(zone, E((22, 16, 12), (-1.3, 0.008, cz), (0.04, 0.02, SEG_LEN)))
        add_env(zone, E((22, 16, 12), (1.3, 0.008, cz), (0.04, 0.02, SEG_LEN)))
        if i % 2 == 0:
            add_env(zone, E((18, 13, 10), (-1.4, 0.012, cz + 1.1),
                            (1.1, 0.015, 1.8)))
        else:
            add_env(zone, E((18, 13, 10), (1.5, 0.012, cz - 0.9),
                            (0.9, 0.015, 1.5)))

        # --- ПОТОЛОК ---
        add_env(zone, E((38, 35, 30), (0, 3.1, cz), (5.2, 0.2, SEG_LEN)))
        add_env(zone, E((24, 22, 18), (0, 2.92, Z_START + i * SEG_LEN),
                        (5.2, 0.22, 0.28)))

        # --- СТЕНЫ ---
        wp = wall_papers[i % len(wall_papers)]
        for side in (-1, 1):
            x = side * WALL_X
            add_env(zone, E(wp, (x, 1.55, cz), (0.2, 3.1, SEG_LEN), collider='box'))
            add_env(zone, E((32, 30, 24), (x - side * 0.04, 2.86, cz),
                            (0.04, 0.28, SEG_LEN)))
            add_env(zone, E((38, 26, 16), (x - side * 0.045, 0.52, cz),
                            (0.03, 1.04, SEG_LEN)))
            for rz in (-2.0, 0.0, 2.0):
                add_env(zone, E((24, 16, 10), (x - side * 0.06, 0.52, cz + rz),
                                (0.025, 1.0, 0.08)))
            add_env(zone, E((20, 13, 8), (x - side * 0.055, 1.08, cz),
                            (0.04, 0.08, SEG_LEN)))
            add_env(zone, E((16, 11, 8), (x - side * 0.055, 0.08, cz),
                            (0.04, 0.16, SEG_LEN)))

            for sz in (-2.0, 0.0, 2.0):
                add_env(zone, E((42, 52, 32), (x - side * 0.05, 1.85, cz + sz),
                                (0.02, 1.45, 0.04)))

            mold_z = cz + (1.2 if side < 0 else -1.1)
            add_env(zone, E((34, 40, 26), (x - side * 0.052, 2.05, mold_z),
                            (0.02, 0.55, 0.85)))
            add_env(zone, E((20, 26, 16), (x - side * 0.055, 1.82, mold_z + 0.25),
                            (0.02, 0.12, 0.45)))

        # --- ПИЛЯСТРА ---
        pz = Z_START + i * SEG_LEN
        for side in (-1, 1):
            add_env(zone, E((34, 42, 26), (side * (WALL_X - 0.08), 1.55, pz),
                            (0.14, 3.0, 0.24)))

        # --- ТРУБЫ ---
        for px, py, prgb in [
            (-1.25, 2.84, (86, 58, 38)),
            (-1.08, 2.88, (64, 46, 32)),
            (1.18, 2.84, (78, 54, 36)),
        ]:
            add_env(zone, E(prgb, (px, py, cz), (0.085, 0.085, SEG_LEN)))
        add_env(zone, E((24, 18, 12), (-1.16, 2.86, cz), (0.24, 0.05, 0.08)))

        # --- СТОЯКИ ---
        if i % 2 == 0:
            for side in (-1, 1):
                add_env(zone, E((82, 54, 34),
                                (side * (WALL_X - 0.13), 1.45, cz + 2.5),
                                (0.09, 2.7, 0.09)))

        # --- ЛАМПЫ ---
        lz = cz
        add_env(zone, E((24, 20, 14), (0, 2.99, lz), (1.15, 0.07, 0.24)))
        is_dead = (i in (1, 4, 7, 10))
        bulb = E((24, 26, 20), (0, 2.94, lz), (0.95, 0.04, 0.10))
        lamps.append({
            'entity': bulb,
            'zone': zone,
            'flicker': 0.55 if is_dead else random.uniform(0.12, 0.26),
            'phase': random.random() * 10,
            'dead': is_dead,
        })

        # --- БУМАГИ ---
        if i in (2, 5, 8, 10):
            bx = (-0.9 if i % 2 == 0 else 1.0)
            b = add_env(zone, E((120, 112, 86), (bx, 0.015, cz + 0.8),
                                (0.32, 0.02, 0.22)))
            b.rotation_y = random.uniform(0, 180)

    # --- ТОРЦЫ ---
    add_env(0, E((44, 52, 32), (0, 1.55, -36.1), (5.2, 3.2, 0.2), collider='box'))
    add_env(0, E((74, 48, 26), (0, 1.08, -35.92), (1.4, 2.15, 0.14)))
    add_env(0, E((22, 15, 9), (0, 1.08, -35.84), (1.56, 2.28, 0.08)))
    add_env(0, E((195, 155, 65), (0.52, 1.02, -35.80), (0.07, 0.16, 0.08)))
    add_env(0, E((165, 32, 30), (0, 1.92, -35.82), (0.62, 0.22, 0.04)))
    add_env(0, E((200, 190, 165), (0, 1.92, -35.78), (0.44, 0.10, 0.02)))

    add_env(3, E((38, 44, 28), (0, 1.55, 36.1), (5.2, 3.2, 0.2), collider='box'))

    # --- ЩИТОВАЯ ---
    add_env(3, E((30, 78, 42), (0, 0.03, 32.0), (2.8, 0.04, 7.6)))
    add_env(3, E((38, 92, 50), (0, 1.35, 35.4), (2.8, 2.7, 0.18), collider='box'))
    for sx in (-0.85, 0.0, 0.85):
        add_env(3, E((68, 86, 70), (sx, 1.45, 35.25), (0.55, 0.85, 0.14)))
        add_env(3, E((215, 190, 70), (sx, 1.7, 35.16), (0.10, 0.10, 0.04)))
        add_env(3, E((175, 45, 45), (sx + 0.14, 1.7, 35.16), (0.07, 0.07, 0.04)))
        add_env(3, E((220, 40, 40), (sx, 0.35, 35.25), (0.12, 0.12, 0.04)))
    add_env(3, E((75, 195, 98), (0, 2.46, 35.2), (1.35, 0.30, 0.06)))
    add_env(3, E((18, 46, 24), (0, 2.46, 35.16), (1.15, 0.16, 0.08)))
    for oz in (29.5, 32.5, 35.0):
        add_env(3, E((46, 120, 60), (-1.42, 1.15, oz), (0.12, 2.3, 2.6),
                     collider='box'))
        add_env(3, E((46, 120, 60), (1.42, 1.15, oz), (0.12, 2.3, 2.6),
                     collider='box'))

    def zzone(z):
        return 3 if z >= 18 else (2 if z >= 0 else (1 if z >= -18 else 0))

    # Лифт / мусоропровод
    lx = -WALL_X + 0.12
    add_env(1, E((84, 78, 66), (lx, 1.12, -18), (0.12, 2.2, 1.6), collider='box'))
    add_env(1, E((50, 46, 40), (lx + 0.08, 1.06, -18.38), (0.06, 2.0, 0.68)))
    add_env(1, E((50, 46, 40), (lx + 0.08, 1.06, -17.62), (0.06, 2.0, 0.68)))
    add_env(1, E((14, 12, 10), (lx + 0.09, 1.06, -18.0), (0.08, 2.0, 0.04)))
    add_env(1, E((24, 22, 18), (lx + 0.06, 2.36, -18), (0.1, 0.26, 0.5)))
    add_env(1, E((205, 60, 45), (lx + 0.12, 2.36, -18.12), (0.04, 0.11, 0.11)))
    add_env(1, E((165, 155, 125), (lx + 0.08, 1.2, -17.1), (0.06, 0.16, 0.1)))

    rx = WALL_X - 0.12
    add_env(1, E((70, 68, 60), (rx, 1.15, -18), (0.12, 1.5, 1.0), collider='box'))
    add_env(1, E((34, 32, 28), (rx - 0.07, 1.25, -18), (0.06, 0.55, 0.65)))
    add_env(1, E((150, 130, 75), (rx - 0.1, 1.25, -18.22), (0.08, 0.08, 0.18)))

    for z in (-25, -7, 11, 23):
        zi = zzone(z)
        for side_x in (-WALL_X + 0.22, WALL_X - 0.22):
            for i in range(5):
                add_env(zi, E((88, 82, 72), (side_x, 0.62, z + i * 0.13 - 0.26),
                              (0.14, 0.52, 0.09)))

    for row in range(3):
        for col in range(4):
            add_env(0, E((48, 62, 46),
                         (WALL_X - 0.18, 1.22 + row * 0.18, -33 + col * 0.25),
                         (0.14, 0.15, 0.22)))
            add_env(0, E((165, 160, 135),
                         (WALL_X - 0.27, 1.22 + row * 0.18, -33 + col * 0.25),
                         (0.02, 0.05, 0.10)))

    add_env(0, E((170, 165, 130), (-WALL_X + 0.08, 1.75, -24), (0.04, 0.72, 0.52)))
    add_env(0, E((175, 38, 38), (-WALL_X + 0.09, 2.0, -24), (0.05, 0.13, 0.42)))
    add_env(0, E((34, 32, 24), (-WALL_X + 0.09, 1.62, -24), (0.05, 0.28, 0.38)))

    add_env(1, E((165, 158, 125), (WALL_X - 0.08, 1.7, -5), (0.04, 0.62, 0.48)))
    add_env(1, E((160, 36, 36), (WALL_X - 0.09, 1.92, -5), (0.05, 0.12, 0.36)))

    add_env(2, E((155, 168, 135), (-WALL_X + 0.08, 1.68, 18), (0.04, 0.58, 0.78)))
    add_env(2, E((58, 135, 68), (-WALL_X + 0.09, 1.68, 18), (0.05, 0.08, 0.62)))

    add_env(0, E((165, 36, 34), (-1.6, 0.38, -30.0), (0.72, 0.72, 0.72), collider='box'))
    add_env(0, E((115, 92, 58), (-1.85, 0.35, -32.2), (0.68, 0.68, 0.68), collider='box'))
    add_env(0, E((98, 78, 48), (-1.78, 0.92, -32.2), (0.48, 0.48, 0.48), collider='box'))
    add_env(0, E((108, 88, 54), (1.75, 0.22, -31.0), (0.58, 0.42, 0.58), collider='box'))
    add_env(1, E((102, 74, 42), (1.75, 0.34, -26.5), (0.62, 0.42, 0.62), collider='box'))
    add_env(1, E((22, 26, 22), (1.75, 0.34, -26.5), (0.44, 0.46, 0.44)))
    add_env(2, E((92, 72, 46), (-1.8, 0.22, 2), (0.42, 0.42, 0.42), collider='box'))

    add_env(2, E((175, 40, 40), (WALL_X - 0.09, 1.68, 20), (0.06, 0.62, 0.66)))
    add_env(2, E((195, 46, 46), (WALL_X - 0.19, 1.62, 20), (0.16, 0.44, 0.16)))

    # --- ТЕЛЕВИЗОР ---
    tv_pos = (-WALL_X + 0.55, 1.0, -8.0)
    add_env(1, E((78, 62, 40), (tv_pos[0], 0.32, tv_pos[2]),
                 (0.62, 0.64, 0.68), collider='box'))
    add_env(1, E((34, 38, 34), (tv_pos[0], 0.92, tv_pos[2]),
                 (0.56, 0.52, 0.50)))
    tv_screen = E((110, 190, 155), (tv_pos[0] + 0.28, 0.92, tv_pos[2]),
                  (0.06, 0.40, 0.42))

    # --- ВЫКЛЮЧАТЕЛИ (2 на зону) ---
    switches = []
    switch_specs = [
        (0, -1, -25.0),
        (0, 1, -24.5),
        (1, -1, -10.5),
        (1, 1, -11.0),
        (2, -1, 9.0),
        (2, 1, 9.5),
        (3, -1, 26.0),
        (3, 1, 26.5),
    ]
    for zone, side, sz in switch_specs:
        sx = side * (WALL_X - 0.14)
        box = E((54, 66, 58), (sx, 1.35, sz), (0.09, 0.26, 0.18), collider='box')
        box.is_switch = True

        lever = E((180, 45, 40), (sx - side * 0.06, 1.37, sz), (0.04, 0.10, 0.07))
        add_env(zone, E((120, 130, 110), (sx - side * 0.055, 1.22, sz),
                        (0.025, 0.05, 0.11)))

        sw_data = {
            'entity': box,
            'lever': lever,
            'zone': zone,
            'on': False,
            'x': sx,
            'z': sz,
        }
        box.switch_data = sw_data
        switches.append(sw_data)

    print("[DEBUG] world.py: build_world() выполнен, зон:", len(zone_env),
          "выключателей:", len(switches))

    return {
        'lamps': lamps,
        'tv_screen': tv_screen,
        'tv_pos': tv_pos,
        'switches': switches,
        'zone_env': zone_env,
    }