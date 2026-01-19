"""BaseSimulator — base class for simulators."""
from typing import Set, Dict, List, Union, Tuple, Optional, Any
from dataclasses import dataclass
from hypothesis import given, strategies as st

from .visual import Colors, LineStyle, ArrowCurve, VisualMeta
from .primitives import (
    DomainSet, Morphism, Enumeration,
    _get_simulator, _set_simulator,
    _parse_var_name, _format_morphism_name
)


# ===========================================================================
# Equation
# ===========================================================================

@dataclass
class Equation:
    """Relation to verify."""
    left: Union[Morphism, Enumeration]
    right: Union[Morphism, Enumeration]
    domain: DomainSet
    description: str = ""
    verified: bool = None


# ===========================================================================
# Equal — equivalence check (PBT)
# ===========================================================================

def _get_value(comp, point: Any) -> Any:
    if isinstance(comp, Morphism):
        return comp(point)
    elif isinstance(comp, Enumeration):
        return comp.value_at(point)
    return None


def Equal(comp1, comp2, domain) -> bool:
    """Check equivalence via Property-Based Testing."""
    elements = domain.elements if isinstance(domain, DomainSet) else domain
    if not elements:
        return True
    
    @given(st.sampled_from(list(elements)))
    def test(point):
        val1 = _get_value(comp1, point)
        val2 = _get_value(comp2, point)
        assert val1 == val2
    try:
        test()
        return True
    except AssertionError:
        return False


# ===========================================================================
# BaseSimulator
# ===========================================================================

