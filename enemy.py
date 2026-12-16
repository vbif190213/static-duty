"""
Абонент (Mimic) — 2-метровое худощавое существо.
Умеет вылезать из двери в кат-сцене (наклон, пригибание под косяк, шаг в коридор),
а затем переходит в погоню за игроком.
"""
from config import E, Entity, paint_static, set_scale_color, color, Vec3
import random
import math


def _lerp(a, b, t):
    return a + (b - a) * t


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


class MimicEnemy:
    def __init__(self, spawn_pos, player_pos, door_x=None, door_z=None,
                 start_cutscene=False):
        self.alive = True
        self.caught = False
        self.destroyed = False

        self.speed = 4.05
        self.grace = 0.45 if not start_cutscene else 999.0
        self.shelter_timer = 0.0
        self.t = random.uniform(0, 10)
        self.age = 0.0

        self.mode = 'EMERGE' if start_cutscene else 'CHASE'
        self.emerge_t = 0.0
        self.emerge_dur = 1.28

        sx, sz = spawn_pos[0], spawn_pos[2]
        self.door_x = sx if door_x is None else door_x
        self.door_z = sz if door_z is None else door_z
        self.outward = 1 if self.door_x < 0 else -1

        skin = (150, 158, 132)
        skin_dark = (96, 108, 86)
        bone = (118, 122, 98)
        eye_rgb = (240, 235, 95)
        mouth_rgb = (22, 16, 16)

        start_x = (self.door_x + self.outward * 0.06) if start_cutscene else sx
        start_z = self.door_z if start_cutscene else sz

        self.root = Entity(position=(start_x, 0, start_z), model=None)

        # --- НОГИ ---
        self.leg_l = Entity(parent=self.root, position=(-0.13, 0.88, 0), model=None)
        E(skin_dark, (0, -0.44, 0), (0.07, 0.88, 0.07), parent=self.leg_l)
        E((45, 48, 40), (0, -0.86, 0.06), (0.09, 0.08, 0.20), parent=self.leg_l)

        self.leg_r = Entity(parent=self.root, position=(0.13, 0.88, 0), model=None)
        E(skin_dark, (0, -0.44, 0), (0.07, 0.88, 0.07), parent=self.leg_r)
        E((45, 48, 40), (0, -0.86, 0.06), (0.09, 0.08, 0.20), parent=self.leg_r)

        # --- ТОРС ---
        self.torso = Entity(parent=self.root, position=(0, 0.90, 0), model=None)
        E(skin_dark, (0, 0.08, 0), (0.24, 0.16, 0.13), parent=self.torso)
        E(skin, (0, 0.42, 0), (0.27, 0.56, 0.12), parent=self.torso)
        for ry in (0.24, 0.36, 0.48, 0.60):
            E((82, 92, 74), (0, ry, -0.062), (0.20, 0.032, 0.02), parent=self.torso)
        E(bone, (0, 0.70, 0), (0.44, 0.065, 0.10), parent=self.torso)
        E(skin_dark, (0, 0.82, 0.01), (0.065, 0.18, 0.065), parent=self.torso)

        # --- ГОЛОВА ---
        self.head = Entity(parent=self.torso, position=(0, 0.97, 0.02), model=None)
        E(skin, (0, 0.09, 0), (0.19, 0.26, 0.19), parent=self.head)
        E(skin_dark, (0, 0.00, 0.04), (0.13, 0.13, 0.15), parent=self.head)
        E(mouth_rgb, (-0.045, 0.12, 0.10), (0.055, 0.062, 0.02), parent=self.head)
        E(mouth_rgb, (0.045, 0.12, 0.10), (0.055, 0.062, 0.02), parent=self.head)
        self.eye_l = E(eye_rgb, (-0.045, 0.12, 0.112), (0.022, 0.026, 0.015),
                       parent=self.head)
        self.eye_r = E(eye_rgb, (0.045, 0.12, 0.112), (0.022, 0.026, 0.015),
                       parent=self.head)
        E(mouth_rgb, (0, -0.04, 0.095), (0.085, 0.055, 0.03), parent=self.head)

        # --- РУКИ ---
        self.arm_l = Entity(parent=self.torso, position=(-0.25, 0.68, 0), model=None)
        E(skin, (0, -0.40, 0.04), (0.058, 0.82, 0.058),
          rotation=(12, 0, -6), parent=self.arm_l)
        E(skin_dark, (0, -0.82, 0.12), (0.07, 0.18, 0.05),
          rotation=(18, 0, -6), parent=self.arm_l)
        for fx, fz in [(-0.025, 0.16), (0.0, 0.18), (0.025, 0.16)]:
            E(bone, (fx, -0.98, fz + 0.04), (0.017, 0.24, 0.017),
              rotation=(25, 0, fx * 120), parent=self.arm_l)

        self.arm_r = Entity(parent=self.torso, position=(0.25, 0.68, 0), model=None)
        E(skin, (0, -0.40, 0.04), (0.058, 0.82, 0.058),
          rotation=(12, 0, 6), parent=self.arm_r)
        E(skin_dark, (0, -0.82, 0.12), (0.07, 0.18, 0.05),
          rotation=(18, 0, 6), parent=self.arm_r)
        for fx, fz in [(-0.025, 0.16), (0.0, 0.18), (0.025, 0.16)]:
            E(bone, (fx, -0.98, fz + 0.04), (0.017, 0.24, 0.017),
              rotation=(25, 0, fx * 120), parent=self.arm_r)

        if start_cutscene:
            self._set_emerge_pose(0.0, player_pos)
        else:
            self.face(player_pos)

    def face(self, target_pos):
        dx = target_pos[0] - self.root.x
        dz = target_pos[2] - self.root.z
        if abs(dx) > 0.001 or abs(dz) > 0.001:
            self.root.rotation_y = math.degrees(math.atan2(dx, dz))

    def _set_emerge_pose(self, p, player_pos):
        """
        p — прогресс от 0 до 1:
        0..0.26 — наклоняется/пригибается в проёме
        0.26..0.70 — вылезает в коридор (боком/согнувшись, хватаясь за косяк)
        0.70..1.0 — выпрямляется, резко поворачивает голову к игроку
        """
        outward = self.outward
        out_yaw = 90.0 if outward > 0 else -90.0

        # Выход из проёма в коридор
        if p < 0.26:
            a = _smooth(p / 0.26)
            dist_out = _lerp(0.06, 0.34, a)
            duck = a
            lean_side = outward * _lerp(0.0, -34.0, a)
            hunch = _lerp(8.0, 56.0, a)
            head_crane = outward * _lerp(0.0, -62.0, a)
            walk_cycle = 0.0
        elif p < 0.70:
            b = _smooth((p - 0.26) / 0.44)
            dist_out = _lerp(0.34, 1.04, b)
            duck = _lerp(1.0, 0.72, b)
            lean_side = outward * _lerp(-34.0, -10.0, b)
            hunch = _lerp(56.0, 36.0, b)
            head_crane = outward * _lerp(-62.0, 0.0, b)
            walk_cycle = math.sin(b * math.pi * 2.0)
        else:
            c = _smooth((p - 0.70) / 0.30)
            dist_out = 1.06
            duck = _lerp(0.72, 0.0, c)
            lean_side = outward * _lerp(-10.0, 0.0, c)
            hunch = _lerp(36.0, 14.0, c)
            head_crane = 0.0
            walk_cycle = 0.0

        lurch_z = math.sin(p * math.pi) * 0.10 if p < 0.70 else 0.0
        rx = self.door_x + outward * dist_out
        rz = self.door_z + lurch_z
        self.root.position = Vec3(rx, 0, rz)

        # Поворот корпуса: сначала из двери в коридор, затем к игроку
        if p < 0.70:
            self.root.rotation_y = out_yaw
        elif p < 0.88:
            c = _smooth((p - 0.70) / 0.18)
            dx = player_pos[0] - rx
            dz = player_pos[2] - rz
            target_yaw = math.degrees(math.atan2(dx, dz)) if (abs(dx) + abs(dz)) > 0.01 else out_yaw
            self.root.rotation_y = _lerp(out_yaw, target_yaw, c)
        else:
            self.face(player_pos)

        # Торс: приседание под косяк + наклон вбок + наклон вперёд
        self.torso.position = (0, _lerp(0.90, 0.70, duck), 0)
        self.torso.rotation_x = hunch
        self.torso.rotation_z = lean_side

        # Голова крадётся из-за косяка
        self.head.position = (0, 0.97 - 0.06 * duck, 0.02 + 0.04 * (1.0 if p > 0.26 else 0.0))
        self.head.rotation_y = head_crane
        self.head.rotation_x = _lerp(0.0, 22.0, duck) - (10.0 if p > 0.8 else 0.0)
        twitch = math.sin(self.emerge_t * 41.0) * 9.0 * max(0.0, 1.0 - abs(p - 0.82) * 4.0)
        self.head.rotation_z = twitch + outward * _lerp(16.0, 0.0, _smooth(p))

        # Ноги: длинный шаг из проёма, затем выпрямление
        if 0.26 <= p < 0.70:
            step = walk_cycle
            self.leg_l.rotation_x = -44.0 * step + 12.0
            self.leg_r.rotation_x = 44.0 * step + 12.0
            self.leg_l.rotation_z = 8.0 * step
            self.leg_r.rotation_z = -8.0 * step
        elif p < 0.26:
            a = _smooth(p / 0.26)
            self.leg_l.rotation_x = -38.0 * a
            self.leg_r.rotation_x = 18.0 * a
            self.leg_l.rotation_z = 0.0
            self.leg_r.rotation_z = 0.0
        else:
            c = _smooth((p - 0.70) / 0.30)
            self.leg_l.rotation_x = _lerp(-20.0, 12.0, c)
            self.leg_r.rotation_x = _lerp(25.0, -10.0, c)
            self.leg_l.rotation_z = 0.0
            self.leg_r.rotation_z = 0.0

        # Руки: одна хватается за косяк, вторая тянется вперёд
        if p < 0.45:
            frame_arm_x = -96.0
            frame_arm_z = outward * 24.0
            self.arm_l.rotation_x = frame_arm_x
            self.arm_l.rotation_z = -frame_arm_z
            self.arm_r.rotation_x = -52.0
            self.arm_r.rotation_z = 14.0
        else:
            s = math.sin(p * math.pi * 3.0) * 16.0
            self.arm_l.rotation_x = -72.0 - s
            self.arm_r.rotation_x = -72.0 + s
            self.arm_l.rotation_z = -14.0 + math.sin(self.emerge_t * 16.0) * 6.0
            self.arm_r.rotation_z = 14.0 - math.sin(self.emerge_t * 16.0) * 6.0

    def _update_emerge(self, dt, player_pos):
        self.emerge_t += dt
        p = min(1.0, self.emerge_t / self.emerge_dur)
        self._set_emerge_pose(p, player_pos)

        # Разгорающиеся глаза к моменту, когда он повернётся
        flare = 0.65 + 0.35 * _smooth(max(0.0, (p - 0.65) / 0.35))
        pulse = 0.82 + 0.18 * math.sin(self.emerge_t * 28.0)
        k = max(0.35, min(1.0, flare * pulse))
        set_scale_color(self.eye_l, k)
        set_scale_color(self.eye_r, k)

        if self.emerge_t >= self.emerge_dur:
            self.mode = 'CHASE'
            self.grace = 0.32
            self.root.position = Vec3(self.door_x + self.outward * 1.06, 0, self.door_z)
            self.torso.position = (0, 0.90, 0)
            self.torso.rotation_z = 0.0
            self.head.position = (0, 0.97, 0.02)
            self.head.rotation_y = 0.0
            self.face(player_pos)

    def update(self, dt, player_pos):
        if not self.alive:
            return

        self.age += dt
        self.t += dt

        if self.mode == 'EMERGE':
            self._update_emerge(dt, player_pos)
            return

        if self.grace > 0:
            self.grace -= dt

        px, pz = player_pos[0], player_pos[2]
        dx = px - self.root.x
        dz = pz - self.root.z
        dist = math.hypot(dx, dz)

        in_shelter = abs(px) < 1.2 and pz > 29.0
        if in_shelter:
            self.shelter_timer += dt
            if self.shelter_timer >= 1.2:
                self.destroy()
                return
        else:
            self.shelter_timer = max(0.0, self.shelter_timer - dt * 0.5)

        self.face(player_pos)

        if self.grace <= 0 and dist > 1.0 and not in_shelter:
            step = self.speed * dt
            nx = self.root.x + (dx / dist) * step
            nz = self.root.z + (dz / dist) * step
            self.root.x = max(-2.15, min(2.15, nx))
            self.root.z = max(-35.2, min(35.2, nz))

        if self.grace <= 0 and dist < 1.18:
            self.caught = True
            return

        # Процедурная анимация погони
        walk = self.t * 9.5
        swing = math.sin(walk)
        panic = 1.0 if dist < 5.0 else 0.65

        self.leg_l.rotation_x = swing * 42 * panic
        self.leg_r.rotation_x = -swing * 42 * panic
        self.leg_l.rotation_z = 0.0
        self.leg_r.rotation_z = 0.0

        self.torso.y = 0.90 + abs(swing) * 0.05 * panic
        self.torso.rotation_x = 14 + math.sin(self.t * 4.5) * 3
        self.torso.rotation_z = math.sin(walk) * 4

        reach = 68 if dist < 7.0 else 25
        self.arm_l.rotation_x = -(reach + swing * 20)
        self.arm_r.rotation_x = -(reach - swing * 20)
        self.arm_l.rotation_z = -8 + math.sin(self.t * 13) * 7
        self.arm_r.rotation_z = 8 - math.sin(self.t * 13) * 7

        self.head.rotation_x = -10 + math.sin(self.t * 9.0) * 6
        self.head.rotation_y = math.sin(self.t * 7.3) * 14
        self.head.rotation_z = math.sin(self.t * 5.1) * 10
        lunge = max(0.0, 3.5 - dist) * 0.04
        self.head.position = (0, 0.97 + math.sin(self.t * 31.0) * 0.015, 0.02 + lunge)

        eye_k = 0.72 + 0.28 * math.sin(self.t * 21.0)
        set_scale_color(self.eye_l, max(0.35, min(1.0, eye_k)))
        set_scale_color(self.eye_r, max(0.35, min(1.0, eye_k)))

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