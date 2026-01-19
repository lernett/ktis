"""
Interactive web visualization of diagrams via Cytoscape.js.

Generates HTML file with interactive diagram:
- Drag & drop nodes
- Zoom & pan
- Beautiful styles
- Legend with equations
"""
import json
import webbrowser
from pathlib import Path
from typing import Dict, List, Any
from diagram import Diagram, Node, Arrow, LineStyle, ArrowCurve


def _format_label_unicode(base: str, subscript: str = None, superscript: str = None) -> str:
    """Format label with Unicode sub/superscript symbols."""
    
    # Superscript table
    sup_map = {
        '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
        '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
        '+': '⁺', '-': '⁻', '−': '⁻', 
        'n': 'ⁿ', 'i': 'ⁱ'
    }
    
    # Subscript table
    sub_map = {
        '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
        '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
        '+': '₊', '-': '₋', '−': '₋',
        'a': 'ₐ', 'e': 'ₑ', 'o': 'ₒ', 'x': 'ₓ',
        'i': 'ᵢ', 'j': 'ⱼ', 'n': 'ₙ', 'm': 'ₘ',
        'p': 'ₚ', 's': 'ₛ', 't': 'ₜ', 'u': 'ᵤ', 'v': 'ᵥ',
        'r': 'ᵣ', 'k': 'ₖ', 'l': 'ₗ', 'h': 'ₕ',
        'f': 'ᶠ',  # small f as modifier letter
    }
    
    result = base
    
    # Subscript
    if subscript:
        sub_text = ''.join(sub_map.get(c, c) for c in subscript)
        result += sub_text
    
    # Superscript
    if superscript:
        sup_text = ''.join(sup_map.get(c, c) for c in superscript)
        result += sup_text
    
    return result


def _compute_layout(diagram: Diagram) -> Dict[str, tuple]:
    """
    Compute node positions.
    
    If diagram.use_grid_layout=True, use explicit positions from node.pos.
    Otherwise compute automatically based on topology.
    """
    from collections import defaultdict, deque
    
    positions = {}
    x_spacing = 180  # horizontal distance
    y_spacing = 120  # vertical distance
    
    # Use explicit grid if specified in diagram
    if getattr(diagram, 'use_grid_layout', False):
        # Use given positions (row=y, col=x)
        for node_id, node in diagram.nodes.items():
            row, col = node.pos if node.pos else (0, 0)
            x = col * x_spacing
            y = row * y_spacing
            positions[node_id] = (x, y)
        return positions
    
    # Automatic layout based on topology
    nodes = set(diagram.nodes.keys())
    incoming = defaultdict(set)
    outgoing = defaultdict(set)
    
    for arrow in diagram.arrows.values():
        if arrow.source in nodes and arrow.target in nodes:
            outgoing[arrow.source].add(arrow.target)
            incoming[arrow.target].add(arrow.source)
    
    roots = [n for n in nodes if not incoming[n]]
    if not roots:
        roots = list(nodes)[:1]
    
    layers = {}
    queue = deque()
    for r in roots:
        layers[r] = 0
        queue.append(r)
    
    while queue:
        node = queue.popleft()
        for child in outgoing[node]:
            if child not in layers:
                layers[child] = layers[node] + 1
                queue.append(child)
    
    for n in nodes:
        if n not in layers:
            layers[n] = max(layers.values(), default=0) + 1
    
    by_layer = defaultdict(list)
    for n, l in layers.items():
        by_layer[l].append(n)
    
    for l in by_layer:
        by_layer[l].sort()
    
    for layer_idx in sorted(by_layer.keys()):
        layer_nodes = by_layer[layer_idx]
        n = len(layer_nodes)
        start_x = -(n - 1) * x_spacing / 2
        
        for i, node_id in enumerate(layer_nodes):
            x = start_x + i * x_spacing
            y = layer_idx * y_spacing
            positions[node_id] = (x, y)
    
    return positions


