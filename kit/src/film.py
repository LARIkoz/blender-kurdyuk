"""film.py : YOUR scene for Blender. bl45 film.py -- --frames 0-29 --px 390 --s 24 --out rough   (all options: filmkit.main)
Hard things are built once in build() and get keys; soft things come from frameparts.py for every frame; what has no key is set in moment() for EVERY frame."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import act  # noqa: E402
import bl  # noqa: E402
import mats as M  # noqa: E402
from bl import *  # noqa: E402,F401,F403
from filmkit import Base, Rm, Sc, T, main  # noqa: E402
from sdf import rx, ry, rz  # noqa: E402

AMBER = (1.0, .36, .035)


def jelly_mat():
    """light goes a little into it; its bubbles stick to the body by the vector `rest`"""
    m = Mat('jelly')
    m.base = m.n('Attribute', attribute_name='rest').outputs['Vector']
    dots = m.mul(m.rng(m.voro(17), .17, .10), m.rng(m.noise(5, 2), .45, .60))
    c = m.mix(m.rng(m.attr('edge'), .0, .30), (.030, .330, .055), (.120, .620, .140))
    c = m.mix(m.mul(m.rng(m.attr('cav'), -.03, -.25), .6), c, (.006, .110, .022))
    m.bsdf(color=m.mix(m.mul(dots, .35), c, (.45, .90, .45)), rough=.08, ior=1.36, trans=.55, sss=.6, sssr=(.35, 1.0, .40), ssss=.20, coat=.6, coatr=.03)
    return m.m


class Film(Base):
    LAMPS = ('display',)
    CARRY = ('sign', 'halo')
    FSTOP = .55

    def build(s):
        # room and light: night, a warm key lamp from the right above, a cool fill from the left, a cool rim from behind
        world('#07181b', .42)
        from_arrays('table', [(-7, -7, 0), (7, -7, 0), (7, 3.2, 0), (-7, 3.2, 0)], [(0, 1, 2, 3)], M.desk())
        bl.board('wall', 16, 9, plain('wall', '#1d4c50', .9), loc=(0, 3.2, 4.5))
        spot('key', (1.7, -3.6, 4.4), (.05, -.10, .75), 2600, '#ffcf98', 36, .85, .35)
        area('fill', (-3.4, -3.2, 1.9), (0, 0, .7), 2.2, 26, '#4fd0d2', gloss=False)
        area('rim', (-2.7, 1.9, 2.9), (0, 0, .8), 1.0, 190, '#35c4cf')
        area('wall_light', (-1.6, 1.7, 3.6), (-.7, 3.2, 2.2), .7, 45, '#35c9c4', gloss=False)
        # hard things from formulas
        mug = s.mover('mug_place', lambda t: T(act.MUG_AT) @ Rm(rz(act.mug_turn(t))))
        bl.load('mug', M.toy_paint('mug', c=(.46, .035, .022), chips=.75), mug)
        lathe('tea', [(0, .690), (.300, .690), (.3115, .697)], plain('tea', (.045, .014, .004), .06, coat=1.0), parent=mug)
        lathe('plate', [(0, 0), (.36, 0), (.40, .012), (.60, .045), (.612, .056), (.60, .060), (.42, .034), (0, .034)], plain('china', (.72, .70, .64), .22, coat=.6), loc=(*act.JELLY_AT[:2], 0), n=96, deg=60)
        # the sign is filmed EMPTY: two boards, their corners go to NNNN.json
        sign = s.mover('sign_place', lambda t: T(act.SIGN_AT) @ Rm(rx(act.sign_tilt(t))))
        bl.load('sign', M.toy_paint('sign', c=(.020, .155, .150), chips=.5, seed=3), sign)
        m = Mat('display')
        power = m.n('Value')                                     # a knob: its number is set in moment()
        s.power = power.outputs[0]
        m.bsdf(color=(.010, .009, .008), rough=.22, coat=.6, emit=AMBER, emits=m.mul(power, .02))
        s.boards['number'] = bl.board('display', 1.30, .40, m.m, sign, (0, -.030, 1.585))
        s.boards['word'] = bl.board('label', 1.30, .21, plain('label', (.62, .56, .42), .45), sign, (0, -.030, 1.165))
        s.lamp = area('display_light', (0, .30, 1.50), (0, -1.2, .4), .8, 1, AMBER, size_y=.3, gloss=False)
        s.halo = bl.glow('halo', AMBER, 1.5, .10, loc=(0, 1.1, 1.5))
        # the thing that comes in the middle
        s.cherry = s.mover('cherry_place', s.cherry_at)
        bl.load('cherry', plain('cherry', (.42, .008, .012), .18, coat=1.0, coatr=.04), s.cherry)
        bl.load('stem', plain('stem', (.10, .16, .03), .5), s.cherry)
        s.flash = bl.glow('flash', (1.0, .75, .45), .34, 1.1, s.cherry, (0, .16, 0))
        # soft things: name of the piece -> material, parent
        s.put['jelly'] = (jelly_mat(), bl.empty('jelly_place', tuple(act.JELLY_AT)))

    def cherry_at(s, t):
        p, lean, k = act.cherry(t)
        return T(p) @ Rm(ry(lean)) @ Sc(k)

    def moment(s, i):
        t = act.time(i)
        s.show(s.cherry, act.cherry_seen(t))                     # with its children, in every frame, also when it is NOT there
        s.flash.color = (1, 1, 1, act.bp(t, act.POP - .01, act.POP + .16))
        hit = act.bp(t, act.LAND, act.LAND + .3)
        s.power.default_value = 1 + 2 * hit
        s.lamp.data.energy = 5 + 9 * hit
        s.halo.color = (1, 1, 1, .7 + .6 * hit)
        s.cam.data.dof.focus_distance = float(np.linalg.norm(act.FOCUS - act.eye(t)[0]))


if __name__ == '__main__':
    main(Film)
