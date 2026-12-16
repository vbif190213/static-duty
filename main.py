"""
КАНАЛ 0 — Заречный-7
+ Офис «Эфир» перед сменой: сбор вещей, сюжет (Виктор, Ольга, Маша), осмотр.
Запускать этот файл.
"""
import traceback
import math
import random
from panda3d.core import LColor

from config import *
import world
import doors
import game_ui as ui
import enemy
import montazhnik
import glushilka
import director as diktor_mod
import office

try:
    from ursina import held_keys, destroy, invoke
except Exception:
    held_keys = {}
    destroy = lambda e: None
    invoke = lambda fn, *a, **kw: None

load_settings()

app = Ursina()
window.title = 'KANAL 0 - Zarechny-7'
window.color = color.rgb(3, 6, 4)
camera.background_color = color.rgb(3, 6, 4)
camera.clip_plane_near = 0.08
camera.clip_plane_far = settings.get('far_plane', 150)
camera.fov = settings.get('fov', 85)

try:
    scene.setShaderOff(100)
    scene.setFogOff(100)
except Exception as e:
    print("[WARN] scene setup:", e)

from ursina.prefabs.first_person_controller import FirstPersonController

player = FirstPersonController(speed=4.5, jump_height=0, gravity=0)
player.position = (50, 0, 1.6)
player.rotation_y = 0
player.visible_self = False
if hasattr(player, 'cursor'):
    try:
        player.cursor.enabled = False
    except Exception:
        pass
player.enabled = True
mouse.locked = True
mouse.visible = False

DEFAULT_CAM_POS = Vec3(camera.position)

world_data = world.build_world()
hud = ui.HUD()
dialog = ui.DialogWindow()
tv_screen = world_data['tv_screen']
lamps = world_data['lamps']
tv_pos = world_data['tv_pos']
switches = world_data.get('switches', [])
zone_env = world_data.get('zone_env', [[], [], [], []])
tv_stare_timer = 0.0

office_state = None

hud.controls_text.text = (
    'WASD — идти | Shift — бег | E — действие | F — фонарь | '
    'G — банка | C — дыхание | J — Глушилка | ESC — меню'
)

stealth_text = Text(
    text='', parent=camera.ui,
    position=(0.46, 0.39), scale=0.82,
    color=color.rgb(210, 200, 140), z=-0.1
)

flashlight_text = Text(
    text='', parent=camera.ui,
    position=(0.46, 0.33), scale=0.82,
    color=color.rgb(230, 220, 130), z=-0.1
)

jammer = glushilka.GlushilkaEvent()


class GS:
    def __init__(self):
        self.night = 1
        self.state = 'OFFICE'
        self.paused = False
        self.signal = 15.0
        self.jobs_done = 0
        self.jobs_total = 12
        self.doors = []
        self.dialog_door = None
        self.dialog_stage = 0
        self.safe_progress = 0.0
        self.flashlight_on = False
        self.battery = 100.0
        self.zone_on = [False, False, False, False]
        self.fx_timer = 0.0
        self.mimics = []
        self.director = None
        self.inventory = set()

        self.cutscene_t = 0.0
        self.cutscene_duration = 1.58
        self.cutscene_door = None
        self.cutscene_enemy = None
        self.cutscene_open_ang = 0.0
        self.cutscene_cam_pos = DEFAULT_CAM_POS
        self.cutscene_cam_rot_z = 0.0

        self.montazhnik = None
        self.noise_events = []
        self.breath_hold = 0.0
        self.breath_max = 6.0
        self.cans = 1
        self.throw_cd = 0.0
        self.running = False
        self.holding_breath = False

        self.jammer_done_this_night = False
        self.jammer_clock = 0.0


game = GS()


def player_zone():
    z = player.position.z
    if z >= 18.0:
        return 3
    if z >= 0.0:
        return 2
    if z >= -18.0:
        return 1
    return 0


def current_bg_rgb():
    if game.state == 'OFFICE':
        base = (16, 22, 16)
        b = settings.get('brightness', 'normal')
        mult = 0.7 if b == 'dark' else (1.25 if b == 'bright' else 1.0)
        return (
            int(min(255, base[0] * mult)),
            int(min(255, base[1] * mult)),
            int(min(255, base[2] * mult)),
        )
    if jammer.active:
        return (14, 20, 22)
    pz = player_zone()
    lit = game.zone_on[pz]
    if lit:
        base = (20, 28, 15)
    elif game.flashlight_on and game.battery > 0:
        base = (7, 11, 7) if game.battery > 20 else (5, 8, 5)
    else:
        base = (2, 4, 2)

    b = settings.get('brightness', 'normal')
    mult = 0.7 if b == 'dark' else (1.25 if b == 'bright' else 1.0)
    return (
        int(min(255, base[0] * mult)),
        int(min(255, base[1] * mult)),
        int(min(255, base[2] * mult)),
    )


def update_background():
    rgb = current_bg_rgb()
    window.color = color.rgb(*rgb)
    camera.background_color = color.rgb(*rgb)


def set_ent_color_direct(ent, r, g, b):
    rr = max(0, min(255, int(r))) / 255.0
    gg = max(0, min(255, int(g))) / 255.0
    bb = max(0, min(255, int(b))) / 255.0
    try:
        ent.setColor(LColor(rr, gg, bb, 1.0))
        ent.setColorScale(LColor(1.0, 1.0, 1.0, 1.0))
    except Exception:
        pass


