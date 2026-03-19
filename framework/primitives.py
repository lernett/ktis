"""Core primitives: DomainSet, Morphism, Enumeration, Entity."""
from typing import Callable, Set, Any, List, Union, Dict, Optional
from dataclasses import dataclass, field
import threading

from .visual import Colors, LineStyle, ArrowCurve, VisualMeta


# ===========================================================================
# Simulator context (thread-safe)
# ===========================================================================

_current_simulator = threading.local()


def _get_simulator():
    """Get current simulator from context."""
    return getattr(_current_simulator, 'instance', None)


def _set_simulator(sim):
    """Set current simulator in context."""
    _current_simulator.instance = sim


# ===========================================================================
# Name parsing utilities
# ===========================================================================

def _parse_var_name(var_name: str) -> tuple:
    """
    Parse variable name into (base, subscript, superscript).
    
    Examples:
        P_minus → ("P", None, "−")
        P_plus  → ("P", None, "+")
        P_f_minus → ("P", "f", "−")
        U_f → ("U", "f", None)
    """
    superscript = None
    subscript = None
    name = var_name
    
    if "_f_" in name:
        parts = name.split("_f_")
        name = parts[0]
        subscript = "f"
        suffix = parts[1] if len(parts) > 1 else ""
        if suffix == "minus":
            superscript = "−"
        elif suffix == "plus":
            superscript = "+"
    elif name.endswith("_f"):
        name = name[:-2]
        subscript = "f"
    elif name.endswith("_minus"):
        name = name[:-6]
        superscript = "−"
    elif name.endswith("_plus"):
        name = name[:-5]
        superscript = "+"
    
    return name, subscript, superscript


def _format_morphism_name(var_name: str) -> str:
    """Format morphism name: hype_plus → hype⁺"""
    if var_name.endswith("_plus"):
        return var_name[:-5] + "⁺"
    elif var_name.endswith("_minus"):
        return var_name[:-6] + "⁻"
    return var_name


def identity(x):
    """Identity function."""
    return x


# ===========================================================================
# DomainSet
# ===========================================================================