def diagram_to_cytoscape(diagram: Diagram) -> Dict[str, Any]:
    """Convert diagram to Cytoscape.js format."""
    
    elements = []
    
    # Compute positions automatically
    positions = _compute_layout(diagram)
    
    # === Nodes ===
    for node_id, node in diagram.nodes.items():
        # Format label with Unicode sub/superscript
        label = _format_label_unicode(
            node.base or node.label,
            node.subscript,
            node.superscript
        )
        
        # Position
        pos = positions.get(node_id, (0, 0))
        x = pos[0] + 400  # offset to center
        y = pos[1] + 100
        
        # Make black nodes lighter for dark background
        node_color = node.style.color
        if node_color in ["#000000", "black"]:
            node_color = "#7090b0"  # pleasant gray-blue
        
        elements.append({
            "data": {
                "id": node_id,
                "label": label,
                "color": node_color,
                "isEvolved": node.subscript and "f" in str(node.subscript),
                "isEvent": getattr(node, 'is_event', False)
            },
            "position": {"x": x, "y": y}
        })
    
    # === Arrows ===
    for arrow_id, arrow in diagram.arrows.items():
        style = "solid"
        if arrow.style.line_style == LineStyle.DASHED:
            style = "dashed"
        elif arrow.style.line_style == LineStyle.DOTTED:
            style = "dotted"
        
        curve = "bezier"
        if arrow.style.curve in [ArrowCurve.BEND_LEFT, ArrowCurve.BEND_RIGHT]:
            curve = "unbundled-bezier"
        
        # Make black arrows lighter for dark background
        color = arrow.style.color
        if color in ["#000000", "black"]:
            color = "#a0a0a0"
        
        elements.append({
            "data": {
                "id": arrow_id,
                "source": arrow.source,
                "target": arrow.target,
                "label": arrow.label or "",
                "color": color,
                "lineStyle": style,
                "curveStyle": curve,
                "isInclusion": arrow.is_inclusion
            }
        })
    
    return elements


