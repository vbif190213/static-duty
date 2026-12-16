"""
HUD, диалог и система меню (пауза, графика, чувствительность).
Исправлено: Button(text='') не имеет text_entity; тексты меню — отдельные Entity в root.
"""
from ursina import invoke, Button
from panda3d.core import LColor
from config import (
    E, Entity, Text, paint_static, color, camera, window,
    settings, save_settings, reset_settings
)


class HUD:
    def __init__(self):
        self.top_bar = Entity(parent=camera.ui, model='quad')
        paint_static(self.top_bar, 6, 12, 8, 0.78, depth_test=False)
        self.top_bar.scale = (1.9, 0.14)
        self.top_bar.position = (0, 0.45)
        self.top_bar.z = 0.08

        self.danger_quad = Entity(parent=camera.ui, model='quad')
        paint_static(self.danger_quad, 160, 12, 12, 0.0, depth_test=False)
        self.danger_quad.setTransparency(True)
        self.danger_quad.scale = (2.2, 1.3)
        self.danger_quad.position = (0, 0)
        self.danger_quad.z = 0.06

        self.signal_text = Text(
            text='СИГНАЛ: 15%', parent=camera.ui,
            position=(-0.85, 0.46), scale=1.0,
            color=color.rgb(90, 210, 120), z=-0.1
        )
        self.radio_text = Text(
            text='РАДИО: 81.0 FM', parent=camera.ui,
            position=(-0.85, 0.40), scale=0.95,
            color=color.rgb(90, 210, 120), z=-0.1
        )
        self.jobs_text = Text(
            text='КВ 0/12 | СМЕНА 1', parent=camera.ui,
            position=(0.46, 0.46), scale=0.9,
            color=color.rgb(185, 210, 180), z=-0.1
        )
        self.controls_text = Text(
            text='WASD — бег | E — постучать | F — фонарь | ESC — меню | F10 — выход',
            parent=camera.ui, position=(-0.85, -0.48), scale=0.75,
            color=color.rgb(165, 195, 155), z=-0.1
        )
        self.prompt_text = Text(
            text='', parent=camera.ui, origin=(0, 0),
            position=(0, -0.38), scale=1.1,
            color=color.rgb(190, 205, 120), z=-0.1
        )
        self.msg_text = Text(
            text='', parent=camera.ui, origin=(0, 0),
            position=(0, 0.22), scale=1.5,
            color=color.white, z=-0.1
        )
        self.crosshair = Text(
            '+', parent=camera.ui, origin=(0, 0),
            position=(0, 0), scale=1.0,
            color=color.rgba(210, 230, 205, 200), z=-0.15
        )

    def set_danger(self, alpha):
        if not settings.get('danger_overlay', True):
            alpha = 0.0
        a = max(0.0, min(0.58, float(alpha)))
        try:
            self.danger_quad.setColor(LColor(0.75, 0.04, 0.04, a))
        except Exception:
            pass

    def show_message(self, text, col=color.white, delay=2.8):
        self.msg_text.text = text
        self.msg_text.color = col
        invoke(setattr, self.msg_text, 'text', '', delay=delay)


class DialogWindow:
    def __init__(self):
        self.root = Entity(parent=camera.ui, enabled=False)
        self.root.visible = False

        self.bg = Entity(parent=self.root, model='quad')
        paint_static(self.bg, 8, 14, 10, 0.95, depth_test=False)
        self.bg.scale = (1.55, 0.52)
        self.bg.position = (0, -0.18)
        self.bg.z = 0.1
        self.bg.enabled = False
        self.bg.visible = False

        self.text = Text(
            text='', parent=self.root,
            position=(-0.70, 0.06), origin=(-0.5, 0.5),
            scale=0.95, color=color.rgb(205, 225, 195),
            z=-0.15, enabled=False
        )
        self.text.visible = False

        self._opened = False
        self.close()

    @property
    def is_open(self):
        return self._opened

    def open(self, text):
        self._opened = True
        self.root.enabled = True
        self.root.visible = True
        self.root.show()
        self.bg.enabled = True
        self.bg.visible = True
        self.bg.show()
        self.text.enabled = True
        self.text.visible = True
        self.text.show()
        self.text.text = text

    def close(self):
        self._opened = False
        self.text.text = ''
        self.text.enabled = False
        self.text.visible = False
        self.text.hide()
        self.bg.enabled = False
        self.bg.visible = False
        self.bg.hide()
        self.root.enabled = False
        self.root.visible = False
        self.root.hide()


