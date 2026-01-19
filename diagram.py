"""
Module for describing category-style diagrams.

Allows declarative description of nodes (sets) and arrows (functions)
with metadata for visualization.
"""
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict, Any
from enum import Enum


class LineStyle(Enum):
    SOLID = "solid"
    DASHED = "dashed"
    DOTTED = "dotted"


class ArrowCurve(Enum):
    STRAIGHT = "straight"
    BEND_LEFT = "bend_left"
    BEND_RIGHT = "bend_right"
    LOOP = "loop"


@dataclass
class NodeStyle:
    """Node display style."""
    color: str = "black"
    fillcolor: Optional[str] = None
    shape: str = "plaintext"  # plaintext for mathematical notation
    fontsize: int = 14


@dataclass 
class ArrowStyle:
    """Arrow display style."""
    color: str = "black"
    line_style: LineStyle = LineStyle.SOLID
    curve: ArrowCurve = ArrowCurve.STRAIGHT
    fontsize: int = 12
    label_color: Optional[str] = None  # if None, equals color


@dataclass
class Node:
    """
    Diagram node (set or event).
    
    Attributes:
        id: unique identifier
        label: display name (can contain LaTeX-like notation)
        base: base name (e.g., "U")
        subscript: subscript (e.g., "f")
        superscript: superscript (e.g., "-" or "+")
        pos: position (row, col) for grid placement
        style: display style
        is_subset_of: if subset, points to parent node
        is_event: whether node is an event (italic on diagram)
    """
    id: str
    label: str
    pos: Tuple[int, int] = (0, 0)  # (row, col)
    style: NodeStyle = field(default_factory=NodeStyle)
    base: Optional[str] = None
    subscript: Optional[str] = None
    superscript: Optional[str] = None
    is_subset_of: Optional[str] = None  # parent node id
    is_event: bool = False  # events displayed in italic
    
    def __post_init__(self):
        if self.base is None:
            self.base = self.label


@dataclass
class Arrow:
    """
    Diagram arrow (morphism/function).
    
    Attributes:
        id: unique identifier
        source: source node id
        target: target node id
        label: label (function name)
        style: display style
        is_inclusion: whether inclusion (⊆)
    """
    id: str
    source: str
    target: str
    label: str = ""
    style: ArrowStyle = field(default_factory=ArrowStyle)
    is_inclusion: bool = False  # for ∪| instead of arrow


@dataclass
class Equation:
    """
    Relation to verify (commutativity).
    
    Attributes:
        left: left part (list of arrow ids for composition)
        right: right part  
        description: relation description
    """
    left: List[str]
    right: List[str]
    description: str = ""


class Diagram:
    """
    Diagram — collection of nodes, arrows, and equations.
    """
    
    def __init__(self, name: str = "diagram", use_grid_layout: bool = False):
        self.name = name
        self.nodes: Dict[str, Node] = {}
        self.arrows: Dict[str, Arrow] = {}
        self.equations: List[Equation] = []
        self.use_grid_layout = use_grid_layout  # use explicit grid positions
        self._grid_rows = 4
        self._grid_cols = 6
        
    def add_node(self, node: Node) -> 'Diagram':
        """Add node."""
        self.nodes[node.id] = node
        return self
        
    def add_arrow(self, arrow: Arrow) -> 'Diagram':
        """Add arrow."""
        self.arrows[arrow.id] = arrow
        return self
        
    def add_equation(self, eq: Equation) -> 'Diagram':
        """Add equation to verify."""
        self.equations.append(eq)
        return self
    
    def node(self, id: str, label: str, pos: Tuple[int, int], 
             color: str = "black", subscript: str = None, superscript: str = None,
             is_subset_of: str = None, is_event: bool = False, **kwargs) -> 'Diagram':
        """Fluent API for adding node."""
        style = NodeStyle(color=color, **{k: v for k, v in kwargs.items() if hasattr(NodeStyle, k)})
        n = Node(
            id=id,
            label=label,
            pos=pos,
            style=style,
            subscript=subscript,
            superscript=superscript,
            is_subset_of=is_subset_of,
            is_event=is_event
        )
        return self.add_node(n)
    
    def arrow(self, id: str, source: str, target: str, label: str = "",
              color: str = "black", line_style: LineStyle = LineStyle.SOLID,
              curve: ArrowCurve = ArrowCurve.STRAIGHT, is_inclusion: bool = False,
              **kwargs) -> 'Diagram':
        """Fluent API for adding arrow."""
        style = ArrowStyle(
            color=color, 
            line_style=line_style, 
            curve=curve,
            label_color=kwargs.get('label_color', color)
        )
        a = Arrow(
            id=id,
            source=source,
            target=target,
            label=label,
            style=style,
            is_inclusion=is_inclusion
        )
        return self.add_arrow(a)
    
    def equation(self, left: List[str], right: List[str], description: str = "", 
                 verified: bool = None) -> 'Diagram':
        """Fluent API for adding equation."""
        eq = Equation(left, right, description)
        eq.verified = verified
        return self.add_equation(eq)
    
    def evolute(self, base_node_id: str, evolute_fn_id: str, new_subscript: str = "f") -> 'Diagram':
        """
        Evolve node by evolute.
        Creates new node as subset of original with added subscript.
        
        Example: U.evolute("f") creates U_f ⊆ U
        """
        if base_node_id not in self.nodes:
            raise ValueError(f"Node {base_node_id} not found")
            
        base = self.nodes[base_node_id]
        new_id = f"{base_node_id}_{new_subscript}"
        
        # Position below base node
        new_pos = (base.pos[0] + 1, base.pos[1])
        
        # Combine subscripts
        subscript = new_subscript
        if base.subscript:
            subscript = f"{base.subscript},{new_subscript}"
            
        new_label = base.base
        if subscript:
            new_label = f"{base.base}_{{{subscript}}}"
        if base.superscript:
            new_label = f"{new_label}^{{{base.superscript}}}"
        
        # Create new node
        self.node(
            id=new_id,
            label=new_label,
            pos=new_pos,
            color="#CC7000",  # orange for evolute
            subscript=subscript,
            superscript=base.superscript,
            is_subset_of=base_node_id
        )
        
        # Add inclusion arrow
        self.arrow(
            id=f"incl_{new_id}",
            source=new_id,
            target=base_node_id,
            label="∪|",
            color="#CC7000",
            is_inclusion=True
        )
        
        return self
    
    def get_formatted_label(self, node: Node) -> str:
        """Get formatted label for node."""
        label = node.base or node.label
        if node.subscript:
            label = f"{label}<SUB>{node.subscript}</SUB>"
        if node.superscript:
            label = f"{label}<SUP>{node.superscript}</SUP>"
        return label
    
    def __repr__(self):
        return f"Diagram({self.name}, nodes={len(self.nodes)}, arrows={len(self.arrows)})"


# Predefined colors in lecture style
class Colors:
    BLUE = "#0000FF"      # f (base evolute)
    ORANGE = "#CC7000"    # inclusions, indexed sets  
    RED = "#CC0000"       # bug
    PINK = "#FF1493"      # g⁺
    PURPLE = "#8B008B"    # hype, harm
    BLACK = "#000000"     # regular arrows
    GRAY = "#666666"      # dotted lines
