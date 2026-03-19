"""
Web IDE for the simulator.

Two modes:
- /         — preset tasks (select from dropdown)
- /editor   — custom code editor

Launch:
    python webapp.py
"""
import json
import http.server
import socketserver
import webbrowser
import urllib.parse
import traceback
from io import StringIO
import sys

from tasks import TASKS, get_task


def run_simulation(task_id: str, params: dict) -> dict:
    """Run preset simulation and return diagram data."""
    if task_id not in TASKS:
        return {'error': f'Unknown task: {task_id}'}
    
    SimClass = get_task(task_id)
    
    domain_size = int(params.get('domain_size', 20))
    iterations = int(params.get('iterations', 1))
    
    old_stdout = sys.stdout
    sys.stdout = StringIO()
    
    try:
        sim = SimClass(domain_size=domain_size)
        result = sim.simulate(iterations=iterations)
        diagram_data = sim.get_diagram_data()
        output = sys.stdout.getvalue()
    finally:
        sys.stdout = old_stdout
    
    return {
        'success': result,
        'output': output,
        'diagram': diagram_data,
        'task_name': TASKS[task_id]['name']
    }


def run_custom_code(entities_code: str, init_code: str, checks_code: str, 
                    domain_size: int = 20) -> dict:
    """Execute custom code and return diagram data."""
    
    # Build the complete class code
    full_code = f'''
from framework import (
    BaseSimulator, Domain, Entity, Enumeration, Morphism,
    VisualMeta, LineStyle, ArrowCurve, Colors, Event
)

# === Entities ===
{entities_code}

# === Simulator Class ===
class CustomSimulator(BaseSimulator):
    domain_size = {domain_size}
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
{_indent(init_code, 8)}
    
    def simulate(self, iterations=1):
        _all_ok = True
        
{_indent(checks_code, 8)}
        
        return _all_ok

# === Run ===
_sim = CustomSimulator()
_result = _sim.simulate()
_diagram = _sim.get_diagram_data()
'''
    
    old_stdout = sys.stdout
    sys.stdout = StringIO()
    
    try:
        # Execute in isolated namespace
        namespace = {}
        exec(full_code, namespace)
        
        output = sys.stdout.getvalue()
        
        return {
            'success': namespace.get('_result', False),
            'output': output,
            'diagram': namespace.get('_diagram', {}),
            'task_name': 'Custom Simulation',
            'generated_code': full_code
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'traceback': traceback.format_exc(),
            'generated_code': full_code
        }
    finally:
        sys.stdout = old_stdout


def _indent(code: str, spaces: int) -> str:
    """Indent code block."""
    prefix = ' ' * spaces
    lines = code.strip().split('\n')
    return '\n'.join(prefix + line if line.strip() else '' for line in lines)


