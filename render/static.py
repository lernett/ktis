"""
Diagram rendering via Graphviz.

Converts Diagram to DOT format and generates images.
"""
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
from diagram import Diagram, Node, Arrow, LineStyle, ArrowCurve, Colors


def _escape_html(s: str) -> str:
    """Escape for Graphviz HTML labels."""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _format_label_html(node: Node) -> str:
    """
    Format node label in HTML for Graphviz.
    Supports superscripts and subscripts.
    """
    label = node.base or node.label
    
    result = f'<FONT FACE="Times-Italic" POINT-SIZE="16" COLOR="{node.style.color}">'
    result += label
    
    if node.subscript:
        result += f'<SUB><FONT POINT-SIZE="12">{node.subscript}</FONT></SUB>'
    if node.superscript:
        sup = node.superscript
        # Replace minus/plus with more readable symbols
        sup = sup.replace("-", "−").replace("+", "+")
        result += f'<SUP><FONT POINT-SIZE="12">{sup}</FONT></SUP>'
    
    result += '</FONT>'
    return result


def _format_arrow_label(arrow: Arrow) -> str:
    """Format arrow label."""
    if not arrow.label:
        return ""
    
    label = arrow.label
    color = arrow.style.label_color or arrow.style.color
    
    # Handle special characters
    if "∘" in label:
        label = label.replace("∘", " ∘ ")
    
    return f'<<FONT FACE="Times-Italic" POINT-SIZE="12" COLOR="{color}">{label}</FONT>>'


def _get_dot_style(style: LineStyle) -> str:
    """Convert line style to DOT attribute."""
    return {
        LineStyle.SOLID: "solid",
        LineStyle.DASHED: "dashed",
        LineStyle.DOTTED: "dotted"
    }.get(style, "solid")


def diagram_to_dot(diagram: Diagram, rankdir: str = "TB") -> str:
    """
    Convert diagram to DOT format.
    
    Args:
        diagram: diagram to convert
        rankdir: graph direction (TB=top-bottom, LR=left-right)
    
    Returns:
        string in DOT format
    """
    lines = [
        f'digraph "{diagram.name}" {{',
        f'    rankdir={rankdir};',
        '    splines=true;',  # smooth lines
        '    nodesep=0.7;',
        '    ranksep=0.9;',
        '    node [shape=plaintext, fontname="Times-Italic", fontsize=16];',
        '    edge [fontname="Times-Italic", fontsize=12];',
        ''
    ]
    
    # Group nodes by rows for alignment
    rows = {}
    for node_id, node in diagram.nodes.items():
        row = node.pos[0]
        if row not in rows:
            rows[row] = []
        rows[row].append(node)
    
    # Sort nodes in each row by column
    for row in rows:
        rows[row].sort(key=lambda n: n.pos[1])
    
    # Generate nodes with rank=same for horizontal alignment
    for row_idx in sorted(rows.keys()):
        row_nodes = rows[row_idx]
        lines.append(f'    {{ rank=same;')
        for node in row_nodes:
            label_html = _format_label_html(node)
            lines.append(f'        "{node.id}" [label=<{label_html}>];')
        lines.append('    }')
        lines.append('')
    
    # Legend with equations
    if diagram.equations:
        lines.append('    // Legend with equations')
        lines.append('    subgraph cluster_legend {')
        lines.append('        label="Equations";')
        lines.append('        fontname="Times-Italic";')
        lines.append('        fontsize=14;')
        lines.append('        style=rounded;')
        lines.append('        color=gray;')
        
        legend_lines = []
        for eq in diagram.equations:
            desc = eq.description.replace("<", "&lt;").replace(">", "&gt;")
            if hasattr(eq, 'verified') and eq.verified is not None:
                status = "✓" if eq.verified else "✗"
                color = "green" if eq.verified else "red"
                legend_lines.append(f'<FONT COLOR="{color}">{status}</FONT> {desc}')
            else:
                legend_lines.append(desc)
        
        legend_content = "<BR/>".join(legend_lines)
        lines.append(f'        legend [shape=box, style=rounded, label=<{legend_content}>];')
        lines.append('    }')
        lines.append('')
    
    lines.append('')
    
    # Generate arrows
    for arrow_id, arrow in diagram.arrows.items():
        attrs = []
        
        # Line style
        style = _get_dot_style(arrow.style.line_style)
        attrs.append(f'style="{style}"')
        
        # Color
        attrs.append(f'color="{arrow.style.color}"')
        
        # Label
        if arrow.label:
            label = _format_arrow_label(arrow)
            attrs.append(f'label={label}')
            attrs.append(f'fontcolor="{arrow.style.label_color or arrow.style.color}"')
        
        # Curve
        if arrow.style.curve == ArrowCurve.BEND_LEFT:
            attrs.append('constraint=false')
        elif arrow.style.curve == ArrowCurve.BEND_RIGHT:
            attrs.append('constraint=false')
        elif arrow.style.curve == ArrowCurve.LOOP:
            attrs.append('constraint=false')
        
        # For inclusions use special style
        if arrow.is_inclusion:
            attrs.append('arrowhead=empty')
            attrs.append('dir=back')
        
        attrs_str = ", ".join(attrs)
        lines.append(f'    "{arrow.source}" -> "{arrow.target}" [{attrs_str}];')
    
    lines.append('}')
    
    return '\n'.join(lines)