def generate_html(diagram: Diagram, title: str = "Diagram") -> str:
    """Generate HTML with interactive diagram."""
    
    elements = diagram_to_cytoscape(diagram)
    elements_json = json.dumps(elements, indent=2)
    
    # Equations for legend
    equations_html = ""
    if diagram.equations:
        eq_items = []
        for eq in diagram.equations:
            status = ""
            if hasattr(eq, 'verified') and eq.verified is not None:
                if eq.verified:
                    status = '<span style="color: #00aa00;">✓</span> '
                else:
                    status = '<span style="color: #cc0000;">✗</span> '
            eq_items.append(f"<li>{status}{eq.description}</li>")
        equations_html = "<ul>" + "\n".join(eq_items) + "</ul>"
    
    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.28.1/cytoscape.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: 'Palatino Linotype', 'Book Antiqua', Palatino, serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            min-height: 100vh;
            color: #e8e8e8;
        }}
        .container {{
            display: flex;
            height: 100vh;
        }}
        #cy {{
            flex: 1;
            background: rgba(255, 255, 255, 0.02);
            border-right: 1px solid rgba(255, 255, 255, 0.1);
        }}
        .sidebar {{
            width: 320px;
            padding: 24px;
            overflow-y: auto;
            background: rgba(0, 0, 0, 0.2);
        }}
        h1 {{
            font-size: 1.5em;
            margin-bottom: 20px;
            color: #64b5f6;
            font-weight: normal;
            font-style: italic;
        }}
        h2 {{
            font-size: 1.1em;
            margin: 20px 0 12px 0;
            color: #90caf9;
            font-weight: normal;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            padding-bottom: 8px;
        }}
        .legend {{
            background: rgba(255, 255, 255, 0.05);
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 16px;
        }}
        .legend ul {{
            list-style: none;
            font-size: 0.95em;
            line-height: 1.8;
        }}
        .legend li {{
            padding: 4px 0;
            font-style: italic;
        }}
        .color-key {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 8px;
        }}
        .color-item {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 0.85em;
            background: rgba(255, 255, 255, 0.05);
            padding: 4px 10px;
            border-radius: 4px;
        }}
        .color-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
        }}
        .instructions {{
            font-size: 0.85em;
            color: rgba(255, 255, 255, 0.6);
            line-height: 1.6;
        }}
        .instructions kbd {{
            background: rgba(255, 255, 255, 0.1);
            padding: 2px 6px;
            border-radius: 3px;
            font-family: monospace;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div id="cy"></div>
        <div class="sidebar">
            <h1>{title}</h1>
            
            <h2>Equations</h2>
            <div class="legend">
                {equations_html or "<p style='color: rgba(255,255,255,0.5); font-style: italic;'>No equations</p>"}
            </div>
            
            <h2>Colors</h2>
            <div class="color-key">
                <div class="color-item">
                    <div class="color-dot" style="background: #0000FF;"></div>
                    <span>Evolute f</span>
                </div>
                <div class="color-item">
                    <div class="color-dot" style="background: #CC7000;"></div>
                    <span>Evolution</span>
                </div>
                <div class="color-item">
                    <div class="color-dot" style="background: #CC0000;"></div>
                    <span>bug</span>
                </div>
                <div class="color-item">
                    <div class="color-dot" style="background: #8B008B;"></div>
                    <span>hype/harm</span>
                </div>
                <div class="color-item">
                    <div class="color-dot" style="background: #666666;"></div>
                    <span>Compositions</span>
                </div>
            </div>
            
            <h2>Controls</h2>
            <div class="instructions">
                <p>• Drag nodes with mouse</p>
                <p>• <kbd>Scroll</kbd> — zoom</p>
                <p>• <kbd>Shift + Drag</kbd> — select area</p>
                <p>• <kbd>Fit</kbd> — fit to screen</p>
            </div>
            
            <button onclick="cy.fit(50)" style="
                margin-top: 16px;
                padding: 10px 20px;
                background: #64b5f6;
                border: none;
                border-radius: 6px;
                color: #1a1a2e;
                cursor: pointer;
                font-family: inherit;
                font-size: 0.9em;
                display: block;
                width: 100%;
            ">Fit to Screen</button>
        </div>
    </div>
    
    <script>
        const elements = {elements_json};
        
        const cy = cytoscape({{
            container: document.getElementById('cy'),
            elements: elements,
            style: [
                // Nodes
                {{
                    selector: 'node',
                    style: {{
                        'label': 'data(label)',
                        'text-valign': 'center',
                        'text-halign': 'center',
                        'background-color': 'data(color)',
                        'color': '#ffffff',
                        'font-size': '16px',
                        'font-family': 'Palatino Linotype, Georgia, serif',
                        'font-style': 'italic',
                        'font-weight': 'normal',
                        'width': '50px',
                        'height': '50px',
                        'border-width': '2px',
                        'border-color': 'data(color)',
                        'background-opacity': 0.2,
                        'text-outline-color': '#0a0a15',
                        'text-outline-width': '3px'
                    }}
                }},
                // Evolved nodes
                {{
                    selector: 'node[?isEvolved]',
                    style: {{
                        'border-style': 'dashed',
                        'background-opacity': 0.25
                    }}
                }},
                // Arrows
                {{
                    selector: 'edge',
                    style: {{
                        'width': 2,
                        'line-color': 'data(color)',
                        'target-arrow-color': 'data(color)',
                        'target-arrow-shape': 'triangle',
                        'curve-style': 'bezier',
                        'label': 'data(label)',
                        'font-size': '12px',
                        'font-family': 'Palatino Linotype, Georgia, serif',
                        'font-style': 'italic',
                        'color': '#e8e8e8',
                        'text-rotation': 'autorotate',
                        'text-margin-y': -12,
                        'text-outline-color': '#0a0a15',
                        'text-outline-width': '3px',
                        'text-background-color': '#1a1a2e',
                        'text-background-opacity': 0.7,
                        'text-background-padding': '3px'
                    }}
                }},
                // Dashed lines
                {{
                    selector: 'edge[lineStyle="dashed"]',
                    style: {{
                        'line-style': 'dashed'
                    }}
                }},
                {{
                    selector: 'edge[lineStyle="dotted"]',
                    style: {{
                        'line-style': 'dotted',
                        'width': 1.5
                    }}
                }},
                // Inclusions (reverse arrow)
                {{
                    selector: 'edge[?isInclusion]',
                    style: {{
                        'target-arrow-shape': 'triangle-tee',
                        'arrow-scale': 0.8
                    }}
                }},
                // Hover highlight
                {{
                    selector: 'node:active',
                    style: {{
                        'overlay-opacity': 0.2,
                        'overlay-color': '#ffffff'
                    }}
                }},
                {{
                    selector: 'edge:active',
                    style: {{
                        'overlay-opacity': 0.1,
                        'overlay-color': '#ffffff'
                    }}
                }}
            ],
            layout: {{
                name: 'preset'  // use computed positions
            }},
            minZoom: 0.3,
            maxZoom: 3,
            wheelSensitivity: 0.3
        }});
        
        // Fit after load
        cy.ready(function() {{
            cy.fit(50);
        }});
    </script>
</body>
</html>'''
    
    return html


def render_web(diagram: Diagram, output_path: str = None, open_browser: bool = True) -> str:
    """
    Generate interactive HTML diagram.
    
    Args:
        diagram: diagram to render
        output_path: file path (without extension)
        open_browser: auto-open in browser
    
    Returns:
        path to created file
    """
    if output_path is None:
        output_path = "diagram"
    
    html = generate_html(diagram, diagram.name)
    
    output_file = f"{output_path}.html"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)
    
    if open_browser:
        webbrowser.open(f"file://{Path(output_file).absolute()}")
    
    return output_file