@dataclass
class DomainSet:
    """Set with metadata for diagram visualization."""
    elements: Set[Any]
    name: str = None
    superscript: str = None
    subscript: str = None
    layer: int = 0
    column: int = None
    color: str = "black"
    parent: 'DomainSet' = None
    _var_name: str = None
    _is_event: bool = False  # Abstract node (event) without elements
    
    def __iter__(self):
        return iter(self.elements)
    
    def __len__(self):
        return len(self.elements)
    
    def __contains__(self, item):
        return item in self.elements
    
    def __bool__(self):
        """Always True — even empty Event exists as a diagram node."""
        return True
    
    @property
    def id(self) -> str:
        result = self.name
        if self.subscript:
            result += f"_{self.subscript}"
        if self.superscript:
            sup = self.superscript.replace("−", "minus").replace("+", "plus").replace("-", "minus")
            result += f"_{sup}"
        return result
    
    def evolute(self, subscript: str = "f", subset_elements: Set[Any] = None) -> 'DomainSet':
        """Create evolved subset."""
        new_subscript = subscript
        if self.subscript:
            new_subscript = f"{self.subscript},{subscript}"
        
        return DomainSet(
            elements=subset_elements or self.elements,
            name=self.name,
            superscript=self.superscript,
            subscript=new_subscript,
            layer=self.layer + 1,
            column=self.column,
            color=Colors.ORANGE,
            parent=self
        )
    
    def where(self, **conditions) -> 'DomainSet':
        """Create subset by condition."""
        filtered = set()
        for elem in self.elements:
            match = True
            for attr, value in conditions.items():
                if not hasattr(elem, attr) or getattr(elem, attr) != value:
                    match = False
                    break
            if match:
                filtered.add(elem)
        
        superscript = self.superscript
        if not superscript:
            for attr, value in conditions.items():
                if value is True:
                    superscript = "+"
                elif value is False:
                    superscript = "−"
        
        return DomainSet(
            elements=filtered,
            name=self.name,
            superscript=superscript,
            subscript=self.subscript,
            layer=self.layer,
            column=self.column,
            color=self.color,
            parent=self
        )
    
    def map_to(self, entity_class, **field_map) -> 'DomainSet':
        """Transform elements to another Entity type."""
        new_elements = set()
        for elem in self.elements:
            kwargs = {}
            for field_name, mapper in field_map.items():
                if callable(mapper):
                    kwargs[field_name] = mapper(elem)
                else:
                    kwargs[field_name] = mapper
            new_elements.add(entity_class(**kwargs))
        
        result = DomainSet(
            elements=new_elements,
            name=None,
            layer=self.layer,
            column=self.column
        )
        # Set type metadata for morphism auto-detection
        result._entity_class = entity_class
        result._key_field = _detect_key_field(entity_class)
        return result
    
    def with_property(self, **props) -> 'DomainSet':
        """Create set with modified element properties."""
        new_elements = set()
        for elem in self.elements:
            if hasattr(elem, '__dataclass_fields__'):
                from dataclasses import fields
                elem_dict = {f.name: getattr(elem, f.name) for f in fields(elem)}
                elem_dict.update(props)
                new_elements.add(type(elem)(**elem_dict))
            else:
                new_elements.add(elem)
        
        superscript = self.superscript
        for attr, value in props.items():
            if value is True:
                superscript = "+"
            elif value is False:
                superscript = "−"
        
        result = DomainSet(
            elements=new_elements,
            name=self.name,
            superscript=superscript,
            subscript=self.subscript,
            layer=self.layer,
            column=self.column,
            parent=self
        )
        # Propagate type metadata
        if hasattr(self, '_entity_class'):
            result._entity_class = self._entity_class
        if hasattr(self, '_key_field'):
            result._key_field = self._key_field
        # Remember the defining constraints (for auto-inference in morphisms)
        result._defining_props = props
        return result
    
    def evolved(self) -> 'DomainSet':
        """Marker for use in morphisms — evolved version."""
        placeholder = DomainSet(
            elements=self.elements,
            name=self.name,
            superscript=self.superscript,
            subscript="f" if not self.subscript else f"{self.subscript},f",
            layer=self.layer + 1,
            color=Colors.ORANGE,
            parent=self
        )
        placeholder._is_evolved_placeholder = True
        placeholder._base_set = self
        # Propagate type metadata
        if hasattr(self, '_entity_class'):
            placeholder._entity_class = self._entity_class
        if hasattr(self, '_key_field'):
            placeholder._key_field = self._key_field
        if hasattr(self, '_defining_props'):
            placeholder._defining_props = self._defining_props
        return placeholder
    
    def is_evolved_version_of(self, other: 'DomainSet') -> bool:
        """Check if self is evolved version of other."""
        if self.name != other.name:
            return False
        if self.superscript != other.superscript:
            return False
        return self.subscript and "f" in self.subscript and not other.subscript


# ===========================================================================
# Domain — DomainSet factory
# ===========================================================================

def _get_domain_size(size: int = None, scale: float = None) -> int:
    """Calculate domain size from parameters or simulator context."""
    if size is not None:
        return size
    sim = _get_simulator()
    base_size = sim.domain_size if sim else 20
    if scale is not None:
        return int(base_size * scale)
    return base_size