def refresh_lighting(force=False):
    if game.state in ('GAMEOVER', 'OFFICE'):
        return

    p = player.position
    fl_on = game.flashlight_on and game.battery > 0

    for zi in range(4):
        lit = game.zone_on[zi]
        for ent in zone_env[zi]:
            try:
                base = getattr(ent, '_base_rgb', None)
                if base is None:
                    continue
                ez = ent.position.z
                dz = abs(ez - p.z)
                f = 0.95 if lit else 0.10
                if dz < 3.8:
                    near_f = 0.20 * (1.0 - dz / 5.0)
                    if near_f > f:
                        f = near_f
                if fl_on and dz < 11.0:
                    fl_f = 0.80 * (1.0 - dz / 12.5)
                    if fl_f > f:
                        f = fl_f
                if jammer.active and dz < 15.0:
                    jf = random.uniform(0.25, 0.90)
                    if jf > f:
                        f = jf
                f = max(0.06, min(1.0, f))
                ent.setColor(LColor(base[0] / 255.0 * f,
                                    base[1] / 255.0 * f,
                                    base[2] / 255.0 * f, 1.0))
                ent.setColorScale(LColor(1.0, 1.0, 1.0, 1.0))
            except Exception:
                pass

    t = time.time()
    for lp in lamps:
        zi = lp.get('zone', 0)
        lit = game.zone_on[zi]
        bulb = lp['entity']
        try:
            if jammer.active:
                pal = random.choice([
                    (225, 248, 255), (140, 225, 240), (60, 90, 95), (200, 235, 245)
                ])
                set_ent_color_direct(bulb, *pal)
            elif lit:
                if settings.get('flicker', True):
                    if lp.get('dead'):
                        k = 0.28 + (0.35 if random.random() < 0.05 else 0.0)
                    else:
                        k = 1.0 - lp['flicker'] * (0.5 + 0.5 * math.sin(t * 10.0 + lp['phase']))
                        if random.random() < 0.025:
                            k *= 0.40
                    k = max(0.2, min(1.0, k))
                else:
                    k = 0.45 if lp.get('dead') else 0.95
                set_ent_color_direct(bulb, 245 * k, 212 * k, 118 * k)
            else:
                set_ent_color_direct(bulb, 24, 28, 21)
        except Exception:
            pass

    if tv_screen:
        try:
            if game.director and game.director.alive:
                k = random.uniform(0.55, 1.0)
                set_ent_color_direct(tv_screen, 190 * k, 245 * k, 255 * k)
            elif jammer.active:
                k = random.uniform(0.4, 1.0)
                set_ent_color_direct(tv_screen, 180 * k, 235 * k, 250 * k)
            elif settings.get('flicker', True):
                k = 0.78 + 0.22 * math.sin(t * 25.0) + random.uniform(-0.10, 0.10)
                k = max(0.25, min(1.0, k))
                set_ent_color_direct(tv_screen, 110 * k, 190 * k, 155 * k)
            else:
                set_ent_color_direct(tv_screen, 100, 175, 145)
        except Exception:
            pass

    update_background()


def restore_camera():
    camera.position = Vec3(DEFAULT_CAM_POS)
    camera.rotation_z = 0.0


def apply_settings():
    try:
        try:
            window.fullscreen = bool(settings.get('fullscreen', False))
        except Exception:
            pass
        camera.fov = int(settings.get('fov', 85))
        camera.clip_plane_far = int(settings.get('far_plane', 150))
        s = float(settings.get('sens', 1.0))
        sy = -s if settings.get('invert_y', False) else s
        if hasattr(player, 'mouse_sensitivity'):
            player.mouse_sensitivity = Vec2(40 * s, 40 * sy)
        elif hasattr(player, 'sensitivity'):
            player.sensitivity = s
        hud.controls_text.enabled = bool(settings.get('show_controls', True))
        if not game.paused and game.state == 'PLAYING':
            refresh_lighting()
        elif game.state == 'OFFICE':
            update_background()
    except Exception:
        traceback.print_exc()


def menu_status():
    if game.state == 'OFFICE':
        return f'ОФИС «ЭФИР» · СОБРАНО {len(game.inventory)}'
    return (f'СМЕНА {game.night} · КВ {game.jobs_done}/{game.jobs_total} · '
            f'СИГНАЛ {int(game.signal)}% · ЧУВСТВ. {settings.get("sens", 1.0):.1f}x')


def open_menu(mode='MAIN'):
    if game.paused and menu.is_open:
        menu.close()
        return
    game.paused = True
    player.enabled = False
    mouse.locked = False
    mouse.visible = True
    hud.crosshair.enabled = False
    menu.open(mode)


def resume_game():
    game.paused = False
    menu.close()
    if game.state in ('PLAYING', 'CUTSCENE', 'OFFICE'):
        mouse.locked = True
        mouse.visible = False
        if game.state in ('PLAYING', 'OFFICE'):
            player.enabled = True
            hud.crosshair.enabled = True
        else:
            player.enabled = False
            hud.crosshair.enabled = False
    apply_settings()


def restart_from_menu():
    game.paused = False
    menu.close()
    hud.crosshair.enabled = True
    game.night = 1
    start_office()


def quit_from_menu():
    application.quit()


menu = ui.MenuSystem(
    on_continue=resume_game,
    on_restart=restart_from_menu,
    on_quit=quit_from_menu,
    on_apply_settings=apply_settings,
)
menu.set_status_provider(menu_status)


def clear_mimics():
    for m in list(game.mimics):
        try:
            m.destroy()
        except Exception:
            pass
    game.mimics = []


def clear_montazhnik():
    if game.montazhnik:
        try:
            game.montazhnik.destroy()
        except Exception:
            pass
        game.montazhnik = None


def clear_director():
    if game.director:
        try:
            game.director.destroy()
        except Exception:
            pass
        game.director = None


def spawn_all_doors():
    doors.clear_doors(game.doors)
    game.doors = doors.spawn_doors()
    game.jobs_total = len(game.doors)

    for d in game.doors:
        zi = 3 if d.home_pos.z >= 18 else (2 if d.home_pos.z >= 0 else (1 if d.home_pos.z >= -18 else 0))
        zone_env[zi].append(d)
        for part in getattr(d, 'parts', []):
            zone_env[zi].append(part)


def reset_lights():
    game.zone_on = [False, False, False, False]
    for sw in switches:
        sw['on'] = False
        try:
            set_ent_color_direct(sw['lever'], 180, 45, 40)
        except Exception:
            pass
    refresh_lighting(force=True)


