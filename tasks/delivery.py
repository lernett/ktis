"""Delivery Simulator - e-commerce supply chain model."""
from framework import (
    BaseSimulator, Domain, Event, Entity, Morphism,
    VisualMeta, LineStyle, Colors, identity
)


Thing = Entity('Thing', id=int)


class DeliverySimulator(BaseSimulator):
    """E-commerce delivery simulator (orders, supplies, receipts)."""
    
    domain_size = 20
    use_evolute = False  # No evolute (A, B, f) for this task
    use_grid_layout = True  # Explicit grid positions

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Events (left column)
        self.order = Event(layer=0, column=0, color=Colors.BLUE)
        self.supply = Event(layer=1, column=0, color=Colors.BLUE)
        self.receive = Event(layer=2, column=0, color=Colors.PINK)
        
        # Actual sets (middle column)
        T = Domain()
        
        self.Ordered = T.map_to(Thing, id=identity)
        self.Ordered.layer = 0
        self.Ordered.column = 1
        
        self.Supplied = T.map_to(Thing, id=identity)
        self.Supplied.layer = 1
        self.Supplied.column = 1
        
        self.Received = T.map_to(Thing, id=identity)
        self.Received.layer = 2
        self.Received.column = 1
        self.Received.color = Colors.PINK
        
        # Possible sets (right column)
        self.Things_minus = T.map_to(Thing, id=identity)
        self.Things_minus.layer = 0
        self.Things_minus.column = 2
        
        self.Things = T.map_to(Thing, id=identity)
        self.Things.layer = 1
        self.Things.column = 2
        
        self.Things_plus = T.map_to(Thing, id=identity)
        self.Things_plus.layer = 2
        self.Things_plus.column = 2
        self.Things_plus.color = Colors.PINK
        
        # Morphisms between events (prer/eff)
        self.prer_os = Morphism(lambda x: x, "prer",
                                source=self.order, target=self.supply,
                                meta=VisualMeta(color=Colors.BLUE))
        self.eff_so = Morphism(lambda x: x, "eff",
                               source=self.supply, target=self.order,
                               meta=VisualMeta(color=Colors.BLUE, line_style=LineStyle.DASHED))
        
        self.prer_sr = Morphism(lambda x: x, "prer",
                                source=self.supply, target=self.receive,
                                meta=VisualMeta(color=Colors.PINK))
        self.eff_rs = Morphism(lambda x: x, "eff",
                               source=self.receive, target=self.supply,
                               meta=VisualMeta(color=Colors.PINK, line_style=LineStyle.DASHED))
        
        # heap morphisms (events → actual)
        self.heap_minus = Morphism(lambda x: x, "heap⁻",
                                   source=self.order, target=self.Ordered)
        self.heap = Morphism(lambda x: x, "heap",
                            source=self.supply, target=self.Supplied)
        self.heap_plus = Morphism(lambda x: x, "heap⁺",
                                  source=self.receive, target=self.Received,
                                  meta=VisualMeta(color=Colors.PINK))
        
        # Inclusions ⊆ (actual → possible)
        self.incl_ord = Morphism(lambda x: x, "⊆",
                                 source=self.Ordered, target=self.Things_minus)
        self.incl_sup = Morphism(lambda x: x, "⊆",
                                 source=self.Supplied, target=self.Things)
        self.incl_rec = Morphism(lambda x: x, "⊆",
                                 source=self.Received, target=self.Things_plus,
                                 meta=VisualMeta(color=Colors.PINK))
        
        # g morphisms (between possible sets)
        self.g_minus = Morphism(lambda x: x, "g⁻",
                                source=self.Things, target=self.Things_minus,
                                meta=VisualMeta(color=Colors.PINK))
        self.g_plus = Morphism(lambda x: x, "g⁺",
                               source=self.Things, target=self.Things_plus,
                               meta=VisualMeta(color=Colors.PINK))
        
        # Auxiliary morphisms for equations (hidden from diagram)
        self.heap_prer = Morphism(lambda x: x, "heap_prer",
                                  source=self.order, target=self.Supplied,
                                  meta=VisualMeta(hidden=True))
        
        self.heap_eff = Morphism(lambda x: x, "heap_eff",
                                 source=self.supply, target=self.Received,
                                 meta=VisualMeta(hidden=True))
        
        self.heap_minus_eff = Morphism(lambda x: x, "heap⁻_eff",
                                       source=self.order, target=self.Supplied,
                                       meta=VisualMeta(hidden=True))
        
        self.heap_plus_prer = Morphism(lambda x: x, "heap⁺_prer",
                                       source=self.supply, target=self.Received,
                                       meta=VisualMeta(hidden=True))

    def simulate(self, iterations: int = 1):
        """Verify equivalence relations."""
        domain = self.Supplied
        
        # Relation 1: heap⁻ = g⁻ ∘ heap_prer
        lhs1 = self.incl_ord @ self.heap_minus
        rhs1 = self.g_minus @ self.incl_sup @ self.heap_prer
        cond1 = self.check(lhs1, rhs1, domain=self.order,
                          description="heap⁻ = g⁻ ∘ heap_prer")
        
        # Relation 2: heap⁺ = g⁺ ∘ heap_eff
        lhs2 = self.incl_rec @ self.heap_plus
        rhs2 = self.g_plus @ self.incl_sup @ self.heap_eff
        cond2 = self.check(lhs2, rhs2, domain=self.receive,
                          description="heap⁺ = g⁺ ∘ heap_eff")
        
        # Relation 3: heap⁻_eff = g⁻ ∘ heap
        lhs3 = self.incl_sup @ self.heap_minus_eff
        rhs3 = self.incl_sup @ self.heap
        cond3 = self.check(self.heap_minus_eff, self.heap_prer, domain=self.order,
                          description="heap⁻_eff = g⁻ ∘ heap")
        
        # Relation 4: heap⁺_prer = g⁺ ∘ heap
        cond4 = self.check(self.heap_plus_prer, self.heap_eff, domain=self.supply,
                          description="heap⁺_prer = g⁺ ∘ heap")
        
        ok = cond1 and cond2 and cond3 and cond4
        return ok


def run():
    print(">>> DeliverySimulator")
    sim = DeliverySimulator()
    result = sim.simulate()
    print(f"Result: {'OK' if result else 'FAILED'}")
    return result


if __name__ == "__main__":
    run()
