"""Information Promotion Simulator - hype and viral content model."""
from framework import (
    BaseSimulator, Domain, Entity, Enumeration, Morphism,
    VisualMeta, LineStyle, Colors
)


Page = Entity('Page', url=int, is_bugged=False)
Gain = Entity('Gain', id=int, is_hyped=False, original_url=None)


class InformationPromotionSimulator(BaseSimulator):
    """Information promotion and hype simulator."""
    
    domain_size = 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Sets
        self.U = Domain()
        
        self.P = Domain(Page)  # Page(url=0), Page(url=1), ...
        self.P_minus = self.P.with_property(is_bugged=False)
        self.P_plus = self.P.with_property(is_bugged=True)
        
        self.G = Domain(Gain, scale=0.5)  # Gain(id=0), Gain(id=1), ...
        self.G_minus = self.G.with_property(is_hyped=False)
        self.G_plus = self.G.with_property(is_hyped=True)
        self.G_plus.color = Colors.PURPLE
        
        # Morphisms
        self.u = Enumeration(self.A, self.U, meta=VisualMeta(line_style=LineStyle.DASHED))
        
        # U → P: url auto-inferred from source (integers)
        self.h = Morphism(self.U, self.P, meta=VisualMeta(line_style=LineStyle.DASHED))
        
        # U → P⁻/P⁺: url auto-inferred, is_bugged auto-inferred from target
        self.s = Morphism(self.U, self.P_minus)
        self.j = Morphism(self.U, self.P_plus)
        
        self.g_minus = Morphism(self.P, self.P_minus)
        self.g_plus = Morphism(self.P, self.P_plus, meta=VisualMeta(color=Colors.PINK))
        
        self.bug = Morphism(self.P_minus, self.P_plus,
                           meta=VisualMeta(color=Colors.RED, line_style=LineStyle.DASHED))
        
        # hit: P⁻ → G (id auto-computed, business logic via lambdas)
        self.hit = Morphism(self.P_minus, self.G,
                           is_hyped=lambda p: p.is_bugged,
                           original_url=lambda p: p.url)
        
        self.hype_minus = Morphism(self.G_minus, self.G, meta=VisualMeta(color=Colors.PURPLE))
        self.hype_plus = Morphism(self.G, self.G_plus, meta=VisualMeta(color=Colors.PURPLE))
        
        # harm: G → P (business logic: url from stored original_url)
        self.harm_minus = Morphism(self.G_minus, self.P_minus.evolved(),
                                  url=lambda g: g.original_url)
        self.harm_plus = Morphism(self.G_plus, self.P_plus.evolved(),
                                 url=lambda g: g.original_url,
                                 meta=VisualMeta(color=Colors.PURPLE))

    def simulate(self, iterations: int = 1):
        """Verify equivalence relations."""
        for i in range(iterations):
            u_f = self.u @ self.f
            s_u_f = self.s @ self.u @ self.f
            j_u_f = self.j @ self.u @ self.f
            bug_s_u_f = self.bug @ self.s @ self.u @ self.f
            harm_hype_hit_s_u_f = self.harm_plus @ self.hype_plus @ self.hit @ self.s @ self.u @ self.f

            cond1 = self.check(bug_s_u_f, j_u_f)
            cond2 = self.check(harm_hype_hit_s_u_f, bug_s_u_f)

            ok = cond1 and cond2
            return ok


def run():
    print(">>> InformationPromotionSimulator (hype)")
    sim = InformationPromotionSimulator()
    result = sim.simulate()
    print(f"Result: {'OK' if result else 'FAILED'}")
    return result


if __name__ == "__main__":
    run()