def set_zone_power(zone_idx, state):
    if not (0 <= zone_idx < 4):
        return
    game.zone_on[zone_idx] = bool(state)
    for sw in switches:
        if sw['zone'] == zone_idx:
            sw['on'] = bool(state)
            try:
                if state:
                    set_ent_color_direct(sw['lever'], 75, 245, 105)
                else:
                    set_ent_color_direct(sw['lever'], 180, 45, 40)
            except Exception:
                pass

    refresh_lighting(force=True)
    znum = zone_idx + 1
    if state:
        hud.show_message(f'СВЕТ ЗОНЫ {znum}: ВКЛЮЧЁН', color.rgb(190, 245, 165), 1.8)
    else:
        hud.show_message(f'СВЕТ ЗОНЫ {znum}: ВЫКЛЮЧЕН', color.rgb(190, 190, 170), 1.4)


def start_office():
    global office_state, tv_stare_timer
    tv_stare_timer = 0.0
    dialog.close()
    clear_mimics()
    clear_montazhnik()
    clear_director()
    jammer.stop()
    restore_camera()

    doors.clear_doors(game.doors)
    game.doors = []
    reset_lights()

    if office_state:
        office.destroy_office(office_state)
    office_state = office.build_office()

    game.state = 'OFFICE'
    game.paused = False
    game.night = 1
    game.signal = 15.0
    game.jobs_done = 0
    game.jobs_total = 12
    game.safe_progress = 0.0
    game.fx_timer = 0.0
    game.flashlight_on = False
    game.battery = 100.0
    game.cans = 1
    game.inventory = set()
    game.dialog_door = None
    game.dialog_stage = 0
    game.cutscene_door = None
    game.cutscene_enemy = None
    game.cutscene_t = 0.0
    game.noise_events = []
    game.breath_hold = 0.0
    game.throw_cd = 0.0
    game.running = False
    game.holding_breath = False
    game.jammer_done_this_night = False
    game.jammer_clock = 0.0
    game.zone_on = [False, False, False, False]

    sp = office_state['spawn']
    player.position = (sp.x, sp.y, sp.z)
    player.rotation_y = 0
    player.visible_self = False
    player.enabled = True
    mouse.locked = True
    mouse.visible = False
    hud.crosshair.enabled = True
    hud.prompt_text.text = ''

    update_background()
    apply_settings()

    stealth_text.text = 'СОБРАНО: 0 | E — взять/осмотреть'
    stealth_text.color = color.rgb(210, 200, 140)
    flashlight_text.text = 'ОФИС «ЭФИР» · ЗАРЕЧНЫЙ-7'
    flashlight_text.color = color.rgb(180, 230, 190)

    hud.show_message(
        'ОФИС «ЭФИР». Собери вещи и выйди в подъезд через дверь в конце.',
        color.rgb(180, 230, 160), 5.0
    )
    print("[DEBUG] Офис загружен. Предметов:", len(office_state['items']))


def start_night():
    global tv_stare_timer
    tv_stare_timer = 0.0
    dialog.close()
    clear_mimics()
    clear_montazhnik()
    clear_director()
    jammer.stop()
    restore_camera()

    inv = getattr(game, 'inventory', set())

    game.paused = False
    game.state = 'PLAYING'
    game.signal = 15.0
    game.jobs_done = 0
    game.safe_progress = 0.0
    game.fx_timer = 0.0
    game.dialog_door = None
    game.dialog_stage = 0
    game.cutscene_t = 0.0
    game.cutscene_door = None
    game.cutscene_enemy = None

    # Инвентарь из офиса
    game.flashlight_on = ('flashlight' in inv)
    if 'flashlight' in inv:
        game.battery = 100.0 if 'batteries' in inv else 70.0
    else:
        game.battery = 35.0
    if 'batteries' in inv:
        game.battery = 100.0
    game.cans = 3 if 'cans' in inv else 1

    game.noise_events = []
    game.breath_hold = 0.0
    game.throw_cd = 0.0
    game.running = False
    game.holding_breath = False

    game.jammer_done_this_night = False
    game.jammer_clock = 0.0

    reset_lights()
    spawn_all_doors()
    refresh_lighting(force=True)

    game.montazhnik = montazhnik.Montazhnik((0, 2.45, 24.0), player.position)

    player.position = (0, 0, -32)
    player.rotation_y = 0
    player.visible_self = False
    player.enabled = True
    mouse.locked = True
    mouse.visible = False
    hud.crosshair.enabled = True

    apply_settings()
    refresh_lighting(force=True)

    hud.show_message(
        f'СМЕНА {game.night}: свет выключен. Выключатели (E), фонарь (F).',
        color.rgb(155, 200, 115), 4.0
    )
    print(f"[DEBUG] Смена {game.night}: дверей {len(game.doors)}, "
          f"фонарь={'ВКЛ' if game.flashlight_on else 'ВЫКЛ'}, банок={game.cans}.")


def try_office_interact():
    try:
        hit = raycast(camera.world_position, camera.forward,
                      distance=4.2, ignore=[player])
    except Exception:
        traceback.print_exc()
        return
    if not hit.hit:
        return
    ent = hit.entity

    if getattr(ent, 'is_office_exit', False):
        if 'flashlight' not in game.inventory:
            hud.show_message('Ты не взял фонарь! В подъезде будет почти темно...',
                             color.rgb(230, 200, 90), 2.5)
        start_night()
        return

    if getattr(ent, 'is_office_item', False):
        data = ent.item_data
        if data['takeable'] and not data['taken']:
            data['taken'] = True
            game.inventory.add(data['key'])
            try:
                destroy(ent)
            except Exception:
                pass
            stealth_text.text = f'СОБРАНО: {len(game.inventory)} | E — взять/осмотреть'
            hud.show_message(f'Взято: {data["title"]}', color.rgb(180, 240, 150), 2.2)
            print(f"[DEBUG] Взято: {data['key']} ({data['title']})")
        else:
            dialog.open(data['text'])
            game.state = 'INSPECT'
            player.enabled = False
            mouse.locked = False
            mouse.visible = True


