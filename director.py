"""
Диктор (The Announcer) — сущность Канала 0, выходящая из телевизора.
Активируется при долгом взгляде на ТВ. Медленно плывёт за игроком,
выключает/садит фонарь вблизи, копирует голоса.
При взгляде на него растёт шкала сигнала, но он почти замирает.
Отвлекается брошенной банкой (G). Исчезает в ЩИТОВОЙ.
"""
import math
import random
from config import E, Entity, paint_static, set_scale_color, color, Vec3, destroy


def _clamp(v, a, b):
    return max(a, min(b, v))


class Director:
    def __init__(self, tv_pos, player_pos):
        self.alive = True
        self.caught = False
        self.destroyed = False
        self.mode = 'EMERGE'   # EMERGE / FLOAT / STUNNED
        self.t = 0.0
        self.emerge_t = 0.0
        self.emerge_dur = 1.15
        self.stun_timer = 0.0
        self.shelter_timer = 0.0

        self.tv_x = tv_pos[0]
        self.tv_y = tv_pos[1]
        self.tv_z = tv_pos[2]

        # Цвета: мертвенно-бледный костюм диктора, белое лицо, бирюзовое свечение, тёмная улыбка
        suit = (110, 128, 132)
        suit_dark = (64, 78, 82)
        face = (215, 225, 210)
        grin = (18, 14, 18)
        glow = (160, 240, 255)
        eye = (245, 255, 255)

        # Стартует у экрана ТВ (левая стена z=-8)
        start_x = self.tv_x + 0.28
        start_z = self.tv_z
        self.root = Entity(position=(start_x, 0, start_z), model=None)

        # Высокая плоская/вытянутая фигура (~2.25 м)
        self.torso = Entity(parent=self.root, position=(0, 1.25, 0), model=None)
        E(suit_dark, (0, 0.0, 0), (0.44, 1.10, 0.16), parent=self.torso)
        E(suit, (0, 0.10, 0.02), (0.36, 0.92, 0.14), parent=self.torso)
        # «Лацканы» и статик-полосы на груди
        self.band1 = E(glow, (0, 0.35, 0.10), (0.26, 0.05, 0.03), parent=self.torso)
        self.band2 = E(glow, (0, 0.05, 0.10), (0.32, 0.04, 0.03), parent=self.torso)

        # Длинные свисающие руки
        self.arm_l = Entity(parent=self.torso, position=(-0.26, 0.38, 0), model=None)
        E(suit, (0, -0.48, 0.04), (0.065, 0.96, 0.065), rotation=(10, 0, -8),
          parent=self.arm_l)
        E(glow, (0, -0.98, 0.12), (0.07, 0.14, 0.07), parent=self.arm_l)

        self.arm_r = Entity(parent=self.torso, position=(0.26, 0.38, 0), model=None)
        E(suit, (0, -0.48, 0.04), (0.065, 0.96, 0.065), rotation=(10, 0, 8),
          parent=self.arm_r)
        E(glow, (0, -0.98, 0.12), (0.07, 0.14, 0.07), parent=self.arm_r)

        # Голова: плоское бледное лицо + тёмная улыбка + светящиеся глаза
        self.head = Entity(parent=self.torso, position=(0, 0.78, 0.03), model=None)
        E(face, (0, 0.08, 0), (0.22, 0.30, 0.18), parent=self.head)
        E(suit_dark, (0, 0.24, 0.02), (0.24, 0.08, 0.20), parent=self.head)  # причёска/тень
        E(grin, (0, -0.03, 0.095), (0.15, 0.055, 0.03), parent=self.head)    # улыбка
        self.eye_l = E(eye, (-0.05, 0.10, 0.095), (0.035, 0.045, 0.02), parent=self.head)
        self.eye_r = E(eye, (0.05, 0.10, 0.095), (0.035, 0.045, 0.02), parent=self.head)

        # Ноги-тени (он «плывёт», ноги едва касаются пола)
        E(suit_dark, (-0.11, 0.36, 0), (0.07, 0.72, 0.07), parent=self.root)
        E(suit_dark, (0.11, 0.36, 0), (0.07, 0.72, 0.07), parent=self.root)

        # Аура помех вокруг экрана
        self.halo1 = E(glow, (0, 1.5, -0.08), (0.75, 0.03, 0.03), parent=self.root)
        self.halo2 = E(glow, (0, 1.05, -0.08), (0.85, 0.025, 0.03), parent=self.root)

        self.root.scale = (0.2, 0.2, 0.2)
        self.face(player_pos)

    def face(self, target_pos):
        dx = target_pos[0] - self.root.x
        dz = target_pos[2] - self.root.z
        if abs(dx) > 0.001 or abs(dz) > 0.001:
            self.root.rotation_y = math.degrees(math.atan2(dx, dz))

    def update(self, dt, player_pos, camera_forward, noise_events, in_shelter,
               jammer_active=False):
        if not self.alive:
            return

        self.t += dt

        # В укрытии теряет сигнал
        if in_shelter:
            self.shelter_timer += dt
            if self.shelter_timer >= 1.5:
                self.destroy()
                return
        else:
            self.shelter_timer = max(0.0, self.shelter_timer - dt * 0.5)

        # Фаза выхода из экрана
        if self.mode == 'EMERGE':
            self.emerge_t += dt
            p = min(1.0, self.emerge_t / self.emerge_dur)
            sc = 0.2 + 0.8 * p
            self.root.scale = (sc, sc, sc)
            # Сдвигается от стены в коридор
            target_x = self.tv_x + 0.90
            self.root.x += (target_x - self.root.x) * min(1.0, dt * 4.5)
            self.root.z = self.tv_z
            self.root.rotation_z = math.sin(self.t * 38.0) * 4.0 * (1.0 - p)
            k = 0.6 + 0.4 * math.sin(self.t * 28.0)
            set_scale_color(self.eye_l, max(0.4, min(1.0, k)))
            set_scale_color(self.eye_r, max(0.4, min(1.0, k)))
            if p >= 1.0:
                self.mode = 'FLOAT'
                self.root.scale = (1, 1, 1)
                self.root.rotation_z = 0.0
            return

        # Оглушение/отвлечение банкой
        if self.mode == 'STUNNED':
            self.stun_timer -= dt
            self.root.rotation_y += math.sin(self.t * 18.0) * 1.5
            k = 0.35 + 0.25 * math.sin(self.t * 24.0)
            set_scale_color(self.eye_l, max(0.25, min(0.9, k)))
            set_scale_color(self.eye_r, max(0.25, min(0.9, k)))
            if self.stun_timer <= 0:
                self.mode = 'FLOAT'
            return

        # Проверка шума от банки (приоритетное отвлечение)
        active_noises = [ev for ev in noise_events if ev.get('ttl', 0) > 0]
        if active_noises:
            ev = active_noises[0]
            npos = ev['pos']
            self.mode = 'STUNNED'
            self.stun_timer = 4.2
            self.root.x = _clamp(npos.x, -2.0, 2.0)
            self.root.z = _clamp(npos.z, -34.0, 34.0)
            # Поворачивается к источнику шума
            self.root.rotation_y = math.degrees(math.atan2(npos.x - self.root.x,
                                                           npos.z - self.root.z))
            return

        px, pz = player_pos[0], player_pos[2]
        dx = px - self.root.x
        dz = pz - self.root.z
        dist = math.hypot(dx, dz)

        # Проверка взгляда игрока на Диктора
        fwd = camera_forward
        if dist > 0.1:
            dir_x = dx / dist
            dir_z = dz / dist
            dot = fwd.x * dir_x + fwd.z * dir_z
        else:
            dot = 1.0
        looking_at = (dot > 0.80 and dist < 18.0)
        self.looked_at = looking_at

        self.face(player_pos)

        # Скорость: пока на него смотрят — почти замирает (но растёт сигнал)
        base_speed = 2.25 if not jammer_active else 1.6
        speed = base_speed * (0.10 if looking_at else 1.0)

        if dist > 1.05:
            step = speed * dt
            nx = self.root.x + (dx / dist) * step
            nz = self.root.z + (dz / dist) * step
            self.root.x = _clamp(nx, -2.05, 2.05)
            self.root.z = _clamp(nz, -34.5, 34.5)

        # Парение
        self.root.y = 0.10 + math.sin(self.t * 2.6) * 0.06

        # Поимка
        if dist < 1.22 and not looking_at:
            # Если смотришь прямо на него в упор — всё равно ловит, если ближе 0.9
            if dist < 0.9 or not looking_at:
                self.caught = True
                return

        # Анимация парения и дёрганья
        self.torso.rotation_z = math.sin(self.t * 3.2) * 5.0
        self.torso.position = (0, 1.25 + math.sin(self.t * 2.6) * 0.05, 0)
        self.arm_l.rotation_x = -18.0 + math.sin(self.t * 4.5) * 10.0
        self.arm_r.rotation_x = -18.0 - math.sin(self.t * 4.5) * 10.0
        self.head.rotation_z = math.sin(self.t * 7.5) * 12.0
        self.head.rotation_y = math.sin(self.t * 6.0) * 16.0

        # Мигание полос-помех
        hk = random.uniform(0.3, 1.0)
        set_scale_color(self.halo1, hk)
        set_scale_color(self.halo2, max(0.2, 1.0 - hk))

        eye_k = random.uniform(0.7, 1.0)
        set_scale_color(self.eye_l, eye_k)
        set_scale_color(self.eye_r, eye_k)

    def destroy(self):
        if self.destroyed:
            return
        self.destroyed = True
        self.alive = False
        try:
            destroy(self.root)
        except Exception:
            pass