def Domain(entity_class_or_elements=None, size: int = None, scale: float = None, **kwargs) -> DomainSet:
    """
    Create a set declaratively.
    
    Variants:
        Domain()             # integers, size from simulator
        Domain(Page)         # Page(url=0), Page(url=1), ... (typed domain)
        Domain(size=20)      # explicit 20 integers
        Domain(scale=0.5)    # 50% of domain_size integers
        Domain({1, 2, 3})    # from existing set
    """
    from hypothesis import strategies as st
    
    # Check if first arg is an Entity class
    if entity_class_or_elements is not None and \
       hasattr(entity_class_or_elements, '__dataclass_fields__'):
        # It's an Entity class → create typed domain
        entity_class = entity_class_or_elements
        actual_size = _get_domain_size(size, scale)
        key = _detect_key_field(entity_class)
        
        elements = set()
        for i in range(actual_size):
            elem_kwargs = {key: i}
            elements.add(entity_class(**elem_kwargs))
        
        ds = DomainSet(elements=elements, **kwargs)
        ds._entity_class = entity_class
        ds._key_field = key
        return ds
    
    # Otherwise it's elements or None
    elements = entity_class_or_elements
    if elements is None:
        actual_size = _get_domain_size(size, scale)
        elements = st.lists(
            st.integers(min_value=0, max_value=100), 
            unique=True, min_size=actual_size, max_size=actual_size + 10
        ).example()[:actual_size]
        elements = set(elements)
    else:
        elements = set(elements)
    
    return DomainSet(elements=elements, **kwargs)


def TypedDomain(entity_class, size: int = None, scale: float = None, 
                key: str = None, **kwargs) -> DomainSet:
    """
    Create a typed domain directly with Entity elements.
    
    Args:
        entity_class: Entity class to instantiate
        size: explicit size (default: from simulator.domain_size)
        scale: fraction of domain_size (e.g., 0.5 = half)
        key: name of the key field (auto-detected if Entity has one int field)
        **kwargs: default values for other fields
    
    Examples:
        Page = Entity('Page', url=int, is_bugged=False)
        
        self.P = TypedDomain(Page)           # Page(url=0), Page(url=1), ...
        self.G = TypedDomain(Gain, scale=0.5) # half the size
    """
    actual_size = _get_domain_size(size, scale)
    
    # Find the key field (int field without default, or explicitly specified)
    if key is None:
        key = _detect_key_field(entity_class)
    
    # Create elements: Entity(key=0), Entity(key=1), ...
    elements = set()
    for i in range(actual_size):
        elem_kwargs = {key: i}
        elem_kwargs.update(kwargs)
        elements.add(entity_class(**elem_kwargs))
    
    ds = DomainSet(elements=elements)
    ds._entity_class = entity_class
    ds._key_field = key
    return ds


def _detect_key_field(entity_class) -> str:
    """Detect the key field of an Entity (first int field without default)."""
    if hasattr(entity_class, '__dataclass_fields__'):
        from dataclasses import fields, MISSING
        for f in fields(entity_class):
            if f.type == int and f.default is MISSING and f.default_factory is MISSING:
                return f.name
        # Fallback: first int field
        for f in fields(entity_class):
            if f.type == int:
                return f.name
    raise ValueError(f"Cannot detect key field for {entity_class}. Specify key= explicitly.")


def Event(name: str = None, **kwargs) -> DomainSet:
    """
    Create an abstract node (event) for the diagram.
    
    Events have no elements — they are just diagram nodes
    for visualizing structure (like order, supply, receive).
    
    Example:
        self.order = Event()
        self.supply = Event(color=Colors.BLUE)
    """
    ds = DomainSet(elements=set(), name=name, **kwargs)
    ds._is_event = True
    return ds


# ===========================================================================
# Entity — dataclass factory
# ===========================================================================

def Entity(__name__: str = None, **fields):
    """
    Create an Entity (frozen dataclass) declaratively.
    
    Examples:
        Page = Entity('Page', url=int, is_bugged=False)
        Gain = Entity('Gain', id=int, is_hyped=False, original_url=None)
    """
    from dataclasses import make_dataclass, field as dc_field
    
    dc_fields = []
    for name, spec in fields.items():
        if isinstance(spec, type):
            dc_fields.append((name, spec))
        else:
            field_type = type(spec) if spec is not None else object
            dc_fields.append((name, field_type, dc_field(default=spec)))
    
    class_name = __name__ or 'Entity'
    cls = make_dataclass(class_name, dc_fields, frozen=True)
    
    def __hash__(self):
        return hash(tuple(getattr(self, f[0]) for f in dc_fields))
    cls.__hash__ = __hash__
    
    return cls