def show_dialog():
    d = game.dialog_door
    if not d:
        return
    text = f'КВАРТИРА {d.apt}\n\nТы стучишь в дверь...\n'
    if game.dialog_stage >= 1:
        text += f'«{d.response}»\n'
    if game.dialog_stage >= 2:
        text += f'\nНаблюдение: {d.clue}\n\n[Y / Н] Открыть   [N / Т] Уйти'
    else:
        text += '\n[ПРОБЕЛ] — слушать дальше'
    dialog.open(text)


def start_mimic_cutscene(d):
    d.resolved = True
    d.mark_resolved()

    open_ang = 108.0 if d.home_pos.x < 0 else -108.0

    m = enemy.MimicEnemy(
        (d.home_pos.x, 0, d.home_pos.z),
        player.position,
        door_x=d.home_pos.x,
        door_z=d.home_pos.z,
        start_cutscene=True,
    )
    game.mimics.append(m)

    dx = d.home_pos.x - player.x
    dz = d.home_pos.z - player.z
    player.rotation_y = math.degrees(math.atan2(dx, dz))
    if hasattr(player, 'camera_pivot'):
        try:
            player.camera_pivot.rotation_x = -9.0
        except Exception:
            pass

    game.cutscene_t = 0.0
    game.cutscene_duration = 1.58
    game.cutscene_door = d
    game.cutscene_enemy = m
    game.cutscene_open_ang = open_ang
    game.cutscene_cam_pos = Vec3(camera.position)
    game.cutscene_cam_rot_z = camera.rotation_z

    game.state = 'CUTSCENE'
    game.signal = min(100.0, game.signal + 25.0)

    player.enabled = False
    mouse.locked = True
    mouse.visible = False
    hud.crosshair.enabled = False

    hud.prompt_text.text = 'С НОГИ! ДВЕРЬ ВЫБИТА!'
    hud.prompt_text.color = color.rgb(255, 60, 50)
    hud.show_message('АБОНЕНТ ВЫЛЕЗАЕТ ИЗ КВАРТИРЫ...', color.rgb(240, 50, 50), 3.0)


def resolve_door(open_it):
    d = game.dialog_door
    if not d:
        dialog.close()
        return
    d.mark_resolved()

    if open_it:
        if d.is_mimic:
            dialog.close()
            game.dialog_door = None
            game.dialog_stage = 0
            start_mimic_cutscene(d)
            return
        else:
            game.jobs_done += 1
            game.signal = max(0.0, game.signal - 8.0)
            hud.show_message(f'кв. {d.apt}: Наряд закрыт.', color.rgb(85, 200, 110))
    else:
        if d.is_mimic:
            game.signal = max(0.0, game.signal - 5.0)
            hud.show_message(f'кв. {d.apt}: Ты ушёл. Правильно.', color.rgb(85, 200, 110))
        else:
            game.signal = min(100.0, game.signal + 10.0)
            hud.show_message(f'кв. {d.apt}: Ты бросил заявку.', color.rgb(195, 180, 75))

    dialog.close()
    game.dialog_door = None
    game.dialog_stage = 0
    game.state = 'PLAYING'
    player.enabled = True
    mouse.locked = True
    mouse.visible = False

    if all(x.resolved for x in game.doors) and not game.mimics:
        invoke(end_night, delay=1.2)


def end_night():
    game.night += 1
    if game.night > 3:
        win_game()
    else:
        start_night()


def trigger_glushilka(force=False):
    if jammer.active or jammer.finished:
        return
    if game.state not in ('PLAYING', 'GLUSHILKA'):
        return
    if game.jammer_done_this_night and not force:
        return

    game.state = 'GLUSHILKA'
    game.jammer_done_this_night = True
    jammer.start()
    hud.show_message('ГЛУШИЛКА! БЕГИ В ЗЕЛЁНУЮ ЩИТОВУЮ В КОНЕЦ КОРИДОРА!',
                     color.rgb(220, 45, 45), 4.5)
    refresh_lighting(force=True)


def is_in_shelter():
    p = player.position
    return abs(p.x) < 1.25 and p.z > 29.0


def end_glushilka_success():
    jammer.stop()
    game.signal = 40.0
    game.state = 'PLAYING'
    game.safe_progress = 0.0
    refresh_lighting(force=True)
    hud.show_message('Глушилка прошла. Ты выжил.', color.rgb(85, 200, 110))


def lose_game(reason):
    dialog.close()
    clear_mimics()
    clear_montazhnik()
    clear_director()
    jammer.stop()
    restore_camera()
    game.paused = False
    game.state = 'GAMEOVER'
    player.enabled = False
    mouse.locked = False
    mouse.visible = True
    hud.crosshair.enabled = False
    window.color = color.rgb(45, 5, 5)
    camera.background_color = color.rgb(45, 5, 5)
    hud.msg_text.text = f'СИГНАЛ ПОТЕРЯН\n\n{reason}\n\n[ПРОБЕЛ] — заново   |   [ESC] — меню'
    hud.msg_text.color = color.rgb(235, 50, 50)
    hud.msg_text.scale = 1.8


def win_game():
    dialog.close()
    clear_mimics()
    clear_montazhnik()
    clear_director()
    jammer.stop()
    restore_camera()
    game.paused = False
    game.state = 'WIN'
    player.enabled = False
    mouse.locked = False
    mouse.visible = True
    hud.crosshair.enabled = False
    refresh_lighting(force=True)
    hud.msg_text.text = (
        'СМЕНА ЗАКРЫТА\n\n'
        'Ты отработал три ночи.\n'
        'Зелёный коридор остался позади.\n'
        'Город всё ещё смотрит телевизор.\n\n'
        '[ПРОБЕЛ] — заново   |   [ESC] — меню'
    )
    hud.msg_text.color = color.rgb(95, 200, 115)
    hud.msg_text.scale = 1.6


def reset_game():
    hud.msg_text.scale = 1.5
    game.night = 1
    start_office()