def generate_editor_html():
    """Generate the code editor HTML page."""
    
    # Задача о быстром Смите (Fast Smith problem)
    default_entities = '''# Человек с именем (номер) и статусом брака
# T⁻ = Смиты (не в браке), T⁺ = Джонсы (в браке)
Person = Entity('Person', id=int, married=False)'''
    
    default_init = '''# === Множества ===
# T — все люди
self.T = Domain(Person)
self.T_minus = self.T.with_property(married=False)  # T⁻ = Смиты
self.T_plus = self.T.with_property(married=True)    # T⁺ = Джонсы
self.T_plus.color = Colors.GREEN

# C_f — эволюты (развитые множества)
# (создаются автоматически при композиции с f)

# === Морфизмы ===
# h: A → T — именование (пунктир)
self.h = Morphism(self.A, self.T, meta=VisualMeta(line_style=LineStyle.DASHED))

# s: A → T⁻ — "быть Смитом"
self.s = Morphism(self.A, self.T_minus)

# j: A → T⁺ — "быть Джонсом" 
self.j = Morphism(self.A, self.T_plus, 
                 meta=VisualMeta(curve=ArrowCurve.BEND_LEFT))

# g: T → T⁺ — "вступить в брак" (стать Джонсом)
self.g = Morphism(self.T, self.T_plus, meta=VisualMeta(color=Colors.GREEN))

# not_g: T → T⁻ — "не вступать в брак" (остаться Смитом)
self.not_g = Morphism(self.T, self.T_minus, 
                     meta=VisualMeta(color=Colors.PINK))

# r: T⁻ → T⁺ — переход Смит → Джонс (вступление в брак)
self.r = Morphism(self.T_minus, self.T_plus,
                 meta=VisualMeta(color=Colors.RED, line_style=LineStyle.DASHED))'''
    
    default_checks = '''# === Композиции с эвольвентой f ===
# s_f: B → C_f⁻
s_f = self.s @ self.f

# j_f: B → C_f⁺  
j_f = self.j @ self.f

# r ∘ s_f: B → C_f⁺ (через переход)
r_s_f = self.r @ self.s @ self.f

# === Проверка соотношений ===

# 1) r ∘ s_f = j_f — "стал вести себя как j_f"
#    (Смит, вступивший в брак, ведёт себя как Джонс)
cond1 = self.check(r_s_f, j_f)

# 2) not_g ∘ h = s — "ведёт себя как s"
not_g_h = self.not_g @ self.h
cond2 = self.check(not_g_h, self.s)

# 3) g ∘ h = j — "ведёт себя как j"
g_h = self.g @ self.h
cond3 = self.check(g_h, self.j)

_all_ok = cond1 and cond2 and cond3'''
    
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Simulator IDE</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.28.1/cytoscape.min.js"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/codemirror.min.css">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/theme/dracula.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/codemirror.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/mode/python/python.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            min-height: 100vh;
            color: #e8e8e8;
        }}
        
        .header {{
            background: rgba(0,0,0,0.3);
            padding: 15px 30px;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .header h1 {{
            font-size: 20px;
            font-weight: 300;
            letter-spacing: 2px;
        }}
        
        .header-controls {{
            display: flex;
            gap: 15px;
            align-items: center;
        }}
        
        .header-controls label {{
            font-size: 12px;
            color: #aaa;
        }}
        
        .header-controls input {{
            width: 80px;
            padding: 8px 12px;
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 6px;
            color: #fff;
            font-size: 14px;
        }}
        
        .btn {{
            padding: 10px 25px;
            background: linear-gradient(135deg, #4da6ff, #3d8bd9);
            border: none;
            border-radius: 6px;
            color: #fff;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
        }}
        
        .btn:hover {{
            background: linear-gradient(135deg, #5db3ff, #4da6ff);
            transform: translateY(-1px);
        }}
        
        .btn:disabled {{
            background: #555;
            cursor: not-allowed;
            transform: none;
        }}
        
        .btn-secondary {{
            background: rgba(255,255,255,0.1);
            border: 1px solid rgba(255,255,255,0.2);
        }}
        
        .btn-secondary:hover {{
            background: rgba(255,255,255,0.15);
        }}
        
        .main {{
            display: flex;
            height: calc(100vh - 60px);
        }}
        
        .editor-panel {{
            width: 45%;
            display: flex;
            flex-direction: column;
            border-right: 1px solid rgba(255,255,255,0.1);
            overflow: hidden;
        }}
        
        .editor-section {{
            flex: 1;
            display: flex;
            flex-direction: column;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            min-height: 0;
        }}
        
        .editor-section:last-child {{
            border-bottom: none;
        }}
        
        .section-header {{
            padding: 10px 15px;
            background: rgba(0,0,0,0.2);
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #888;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .section-header .hint {{
            font-size: 10px;
            color: #666;
            text-transform: none;
            letter-spacing: normal;
        }}
        
        .editor-wrapper {{
            flex: 1;
            overflow: auto;
        }}
        
        .CodeMirror {{
            height: 100%;
            font-size: 13px;
            font-family: 'JetBrains Mono', 'Fira Code', monospace;
        }}
        
        .diagram-panel {{
            flex: 1;
            display: flex;
            flex-direction: column;
        }}
        
        #cy {{
            flex: 1;
            background: transparent;
        }}
        
        .status-bar {{
            padding: 12px 20px;
            background: rgba(0,0,0,0.2);
            border-top: 1px solid rgba(255,255,255,0.1);
            font-size: 13px;
            color: #aaa;
            display: flex;
            justify-content: space-between;
        }}
        
        .status-bar.success {{ color: #4caf50; }}
        .status-bar.error {{ color: #f44336; }}
        
        .equations-inline {{
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
        }}
        
        .eq-item {{
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            background: rgba(255,255,255,0.05);
            border-radius: 4px;
            font-family: 'Palatino Linotype', Georgia, serif;
            font-style: italic;
            font-size: 12px;
        }}
        
        .eq-item.verified {{ border-left: 2px solid #4caf50; }}
        .eq-item.failed {{ border-left: 2px solid #f44336; }}
        
        .placeholder {{
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #555;
            font-size: 16px;
            flex-direction: column;
            gap: 15px;
        }}
        
        .placeholder .hint {{
            font-size: 13px;
            color: #444;
        }}
        
        .error-panel {{
            padding: 15px 20px;
            background: rgba(244, 67, 54, 0.1);
            border-left: 3px solid #f44336;
            margin: 10px;
            border-radius: 4px;
            font-family: monospace;
            font-size: 12px;
            white-space: pre-wrap;
            max-height: 200px;
            overflow: auto;
        }}
        
        .tabs {{
            display: flex;
            background: rgba(0,0,0,0.2);
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        
        .tab {{
            padding: 10px 20px;
            cursor: pointer;
            color: #888;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            border-bottom: 2px solid transparent;
            transition: all 0.2s;
        }}
        
        .tab:hover {{
            color: #ccc;
        }}
        
        .tab.active {{
            color: #4da6ff;
            border-bottom-color: #4da6ff;
        }}
        
        .code-view {{
            display: none;
            padding: 15px;
            background: #282a36;
            font-family: monospace;
            font-size: 12px;
            overflow: auto;
            white-space: pre;
            flex: 1;
            color: #f8f8f2;
        }}
        
        .code-view.active {{
            display: block;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>ЗАДАЧА О БЫСТРОМ СМИТЕ</h1>
        <div class="header-controls">
            <label>Размер домена:</label>
            <input type="number" id="domainSize" value="20" min="5" max="100">
            <button class="btn" onclick="runCode()">▶ Симуляция</button>
        </div>
    </div>
    
    <div class="main">
        <div class="editor-panel">
            <div class="editor-section" style="flex: 0.8;">
                <div class="section-header">
                    <span>Сущности</span>
                    <span class="hint">Entity('Name', field=type, ...)</span>
                </div>
                <div class="editor-wrapper">
                    <textarea id="entitiesCode">{default_entities}</textarea>
                </div>
            </div>
            
            <div class="editor-section" style="flex: 2.5;">
                <div class="section-header">
                    <span>Множества и морфизмы</span>
                    <span class="hint">Domain, Morphism, Enumeration</span>
                </div>
                <div class="editor-wrapper">
                    <textarea id="initCode">{default_init}</textarea>
                </div>
            </div>
            
            <div class="editor-section" style="flex: 1;">
                <div class="section-header">
                    <span>Проверки</span>
                    <span class="hint">self.check(left, right) — верификация</span>
                </div>
                <div class="editor-wrapper">
                    <textarea id="checksCode">{default_checks}</textarea>
                </div>
            </div>
        </div>
        
        <div class="diagram-panel">
            <div class="tabs">
                <div class="tab active" onclick="showTab('diagram')">Diagram</div>
                <div class="tab" onclick="showTab('code')">Generated Code</div>
            </div>
            
            <div id="cy" class="active">
                <div class="placeholder" id="placeholder">
                    <span>Click "Simulate" to run</span>
                    <span class="hint">Edit code on the left, see the diagram here</span>
                </div>
            </div>
            
            <div id="codeView" class="code-view"></div>
            <div id="errorPanel" class="error-panel" style="display: none;"></div>
            
            <div class="status-bar" id="statusBar">
                <span id="statusText">Ready</span>
                <div class="equations-inline" id="equationsInline"></div>
            </div>
        </div>
    </div>
    
    <script>
        // Initialize CodeMirror editors
        const entitiesEditor = CodeMirror.fromTextArea(document.getElementById('entitiesCode'), {{
            mode: 'python',
            theme: 'dracula',
            lineNumbers: true,
            indentUnit: 4
        }});
        
        const initEditor = CodeMirror.fromTextArea(document.getElementById('initCode'), {{
            mode: 'python',
            theme: 'dracula',
            lineNumbers: true,
            indentUnit: 4
        }});
        
        const checksEditor = CodeMirror.fromTextArea(document.getElementById('checksCode'), {{
            mode: 'python',
            theme: 'dracula',
            lineNumbers: true,
            indentUnit: 4
        }});
        
        let cy = null;
        let currentTab = 'diagram';
        
        function showTab(tab) {{
            currentTab = tab;
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelector(`.tab:nth-child(${{tab === 'diagram' ? 1 : 2}})`).classList.add('active');
            
            document.getElementById('cy').style.display = tab === 'diagram' ? 'block' : 'none';
            document.getElementById('codeView').classList.toggle('active', tab === 'code');
        }}
        
        async function runCode() {{
            const entitiesCode = entitiesEditor.getValue();
            const initCode = initEditor.getValue();
            const checksCode = checksEditor.getValue();
            const domainSize = document.getElementById('domainSize').value;
            
            const statusBar = document.getElementById('statusBar');
            const statusText = document.getElementById('statusText');
            const errorPanel = document.getElementById('errorPanel');
            const placeholder = document.getElementById('placeholder');
            
            statusText.textContent = 'Running...';
            statusBar.className = 'status-bar';
            errorPanel.style.display = 'none';
            
            try {{
                const response = await fetch('/run_custom', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{
                        entities: entitiesCode,
                        init: initCode,
                        checks: checksCode,
                        domain_size: parseInt(domainSize)
                    }})
                }});
                
                const data = await response.json();
                
                // Show generated code
                document.getElementById('codeView').textContent = data.generated_code || '';
                
                if (data.error) {{
                    errorPanel.textContent = data.traceback || data.error;
                    errorPanel.style.display = 'block';
                    statusText.textContent = '✗ Error: ' + data.error;
                    statusBar.className = 'status-bar error';
                    return;
                }}
                
                if (placeholder) placeholder.style.display = 'none';
                
                renderDiagram(data.diagram);
                renderEquations(data.diagram.equations);
                
                statusText.textContent = data.success ? '✓ All equations verified' : '✗ Some equations failed';
                statusBar.className = 'status-bar ' + (data.success ? 'success' : 'error');
                
            }} catch (err) {{
                statusText.textContent = '✗ Error: ' + err.message;
                statusBar.className = 'status-bar error';
            }}
        }}
        
        function renderDiagram(diagram) {{
            const container = document.getElementById('cy');
            
            if (cy) {{
                cy.destroy();
            }}
            
            cy = cytoscape({{
                container: container,
                elements: diagram.elements,
                style: [
                    {{
                        selector: 'node',
                        style: {{
                            'label': 'data(label)',
                            'text-valign': 'center',
                            'text-halign': 'center',
                            'background-color': 'data(color)',
                            'color': '#ffffff',
                            'font-size': '18px',
                            'font-family': 'Palatino Linotype, Georgia, serif',
                            'font-style': 'italic',
                            'width': '60px',
                            'height': '60px',
                            'border-width': '2px',
                            'border-color': 'data(color)',
                            'background-opacity': 0.15,
                            'text-outline-color': '#1a1a2e',
                            'text-outline-width': '3px'
                        }}
                    }},
                    {{
                        selector: 'node[?isEvolved]',
                        style: {{
                            'border-style': 'dashed',
                            'background-opacity': 0.25
                        }}
                    }},
                    {{
                        selector: 'node[?isEvent]',
                        style: {{
                            'shape': 'rectangle',
                            'width': 'label',
                            'height': 'label',
                            'padding': '10px',
                            'background-opacity': 0,
                            'border-width': 0
                        }}
                    }},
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
                            'text-outline-color': '#1a1a2e',
                            'text-outline-width': '2px'
                        }}
                    }},
                    {{
                        selector: 'edge[lineStyle="dashed"]',
                        style: {{ 'line-style': 'dashed' }}
                    }},
                    {{
                        selector: 'edge[lineStyle="dotted"]',
                        style: {{ 'line-style': 'dotted', 'width': 1.5 }}
                    }},
                    {{
                        selector: 'edge[?isInclusion]',
                        style: {{
                            'target-arrow-shape': 'triangle-tee',
                            'arrow-scale': 0.8
                        }}
                    }}
                ],
                layout: {{
                    name: 'preset',
                    positions: node => node.data('position')
                }},
                minZoom: 0.3,
                maxZoom: 3,
                wheelSensitivity: 0.3
            }});
            
            cy.fit(50);
        }}
        
        function renderEquations(equations) {{
            const container = document.getElementById('equationsInline');
            
            if (!equations || equations.length === 0) {{
                container.innerHTML = '';
                return;
            }}
            
            container.innerHTML = equations.map(eq => `
                <span class="eq-item ${{eq.verified ? 'verified' : 'failed'}}">
                    ${{eq.verified ? '✓' : '✗'}} ${{eq.description}}
                </span>
            `).join('');
        }}
        
        // Keyboard shortcut: Ctrl/Cmd + Enter to run
        document.addEventListener('keydown', (e) => {{
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {{
                e.preventDefault();
                runCode();
            }}
        }});
    </script>
</body>
</html>'''


def generate_tasks_html():
    """Redirect to IDE with Fast Smith preset."""
    return '''<!DOCTYPE html>
<html>
<head>
    <meta http-equiv="refresh" content="0; url=/editor">
    <title>Redirecting...</title>
</head>
<body>
    <p>Redirecting to <a href="/editor">Simulator IDE</a>...</p>
</body>
</html>'''


class SimulatorHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler."""
    
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == '/' or parsed.path == '':
            html = generate_tasks_html()
            self._send_html(html)
            
        elif parsed.path == '/editor':
            html = generate_editor_html()
            self._send_html(html)
            
        elif parsed.path == '/run':
            params = urllib.parse.parse_qs(parsed.query)
            task_id = params.get('task', ['info_promotion'])[0]
            
            result = run_simulation(task_id, {
                'domain_size': params.get('domain_size', ['20'])[0],
                'iterations': params.get('iterations', ['1'])[0]
            })
            self._send_json(result)
            
        else:
            self.send_error(404)
    
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == '/run_custom':
            content_length = int(self.headers['Content-Length'])
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body)
            
            result = run_custom_code(
                entities_code=data.get('entities', ''),
                init_code=data.get('init', ''),
                checks_code=data.get('checks', ''),
                domain_size=data.get('domain_size', 20)
            )
            self._send_json(result)
        else:
            self.send_error(404)
    
    def _send_html(self, html):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def _send_json(self, data):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def log_message(self, format, *args):
        pass


def main():
    PORT = 8080
    
    with socketserver.TCPServer(("", PORT), SimulatorHandler) as httpd:
        url = f"http://localhost:{PORT}/editor"
        print(f"Server started: http://localhost:{PORT}")
        print(f"  - Preset tasks: http://localhost:{PORT}/")
        print(f"  - Code editor:  http://localhost:{PORT}/editor")
        print("Press Ctrl+C to stop")
        
        webbrowser.open(url)
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped")


if __name__ == "__main__":
    main()