class MenuButton(Button):
    """
    Кнопка-плашка меню. Без собственного text_entity (Ursina 8.3 создаёт None при пустом тексте).
    Текст меню рисуется отдельными Text-объектами в MenuSystem.
    """
    def __init__(self, label='', on_activate=None, pos=(0, 0),
                 width=1.06, height=0.052, parent=None):
        self.on_activate = on_activate
        super().__init__(
            text='',
            parent=parent,
            position=(pos[0], pos[1], 0.05),
            scale=(width, height),
            origin=(0, 0),
            on_click=self._activate,
        )
        # НЕ трогаем self.text_entity: при text='' он None
        paint_static(self, 16, 30, 22, 0.92, depth_test=False)
        # Отключаем подсветку Ursina, чтобы наш цвет не сбрасывался
        try:
            self.highlight_color = None
            self.pressed_color = None
        except Exception:
            pass

    def _activate(self):
        if self.on_activate:
            self.on_activate()

    def set_selected(self, selected):
        if selected:
            paint_static(self, 42, 86, 58, 0.96, depth_test=False)
        else:
            paint_static(self, 16, 30, 22, 0.92, depth_test=False)


class MenuSystem:
    def __init__(self, on_continue, on_restart, on_quit, on_apply_settings):
        self.on_continue = on_continue
        self.on_restart = on_restart
        self.on_quit = on_quit
        self.on_apply_settings = on_apply_settings

        self.is_open = False
        self.mode = 'MAIN'
        self.selected = 0
        self._status_provider = None
        self.rows = []

        self.root = Entity(parent=camera.ui, enabled=False)
        self.root.visible = False

        # Затемнение
        self.backdrop = Entity(parent=self.root, model='quad')
        paint_static(self.backdrop, 3, 7, 5, 0.90, depth_test=False)
        self.backdrop.scale = (2.2, 1.3)
        self.backdrop.position = (0, 0)
        self.backdrop.z = 0.12

        # Панель
        self.panel = Entity(parent=self.root, model='quad')
        paint_static(self.panel, 8, 18, 12, 0.96, depth_test=False)
        self.panel.scale = (1.28, 0.90)
        self.panel.position = (0, 0)
        self.panel.z = 0.10

        self.title_text = Text(
            text='КАНАЛ 0 — ЗАРЕЧНЫЙ-7', parent=self.root,
            origin=(0, 0), position=(0, 0.36), scale=1.25,
            color=color.rgb(150, 240, 165), z=-0.05
        )
        self.subtitle_text = Text(
            text='', parent=self.root,
            origin=(0, 0), position=(0, 0.30), scale=0.85,
            color=color.rgb(160, 185, 150), z=-0.05
        )
        self.footer_text = Text(
            text='', parent=self.root,
            origin=(0, 0), position=(0, -0.41), scale=0.72,
            color=color.rgb(155, 185, 145), z=-0.05
        )

        self._build_main()
        self.close()

    def set_status_provider(self, fn):
        self._status_provider = fn

    def _clear_rows(self):
        for r in self.rows:
            for key in ('btn', 'label', 'value'):
                try:
                    destroy(r[key])
                except Exception:
                    pass
        self.rows = []

    def _add_row(self, y, label, value, callback):
        btn = MenuButton(
            label=label, on_activate=callback,
            pos=(0, y), width=1.06, height=0.052, parent=self.root
        )
        label_t = Text(
            text=label, parent=self.root,
            position=(-0.50, y, 0.04), origin=(-0.5, 0),
            scale=0.82, color=color.rgb(205, 230, 195), z=-0.02
        )
        value_t = Text(
            text=value, parent=self.root,
            position=(0.50, y, 0.04), origin=(0.5, 0),
            scale=0.82, color=color.rgb(240, 215, 115), z=-0.02
        )
        self.rows.append({'btn': btn, 'label': label_t, 'value': value_t})
        return btn

    def _build_main(self):
        self._clear_rows()
        self.mode = 'MAIN'
        self.selected = 0
        self.title_text.text = 'КАНАЛ 0 — ЗАРЕЧНЫЙ-7'

        status = ''
        if self._status_provider:
            try:
                status = self._status_provider()
            except Exception:
                status = ''
        self.subtitle_text.text = status or 'НОЯБРЬ 1998 · НОЧНАЯ СМЕНА'

        y0 = 0.16
        dy = 0.068
        self._add_row(y0,          'ПРОДОЛЖИТЬ СМЕНУ', '', self._act_continue)
        self._add_row(y0 - dy * 1, 'НАСТРОЙКИ ГРАФИКИ И УПРАВЛЕНИЯ', '>>', self._open_settings)
        self._add_row(y0 - dy * 2, 'НАЧАТЬ СМЕНУ ЗАНОВО', '', self._act_restart)
        self._add_row(y0 - dy * 3, 'ВЫХОД ИЗ ИГРЫ', 'F10', self._act_quit)

        self.footer_text.text = (
            'W/S или ↑/↓ — выбор   |   ENTER — подтвердить   |   ESC — продолжить'
        )
        self._refresh_selection()

    def _open_settings(self):
        self._clear_rows()
        self.mode = 'SETTINGS'
        self.selected = 0
        self.title_text.text = 'НАСТРОЙКИ'
        self.subtitle_text.text = 'ГРАФИКА · ЧУВСТВИТЕЛЬНОСТЬ · УПРАВЛЕНИЕ'

        y0 = 0.20
        dy = 0.048
        self._add_row(y0 - dy * 0, 'ПОЛНЫЙ ЭКРАН', self._val_fullscreen(), self._toggle_fullscreen)
        self._add_row(y0 - dy * 1, 'ДАЛЬНОСТЬ ПРОРИСОВКИ', self._val_far_plane(), self._cycle_far_plane)
        self._add_row(y0 - dy * 2, 'УГОЛ ОБЗОРА (FOV)', self._val_fov(), self._cycle_fov)
        self._add_row(y0 - dy * 3, 'ЧУВСТВИТЕЛЬНОСТЬ МЫШИ', self._val_sens(), self._cycle_sens)
        self._add_row(y0 - dy * 4, 'ИНВЕРСИЯ ОСИ Y', self._val_invert(), self._toggle_invert)
        self._add_row(y0 - dy * 5, 'МЕРЦАНИЕ ЛАМП И ТВ', self._val_flicker(), self._toggle_flicker)
        self._add_row(y0 - dy * 6, 'КРАСНАЯ ПЕЛЕНА ПРИ ПОГОНЕ', self._val_danger(), self._toggle_danger)
        self._add_row(y0 - dy * 7, 'ЯРКОСТЬ ПОДЪЕЗДА', self._val_brightness(), self._cycle_brightness)
        self._add_row(y0 - dy * 8, 'ПОДСКАЗКИ ВНИЗУ ЭКРАНА', self._val_controls(), self._toggle_controls)
        self._add_row(y0 - dy * 9, 'СБРОСИТЬ НАСТРОЙКИ', '', self._act_reset_settings)
        self._add_row(y0 - dy * 10, 'НАЗАД В МЕНЮ', '', self._back_to_main)

        self.footer_text.text = (
            'W/S — выбор   |   A/D — изменить   |   ENTER — применить/назад   |   ESC — назад'
        )
        self._refresh_selection()

    # ---------- значения ----------
    def _val_fullscreen(self):
        return 'ВКЛ' if settings['fullscreen'] else 'ВЫКЛ'

    def _val_far_plane(self):
        return f"{settings['far_plane']} м"

    def _val_fov(self):
        return f"{settings['fov']}°"

    def _val_sens(self):
        return f"{settings['sens']:.1f}x"

    def _val_invert(self):
        return 'ВКЛ' if settings['invert_y'] else 'ВЫКЛ'

    def _val_flicker(self):
        return 'ВКЛ' if settings['flicker'] else 'ВЫКЛ'

    def _val_danger(self):
        return 'ВКЛ' if settings['danger_overlay'] else 'ВЫКЛ'

    def _val_brightness(self):
        return {
            'dark': 'ТЁМНАЯ',
            'normal': 'НОРМА',
            'bright': 'СВЕТЛАЯ',
        }.get(settings['brightness'], 'НОРМА')

    def _val_controls(self):
        return 'ВКЛ' if settings['show_controls'] else 'ВЫКЛ'

    def _refresh_values(self):
        if self.mode != 'SETTINGS':
            return
        vals = [
            self._val_fullscreen(),
            self._val_far_plane(),
            self._val_fov(),
            self._val_sens(),
            self._val_invert(),
            self._val_flicker(),
            self._val_danger(),
            self._val_brightness(),
            self._val_controls(),
            '',
            '',
        ]
        for i, r in enumerate(self.rows):
            if i < len(vals):
                r['value'].text = vals[i]

    def _refresh_selection(self):
        for i, r in enumerate(self.rows):
            sel = (i == self.selected)
            r['btn'].set_selected(sel)
            r['label'].color = (color.rgb(255, 245, 180) if sel
                                else color.rgb(205, 230, 195))
            r['value'].color = (color.rgb(255, 235, 130) if sel
                                else color.rgb(240, 215, 115))

    def _after_change(self):
        save_settings()
        self._refresh_values()
        if self.on_apply_settings:
            self.on_apply_settings()

    # ---------- действия ----------
    def _act_continue(self):
        if self.on_continue:
            self.on_continue()

    def _act_restart(self):
        if self.on_restart:
            self.on_restart()

    def _act_quit(self):
        if self.on_quit:
            self.on_quit()

    def _back_to_main(self):
        self._build_main()

    def _act_reset_settings(self):
        reset_settings()
        self._after_change()
        sel = self.selected
        self._open_settings()
        self.selected = min(sel, len(self.rows) - 1)
        self._refresh_selection()

    def _toggle_fullscreen(self):
        settings['fullscreen'] = not settings['fullscreen']
        self._after_change()

    def _cycle_far_plane(self, step=1):
        opts = [80, 150, 220]
        try:
            idx = opts.index(settings['far_plane'])
        except ValueError:
            idx = 1
        settings['far_plane'] = opts[(idx + step) % len(opts)]
        self._after_change()

    def _cycle_fov(self, step=1):
        opts = [65, 75, 85, 95]
        try:
            idx = opts.index(settings['fov'])
        except ValueError:
            idx = 2
        settings['fov'] = opts[(idx + step) % len(opts)]
        self._after_change()

    def _cycle_sens(self, step=1):
        v = round(settings['sens'] + step * 0.1, 1)
        v = max(0.4, min(2.4, v))
        settings['sens'] = v
        self._after_change()

    def _toggle_invert(self):
        settings['invert_y'] = not settings['invert_y']
        self._after_change()

    def _toggle_flicker(self):
        settings['flicker'] = not settings['flicker']
        self._after_change()

    def _toggle_danger(self):
        settings['danger_overlay'] = not settings['danger_overlay']
        self._after_change()

    def _cycle_brightness(self, step=1):
        opts = ['dark', 'normal', 'bright']
        try:
            idx = opts.index(settings['brightness'])
        except ValueError:
            idx = 1
        settings['brightness'] = opts[(idx + step) % len(opts)]
        self._after_change()

    def _toggle_controls(self):
        settings['show_controls'] = not settings['show_controls']
        self._after_change()

    # ---------- открытие/закрытие ----------
    def open(self, mode='MAIN'):
        self.is_open = True
        self.root.enabled = True
        self.root.visible = True
        self.root.show()
        if mode == 'SETTINGS':
            self._open_settings()
        else:
            self._build_main()
        self._refresh_selection()

    def close(self):
        self.is_open = False
        self.root.enabled = False
        self.root.visible = False
        self.root.hide()

    # ---------- ввод ----------
    def handle_key(self, key):
        if not self.is_open:
            return

        if key in ('w', 'up arrow', 'ц'):
            self.selected = (self.selected - 1) % max(1, len(self.rows))
            self._refresh_selection()
            return
        if key in ('s', 'down arrow', 'ы'):
            self.selected = (self.selected + 1) % max(1, len(self.rows))
            self._refresh_selection()
            return

        if self.mode == 'SETTINGS' and key in ('a', 'left arrow', 'ф', 'd', 'right arrow', 'в'):
            step = -1 if key in ('a', 'left arrow', 'ф') else 1
            self._adjust_selected(step)
            return

        if key in ('enter', 'space', 'return'):
            if 0 <= self.selected < len(self.rows):
                cb = self.rows[self.selected]['btn'].on_activate
                if cb:
                    cb()
            return

        if key in ('escape', 'backspace'):
            if self.mode == 'SETTINGS':
                self._back_to_main()
            else:
                if self.on_continue:
                    self.on_continue()
            return

    def _adjust_selected(self, step):
        if self.selected == 1:
            self._cycle_far_plane(step)
        elif self.selected == 2:
            self._cycle_fov(step)
        elif self.selected == 3:
            self._cycle_sens(step)
        elif self.selected == 7:
            self._cycle_brightness(step)
        elif self.selected in (0, 4, 5, 6, 8):
            cb = self.rows[self.selected]['btn'].on_activate
            if cb:
                cb()