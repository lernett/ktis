"""
Web interface for the simulator.

Launch:
    python webapp.py
    
Opens http://localhost:8080
"""
import json
import http.server
import socketserver
import webbrowser
import urllib.parse
from io import StringIO
import sys

from tasks import TASKS, get_task


def run_simulation(task_id: str, params: dict) -> dict:
    """Run simulation and return diagram data."""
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


def generate_html():
    """Generate HTML page."""
    
    task_options = '\n'.join([
        f'<option value="{tid}">{t["name"]}</option>'
        for tid, t in TASKS.items()
    ])
    
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Simulator</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.28.1/cytoscape.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            min-height: 100vh;
            color: #e8e8e8;
        }}
        
        .header {{
            background: rgba(0,0,0,0.3);
            padding: 20px 40px;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        
        .header h1 {{
            font-size: 24px;
            font-weight: 300;
            letter-spacing: 2px;
        }}
        
        .main {{
            display: flex;
            height: calc(100vh - 80px);
        }}
        
        .sidebar {{
            width: 320px;
            background: rgba(0,0,0,0.2);
            padding: 30px;
            border-right: 1px solid rgba(255,255,255,0.1);
            overflow-y: auto;
        }}
        
        .form-group {{
            margin-bottom: 25px;
        }}
        
        .form-group label {{
            display: block;
            margin-bottom: 8px;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #aaa;
        }}
        
        .form-group select,
        .form-group input {{
            width: 100%;
            padding: 12px 15px;
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 8px;
            color: #fff;
            font-size: 14px;
            transition: all 0.3s;
        }}
        
        .form-group select:focus,
        .form-group input:focus {{
            outline: none;
            border-color: #4da6ff;
            background: rgba(255,255,255,0.1);
        }}
        
        .form-group select option {{
            background: #1a1a2e;
        }}
        
        .btn {{
            width: 100%;
            padding: 15px;
            background: linear-gradient(135deg, #4da6ff, #3d8bd9);
            border: none;
            border-radius: 8px;
            color: #fff;
            font-size: 14px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            cursor: pointer;
            transition: all 0.3s;
        }}
        
        .btn:hover {{
            background: linear-gradient(135deg, #5db3ff, #4da6ff);
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(77, 166, 255, 0.3);
        }}
        
        .btn:disabled {{
            background: #555;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }}
        
        .equations {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid rgba(255,255,255,0.1);
        }}
        
        .equations h3 {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #aaa;
            margin-bottom: 15px;
        }}
        
        .equation {{
            padding: 10px 15px;
            background: rgba(255,255,255,0.05);
            border-radius: 6px;
            margin-bottom: 8px;
            font-family: 'Palatino Linotype', Georgia, serif;
            font-style: italic;
            font-size: 13px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .equation .status {{
            font-style: normal;
            font-size: 16px;
        }}
        
        .equation.verified {{ border-left: 3px solid #4caf50; }}
        .equation.failed {{ border-left: 3px solid #f44336; }}
        
        .content {{
            flex: 1;
            display: flex;
            flex-direction: column;
        }}
        
        #cy {{
            flex: 1;
            background: transparent;
        }}
        
        .status-bar {{
            padding: 15px 30px;
            background: rgba(0,0,0,0.2);
            border-top: 1px solid rgba(255,255,255,0.1);
            font-size: 13px;
            color: #aaa;
        }}
        
        .status-bar.success {{ color: #4caf50; }}
        .status-bar.error {{ color: #f44336; }}
        
        .placeholder {{
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #555;
            font-size: 18px;
        }}
        
        .loading {{
            display: none;
            text-align: center;
            padding: 20px;
            color: #4da6ff;
        }}
        
        .loading.active {{ display: block; }}
        
        @keyframes spin {{
            to {{ transform: rotate(360deg); }}
        }}
        
        .spinner {{
            width: 30px;
            height: 30px;
            border: 3px solid rgba(77, 166, 255, 0.2);
            border-top-color: #4da6ff;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 10px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1></h1>
    </div>
    
    <div class="main">
        <div class="sidebar">
            <div class="form-group">
                <label>Task</label>
                <select id="taskSelect">
                    {task_options}
                </select>
            </div>
            
            <div class="form-group">
                <label>Domain Size</label>
                <input type="number" id="domainSize" value="20" min="5" max="100">
            </div>
            
            <div class="form-group">
                <label>Iterations</label>
                <input type="number" id="iterations" value="1" min="1" max="10">
            </div>
            
            <button class="btn" id="runBtn" onclick="runSimulation()">
                Run Simulation
            </button>
            
            <div class="loading" id="loading">
                <div class="spinner"></div>
                Running...
            </div>
            
            <div class="equations" id="equationsPanel" style="display: none;">
                <h3>Equations</h3>
                <div id="equationsList"></div>
            </div>
        </div>
        
        <div class="content">
            <div id="cy">
                <div class="placeholder" id="placeholder">
                    Select parameters and click "Run Simulation"
                </div>
            </div>
            <div class="status-bar" id="statusBar">
                Ready
            </div>
        </div>
    </div>
    
    <script>
        let cy = null;
        
        async function runSimulation() {{
            const taskId = document.getElementById('taskSelect').value;
            const domainSize = document.getElementById('domainSize').value;
            const iterations = document.getElementById('iterations').value;
            
            const btn = document.getElementById('runBtn');
            const loading = document.getElementById('loading');
            const statusBar = document.getElementById('statusBar');
            const placeholder = document.getElementById('placeholder');
            
            btn.disabled = true;
            loading.classList.add('active');
            statusBar.textContent = 'Running...';
            statusBar.className = 'status-bar';
            
            try {{
                const params = new URLSearchParams({{
                    task: taskId,
                    domain_size: domainSize,
                    iterations: iterations
                }});
                
                const response = await fetch('/run?' + params.toString());
                const data = await response.json();
                
                if (data.error) {{
                    throw new Error(data.error);
                }}
                
                if (placeholder) placeholder.style.display = 'none';
                renderDiagram(data.diagram);
                renderEquations(data.diagram.equations);
                
                statusBar.textContent = data.success 
                    ? `✓ ${{data.task_name}} — all equations verified`
                    : `✗ ${{data.task_name}} — some equations failed`;
                statusBar.className = 'status-bar ' + (data.success ? 'success' : 'error');
                
            }} catch (err) {{
                statusBar.textContent = '✗ Error: ' + err.message;
                statusBar.className = 'status-bar error';
            }} finally {{
                btn.disabled = false;
                loading.classList.remove('active');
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
                            'border-width': 0,
                            'font-style': 'italic',
                            'font-weight': 'normal'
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
            const panel = document.getElementById('equationsPanel');
            const list = document.getElementById('equationsList');
            
            if (!equations || equations.length === 0) {{
                panel.style.display = 'none';
                return;
            }}
            
            panel.style.display = 'block';
            list.innerHTML = equations.map(eq => `
                <div class="equation ${{eq.verified ? 'verified' : 'failed'}}">
                    <span class="status">${{eq.verified ? '✓' : '✗'}}</span>
                    <span>${{eq.description}}</span>
                </div>
            `).join('');
        }}
    </script>
</body>
</html>'''


class SimulatorHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler."""
    
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == '/' or parsed.path == '':
            html = generate_html()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
            
        elif parsed.path == '/run':
            params = urllib.parse.parse_qs(parsed.query)
            task_id = params.get('task', ['info_promotion'])[0]
            
            result = run_simulation(task_id, {
                'domain_size': params.get('domain_size', ['20'])[0],
                'iterations': params.get('iterations', ['1'])[0]
            })
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))
            
        else:
            self.send_error(404)
    
    def log_message(self, format, *args):
        pass


def main():
    PORT = 8080
    
    with socketserver.TCPServer(("", PORT), SimulatorHandler) as httpd:
        url = f"http://localhost:{PORT}"
        print(f"Server started: {url}")
        print("Press Ctrl+C to stop")
        
        webbrowser.open(url)
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped")


if __name__ == "__main__":
    main()