def render_diagram(diagram: Diagram, output_path: str, format: str = "png",
                   rankdir: str = "TB", dpi: int = 150) -> str:
    """
    Render diagram to image file.
    
    Args:
        diagram: diagram to render
        output_path: output file path (without extension)
        format: format (png, svg, pdf)
        rankdir: graph direction
        dpi: resolution for raster formats
    
    Returns:
        path to created file
    """
    dot_source = diagram_to_dot(diagram, rankdir)
    
    output_file = f"{output_path}.{format}"
    
    # Write DOT to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.dot', delete=False) as f:
        f.write(dot_source)
        dot_path = f.name
    
    try:
        # Call Graphviz
        cmd = ['dot', f'-T{format}', f'-Gdpi={dpi}', '-o', output_file, dot_path]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise RuntimeError(f"Graphviz error: {result.stderr}")
        
        return output_file
        
    finally:
        # Delete temp file
        Path(dot_path).unlink(missing_ok=True)


def render_to_string(diagram: Diagram, format: str = "svg", rankdir: str = "TB") -> str:
    """
    Render diagram to string (for embedding SVG).
    """
    dot_source = diagram_to_dot(diagram, rankdir)
    
    cmd = ['dot', f'-T{format}']
    result = subprocess.run(cmd, input=dot_source, capture_output=True, text=True)
    
    if result.returncode != 0:
        raise RuntimeError(f"Graphviz error: {result.stderr}")
    
    return result.stdout


def save_dot(diagram: Diagram, output_path: str, rankdir: str = "TB") -> str:
    """
    Save diagram DOT code to file.
    
    Useful for debugging and manual editing.
    """
    dot_source = diagram_to_dot(diagram, rankdir)
    
    output_file = f"{output_path}.dot"
    with open(output_file, 'w') as f:
        f.write(dot_source)
    
    return output_file


if __name__ == "__main__":
    from diagram import Diagram, LineStyle, ArrowCurve, Colors
    
    # Simple example
    d = Diagram("test")
    d.node("A", "A", pos=(0, 0), color=Colors.BLUE)
    d.node("B", "B", pos=(1, 0), color=Colors.BLUE)
    d.node("U", "U", pos=(0, 1))
    d.arrow("f", "B", "A", "f", color=Colors.BLUE)
    d.arrow("u", "A", "U", "u", line_style=LineStyle.DASHED)
    
    print(diagram_to_dot(d))
