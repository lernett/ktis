"""Fake News Simulator - post-truth and disinformation model."""
from framework import (
    BaseSimulator, Domain, Entity, Enumeration, Morphism,
    VisualMeta, LineStyle, Colors, identity
)

Page = Entity('Page', url=int, is_bugged=False)
Gain = Entity('Gain', id=int, is_faked=False, original_url=None)


class FakeNewsSimulator(BaseSimulator):
    """Fake news propagation simulator."""
    
    domain_size = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Sets
        self.U = Domain()
        
        self.P = self.U.map_to(Page, url=identity)
        self.P_minus = self.P.with_property(is_bugged=False)
        self.P_plus = self.P.with_property(is_bugged=True)
        
        self.G = Domain(scale=0.5).map_to(Gain, id=identity)
        self.G_minus = self.G.with_property(is_faked=False)
        self.G_plus = self.G.with_property(is_faked=True)
        self.G_plus.color = Colors.ORANGE
        
        # Morphisms
        self.u = Enumeration(self.A, self.U, meta=VisualMeta(line_style=LineStyle.DASHED))
        
        self.h = Morphism(self.U, self.P, to=Page, url=identity,
                         meta=VisualMeta(line_style=LineStyle.DASHED))
        
        self.s = Morphism(self.U, self.P_minus, to=Page, url=identity, is_bugged=False)
        self.j = Morphism(self.U, self.P_plus, to=Page, url=identity, is_bugged=True)
        
        self.g_minus = Morphism(self.P, self.P_minus, is_bugged=False)
        self.g_plus = Morphism(self.P, self.P_plus, is_bugged=True,
                              meta=VisualMeta(color=Colors.PINK))
        
        self.bug = Morphism(self.P_minus, self.P_plus, is_bugged=True,
                           meta=VisualMeta(color=Colors.RED, line_style=LineStyle.DASHED))
        
        self.hit = Morphism(self.P_minus, self.G, to=Gain,
                           id=lambda p: p.url % len(self.G),
                           is_faked=lambda p: p.is_bugged,
                           original_url=lambda p: p.url)
        
        self.fake_minus = Morphism(self.G_minus, self.G, is_faked=False,
                                  meta=VisualMeta(color=Colors.ORANGE))
        self.fake_plus = Morphism(self.G, self.G_plus, is_faked=True,
                                 meta=VisualMeta(color=Colors.ORANGE))
        
        self.harm_minus = Morphism(self.G_minus, self.P_minus.evolved(), to=Page,
                                  url=lambda g: g.original_url, is_bugged=False)
        self.harm_plus = Morphism(self.G_plus, self.P_plus.evolved(), to=Page,
                                 url=lambda g: g.original_url, is_bugged=True,
                                 meta=VisualMeta(color=Colors.ORANGE))

    def simulate(self, iterations: int = 1):
        """Verify equivalence relations."""
        for i in range(iterations):
            u_f = self.u @ self.f
            s_u_f = self.s @ self.u @ self.f
            j_u_f = self.j @ self.u @ self.f
            bug_s_u_f = self.bug @ self.s @ self.u @ self.f
            harm_fake_hit_s_u_f = self.harm_plus @ self.fake_plus @ self.hit @ self.s @ self.u @ self.f

            cond1 = self.check(bug_s_u_f, j_u_f)
            cond2 = self.check(harm_fake_hit_s_u_f, bug_s_u_f)

            ok = cond1 and cond2
            return ok


def run():
    print(">>> FakeNewsSimulator (fake)")
    sim = FakeNewsSimulator()
    result = sim.simulate()
    print(f"Result: {'OK' if result else 'FAILED'}")
    return result


if __name__ == "__main__":
    run()
