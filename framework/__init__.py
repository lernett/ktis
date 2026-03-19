"""
Framework for creating and visualizing mathematical simulators.

Core primitives:
    - Domain, DomainSet — sets
    - Morphism, Enumeration — mappings
    - Entity — declarative entity creation
    - Event — diagram node without elements
    - BaseSimulator — base simulator class
"""

from .visual import Colors, LineStyle, ArrowCurve, VisualMeta
from .primitives import (
    DomainSet, Domain, TypedDomain, Event, Morphism, Enumeration, Entity,
    identity, _get_simulator, _set_simulator
)
from .base import BaseSimulator, Equal, Equation

__all__ = [
    # Visual
    'Colors', 'LineStyle', 'ArrowCurve', 'VisualMeta',
    # Primitives
    'DomainSet', 'Domain', 'TypedDomain', 'Event', 'Morphism', 'Enumeration', 'Entity', 'identity',
    # Base
    'BaseSimulator', 'Equal', 'Equation',
]
