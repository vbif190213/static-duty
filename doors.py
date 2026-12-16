"""
Двери квартир 81–92. Дверь висит на петле (set_swing) и умеет выбиваться с ноги.
Ручка, глазок и номерная табличка прикреплены к полотну через компенсатор масштаба.
"""
import math
from config import E, Entity, paint_static, color, random, Vec3, destroy

door_parts = []


class Door(Entity):
    def __init__(self, x, y, z, apt, is_mimic, style):
        super().__init__(
            model='cube',
            scale=(0.14, 2.12, 0.92),
            position=(x, y, z),
            collider='box',
        )
        self.apt = apt
        self.is_mimic = is_mimic
        self.resolved = False
        self.style = style
        self._gen()

        # Позиция в мире (для спавна врага и радио)
        self.home_pos = Vec3(x, y, z)
        self.half_w = 0.46
        self.swing_angle = 0.0

        if style == 'wood':
            self.base_rgb = (72, 54, 34)
            trim_rgb = (28, 24, 16)
        else:
            self.base_rgb = (32, 58, 42)
            trim_rgb = (16, 30, 22)

        paint_static(self, *self.base_rgb)
        side = -1 if x < 0 else 1

        # Наличник остаётся в стене (не вращается с полотном)
        p1 = E(trim_rgb, (x - side * 0.02, y + 1.13, z), (0.19, 0.12, 1.12))
        p2 = E(trim_rgb, (x - side * 0.02, y, z - 0.50), (0.19, 2.20, 0.10))
        p3 = E(trim_rgb, (x - side * 0.02, y, z + 0.50), (0.19, 2.20, 0.10))
        parts = [p1, p2, p3]

        # Компенсатор масштаба: внутри att единицы измерения = метры,
        # поэтому ручка/глазок/табличка не искажаются и вращаются вместе с дверью.
        self.att = Entity(parent=self, model=None)
        self.att.position = (0, 0, 0)
        self.att.rotation = (0, 0, 0)
        self.att.scale = (1.0 / 0.14, 1.0 / 2.12, 1.0 / 0.92)

        # Тёмные филёнки (чуть выступают)
        dark_rgb = (max(0, self.base_rgb[0] - 18),
                    max(0, self.base_rgb[1] - 16),
                    max(0, self.base_rgb[2] - 12))
        f1 = E(dark_rgb, (-side * 0.075, 0.42, 0), (0.03, 0.72, 0.62),
               parent=self.att)
        f2 = E(dark_rgb, (-side * 0.075, -0.42, 0), (0.03, 0.72, 0.62),
               parent=self.att)
        # Ручка
        p4 = E((145, 130, 68), (-side * 0.09, -0.04, -0.28),
               (0.09, 0.06, 0.16), parent=self.att)
        # Глазок
        p5 = E((120, 115, 70), (-side * 0.09, 0.34, 0),
               (0.05, 0.06, 0.06), parent=self.att)
        # Номерная табличка
        p6 = E((145, 152, 128), (-side * 0.09, 0.84, -0.20),
               (0.05, 0.17, 0.28), parent=self.att)

        parts.extend([f1, f2, p4, p5, p6])

        for k in range(2):
            parts.append(E(
                (18, 24, 20),
                (-side * 0.115, 0.84, -0.26 + k * 0.10),
                (0.02, 0.09, 0.055),
                parent=self.att,
            ))

        # Тёмная тень/кровь под дверью у мимиков (статичная)
        if self.is_mimic:
            self.stain = E((78, 14, 16), (x - side * 0.04, 0.02, z),
                           (0.12, 0.03, 0.88))
            parts.append(self.stain)
            parts.append(E((140, 22, 22), (x - side * 0.08, 0.06, z + 0.35),
                           (0.03, 0.05, 0.08)))
        else:
            self.stain = None

        parts.append(E((95, 108, 88),
                       (x - side * 0.10, y + 1.04, z + 0.42),
                       (0.04, 0.11, 0.11)))

        self.parts = parts
        door_parts.extend(parts)

    def set_swing(self, angle_deg):
        """Поворот полотна вокруг петли в мировых координатах."""
        self.swing_angle = angle_deg
        rad = math.radians(angle_deg)
        hw = self.half_w
        hx = self.home_pos.x
        hy = self.home_pos.y
        hz = self.home_pos.z - hw

        x_off = hw * math.sin(rad)
        z_off = hw * math.cos(rad)

        self.position = Vec3(hx + x_off, hy, hz + z_off)
        self.rotation_y = angle_deg

    def _gen(self):
        if self.is_mimic:
            self.response = random.choice([
                "Витя... открой... это мама...",
                "Помоги... я ногу подвернул... зайди...",
                "У меня ребёнок плачет... зайди на секунду...",
                "Сынок, это я... открой дверь...",
                "Тут темно и страшно... впусти меня...",
                "Не смотри в телевизор... открой мне...",
            ])
            self.clue = random.choice([
                "Дыхание не в такт с речью.",
                "Ответил быстрее, чем должен.",
                "Назвал тебя по имени. Откуда он знает?",
                "Тень под дверью слишком длинная.",
                "За дверью звучит телевизионный шум.",
                "Из щели пахнет сыростью и гарью.",
            ])
        else:
            self.response = random.choice([
                "Кто там? ...А, техник. Секунду.",
                "Да, заходите, приставка опять сдохла.",
                "Сейчас открою, только свет включу.",
                "Здравствуйте. Опять антенна?",
                "Погодите, я ребёнка уложу...",
                "Тише... соседи спят. Что нужно?",
            ])
            self.clue = random.choice([
                "Дыхание ровное.",
                "Слышно, как он идёт к двери.",
                "Голос сонный, но живой.",
                "Звякнул ключами.",
                "Слышен шорох одежды.",
                "Кашлянул, как обычный человек.",
            ])

    def mark_resolved(self):
        self.resolved = True
        if self.is_mimic:
            paint_static(self, 155, 34, 34)
            if self.stain:
                paint_static(self.stain, 190, 24, 24)
        else:
            paint_static(self, 42, 138, 60)
            if self.stain:
                paint_static(self.stain, 24, 82, 36)


def clear_doors(old_doors):
    global door_parts
    for d in list(old_doors):
        try:
            destroy(d)
        except Exception:
            pass
    for p in list(door_parts):
        try:
            destroy(p)
        except Exception:
            pass
    door_parts = []


def spawn_doors():
    z_positions = [-28, -21, -13, -5, 5, 13]
    apt = 81
    doors = []
    for z in z_positions:
        style_l = random.choice(['wood', 'iron'])
        doors.append(Door(-2.44, 1.06, z, apt, random.random() < 0.45, style_l))
        apt += 1
        style_r = random.choice(['wood', 'iron'])
        doors.append(Door(2.44, 1.06, z, apt, random.random() < 0.45, style_r))
        apt += 1
    return doors