import math
from pathlib import Path

RECT, KEY, OSC = 7808, 7792, 7728

def rgb(c):
    return ((c >> 8) & 0xf800) | ((c >> 5) & 0x7e0) | ((c >> 3) & 31)

def voice(hz, amplitude, seconds):
    return [1, round(hz*65536/44100), round(amplitude*32768),
            round(32768*math.exp(math.log(.01)*64/(seconds*44100)))]

def make_source():
    scene=[]
    def rect(x,y,w,h,c):
        scene.extend([1,x,y,w,h,rgb(c)])
    rect(0,0,640,480,0x243b36)
    for i in range(7): rect(0,60+i*60,640,60,0x6ab563)
    for i in range(7):
        for j in range(4): rect(0,0,0,0,0)
    player = len(scene)//6
    parts=[(-16,14,32,8,0x2e523d),(-14,-4,28,21,0xfff3ce),(-11,-17,23,19,0xffffff),(-5,-22,13,6,0xe55748),(8,-5,9,7,0xf6a440),(5,-12,4,4,0x263839)]
    for x,y,w,h,c in parts: rect(320+x,450+y,w,h,c)
    digit = len(scene)//6
    seg=[(4,0,15,3),(19,3,3,12),(19,17,3,12),(4,29,15,3),(1,17,3,12),(1,3,3,12),(4,14,15,3)]
    for i in range(3):
        for x,y,w,h in seg: rect(277+i*30+x,13+y,w,h,0xfff1c8)
    rect(0,55,640,5,0xf6c15d)
    assert len(scene)==384
    def adr(i,k):return RECT+i*6+k
    draw='\n'.join(f'    poke({adr(player+i,1)}, px + ({x}))\n    poke({adr(player+i,2)}, py + ({y}))' for i,(x,y,w,h,c) in enumerate(parts))
    notes=[[(520,.19,.095),(850,.09,.07),(1200,.04,.05)],[(660,.18,.24),(880,.13,.28),(1320,.06,.21)],[(105,.30,.34),(173,.20,.27),(283,.12,.19)],[(392,.13,.32),(523,.14,.38),(659,.11,.44)]]
    audio=[v for event in notes for n in event for v in voice(*n)]
    return f'''
def main():
    i = 0
    while i < 384:
        poke(7808 + i, initial[i])
        i += 1
    i = 0
    while i < 64:
        poke(7728 + i, 0)
        i += 1
    restart()
    wait()
    while 1:
        clear_triggers()
        if over:
            if peek(7796) == 0:
                ready = 1
            elif ready:
                restart()
        else:
            tick()
        wait()

def rng():
    seed ^= seed << 7
    seed ^= seed >> 9
    seed ^= seed << 8
    return seed

def restart():
    px = 320
    row = 6
    progress = 0
    score = 0
    over = 0
    ready = 0
    cooldown = 0
    hop = 0
    prior = 0
    i = 0
    while i < 7:
        kind[i] = start_kind[i]
        phase[i] = start_phase[i]
        speed[i] = start_speed[i]
        shade[i] = i & 3
        i += 1
    poke({adr(player+1,5)}, {rgb(0xfff3ce)})
    poke({adr(63,5)}, {rgb(0xf6c15d)})
    draw_world()
    draw_chicken()
    draw_score()
    sound(3)

def clear_triggers():
    i = 0
    while i < 3:
        poke(7730 + i * 4, 0)
        i += 1

def sound(event):
    i = 0
    while i < 12:
        poke(7728 + i, sounds[event * 12 + i])
        i += 1

def wrap(x):
    if x < 0:
        x += 800
    if x >= 800:
        x -= 800
    return x

def shift_world():
    i = 6
    while i > 0:
        kind[i] = kind[i - 1]
        phase[i] = phase[i - 1]
        speed[i] = speed[i - 1]
        shade[i] = shade[i - 1]
        i -= 1
    r = rng()
    kind[0] = 1
    if (r & 3) == 0:
        kind[0] = 0
    if (r & 7) == 5:
        kind[0] = 2
    if (kind[1] != 0) & (kind[2] != 0) & (kind[3] != 0):
        kind[0] = 0
    if (kind[1] | kind[2]) == 0:
        kind[0] = 1
    phase[0] = (r >> 3) & 511
    speed[0] = 2 + ((r >> 10) & 3)
    if r & 4:
        speed[0] = 0 - speed[0]
    shade[0] = (r >> 8) & 3
    row += 1

def tick():
    i = 0
    bonus = (score >= 15) + (score >= 35) + (score >= 65)
    while i < 7:
        s = speed[i]
        if s > 0:
            s += bonus
        else:
            s -= bonus
        phase[i] = wrap(phase[i] + s)
        i += 1
    if kind[row] == 2:
        drift = speed[row]
        if drift > 0:
            drift += bonus
        else:
            drift -= bonus
        px += drift
    buttons = peek(7792) + peek(7793) * 2 + peek(7794) * 4 + peek(7795) * 8
    if cooldown > 0:
        cooldown -= 1
    if buttons == 0:
        prior = 0
    if buttons != 0:
        if (cooldown == 0) | (buttons != prior):
            if cooldown <= 3:
                oldx = px
                oldrow = row
                if buttons & 1:
                    if row > 0:
                        row -= 1
                        progress += 1
                elif buttons & 2:
                    if row < 6:
                        row += 1
                        progress -= 1
                elif buttons & 4:
                    if px > 40:
                        px -= 40
                        if px < 40:
                            px = 40
                elif buttons & 8:
                    if px < 600:
                        px += 40
                        if px > 600:
                            px = 600
                prior = buttons
                if (oldx != px) | (oldrow != row):
                    cooldown = 10
                    hop = 6
                    sound(0)
                    if progress > score:
                        if score < 999:
                            score += 1
                            if score > best:
                                best = score
                            if (score & 7) == 0:
                                sound(1)
                    if row == 3:
                        shift_world()
                    if progress > 1000:
                        progress = 1000
    if hop > 0:
        hop -= 1
    if kind[row] == 1:
        if hit(phase[row] - 96) | hit(wrap(phase[row] + 400) - 96):
            crash(2)
    elif kind[row] == 2:
        if (on_log(phase[row] - 152) | on_log(wrap(phase[row] + 400) - 152)) == 0:
            crash(2)
        elif (px < 14) | (px > 626):
            crash(2)
    draw_world()
    draw_chicken()
    draw_score()

def crash(event):
    over = 1
    ready = 0
    hop = 0
    sound(event)
    poke({adr(player+1,5)}, {rgb(0xe55748)})
    poke({adr(63,5)}, {rgb(0xe55748)})

def on_log(x):
    return (px >= x + 8) & (px <= x + 144)

def hit(x):
    return (px + 12 > x) & (px - 12 < x + 96)

def draw_world():
    i = 0
    while i < 7:
        y = 60 + i * 60
        a = {adr(8,0)} + i * 24
        if kind[i] == 1:
            poke({adr(1,5)} + i * 6, road_colors[i & 1])
            car(a, phase[i] - 96, y, car_colors[shade[i]], speed[i])
            car(a + 12, wrap(phase[i] + 400) - 96, y, car_colors[(shade[i] + 1) & 3], speed[i])
        elif kind[i] == 2:
            poke({adr(1,5)} + i * 6, water_colors[i & 1])
            log(a, phase[i] - 152, y)
            log(a + 12, wrap(phase[i] + 400) - 152, y)
        else:
            poke({adr(1,5)} + i * 6, grass_colors[i & 1])
            tree(a, 10, y)
            tree(a + 12, 598, y)
        i += 1

def car(a, x, y, color, direction):
    set_rect(a, x, y + 13, 96, 34, color)
    roof = x + 16
    if direction > 0:
        roof = x + 42
    set_rect(a + 6, roof, y + 17, 36, 24, {rgb(0xbde2de)})

def log(a, x, y):
    set_rect(a, x, y + 12, 152, 36, {rgb(0x92613e)})
    set_rect(a + 6, x + 8, y + 16, 136, 8, {rgb(0xc49360)})

def tree(a, x, y):
    set_rect(a, x + 10, y + 28, 12, 22, {rgb(0x91633f)})
    set_rect(a + 6, x, y + 9, 32, 29, {rgb(0x32854e)})

def set_rect(a, x, y, w, h, color):
    poke(a + 1, x)
    poke(a + 2, y)
    poke(a + 3, w)
    poke(a + 4, h)
    poke(a + 5, color)

def draw_chicken():
    py = 90 + row * 60 - hop * 2
{draw}

def draw_digit(a, n):
    mask = digit_masks[n]
    j = 0
    while j < 7:
        poke(a + j * 6 + 3, widths[j] * (mask & 1))
        mask = mask >> 1
        j += 1

def draw_score():
    n = score
    h = 0
    t = 0
    while n >= 100:
        n -= 100
        h += 1
    while n >= 10:
        n -= 10
        t += 1
    draw_digit({adr(digit,0)}, h)
    draw_digit({adr(digit+7,0)}, t)
    draw_digit({adr(digit+14,0)}, n)

initial = {scene}
sounds = {audio}
widths = {[w for x,y,w,h in seg]}
digit_masks = [63, 6, 91, 79, 102, 109, 125, 7, 127, 111]
road_colors = {[rgb(c) for c in [0x545e64,0x616d72]]}
grass_colors = {[rgb(c) for c in [0x78b96a,0x68ad61]]}
water_colors = {[rgb(c) for c in [0x4589ad,0x3e80a4]]}
car_colors = {[rgb(c) for c in [0xe36851,0xf2bb54,0x6ea6de,0xd78ab4]]}
start_kind = [0,2,1,1,0,1,0]
start_phase = [64,300,128,510,0,100,0]
start_speed = [4,3,-3,3,2,-3,2]
kind = [0,0,0,0,0,0,0]
phase = [0,0,0,0,0,0,0]
speed = [0,0,0,0,0,0,0]
shade = [0,0,0,0,0,0,0]
seed = 4381
px = 320
row = 6
progress = 0
score = 0
best = 0
over = 0
ready = 0
cooldown = 0
hop = 0
prior = 0
'''

if __name__ == '__main__':
    from brus16 import save_game
    save_game('road_hop.bin', make_source())
