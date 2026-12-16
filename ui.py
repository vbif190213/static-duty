"""
Двери квартир 81–92 в тёмно-зелёном советском стиле.
"""
from config import E, Entity, paint_static, color, random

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

        if style == 'wood':
            self.base_rgb = (72, 54, 34)
            trim_rgb = (28, 24, 16)
        else:
            self.base_rgb = (32, 58, 42)
            trim_rgb = (16, 30, 22)

        paint_static(self, *self.base_rgb)
        side = -1 if x < 0 else 1

        # Наличник
        p1 = E(trim_rgb, (x - side * 0.02, y + 1.13, z), (0.19, 0.12, 1.12))
        p2 = E(trim_rgb, (x - side * 0.02, y, z - 0.50), (0.19, 2.20, 0.10))
        p3 = E(trim_rgb, (x - side * 0.02, y, z + 0.50), (0.19, 2.20, 0.10))
        # Филёнки
        dark_rgb = (max(0, self.base_rgb[0] - 18),
                    max(0, self.base_rgb[1] - 16),
                    max(0, self.base_rgb[2] - 12))
        p_f1 = E(dark_rgb, (x - side * 0.075, y + 0.42, z), (0.03, 0.72, 0.62))
        p_f2 = E(dark_rgb, (x - side * 0.075, y - 0.42, z), (0.03, 0.72, 0.62))
        # Ручка, глазок, табличка
        p4 = E((145, 130, 68), (x - side * 0.09, y - 0.04, z - 0.28),
               (0.09, 0.06, 0.16))
        p5 = E((120, 115, 70), (x - side * 0.09, y + 0.34, z), (0.05, 0.06, 0.06))
        p6 = E((145, 152, 128), (x - side * 0.09, y + 0.84, z - 0.20),
               (0.05, 0.17, 0.28))

        parts = [p1, p2, p3, p_f1, p_f2, p4, p5, p6]
        for k in range(2):
            parts.append(E((18, 24, 20),
                           (x - side * 0.115, y + 0.84, z - 0.26 + k * 0.10),
                           (0.02, 0.09, 0.055)))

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
