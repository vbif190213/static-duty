"""
Событие «Глушилка» (Техническое обслуживание эфира).
Волна белого шума и сущностей катится по коридору от z=-34 к z=+36.
Игрок должен спрятаться в ЩИТОВОЙ (|x|<1.25, z>29), не глядя на экраны/коридор.
"""
import math
import random
from panda3d.core import LColor
from config import (
    E, Entity, Text, paint_static, set_scale_color, color, camera, Vec3, destroy
)


def _clamp(v, a, b):
    return max(a, min(b, v))


class WaveShade:
    """Глючный высокий силуэт в составе волны Глушилки."""
    def __init__(self, z_pos, x_offset=0.0):
        self.z = z_pos
        self.x = _clamp(x_offset, -1.9, 1.9)
        self.t = random.uniform(0, 10)
        self.destroyed = False

        white = (230, 245, 255)
        cyan = (140, 225, 240)
        dark = (18, 22, 24)

        self.root = Entity(position=(self.x, 0, self.z), model=None)

        # Высокое тело-помеха (~2.4 м)
        self.body = E(dark, (0, 1.20, 0), (0.42, 2.20, 0.18), parent=self.root)
        self.core = E(white, (0, 1.35, 0.02), (0.16, 1.70, 0.14), parent=self.root)
        self.head = E(white, (0, 2.28, 0.02), (0.24, 0.30, 0.20), parent=self.root)
        self.band1 = E(cyan, (0, 1.75, 0.10), (0.46, 0.08, 0.05), parent=self.root)
        self.band2 = E(cyan, (0, 1.10, 0.10), (0.46, 0.08, 0.05), parent=self.root)
        self.band3 = E(white, (0, 0.55, 0.10), (0.40, 0.10, 0.05), parent=self.root)

        # Длинные руки-помехи
        self.arm_l = E(white, (-0.28, 1.45, 0.06), (0.07, 1.15, 0.07),
                       rotation=(12, 0, -8), parent=self.root)
        self.arm_r = E(white, (0.28, 1.45, 0.06), (0.07, 1.15, 0.07),
                       rotation=(12, 0, 8), parent=self.root)

    def update(self, dt, wave_z):
        if self.destroyed:
            return
        self.t += dt
        self.z = wave_z + random.uniform(-0.6, 0.9)
        self.x += math.sin(self.t * 17.0) * dt * 1.2
        self.x = _clamp(self.x, -2.0, 2.0)
        self.root.position = Vec3(self.x, 0, self.z)

        jitter = 1 if random.random() < 0.5 else -1
        self.root.rotation_z = jitter * random.uniform(1.0, 5.5)
        self.root.rotation_y = random.uniform(-25, 25)

        k = random.uniform(0.65, 1.0)
        set_scale_color(self.core, k)
        set_scale_color(self.head, k)
        set_scale_color(self.arm_l, max(0.4, k * 0.9))
        set_scale_color(self.arm_r, max(0.4, k * 0.9))

        self.arm_l.rotation_x = 15.0 + math.sin(self.t * 23.0) * 28.0
        self.arm_r.rotation_x = 15.0 - math.sin(self.t * 23.0) * 28.0

    def destroy(self):
        if self.destroyed:
            return
        self.destroyed = True
        try:
            destroy(self.root)
        except Exception:
            pass


