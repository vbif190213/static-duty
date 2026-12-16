"""
Монтажник — высокий худой силуэт с кабелями вместо сухожилий.
Ползает под потолком, охотится на звук (бег, брошенные банки) и дыхание.
"""
from config import E, Entity, paint_static, set_scale_color, color, Vec3
import random
import math


class Montazhnik:
    def __init__(self, spawn_pos, player_pos):
        self.alive = True
        self.caught = False
        self.destroyed = False
        self.stunned = 0.0
        self.mode = 'PATROL'
        self.t = random.uniform(0, 10)
        self.age = 0.0

        sx, sy, sz = spawn_pos
        if sy == 0:
            sy = 2.45

        self.root = Entity(position=(sx, sy, sz), model=None)

        metal = (28, 32, 36)
        metal_dark = (16, 18, 22)
        cable_rgb = (62, 48, 36)
        cable_rgb2 = (48, 56, 60)
        eye_rgb = (220, 60, 45)

        # Торс, свисающий от потолка
        self.torso = Entity(parent=self.root, position=(0, -0.35, 0), model=None)
        E(metal_dark, (0, 0.10, 0), (0.30, 0.50, 0.20), parent=self.torso)
        E(metal, (0, -0.25, 0), (0.24, 0.60, 0.16), parent=self.torso)
        for ry in (-0.15, -0.35, -0.55):
            E(cable_rgb, (0, ry, -0.085), (0.18, 0.03, 0.03), parent=self.torso)

        # Голова (внизу, вытянутая, смотрит вниз/вперёд)
        self.head = Entity(parent=self.torso, position=(0, -0.78, 0.04), model=None)
        E(metal, (0, 0, 0), (0.18, 0.24, 0.18), parent=self.head)
        E(metal_dark, (0, -0.10, 0.05), (0.12, 0.12, 0.14), parent=self.head)
        self.eye_l = E(eye_rgb, (-0.045, -0.02, 0.095), (0.025, 0.025, 0.015),
                       parent=self.head)
        self.eye_r = E(eye_rgb, (0.045, -0.02, 0.095), (0.025, 0.025, 0.015),
                       parent=self.head)

        # Кабели-руки
        self.arm_l = Entity(parent=self.torso, position=(-0.20, -0.15, 0), model=None)
        E(cable_rgb, (0, -0.55, 0.05), (0.055, 1.10, 0.055),
          rotation=(8, 0, -8), parent=self.arm_l)
        E(cable_rgb2, (0, -1.25, 0.18), (0.045, 0.90, 0.045),
          rotation=(18, 0, -10), parent=self.arm_l)
        E(metal, (0, -1.72, 0.30), (0.09, 0.12, 0.09), parent=self.arm_l)

        self.arm_r = Entity(parent=self.torso, position=(0.20, -0.15, 0), model=None)
        E(cable_rgb, (0, -0.55, 0.05), (0.055, 1.10, 0.055),
          rotation=(8, 0, 8), parent=self.arm_r)
        E(cable_rgb2, (0, -1.25, 0.18), (0.045, 0.90, 0.045),
          rotation=(18, 0, 10), parent=self.arm_r)
        E(metal, (0, -1.72, 0.30), (0.09, 0.12, 0.09), parent=self.arm_r)

        # Задние кабели, цепляющиеся за потолок
        self.cable_b1 = E(cable_rgb, (0.15, 0.25, -0.15), (0.04, 0.80, 0.04),
                          rotation=(0, 0, 25), parent=self.root)
        self.cable_b2 = E(cable_rgb2, (-0.15, 0.25, -0.15), (0.04, 0.80, 0.04),
                          rotation=(0, 0, -25), parent=self.root)
        self.cable_b3 = E(cable_rgb, (0, 0.30, 0.15), (0.04, 0.70, 0.04),
                          rotation=(20, 0, 0), parent=self.root)

        self.patrol_targets = [Vec3(0, 0, -30), Vec3(0, 0, 10), Vec3(0, 0, -10)]
        self.patrol_idx = 0

    def update(self, dt, player_pos, is_running, holding_breath, noise_events, in_shelter):
        if not self.alive:
            return
        self.age += dt
        self.t += dt

        # Оглушение (запутался в кабелях)
        if self.stunned > 0:
            self.stunned -= dt
            self.root.rotation_z = math.sin(self.t * 35.0) * 8.0
            self.root.rotation_x = math.sin(self.t * 27.0) * 5.0
            k = 0.45 + 0.25 * math.sin(self.t * 30.0)
            set_scale_color(self.eye_l, max(0.25, min(1.0, k)))
            set_scale_color(self.eye_r, max(0.25, min(1.0, k)))
            return
        else:
            self.root.rotation_z = 0.0
            self.root.rotation_x = 0.0

        px, pz = player_pos[0], player_pos[2]
        dist_player = math.hypot(px - self.root.x, pz - self.root.z)

        # 1) Приоритет — активный шум (брошенная банка)
        active_noise = [ev for ev in noise_events if ev.get('ttl', 0) > 0]
        if active_noise:
            ev = min(active_noise,
                     key=lambda e: math.hypot(e['pos'].x - self.root.x,
                                              e['pos'].z - self.root.z))
            target = Vec3(ev['pos'].x, 0, ev['pos'].z)
            speed = 3.4
            self.mode = 'INVESTIGATE'
        elif in_shelter:
            self.mode = 'PATROL'
            pt = self.patrol_targets[self.patrol_idx % len(self.patrol_targets)]
            target = Vec3(pt.x, 0, pt.z)
            speed = 1.6
        else:
            hears_run = is_running and dist_player < 16.0
            hears_breath = (not holding_breath) and dist_player < 4.2
            if hears_run or hears_breath:
                self.mode = 'HUNT'
                target = Vec3(px, 0, pz)
                speed = 3.4
            else:
                self.mode = 'PATROL'
                pt = self.patrol_targets[self.patrol_idx % len(self.patrol_targets)]
                target = Vec3(pt.x, 0, pt.z)
                speed = 1.6

        dx = target.x - self.root.x
        dz = target.z - self.root.z
        dist_t = math.hypot(dx, dz)
        if dist_t > 0.25:
            step = speed * dt
            nx = self.root.x + (dx / dist_t) * step
            nz = self.root.z + (dz / dist_t) * step
            self.root.x = max(-2.15, min(2.15, nx))
            self.root.z = max(-35.2, min(35.2, nz))

        # Высота: при охоте спускается ниже
        target_y = 1.55 if self.mode == 'HUNT' else (1.9 if self.mode == 'INVESTIGATE' else 2.45)
        self.root.y += (target_y - self.root.y) * min(1.0, dt * 4.0)

        if dist_t > 0.1:
            self.root.rotation_y = math.degrees(math.atan2(dx, dz))

        # Атака
        if self.mode == 'HUNT':
            can_catch = (not holding_breath) or is_running
            if dist_player < 1.35 and can_catch:
                self.caught = True
                return

        # Анимация
        sway = math.sin(self.t * 5.0)
        self.torso.rotation_z = sway * 6.0
        self.torso.rotation_x = math.sin(self.t * 3.0) * 4.0

        reach = 1.0 if self.mode == 'HUNT' else (0.6 if self.mode == 'INVESTIGATE' else 0.25)
        self.arm_l.rotation_x = -10.0 - reach * 35.0 + sway * 8.0
        self.arm_r.rotation_x = -10.0 - reach * 35.0 - sway * 8.0
        self.arm_l.rotation_z = -8.0 + math.sin(self.t * 6.0) * 5.0
        self.arm_r.rotation_z = 8.0 - math.sin(self.t * 6.0) * 5.0

        self.cable_b1.rotation_z = 25.0 + sway * 12.0
        self.cable_b2.rotation_z = -25.0 - sway * 12.0
        self.cable_b3.rotation_x = 20.0 + sway * 6.0

        self.head.rotation_y = math.sin(self.t * 4.0) * 20.0
        self.head.rotation_x = 18.0 + math.sin(self.t * 5.0) * 8.0

        k = 0.7 + 0.3 * math.sin(self.t * 17.0)
        set_scale_color(self.eye_l, max(0.3, min(1.0, k)))
        set_scale_color(self.eye_r, max(0.3, min(1.0, k)))

        if self.mode == 'PATROL' and dist_t < 0.6:
            self.patrol_idx += 1

    def destroy(self):
        if self.destroyed:
            return
        self.destroyed = True
        self.alive = False
        from ursina import destroy as u_destroy
        try:
            u_destroy(self.root)
        except Exception:
            pass