# ===========================================================================
# Morphism
# ===========================================================================

class Morphism:
    """
    Morphism — unified declarative interface.
    
    Variants:
        Morphism(P_minus, P_plus, is_bugged=True)           # property change
        Morphism(P, G, is_faked="is_bugged", keep="url")    # type transformation (auto to=)
        Morphism(U, P, to=Page, url=identity)               # explicit type transformation
        Morphism(lambda x: ..., source, target)             # legacy
    
    Field mapping shortcuts:
        field="other_field"    # copy value from other_field
        field=lambda x: ...    # compute from element
        field=constant_value   # set constant
    """
    
    def __init__(self, first, second=None, source: DomainSet = None, 
                 target: DomainSet = None, to=None, meta: VisualMeta = None,
                 keep: Union[str, List[str]] = None,
                 **field_mappings):
        
        self._components: List['Morphism'] = None
        self._is_composition = False
        self.meta = meta or VisualMeta()
        self.name = None
        
        if callable(first) and not isinstance(first, DomainSet):
            # Legacy: Morphism(func, source, target)
            self.func = first
            if isinstance(second, DomainSet):
                self._source = second
                self._target = source
            elif isinstance(second, str):
                self.name = second
                self._source = source
                self._target = target
            else:
                self._source = source
                self._target = target
        
        elif isinstance(first, DomainSet):
            # Declarative: Morphism(source, target, ...)
            self._source = first
            self._target = second
            
            # Detect source and target types
            source_type = self._detect_entity_class(first)
            target_type = self._detect_entity_class(second) if to is None else to
            
            # If same type → property change, if different → type transformation
            if to is None and source_type and target_type and source_type == target_type:
                # Same type: property change (preserve all fields, update only specified)
                # Auto-use target's defining properties if no explicit mappings
                props = dict(field_mappings)
                if hasattr(second, '_defining_props'):
                    for k, v in second._defining_props.items():
                        if k not in props:
                            props[k] = v
                if props:
                    self.func = self._make_property_func(props)
                else:
                    # No props specified and no target constraints → identity morphism
                    self.func = lambda x: x
            elif target_type is not None:
                # Different types or explicit to=: type transformation
                self.func = self._make_transform_func(target_type, second, field_mappings, keep)
            elif field_mappings:
                # Fallback: property change
                self.func = self._make_property_func(field_mappings)
            else:
                raise ValueError("Morphism(src, tgt) requires field mappings or different types")
        else:
            raise ValueError(f"Invalid first argument: {type(first)}")
    
    def _detect_entity_class(self, target: DomainSet):
        """Auto-detect entity class from target DomainSet."""
        if target is None:
            return None
        # Check if target has explicit entity class
        if hasattr(target, '_entity_class'):
            return target._entity_class
        # Check elements
        if target.elements:
            elem = next(iter(target.elements))
            if hasattr(elem, '__dataclass_fields__'):
                return type(elem)
        return None
    
    def _make_property_func(self, props: dict) -> Callable:
        """Create property change function."""
        # Normalize string mappings
        normalized = {}
        for k, v in props.items():
            if isinstance(v, str) and not v.startswith('_'):
                # String = field name to copy from
                field_name = v
                normalized[k] = lambda elem, f=field_name: getattr(elem, f, None)
            else:
                normalized[k] = v
        
        def transform(elem):
            if elem is None:
                return None
            if hasattr(elem, '__dataclass_fields__'):
                from dataclasses import fields
                d = {f.name: getattr(elem, f.name) for f in fields(elem)}
                for k, v in normalized.items():
                    if callable(v):
                        d[k] = v(elem)
                    else:
                        d[k] = v
                return type(elem)(**d)
            return elem
        return transform
    
    def _make_transform_func(self, entity_class, target: DomainSet, 
                             mappings: dict, keep: Union[str, List[str]] = None) -> Callable:
        """
        Create type transformation function.
        
        Auto-inference:
        - Key field = identity when source is integers
        - Key field = source_key % target_size when source is typed
        - Target's defining properties (from with_property)
        """
        target_key = getattr(target, '_key_field', None) if target else None
        target_size = len(target) if target else 1
        source_key = self._detect_source_key()
        source_is_integers = source_key is None and self._source and \
                            self._source.elements and \
                            isinstance(next(iter(self._source.elements)), int)
        
        # Normalize 'keep' to list
        if keep is None:
            keep = []
        elif isinstance(keep, str):
            keep = [keep]
        
        # Build normalized mappings
        normalized = {}
        
        # 1. Add keep fields (copy with same name)
        for field_name in keep:
            normalized[field_name] = lambda elem, f=field_name: getattr(elem, f, None)
        
        # 2. Process explicit mappings from user
        for field_name, mapper in mappings.items():
            if callable(mapper):
                normalized[field_name] = mapper
            else:
                # Constant value
                normalized[field_name] = lambda elem, v=mapper: v
        
        # 3. Auto-apply target's defining properties (from with_property)
        #    e.g., if target is P_minus with is_bugged=False, auto-set is_bugged=False
        if target and hasattr(target, '_defining_props'):
            for prop_name, prop_value in target._defining_props.items():
                if prop_name not in normalized:
                    normalized[prop_name] = lambda elem, v=prop_value: v
        
        # 4. Auto-compute key field
        if target_key and target_key not in normalized:
            if source_is_integers:
                # Source is integers → key = elem (identity)
                normalized[target_key] = lambda elem: elem
            elif source_key:
                # Source is typed → key = source_key % target_size
                normalized[target_key] = lambda elem, sk=source_key, ts=target_size: \
                    getattr(elem, sk, 0) % ts if ts > 0 else 0
        
        def transform(elem):
            if elem is None:
                return None
            kwargs = {}
            for field_name, mapper in normalized.items():
                kwargs[field_name] = mapper(elem)
            return entity_class(**kwargs)
        return transform
    
    def _detect_source_key(self) -> Optional[str]:
        """Detect key field from source DomainSet."""
        if self._source is None:
            return None
        if hasattr(self._source, '_key_field'):
            return self._source._key_field
        # Check element type
        if self._source.elements:
            elem = next(iter(self._source.elements))
            if hasattr(elem, '__dataclass_fields__'):
                from dataclasses import fields, MISSING
                for f in fields(elem):
                    if f.type == int and f.default is MISSING:
                        return f.name
                # Fallback: first int field
                for f in fields(elem):
                    if f.type == int:
                        return f.name
        return None
    
    @property
    def source(self) -> Optional[DomainSet]:
        return self._source
    
    @source.setter
    def source(self, val):
        self._source = val
    
    @property
    def target(self) -> Optional[DomainSet]:
        return self._target
    
    @target.setter
    def target(self, val):
        self._target = val

    def __call__(self, x: Any) -> Any:
        return self.func(x)

    def __matmul__(self, other: Union['Morphism', 'Enumeration']) -> 'Morphism':
        """Composition: self @ other."""
        if isinstance(other, Enumeration):
            composed = lambda idx: self.func(other.value_at(idx))
            result = Morphism(composed, f"{self.name} ∘ {other.name}")
            result._source = other._source
            result._target = self._target
            result._components = [self, other]
            result._is_composition = True
        elif isinstance(other, Morphism):
            composed = lambda x: self.func(other(x))
            result = Morphism(composed, f"{self.name} ∘ {other.name}")
            result._source = other._source
            result._target = self._target
            comps = []
            if self._components:
                comps.extend(self._components)
            else:
                comps.append(self)
            if other._components:
                comps.extend(other._components)
            else:
                comps.append(other)
            result._components = comps
            result._is_composition = True
        else:
            raise TypeError(f"Cannot compose {type(self)} with {type(other)}")
        
        # Auto-register on diagram
        sim = _get_simulator()
        if sim and result.involves_evolute(sim._evolute_name):
            sim._register_composition(result)
        
        return result

    def __repr__(self):
        return f"Morphism({self.name})"
    
    def involves_evolute(self, evolute_name: str = "f") -> bool:
        """Check if evolute participates in composition."""
        if self._components:
            return any(c.name == evolute_name for c in self._components)
        return self.name == evolute_name
    
    def get_base_morphisms(self) -> List['Morphism']:
        """Return list of base morphisms."""
        if self._components:
            return self._components
        return [self]