def radio_intensity():
    if jammer.active or game.mimics or (game.director and game.director.alive):
        return 1.0
    best = 999.0
    for d in game.doors:
        if d.is_mimic and not d.resolved:
            pos = getattr(d, 'home_pos', d.position)
            dist = (pos - player.position).length()
            if dist < best:
                best = dist
    if best > 10.0:
        return 0.0
    return max(0.0, 1.0 - best / 10.0)


def throw_can():
    if game.state != 'PLAYING' or game.paused or menu.is_open:
        return
    if game.cans <= 0 or game.throw_cd > 0:
        hud.show_message('БАНОК НЕТ ИЛИ ПЕРЕЗАРЯДКА!', color.rgb(200, 160, 80), 1.2)
        return

    game.cans -= 1
    game.throw_cd = 0.8

    fwd = camera.forward
    fl = math.hypot(fwd.x, fwd.z)
    if fl > 0.01:
        tx = player.x + (fwd.x / fl) * 4.5
        tz = player.z + (fwd.z / fl) * 4.5
    else:
        tx = player.x
        tz = player.z - 4.5
    tx = max(-2.1, min(2.1, tx))
    tz = max(-35.0, min(35.0, tz))

    game.noise_events.append({'pos': Vec3(tx, 0, tz), 'ttl': 3.2})
    can_ent = E((190, 150, 65), (tx, 0.09, tz), (0.20, 0.18, 0.20))
    try:
        invoke(destroy, can_ent, delay=2.2)
    except Exception:
        pass

    if game.montazhnik and game.montazhnik.alive:
        md = math.hypot(tx - game.montazhnik.root.x, tz - game.montazhnik.root.z)
        if md < 3.2:
            game.montazhnik.stunned = 3.5
            hud.show_message('МОНТАЖНИК ЗАПУТАЛСЯ В КАБЕЛЯХ!', color.rgb(120, 230, 140), 2.0)
            return

    if game.director and game.director.alive:
        hud.show_message('ДИКТОР ОТВЛЁКСЯ НА ШУМ!', color.rgb(150, 230, 255), 2.0)
    else:
        hud.show_message('БАНКА БРОШЕНА — ШУМ!', color.rgb(220, 190, 90), 1.5)


def try_interact():
    try:
        hit = raycast(camera.world_position, camera.forward,
                      distance=4.0, ignore=[player])
    except Exception:
        traceback.print_exc()
        return
    if not hit.hit:
        return
    ent = hit.entity

    if getattr(ent, 'is_switch', False):
        if jammer.active:
            hud.show_message('ВО ВРЕМЯ ГЛУШИЛКИ ВЫКЛЮЧАТЕЛИ НЕ РАБОТАЮТ!',
                             color.rgb(230, 70, 60), 2.0)
            return
        sw = getattr(ent, 'switch_data', None)
        if sw:
            set_zone_power(sw['zone'], not sw['on'])
        return

    if jammer.active:
        hud.show_message('НЕ ВРЕМЯ СТУЧАТЬ! ГЛУШИЛКА — БЕГИ В ЩИТОВУЮ!',
                         color.rgb(235, 45, 45), 2.0)
        return
    if game.director and game.director.alive:
        hud.show_message('ДИКТОР В ЭФИРЕ! ОТВЛЕКИ БАНКОЙ (G) И БЕГИ В ЩИТОВУЮ!',
                         color.rgb(150, 230, 255), 2.0)
        return
    if game.mimics:
        hud.show_message('НЕ ВРЕМЯ СТУЧАТЬ! БЕГИ В ЩИТОВУЮ (в конец коридора)!',
                         color.rgb(235, 45, 45), 2.0)
        return
    if game.montazhnik and game.montazhnik.alive and game.montazhnik.mode == 'HUNT':
        md = math.hypot(player.x - game.montazhnik.root.x,
                        player.z - game.montazhnik.root.z)
        if md < 9.0:
            hud.show_message('МОНТАЖНИК РЯДОМ! НЕ СТУЧИ — ЗАЖМИ C ИЛИ БРОСЬ БАНКУ (G)!',
                             color.rgb(235, 90, 45), 2.0)
            return

    if isinstance(ent, doors.Door):
        if ent.resolved:
            hud.show_message(f'кв. {ent.apt}: наряд уже закрыт.', color.rgb(170, 180, 160))
            return
        game.dialog_door = ent
        game.dialog_stage = 0
        game.state = 'DIALOG'
        player.enabled = False
        mouse.locked = False
        mouse.visible = True
        show_dialog()


