from ursina import *

app = Ursina()
Entity.default_shader = __import__('ursina.shaders', fromlist=['unlit_shader']).unlit_shader

cube = Entity(model='cube', color=color.red, position=(0, 0, 5), scale=1.5)

def update():
    cube.rotation_y += 1

app.run()