# ===========================================================================
# Enumeration
# ===========================================================================

class Enumeration:
    """
    Enumeration (mapping via dictionary).
    
    Variants:
        Enumeration(A, U, mapping)           # explicit mapping
        Enumeration(A, U)                    # automatic (modulo)
        Enumeration(A, U, strategy="random") # random
    """
    
    def __init__(self, source: DomainSet, target: DomainSet, 
                 mapping: Dict[Any, Any] = None, name: str = None,
                 meta: VisualMeta = None, strategy: str = "modulo"):
        self._source = source
        self._target = target
        
        if mapping is None:
            # Sort by repr for consistency (objects may not support <)
            target_list = sorted(list(target.elements), key=lambda x: repr(x))
            if strategy == "modulo":
                source_list = sorted(list(source.elements), key=lambda x: repr(x))
                mapping = {s: target_list[i % len(target_list)] 
                          for i, s in enumerate(source_list)}
            elif strategy == "random":
                import random
                mapping = {s: random.choice(target_list) for s in source.elements}
            else:
                source_list = sorted(list(source.elements), key=lambda x: repr(x))
                mapping = {s: target_list[i % len(target_list)] 
                          for i, s in enumerate(source_list)}
        
        self.mapping = mapping
        self.name = name
        self.meta = meta or VisualMeta()
        self._components = None
        self._is_composition = False

    @property
    def source(self):
        return self._source
    
    @property
    def target(self):
        return self._target

    def value_at(self, index: Any) -> Any:
        return self.mapping.get(index, None)
    
    def image(self) -> Set[Any]:
        return set(self.mapping.values())

    def __matmul__(self, other: Union['Enumeration', Morphism]) -> Union['Enumeration', Morphism]:
        if isinstance(other, Enumeration):
            new_mapping = {}
            for idx in other._source.elements:
                intermediate = other.value_at(idx)
                if intermediate is not None:
                    res = self.value_at(intermediate)
                    if res is not None:
                        new_mapping[idx] = res
            result = Enumeration(other._source, self._target, new_mapping, 
                               f"{self.name} ∘ {other.name}")
            result._components = [self, other]
            result._is_composition = True
        elif isinstance(other, Morphism):
            composed = lambda x: self.value_at(other(x))
            result = Morphism(composed, f"{self.name} ∘ {other.name}")
            result._source = other._source
            result._target = self._target
            result._components = [self, other]
            result._is_composition = True
        else:
            raise TypeError(f"Cannot compose {type(self)} with {type(other)}")
        
        sim = _get_simulator()
        if sim and result.involves_evolute(sim._evolute_name):
            sim._register_composition(result)
        
        return result

    def __repr__(self):
        return f"Enumeration({self.name})"
    
    def involves_evolute(self, evolute_name: str = "f") -> bool:
        if self._components:
            return any(getattr(c, 'name', '') == evolute_name for c in self._components)
        return self.name == evolute_name