class BaseSimulator:
    """
    Base simulator class.
    
    Class attributes (override in subclass):
        domain_size: int = 20    — size of base sets
        evolute_size: int = None — size of A, B (default = domain_size)
        use_evolute: bool = True — whether to use evolute A, B, f
        use_grid_layout: bool = False — use explicit grid positioning
    
    Diagram is built automatically.
    """
    
    domain_size: int = 20
    evolute_size: int = None
    use_evolute: bool = True  # Can be disabled for tasks without evolute
    use_grid_layout: bool = False  # Use explicit grid positions (layer/column)
    
    def __init__(self, domain_size: int = None, evolute_size: int = None):
        object.__setattr__(self, '_equations', [])
        object.__setattr__(self, '_composition_arrows', [])
        object.__setattr__(self, '_evolute_name', 'f')
        
        if domain_size is not None:
            object.__setattr__(self, 'domain_size', domain_size)
        if evolute_size is not None:
            object.__setattr__(self, 'evolute_size', evolute_size)
        if self.evolute_size is None:
            object.__setattr__(self, 'evolute_size', self.domain_size)
        
        _set_simulator(self)
        
        # Evolute is optional
        if self.use_evolute:
            self._init_evolute()
        else:
            object.__setattr__(self, '_evolved_sets', {})
    
    def __setattr__(self, name: str, value):
        """Auto-fill names for DomainSet and Morphism."""
        if not name.startswith('_'):
            if isinstance(value, DomainSet):
                if value.name is None:
                    base, subscript, superscript = _parse_var_name(name)
                    value.name = base
                    if subscript and not value.subscript:
                        value.subscript = subscript
                    if superscript and not value.superscript:
                        value.superscript = superscript
                value._var_name = name
            
            elif isinstance(value, Morphism) and value.name is None:
                value.name = _format_morphism_name(name)
            
            elif isinstance(value, Enumeration) and value.name is None:
                value.name = _format_morphism_name(name)
        
        object.__setattr__(self, name, value)
    
    def _init_evolute(self):
        """Initialize base sets A, B and evolute f."""
        A_elements = self._pbt_generate_domain(size=self.evolute_size)
        B_elements = self._pbt_generate_domain(
            offset=max(A_elements) + 1 if A_elements else 0,
            size=self.evolute_size
        )
        
        A = DomainSet(A_elements, "A", layer=0, column=0, color=Colors.BLUE)
        B = DomainSet(B_elements, "B", layer=1, column=0, color=Colors.BLUE)
        object.__setattr__(self, 'A', A)
        object.__setattr__(self, 'B', B)
        
        A_list = sorted(list(A_elements))
        f = Morphism(
            lambda b: A_list[b % len(A_list)] if A_list else None,
            "f", source=B, target=A,
            meta=VisualMeta(color=Colors.BLUE)
        )
        object.__setattr__(self, 'f', f)
        object.__setattr__(self, '_evolved_sets', {})
    
    def _register_composition(self, composition):
        """Register composition for diagram."""
        source, target = self._infer_composition_endpoints(composition)
        if source and target:
            arrow_id = composition.name.replace(" ", "_").replace("∘", "_")
            existing = [a for a in self._composition_arrows if a[0] == arrow_id]
            if not existing:
                meta = VisualMeta(color=Colors.GRAY, line_style=LineStyle.DOTTED)
                self._composition_arrows.append(
                    (arrow_id, source.id, target.id, composition.name, meta)
                )
    
    def get_evolved(self, domain: DomainSet, morphism=None) -> DomainSet:
        """Get or create evolved version of a set."""
        if getattr(domain, '_is_evolved_placeholder', False):
            base = domain._base_set
            key = base.id
        elif domain.subscript and 'f' in domain.subscript:
            return domain
        else:
            base = domain
            key = domain.id
        
        if key in self._evolved_sets:
            return self._evolved_sets[key]
        
        if morphism is not None:
            image = set()
            source = morphism._source if hasattr(morphism, '_source') else self.B
            for elem in source.elements:
                if isinstance(morphism, Enumeration):
                    result = morphism.value_at(elem)
                else:
                    result = morphism(elem)
                if result is not None and result in base.elements:
                    image.add(result)
            evolved = base.evolute("f", image)
        else:
            evolved = base.evolute("f")
        
        self._evolved_sets[key] = evolved
        var_name = f"{base._var_name or base.name}_f"
        setattr(self, var_name, evolved)
        
        return evolved

    def _pbt_generate_domain(self, offset: int = 0, size: int = None) -> Set[int]:
        if size is None:
            size = self.domain_size
        elements = st.lists(st.integers(min_value=offset, max_value=offset + 100), 
                          unique=True, min_size=size, max_size=size + 10).example()
        return set(elements[:size])
    
    def _find_evolved_target(self, composition, base_target: DomainSet) -> DomainSet:
        """Find or create evolved target."""
        if not composition.involves_evolute(self._evolute_name):
            return base_target
        
        for name in dir(self):
            if name.startswith('_'):
                continue
            obj = getattr(self, name)
            if isinstance(obj, DomainSet) and obj.is_evolved_version_of(base_target):
                return obj
        
        return self.get_evolved(base_target, composition)
    
    def _infer_composition_endpoints(self, composition) -> Tuple[DomainSet, DomainSet]:
        """Determine source and target for composition."""
        if not composition._components:
            return composition._source, composition._target
        
        source = None
        for comp in reversed(composition._components):
            if hasattr(comp, '_source') and comp._source:
                source = comp._source
                break
        
        target = None
        for comp in composition._components:
            if hasattr(comp, '_target') and comp._target:
                target = comp._target
                break
        
        if target and composition.involves_evolute(self._evolute_name):
            target = self._find_evolved_target(composition, target)
        
        return source, target
    
    def check(self, left, right, domain: DomainSet = None, 
              description: str = None) -> bool:
        """Check equality and register for legend."""
        if domain is None:
            # For tasks with evolute use B, otherwise try to get source from left arg
            if self.use_evolute:
                domain = self.B
            elif hasattr(left, '_source') and left._source:
                domain = left._source
            else:
                raise ValueError("domain must be specified for tasks without evolute")
        
        result = Equal(left, right, domain)
        
        if description is None:
            description = f"{left.name} = {right.name}"
        
        eq = Equation(left, right, domain, description, result)
        self._equations.append(eq)
        
        return result
    
    def _collect_sets(self) -> Dict[str, DomainSet]:
        sets = {}
        for name in dir(self):
            if name.startswith('_'):
                continue
            obj = getattr(self, name)
            if isinstance(obj, DomainSet):
                sets[obj.id] = obj
        return sets
    
    def _collect_morphisms(self) -> Dict[str, Union[Morphism, Enumeration]]:
        morphisms = {}
        for var_name in dir(self):
            if var_name.startswith('_'):
                continue
            obj = getattr(self, var_name)
            if isinstance(obj, (Morphism, Enumeration)):
                if not getattr(obj, '_is_composition', False):
                    # Use variable name as key (unique)
                    morphisms[var_name] = obj
        return morphisms
    
    def build_diagram(self):
        from diagram import Diagram, LineStyle as DLS, ArrowCurve as DAC
        
        d = Diagram(self.__class__.__name__, use_grid_layout=self.use_grid_layout)
        
        sets = self._collect_sets()
        morphisms = self._collect_morphisms()
        
        # Positioning
        layers: Dict[int, List[DomainSet]] = {}
        for ds in sets.values():
            if ds.layer not in layers:
                layers[ds.layer] = []
            layers[ds.layer].append(ds)
        
        for layer in layers:
            layers[layer].sort(key=lambda x: (x.column if x.column is not None else 999, x.id))
        
        # Nodes
        for layer_idx in sorted(layers.keys()):
            for col_idx, ds in enumerate(layers[layer_idx]):
                actual_col = ds.column if ds.column is not None else col_idx
                d.node(
                    id=ds.id,
                    label=ds.name,
                    pos=(layer_idx, actual_col),
                    color=ds.color,
                    subscript=ds.subscript,
                    superscript=ds.superscript,
                    is_event=getattr(ds, '_is_event', False)
                )
        
        # Base arrows
        for m_id, m in morphisms.items():
            # Skip hidden morphisms
            if m.meta and getattr(m.meta, 'hidden', False):
                continue
                
            source_id = m._source.id if m._source else None
            target_id = m._target.id if m._target else None
            
            if source_id and target_id and source_id in d.nodes and target_id in d.nodes:
                line_style = DLS.SOLID
                curve = DAC.STRAIGHT
                color = "black"
                
                if m.meta:
                    if m.meta.line_style == LineStyle.DASHED:
                        line_style = DLS.DASHED
                    elif m.meta.line_style == LineStyle.DOTTED:
                        line_style = DLS.DOTTED
                    if m.meta.curve == ArrowCurve.BEND_LEFT:
                        curve = DAC.BEND_LEFT
                    elif m.meta.curve == ArrowCurve.BEND_RIGHT:
                        curve = DAC.BEND_RIGHT
                    color = m.meta.color
                
                d.arrow(m_id, source_id, target_id, m.name, color, line_style, curve)
        
        # Composition arrows
        for arrow_id, source_id, target_id, label, meta in self._composition_arrows:
            if source_id in d.nodes and target_id in d.nodes:
                line_style = DLS.DOTTED if meta.line_style == LineStyle.DOTTED else DLS.SOLID
                d.arrow(arrow_id, source_id, target_id, label, meta.color, line_style)
        
        # Inclusions
        for ds in sets.values():
            if ds.parent and ds.parent.id in d.nodes:
                d.arrow(f"incl_{ds.id}", ds.id, ds.parent.id, "⊆", Colors.ORANGE, is_inclusion=True)
        
        # Equations
        for eq in self._equations:
            d.equation([eq.left.name], [eq.right.name], eq.description, eq.verified)
        
        return d
    
    def render(self, output_path: str = None, format: str = "png", rankdir: str = "TB"):
        """Render diagram to PNG/SVG/PDF."""
        from render.static import render_diagram, save_dot
        
        if output_path is None:
            output_path = self.__class__.__name__.lower()
        
        diagram = self.build_diagram()
        save_dot(diagram, output_path, rankdir=rankdir)
        result = render_diagram(diagram, output_path, format, rankdir=rankdir)
        print(f"Diagram saved: {result}")
        return result

    def render_web(self, output_path: str = None, open_browser: bool = True):
        """Render interactive web diagram."""
        from render.web import render_web
        
        if output_path is None:
            output_path = self.__class__.__name__.lower()
        
        diagram = self.build_diagram()
        result = render_web(diagram, output_path, open_browser)
        print(f"Interactive diagram: {result}")
        return result

    def get_diagram_data(self) -> dict:
        """Return diagram data for web interface."""
        from render.web import diagram_to_cytoscape
        
        diagram = self.build_diagram()
        elements = diagram_to_cytoscape(diagram)
        
        equations = []
        for eq in diagram.equations:
            equations.append({
                'description': eq.description,
                'verified': eq.verified if hasattr(eq, 'verified') else None
            })
        
        return {
            'elements': elements,
            'equations': equations
        }

    def simulate(self, iterations: int = 1):
        raise NotImplementedError("Implement in subclass")
