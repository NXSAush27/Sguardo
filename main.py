"""SGUARDO - punto d'ingresso. Avvio: python main.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame
import moderngl


def run(size=(1280, 720), fullscreen=False):
    pygame.init()
    pygame.display.set_caption('SGUARDO')
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    flags = pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE | (pygame.FULLSCREEN if fullscreen else 0)
    screen = pygame.display.set_mode(size, flags, vsync=1)
    ctx = moderngl.create_context()
    from sguardo.audio import Audio
    from sguardo.game import Game
    audio = Audio()
    size = screen.get_size()
    game = Game(ctx, size, audio)
    pygame.mouse.set_visible(True)
    clock = pygame.time.Clock()
    grabbed = False
    running = True
    edges = {}
    smoke = os.environ.get('SGUARDO_SMOKE')
    frame_no = 0
    while running:
        dt = min(.05, clock.tick(144) / 1000.0)
        edges = {}
        frame_no += 1
        look = [0, 0]
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.VIDEORESIZE:
                size = (max(320, ev.w), max(240, ev.h))
                ctx.viewport = (0, 0, size[0], size[1])
                game.size = size
                game.R.resize(size)
                game.ui = pygame.Surface(size, pygame.SRCALPHA)
                game.ui_key = None
            elif ev.type == pygame.MOUSEMOTION and grabbed:
                look[0] += ev.rel[0]; look[1] += ev.rel[1]
            elif ev.type == pygame.KEYDOWN:
                k = ev.key
                if k == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif k in (pygame.K_e, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE if game.state in ('note', 'card') else -1):
                    edges['interact_p'] = True
                    if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        edges['enter_p'] = True
                elif k == pygame.K_f:
                    edges['flash_p'] = True
                elif k == pygame.K_ESCAPE:
                    edges['esc_p'] = True
                elif k == pygame.K_TAB:
                    edges['tab_p'] = True
                elif k in (pygame.K_UP, pygame.K_w):
                    edges['up_p'] = True
                elif k in (pygame.K_DOWN, pygame.K_s):
                    edges['down_p'] = True
                elif k == pygame.K_q:
                    edges['q_p'] = True
                elif k == pygame.K_c:
                    edges['c_p'] = True
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                edges['interact_p'] = True
        keys = pygame.key.get_pressed()
        mb = pygame.mouse.get_pressed()
        playing = game.state in ('play', 'dead')
        if playing != grabbed:
            grabbed = playing
            pygame.event.set_grab(playing)
            pygame.mouse.set_visible(not playing)
            pygame.mouse.get_rel()
        mx = (1 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0) - (1 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0)
        mz = (1 if keys[pygame.K_w] or keys[pygame.K_UP] else 0) - (1 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0)
        inp = dict(edges)
        inp.update(move=(mx, mz), look=tuple(look), open=bool(keys[pygame.K_SPACE] or mb[2] or keys[pygame.K_LSHIFT]))
        if smoke:
            if frame_no == 10:
                inp['enter_p'] = True
            if frame_no > 30 and game.state in ('card',):
                inp['interact_p'] = True
            if frame_no > 40 and game.state == 'card':
                game.card_t = max(game.card_t, 7.0)
            if game.state == 'play':
                inp['move'] = (0, 1); inp['open'] = frame_no % 120 > 60
        game.update(dt, inp)
        game.draw(ctx.screen)
        pygame.display.flip()
        if smoke and frame_no in (int(smoke), int(smoke) // 2):
            from PIL import Image
            w, h = size
            data = ctx.screen.read(components=3, viewport=(0, 0, w, h))
            Image.frombytes('RGB', (w, h), data).transpose(Image.FLIP_TOP_BOTTOM).save('/tmp/claude-0/-home-claude/da212037-d3f8-5f3e-8603-4155543bb0ec/scratchpad/shots/smoke_%d.png' % frame_no)
            print('smoke frame', frame_no, 'state', game.state)
            if frame_no == int(smoke):
                running = False
    pygame.quit()


if __name__ == '__main__':
    run(fullscreen='--fullscreen' in sys.argv)