class GlushilkaEvent:
    def __init__(self):
        self.active = False
        self.phase = 'IDLE'      # IDLE / WARN / SWEEP / DONE
        self.timer = 0.0
        self.warn_dur = 2.6
        self.max_sweep_dur = 26.0
        self.safe_duration = 7.0
        self.safe_progress = 0.0
        self.wave_z = -34.0
        self.wave_speed = 3.15
        self.finished = False
        self.caught = False
        self.caught_reason = ''
        self.look_exposure = 0.0
        self.was_in_shelter = False
        self.fx_timer = 0.0

        # UI: предупреждение и полосы белого шума
        self.root_ui = Entity(parent=camera.ui, enabled=False)
        self.root_ui.visible = False

        self.warn_bg = Entity(parent=self.root_ui, model='quad')
        paint_static(self.warn_bg, 12, 16, 20, 0.88, depth_test=False)
        self.warn_bg.scale = (1.9, 0.16)
        self.warn_bg.position = (0, 0.31)
        self.warn_bg.z = 0.04

        self.warn_text = Text(
            text='', parent=self.root_ui, origin=(0, 0),
            position=(0, 0.31), scale=1.05,
            color=color.rgb(235, 250, 255), z=-0.1
        )
        self.sub_text = Text(
            text='', parent=self.root_ui, origin=(0, 0),
            position=(0, 0.255), scale=0.85,
            color=color.rgb(190, 235, 245), z=-0.1
        )

        # Полосы помех по краям/экрану (создаём один раз)
        self.noise_bars = []
        for i in range(14):
            bar = Entity(parent=self.root_ui, model='quad')
            paint_static(bar, 235, 250, 255, 0.22, depth_test=False)
            bar.scale = (2.2, 0.018)
            bar.position = (0, -0.62 + i * 0.095)
            bar.z = 0.07
            bar.enabled = False
            bar.visible = False
            self.noise_bars.append(bar)

        # 3D-волна: 3 силуэта + светящийся «фронт»
        self.shades = []
        self.wave_bar = Entity(model=None)
        self.wave_plane = E((210, 245, 255), (0, 1.5, -34.0), (4.6, 2.9, 0.08))
        self.wave_plane_2 = E((120, 215, 235), (0, 1.5, -34.3), (4.9, 3.0, 0.06))
        self._hide_wave_entities()

    def _hide_wave_entities(self):
        for sh in self.shades:
            try:
                sh.destroy()
            except Exception:
                pass
        self.shades = []
        try:
            self.wave_plane.enabled = False
            self.wave_plane.visible = False
            self.wave_plane_2.enabled = False
            self.wave_plane_2.visible = False
        except Exception:
            pass

    def _show_wave_entities(self):
        try:
            self.wave_plane.enabled = True
            self.wave_plane.visible = True
            self.wave_plane_2.enabled = True
            self.wave_plane_2.visible = True
        except Exception:
            pass
        if not self.shades:
            self.shades = [
                WaveShade(-33.0, -0.9),
                WaveShade(-34.0, 0.2),
                WaveShade(-32.5, 1.1),
            ]

    def start(self):
        if self.active:
            return
        self.active = True
        self.finished = False
        self.caught = False
        self.caught_reason = ''
        self.phase = 'WARN'
        self.timer = 0.0
        self.safe_progress = 0.0
        self.look_exposure = 0.0
        self.wave_z = -34.0
        self.was_in_shelter = False

        self.root_ui.enabled = True
        self.root_ui.visible = True
        self.root_ui.show()
        self.warn_text.text = '!! ТЕХОБСЛУЖИВАНИЕ ЭФИРА // ГЛУШИЛКА !!'
        self.sub_text.text = 'ВСЕ ЭКРАНЫ ТРАНСЛИРУЮТ ШУМ. БЕГИ В ЗЕЛЁНУЮ ЩИТОВУЮ (z = +32)!'
        self._show_wave_entities()

    def stop(self):
        self.active = False
        self.phase = 'IDLE'
        self.root_ui.enabled = False
        self.root_ui.visible = False
        self.root_ui.hide()
        for bar in self.noise_bars:
            bar.enabled = False
            bar.visible = False
        self._hide_wave_entities()

    def update(self, dt, player_pos, camera_forward, in_shelter, tv_pos=None):
        if not self.active:
            return

        self.timer += dt
        self.fx_timer += dt

        # Обновление полос шума
        if self.fx_timer >= 0.06:
            self.fx_timer = 0.0
            for i, bar in enumerate(self.noise_bars):
                if random.random() < 0.55:
                    bar.enabled = True
                    bar.visible = True
                    y = random.uniform(-0.55, 0.55)
                    h = random.uniform(0.008, 0.032)
                    w = random.uniform(1.1, 2.3)
                    bar.position = (random.uniform(-0.08, 0.08), y)
                    bar.scale = (w, h)
                    alpha = random.uniform(0.12, 0.36)
                    try:
                        bar.setColor(LColor(0.86, 0.96, 1.0, alpha))
                    except Exception:
                        pass
                else:
                    bar.enabled = False
                    bar.visible = False

        # ================= WARN =================
        if self.phase == 'WARN':
            self.sub_text.text = (
                f'ВОЛНА ПОМЕХ ЧЕРЕЗ {max(0.0, self.warn_dur - self.timer):.1f} с — '
                'БЕГИ В ЩИТОВУЮ (z = +32)!'
            )
            if self.timer >= self.warn_dur:
                self.phase = 'SWEEP'
                self.timer = 0.0
                self.warn_text.text = 'ГЛУШИЛКА ИДЁТ ПО ПОДЪЕЗДУ! НЕ СМОТРИ В ЭКРАНЫ!'
            return

        # ================= SWEEP =================
        if self.phase == 'SWEEP':
            self.wave_z += self.wave_speed * dt
            if self.wave_z > 36.0:
                self.wave_z = 36.0

            try:
                self.wave_plane.position = Vec3(0, 1.5, self.wave_z)
                self.wave_plane_2.position = Vec3(0, 1.5, self.wave_z - 0.35)
                k = random.uniform(0.65, 1.0)
                set_scale_color(self.wave_plane, k)
                set_scale_color(self.wave_plane_2, max(0.4, k * 0.8))
            except Exception:
                pass

            for sh in self.shades:
                sh.update(dt, self.wave_z)

            px, pz = player_pos[0], player_pos[2]
            fwd = camera_forward

            # Проверка взгляда на экраны/волну
            looking_back_at_wave = False
            if in_shelter:
                # В щитовой безопасно, если не оборачиваться назад в коридор
                if fwd.z < -0.15:
                    looking_back_at_wave = True
            else:
                # В коридоре: смотреть на волну/ТВ — опасно
                if fwd.z < -0.25 and self.wave_z < pz:
                    looking_back_at_wave = True
                if tv_pos is not None:
                    tvx, tvy, tvz = tv_pos[0] + 0.28, 0.92, tv_pos[2]
                    dx = tvx - px
                    dz = tvz - pz
                    dist_tv = math.hypot(dx, dz)
                    if dist_tv < 9.0 and dist_tv > 0.1:
                        dot = (fwd.x * (dx / dist_tv) + fwd.z * (dz / dist_tv))
                        if dot > 0.72:
                            looking_back_at_wave = True

            if looking_back_at_wave and not (in_shelter and fwd.y < -0.35):
                self.look_exposure += dt
            else:
                self.look_exposure = max(0.0, self.look_exposure - dt * 1.6)

            if self.look_exposure > 2.1:
                self.caught = True
                self.caught_reason = 'Ты слишком долго смотрел в экран во время Глушилки.'
                return

            # Прогресс в укрытии
            if in_shelter:
                self.was_in_shelter = True
                if not looking_back_at_wave or fwd.y < -0.30:
                    self.safe_progress += dt
                else:
                    self.safe_progress = max(0.0, self.safe_progress - dt * 0.7)

                if self.safe_progress >= self.safe_duration:
                    self.finished = True
                    self.active = False
                    self.phase = 'DONE'
                    return
            else:
                self.safe_progress = max(0.0, self.safe_progress - dt * 0.5)

                # Волна догнала в коридоре
                if abs(self.wave_z - pz) < 1.75 or self.wave_z > pz + 0.8:
                    self.caught = True
                    self.caught_reason = 'Волна Глушилки накрыла тебя в коридоре.'
                    return

            # Подсказки
            if in_shelter:
                if looking_back_at_wave and fwd.y >= -0.30:
                    self.warn_text.text = 'ОТВЕРНИСЬ! НЕ СМОТРИ В КОРИДОР И ЭКРАНЫ!'
                    self.sub_text.text = (
                        f'Смотри в стену/пол и переждать: '
                        f'{self.safe_progress:.1f}/{self.safe_duration:.0f}'
                    )
                else:
                    self.warn_text.text = 'ТЫ В ЩИТОВОЙ — ПЕРЕЖИДАЕШЬ ВОЛНУ'
                    self.sub_text.text = (
                        f'ПЕРЕЖДАТЬ: {self.safe_progress:.1f}/{self.safe_duration:.0f}  '
                        '(не оборачивайся к экранам)'
                    )
            else:
                self.warn_text.text = 'ГЛУШИЛКА ИДЁТ! БЕГИ В ЗЕЛЁНУЮ ЩИТОВУЮ (z = +32)!'
                self.sub_text.text = (
                    f'ДО ВОЛНЫ: {max(0.0, pz - self.wave_z):.1f} м  |  '
                    'НЕ СМОТРИ В ЭКРАНЫ!'
                )

            if self.timer > self.max_sweep_dur and not in_shelter:
                self.caught = True
                self.caught_reason = 'Волна накрыла подъезд — ты не успел спрятаться.'

    def get_hud_line(self):
        if not self.active:
            return ''
        if self.phase == 'WARN':
            return 'ГЛУШИЛКА: ПРИГОТОВЬСЯ!'
        if self.phase == 'SWEEP':
            return f'ГЛУШИЛКА: {self.safe_progress:.1f}/{self.safe_duration:.0f}'
        return ''