def update():
    try:
        if game.paused or menu.is_open:
            return

        # ====================================================
        #  ОФИС
        # ====================================================
        if game.state == 'OFFICE':
            hit = raycast(camera.world_position, camera.forward,
                          distance=4.2, ignore=[player])
            if hit.hit and getattr(hit.entity, 'is_office_exit', False):
                hud.prompt_text.text = '[E / У] Выехать на смену в подъезд'
                hud.prompt_text.color = color.rgb(230, 220, 120)
            elif hit.hit and getattr(hit.entity, 'is_office_item', False):
                data = hit.entity.item_data
                act = 'Взять' if data['takeable'] and not data['taken'] else 'Осмотреть'
                hud.prompt_text.text = f'[E / У] {act}: {data["title"]}'
                hud.prompt_text.color = color.rgb(190, 220, 160)
            else:
                hud.prompt_text.text = ''
            return

        if game.state == 'INSPECT':
            return

        t = time.time()

        # ====================================================
        #  КАТ-СЦЕНА ДВЕРИ
        # ====================================================
        if game.state == 'CUTSCENE':
            dt = time.dt
            game.cutscene_t += dt
            ct = game.cutscene_t
            d = game.cutscene_door
            open_ang = game.cutscene_open_ang

            if d:
                if ct < 0.16:
                    p = ct / 0.16
                    ease = 1.0 - (1.0 - p) ** 3
                    ang = open_ang * (1.07 * ease)
                elif ct < 0.32:
                    p = (ct - 0.16) / 0.16
                    ang = open_ang * (1.07 - 0.09 * p)
                else:
                    settle = 0.98 + 0.018 * math.sin(ct * 30.0) * max(0.0, 1.0 - (ct - 0.32) * 1.4)
                    ang = open_ang * settle
                d.set_swing(ang)

            shake = 0.0
            if ct < 0.45:
                shake = max(shake, (1.0 - ct / 0.45) * 0.095)
            if 1.06 <= ct <= 1.38:
                snap_p = (ct - 1.06) / 0.32
                shake = max(shake, math.sin(snap_p * math.pi) * 0.055)
            sx = random.uniform(-1.0, 1.0) * shake
            sy = random.uniform(-1.0, 1.0) * shake
            roll = random.uniform(-1.0, 1.0) * shake * 38.0
            camera.position = game.cutscene_cam_pos + Vec3(sx, sy, 0)
            camera.rotation_z = roll

            flash = max(0.0, 1.0 - abs(ct - 0.16) / 0.34)
            snap_flash = max(0.0, 1.0 - abs(ct - 1.20) / 0.26) * 0.55
            hud.set_danger(0.26 + 0.32 * flash + 0.28 * snap_flash)

            if ct < 0.30:
                hud.prompt_text.text = 'УДАР С НОГИ! ДВЕРЬ ВЫЛЕТЕЛА!'
            elif ct < 1.06:
                hud.prompt_text.text = 'АБОНЕНТ ВЫЛЕЗАЕТ ИЗ КВАРТИРЫ...'
            else:
                hud.prompt_text.text = 'ОН ПОВЕРНУЛСЯ К ТЕБЕ — БЕГИ!'
            hud.prompt_text.color = color.rgb(255, 55, 50)

            for m in list(game.mimics):
                m.update(dt, player.position)
                if not m.alive:
                    game.mimics.remove(m)

            if ct >= game.cutscene_duration:
                restore_camera()
                game.state = 'PLAYING'
                game.cutscene_door = None
                game.cutscene_enemy = None
                player.enabled = True
                mouse.locked = True
                mouse.visible = False
                hud.crosshair.enabled = True
                hud.prompt_text.text = 'АБОНЕНТ ГОНИТСЯ! БЕГИ В ЗЕЛЁНУЮ ЩИТОВУЮ (z = +32)!'
                for m in game.mimics:
                    m.mode = 'CHASE'
                    m.grace = 0.32
            return

        in_shelter_now = is_in_shelter()
        if game.state in ('PLAYING', 'GLUSHILKA'):
            if game.flashlight_on and game.battery > 0:
                drain = 2.2 * time.dt
                if game.director and game.director.alive:
                    dd = math.hypot(player.x - game.director.root.x,
                                    player.z - game.director.root.z)
                    if dd < 6.0:
                        drain += 4.5 * time.dt
                game.battery = max(0.0, game.battery - drain)
                if game.battery <= 0:
                    game.flashlight_on = False
                    refresh_lighting(force=True)
                    hud.show_message('БАТАРЕЯ ФОНАРЯ СЕЛА! ЗАРЯДИ В ЩИТОВОЙ.',
                                     color.rgb(230, 80, 60), 2.5)

            if in_shelter_now and game.battery < 100.0:
                game.battery = min(100.0, game.battery + 9.0 * time.dt)

        if game.state in ('PLAYING', 'GLUSHILKA'):
            try:
                running = (held_keys['shift'] > 0 or
                           held_keys['left shift'] > 0 or
                           held_keys['right shift'] > 0)
            except Exception:
                running = False
            try:
                holding_c = held_keys['c'] > 0 or held_keys['с'] > 0
            except Exception:
                holding_c = False

            if holding_c and game.breath_hold < game.breath_max:
                game.holding_breath = True
                game.breath_hold += time.dt
                if game.breath_hold >= game.breath_max:
                    game.breath_hold = game.breath_max
                    game.holding_breath = False
            else:
                game.holding_breath = False
                game.breath_hold = max(0.0, game.breath_hold - time.dt * 0.6)

            game.running = running and not game.holding_breath
            player.speed = 6.2 if game.running else 4.5
        else:
            game.running = False
            game.holding_breath = False
            player.speed = 4.5

        if game.throw_cd > 0:
            game.throw_cd = max(0.0, game.throw_cd - time.dt)

        for ev in list(game.noise_events):
            ev['ttl'] -= time.dt
            if ev['ttl'] <= 0:
                game.noise_events.remove(ev)

        breath_state = 'ЗАДЕРЖАНО' if game.holding_breath else 'НОРМА'
        stealth_text.text = (
            f'ДЫХАНИЕ: {game.breath_hold:.1f}/{game.breath_max:.0f} ({breath_state})  |  '
            f'БАНКИ: {game.cans}'
        )
        stealth_text.color = (color.rgb(120, 220, 255) if game.holding_breath
                              else color.rgb(210, 200, 140))

        fl_state = 'ВКЛ' if game.flashlight_on else 'ВЫКЛ'
        zones_lit = sum(1 for z in game.zone_on if z)
        charging = ' [ЗАРЯДКА]' if in_shelter_now and game.battery < 100.0 else ''
        flashlight_text.text = (
            f'ФОНАРЬ: {fl_state} {int(game.battery)}%{charging}  |  СВЕТ: {zones_lit}/4'
        )
        if in_shelter_now and game.battery < 100.0:
            flashlight_text.color = color.rgb(120, 235, 255)
        elif game.battery < 20.0:
            flashlight_text.color = color.rgb(240, 85, 65)
        else:
            flashlight_text.color = color.rgb(230, 220, 130)

        game.fx_timer += time.dt
        if game.fx_timer >= 0.10:
            game.fx_timer = 0.0
            refresh_lighting()

        if game.state == 'PLAYING' and not jammer.active:
            tv_dist_p = math.hypot(player.x - tv_pos[0], player.z - tv_pos[2])
            if (game.director is None and
                    (tv_stare_timer > 1.9 or (game.signal >= 78.0 and tv_dist_p < 14.0))):
                game.director = diktor_mod.Director(tv_pos, player.position)
                game.signal = min(100.0, game.signal + 12.0)
                hud.show_message('ДИКТОР ВЫХОДИТ ИЗ ЭКРАНА... НЕ СМОТРИ НА НЕГО!',
                                 color.rgb(150, 235, 255), 4.0)

        if game.director and game.director.alive:
            game.director.update(
                time.dt, player.position, camera.forward,
                game.noise_events, in_shelter_now, jammer_active=jammer.active
            )
            if game.director.caught:
                lose_game('Диктор скопировал твой голос и пригласил в эфир.')
                return
            if not game.director.alive:
                hud.show_message('ДИКТОР ПОТЕРЯЛ СИГНАЛ В ЩИТОВОЙ.', color.rgb(85, 220, 130), 2.5)
                game.director = None
            else:
                if getattr(game.director, 'looked_at', False):
                    game.signal = min(100.0, game.signal + 6.5 * time.dt)
                    hud.prompt_text.text = 'НЕ СМОТРИ НА ДИКТОРА — РАСТЁТ СИГНАЛ! БРОСЬ БАНКУ (G) ИЛИ БЕГИ В ЩИТОВУЮ!'
                    hud.prompt_text.color = color.rgb(150, 235, 255)
                elif game.director.mode == 'STUNNED':
                    hud.prompt_text.text = 'ДИКТОР ЗАМЕР НА ШУМ — УХОДИ В ЩИТОВУЮ!'
                    hud.prompt_text.color = color.rgb(120, 230, 140)
                else:
                    hud.prompt_text.text = 'ДИКТОР ИДЁТ ЗА ТОБОЙ! БЕГИ В ЩИТОВУЮ (z = +32)!'
                    hud.prompt_text.color = color.rgb(255, 110, 180)
                hud.radio_text.text = 'РАДИО: ГОЛОС ИЗ ТЕЛЕВИЗОРА // КАНАЛ 0'
                hud.radio_text.color = color.rgb(150, 235, 255)

        if game.state == 'PLAYING' and not jammer.active and not game.jammer_done_this_night:
            game.jammer_clock += time.dt
            if (game.signal >= 95.0 or
                    game.jammer_clock >= 50.0 or
                    game.jobs_done >= 4):
                trigger_glushilka(force=False)

        if jammer.active:
            in_sh = in_shelter_now
            jammer.update(time.dt, player.position, camera.forward, in_sh, tv_pos=tv_pos)
            if jammer.caught:
                lose_game(jammer.caught_reason or 'Глушилка накрыла тебя.')
                return
            if jammer.finished:
                end_glushilka_success()
            else:
                if jammer.phase == 'SWEEP':
                    pulse = 0.22 + 0.16 * math.sin(time.time() * 18.0)
                    if in_sh and jammer.look_exposure < 0.2:
                        pulse = 0.12
                    hud.set_danger(max(0.14, pulse))
                else:
                    hud.set_danger(0.22 + 0.10 * math.sin(time.time() * 14.0))

        danger_alpha = 0.0
        nearest_mimic = 999.0
        for m in list(game.mimics):
            m.update(time.dt, player.position)
            if m.caught:
                lose_game('Двухметровый абонент догнал тебя.')
                return
            if not m.alive:
                game.mimics.remove(m)
                continue
            dist = math.hypot(player.x - m.root.x, player.z - m.root.z)
            if dist < nearest_mimic:
                nearest_mimic = dist

        if game.mimics and not jammer.active:
            danger_alpha = max(
                danger_alpha,
                max(0.22, min(0.55, 1.0 - (nearest_mimic - 1.0) / 14.0))
            )
            if not (game.director and game.director.alive):
                hud.prompt_text.text = 'АБОНЕНТ ГОНИТСЯ! БЕГИ В ЗЕЛЁНУЮ ЩИТОВУЮ (z = +32)!'
                hud.prompt_text.color = color.rgb(255, 55, 55)
                hud.radio_text.text = 'РАДИО: КРИТИЧЕСКИЙ ШУМ (АБОНЕНТ РЯДОМ)'
                hud.radio_text.color = color.rgb(235, 45, 45)
            if is_in_shelter():
                hud.prompt_text.text = 'ТЫ В ЩИТОВОЙ... ОН ТЕРЯЕТ СЛЕД...'

        if game.montazhnik and game.montazhnik.alive and game.state != 'DIALOG':
            game.montazhnik.update(
                time.dt, player.position, game.running,
                game.holding_breath, game.noise_events, is_in_shelter()
            )
            if game.montazhnik.caught:
                lose_game('Монтажник поймал тебя кабелями.')
                return

            if not jammer.active:
                md = math.hypot(player.x - game.montazhnik.root.x,
                                player.z - game.montazhnik.root.z)
                if md < 12.0:
                    danger_alpha = max(
                        danger_alpha,
                        max(0.18, min(0.50, 1.0 - (md - 1.0) / 11.0))
                    )
                if md < 6.0 or game.montazhnik.mode == 'HUNT':
                    if not game.mimics and not (game.director and game.director.alive):
                        if game.montazhnik.stunned > 0:
                            hud.prompt_text.text = 'МОНТАЖНИК ЗАПУТАЛСЯ В КАБЕЛЯХ — УХОДИ!'
                            hud.prompt_text.color = color.rgb(120, 230, 140)
                        else:
                            hud.prompt_text.text = 'МОНТАЖНИК СЛЫШИТ! ЗАЖМИ C (ДЫХАНИЕ) ИЛИ БРОСЬ БАНКУ (G)!'
                            hud.prompt_text.color = color.rgb(255, 110, 60)
                        hud.radio_text.text = 'РАДИО: СКРЕЖЕТ КАБЕЛЕЙ НАД ГОЛОВОЙ'
                        hud.radio_text.color = color.rgb(235, 90, 45)

        if not jammer.active:
            hud.set_danger(danger_alpha)
        else:
            hud.radio_text.text = 'РАДИО: БЕЛЫЙ ШУМ // 81.0 ГЛУШИЛКА'
            hud.radio_text.color = color.rgb(180, 240, 255)

        if game.state == 'PLAYING':
            if not game.mimics and not jammer.active:
                hit = raycast(camera.world_position, camera.forward,
                              distance=4.0, ignore=[player])
                if hit.hit and getattr(hit.entity, 'is_switch', False):
                    sw = getattr(hit.entity, 'switch_data', None)
                    if sw:
                        znum = sw['zone'] + 1
                        act = 'ВЫКЛЮЧИТЬ' if sw['on'] else 'ВКЛЮЧИТЬ'
                        hud.prompt_text.text = f'[E / У] {act} СВЕТ — ЗОНА {znum}'
                        hud.prompt_text.color = color.rgb(230, 220, 120)
                elif hit.hit and isinstance(hit.entity, doors.Door):
                    d = hit.entity
                    if not d.resolved:
                        hud.prompt_text.text = f'[E / У] Постучать — кв. {d.apt}'
                    else:
                        hud.prompt_text.text = f'кв. {d.apt} — наряд закрыт'
                    hud.prompt_text.color = color.rgb(190, 205, 120)
                else:
                    if not (game.montazhnik and game.montazhnik.alive and
                            (game.montazhnik.mode == 'HUNT')) and \
                       not (game.director and game.director.alive):
                        hud.prompt_text.text = ''

                tv_center = Vec3(tv_pos[0] + 0.28, 0.92, tv_pos[2])
                tv_dist = (camera.world_position - tv_center).length()
                if hit.hit and hit.entity == tv_screen and tv_dist < 5.5:
                    tv_stare_timer += time.dt
                    if tv_stare_timer > 1.2:
                        game.signal = min(100.0, game.signal + 8.0 * time.dt)
                        hud.prompt_text.text = 'НЕ СМОТРИ В ЭКРАН!'
                        hud.prompt_text.color = color.rgb(215, 45, 45)
                else:
                    tv_stare_timer = max(0.0, tv_stare_timer - time.dt * 0.8)

                if not (game.director and game.director.alive):
                    game.signal = min(100.0, game.signal + 0.28 * time.dt)
                if game.signal >= 100 and not jammer.active:
                    trigger_glushilka()

            hud.signal_text.text = f'СИГНАЛ: {int(game.signal)}%'
            hud.signal_text.color = (color.rgb(85, 200, 110) if game.signal < 40
                                     else color.rgb(195, 190, 75) if game.signal < 75
                                     else color.rgb(215, 50, 50))
            hud.jobs_text.text = f'КВ {game.jobs_done}/{game.jobs_total} | СМЕНА {game.night}'
            hud.jobs_text.color = color.rgb(165, 195, 155)

            inten = radio_intensity()
            if inten > 0.05:
                if not game.mimics and not jammer.active and not (game.director and game.director.alive):
                    hud.radio_text.text = f'РАДИО: ПОМЕХИ {int(inten * 100)}%'
                    hud.radio_text.color = color.rgb(210, 55, 55)
            else:
                hud.radio_text.text = 'РАДИО: 81.0 FM'
                hud.radio_text.color = color.rgb(85, 195, 110)

        elif game.state == 'GLUSHILKA':
            hud.signal_text.text = 'СИГНАЛ: 100% // ГЛУШИЛКА'
            hud.signal_text.color = color.rgb(190, 245, 255)
            line = jammer.get_hud_line()
            hud.jobs_text.text = line or 'ГЛУШИЛКА!'
            hud.jobs_text.color = color.rgb(190, 245, 255)
            if not jammer.active:
                end_glushilka_success()

    except Exception:
        traceback.print_exc()


def input(key):
    try:
        if menu.is_open:
            menu.handle_key(key)
            return

        if game.state == 'INSPECT':
            if key in ('space', 'enter', 'e', 'у', 'escape', 'backspace'):
                dialog.close()
                game.state = 'OFFICE'
                player.enabled = True
                mouse.locked = True
                mouse.visible = False
            return

        if game.state == 'OFFICE':
            if key in ('e', 'у'):
                try_office_interact()
            elif key == 'escape':
                open_menu('MAIN')
            elif key == 'f10':
                application.quit()
            return

        if game.state == 'DIALOG':
            if key in ('space', 'enter'):
                game.dialog_stage = min(game.dialog_stage + 1, 2)
                show_dialog()
            elif key in ('y', 'н') and game.dialog_stage >= 2:
                resolve_door(True)
            elif key in ('n', 'т', 'escape', 'backspace'):
                resolve_door(False)
            return

        if game.state in ('WIN', 'GAMEOVER'):
            if key in ('space', 'enter'):
                reset_game()
                return
            if key == 'escape':
                open_menu('MAIN')
                return

        if key == 'f10':
            application.quit()
            return

        if key == 'escape':
            if game.state in ('PLAYING', 'GLUSHILKA', 'CUTSCENE'):
                open_menu('MAIN')
            return

        if game.state == 'CUTSCENE':
            return

        if game.state in ('PLAYING', 'GLUSHILKA'):
            if key in ('j', 'о'):
                if not jammer.active:
                    trigger_glushilka(force=True)
                return

        if game.state == 'PLAYING':
            if key in ('e', 'у'):
                try_interact()
            elif key in ('g', 'п'):
                throw_can()
            elif key in ('f', 'а'):
                if not game.flashlight_on and game.battery <= 1.0:
                    hud.show_message('БАТАРЕЯ ПУСТА — ЗАРЯДИ В ЗЕЛЁНОЙ ЩИТОВОЙ!',
                                     color.rgb(235, 85, 65), 2.0)
                else:
                    game.flashlight_on = not game.flashlight_on
                    refresh_lighting(force=True)
                    hud.show_message('ФОНАРЬ: ВКЛ' if game.flashlight_on else 'ФОНАРЬ: ВЫКЛ',
                                     color.rgb(175, 195, 110), 1.2)
            elif key == 'left mouse down':
                if not mouse.locked:
                    mouse.locked = True
                    mouse.visible = False
    except Exception:
        traceback.print_exc()


apply_settings()
start_office()
print("[DEBUG] Офис «Эфир» готов. Собери вещи и выйди в подъезд.")
app.run()