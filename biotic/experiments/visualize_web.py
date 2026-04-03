"""
Biotic Web Visualization - Browser-based real-time viewer

Uses HTTP server + WebSocket for smooth, flicker-free visualization.
"""

import os
import sys
import random
import json
import asyncio
import webbrowser
from pathlib import Path
from typing import List
from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn
import threading
import time

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Load .env
env_file = Path(__file__).parent.parent.parent / ".env"
if env_file.exists():
    for line in env_file.read_text().strip().split('\n'):
        if line.strip() and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            os.environ[key.strip()] = value.strip()

from llm_client import create_llm_client
from cell import Cell, CellType, config as cell_config
from bion import Bion


class DemoLLM:
    """Mock LLM for demo mode"""

    def __init__(self):
        self.call_count = 0

    def query_with_system(self, user_prompt: str, system_prompt: str) -> str:
        self.call_count += 1

        # Generate more patches to help cells survive
        patches = []
        for i in range(random.randint(2, 5)):
            patch_types = ["knowledge", "synapse", "growth", "antibody"]
            patch_type = random.choice(patch_types)
            patches.append({
                "type": patch_type,
                "content": f"{patch_type.capitalize()} resource",
                "x": random.uniform(100, 900),
                "y": random.uniform(100, 900)
            })

        # Proper JSON without f-string formatting issues
        return json.dumps({
            "body_response": "Generating resources",
            "new_patches": patches
        })


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Handle requests in separate threads"""
    daemon = True


class VisualizationHandler(SimpleHTTPRequestHandler):
    """Serve the visualization page and API endpoints"""

    def __init__(self, *args, visualization=None, **kwargs):
        self.visualization = visualization
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(self.visualization.get_html().encode())
        elif self.path == '/api/state':
            # Return current simulation state as JSON
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            state = self.visualization.get_state()
            self.wfile.write(json.dumps(state).encode())
        elif self.path == '/api/step':
            # Advance one step and return new state
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            self.visualization.step()
            state = self.visualization.get_state()
            self.wfile.write(json.dumps(state).encode())
        elif self.path == '/api/restart':
            # Restart the simulation
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            self.visualization.restart()
            state = self.visualization.get_state()
            self.wfile.write(json.dumps(state).encode())
        else:
            super().do_GET()

    def log_message(self, format, *args):
        pass  # Suppress log messages


class WebVisualization:
    """Web-based visualization using HTML5 Canvas"""

    # Simulation parameters
    GENERATIONS = 2000  # Full evolutionary cycle
    DELAY = 0.1
    MAX_POPULATION = 80
    MUTATION_RATE_MULTIPLIER = 3.0
    BION_RESPONSE_INTERVAL = 50  # Bion responds every 50 generations (even fewer LLM calls)

    # Canvas dimensions (logical world is 1000x1000)
    WORLD_WIDTH = 1000
    WORLD_HEIGHT = 1000

    # Colors for cell types (made more distinct)
    COLORS = {
        'neuron': '#4A90E2',     # Blue
        'stem': '#50C878',       # Green
        'wbc': '#E74C3C',        # Red (attackers)
        'rbc': '#FFA500',        # Orange (transporters) - brighter orange
        'cancer': '#9B59B6',     # Purple
        'patch': '#1ABC9C',      # Cyan
        'notable': '#FFD700',    # Gold
    }

    def __init__(self, port=8080, auto_open=True):
        self.port = port
        self.auto_open = auto_open

        # Simulation
        print("[DEMO MODE] Using mock LLM")
        self.llm = DemoLLM()
        self.bion = Bion("Web Visualization", self.llm)
        self.cells: List[Cell] = []
        self.generation = 0
        self.bion_response_count = 0
        self.running = True

        # Boost mutation rates
        cell_config.mutation.point_mutation_rate *= self.MUTATION_RATE_MULTIPLIER
        cell_config.mutation.gene_duplication_rate *= self.MUTATION_RATE_MULTIPLIER
        cell_config.mutation.beneficial_mutation_bias *= self.MUTATION_RATE_MULTIPLIER

        # Spawn initial cells
        self._spawn_cells()

    def _is_cell_consuming(self, cell) -> bool:
        """Check if cell is near/consuming patches"""
        nearby_patches = self.bion.get_nearby_patches(cell.x, cell.y, 80)
        return len(nearby_patches) > 0

    def _get_attacks(self) -> List[dict]:
        """Get recent WBC attacks on cancer for visualization"""
        attacks = []
        recent_events = self.bion.get_recent_events(count=10)
        for event in recent_events:
            if event['event_type'] == 'wbc_attacked':
                # Find attacker and target positions
                attacker = None
                target = None
                for cell in self.cells:
                    if cell.alive:
                        if cell.id == event['cell_id']:
                            attacker = cell
                        elif cell.id == event.get('target_id', ''):
                            target = cell

                if attacker and target:
                    attacks.append({
                        'from': {'x': attacker.x, 'y': attacker.y},
                        'to': {'x': target.x, 'y': target.y},
                        'damage': event.get('damage', 0)
                    })
        return attacks

    def _spawn_cells(self):
        """Spawn initial population"""
        for i in range(8):
            self.cells.append(Cell(
                f"stem_{i}", CellType.STEM, self.bion,
                x=random.uniform(300, 700), y=random.uniform(300, 700)
            ))

        for i in range(10):
            self.cells.append(Cell(
                f"neuron_{i}", CellType.NEURON, self.bion,
                x=random.uniform(200, 800), y=random.uniform(200, 800)
            ))

        for i in range(4):
            self.cells.append(Cell(
                f"wbc_{i}", CellType.WBC, self.bion,
                x=random.uniform(200, 800), y=random.uniform(200, 800)
            ))

        for i in range(3):
            self.cells.append(Cell(
                f"rbc_{i}", CellType.RBC, self.bion,
                x=random.uniform(300, 700), y=random.uniform(300, 700)
            ))

        self.cells.append(Cell(
            "cancer_0", CellType.CANCER, self.bion,
            x=random.uniform(400, 600), y=random.uniform(400, 600)
        ))

    def step(self):
        """Run one simulation step"""
        if not self.running:
            return

        # Check if simulation should end
        alive_count = len([c for c in self.cells if c.alive])
        if alive_count == 0:
            self.running = False
            return

        # Run cell actions
        new_cells = []
        for cell in self.cells:
            if cell.alive:
                child = cell.live()
                if child:
                    new_cells.append(child)

        self.cells.extend(new_cells)
        self.cells = [c for c in self.cells if c.alive]

        # Cull overpopulation
        if len(self.cells) > self.MAX_POPULATION:
            # Track cell IDs before culling (using IDs for set operations)
            cells_before_cull_ids = {c.id for c in self.cells}
            self.cells = random.sample(self.cells, int(self.MAX_POPULATION * 0.7))
            cells_after_cull_ids = {c.id for c in self.cells}

            # Unregister culled cells from Bion to keep stats in sync
            culled_cell_ids = cells_before_cull_ids - cells_after_cull_ids
            for cell_id in culled_cell_ids:
                self.bion.unregister_cell(cell_id)

        # Bion responds periodically (reduced LLM usage)
        # But stop if population is too low
        if self.generation % self.BION_RESPONSE_INTERVAL == 0 and self.generation > 0 and alive_count > 3:
            self.bion.respond_to_cell_activity()
            self.bion_response_count += 1

        # Stop at max generations
        if self.generation >= self.GENERATIONS:
            self.running = False
            return

        self.generation += 1

    def restart(self):
        """Restart the simulation from scratch"""
        # Reset generation and running state
        self.generation = 0
        self.running = True
        self.bion_response_count = 0

        # Unregister all cells from Bion
        for cell in self.cells:
            self.bion.unregister_cell(cell.id)

        # Clear cells list
        self.cells.clear()

        # Clear Bion's awareness and patches
        self.bion.cells_noticed.clear()
        self.bion.cell_observations.clear()
        self.bion.activity_log.clear()  # Fixed: was self.bion.events
        self.bion.patches.clear()
        self.bion.spatial_clusters.clear()

        # Respawn initial cells
        self._spawn_cells()

    def get_state(self):
        """Get current simulation state for API"""
        # Update Bion's awareness
        self.bion.observe_all_cells()

        # Debug: log environment calculation occasionally
        if self.generation % 50 == 0:
            alive_cells = [c for c in self.cells if c.alive]
            print(f"[get_state] Gen {self.generation}: {len(alive_cells)} alive cells")

        # Gather cell data
        cells_data = []
        for cell in self.cells:
            if not cell.alive:
                continue

            # Check if notable
            obs = self.bion.find_cell_observation(cell.id)
            is_notable = False
            if obs:
                is_notable = (
                    obs.age > 80 or
                    obs.energy < 30 or
                    "fire" in obs.last_action.lower()
                )

            cells_data.append({
                'id': cell.id,
                'type': cell.cell_type.value,
                'x': cell.x,
                'y': cell.y,
                'energy': cell.energy,
                'age': cell.age,
                'notable': is_notable,
                'consuming': self._is_cell_consuming(cell),  # True if near patches
            })

        # Gather patch data
        patches_data = []
        for patch in self.bion.patches:
            patches_data.append({
                'id': patch.id,
                'type': patch.resource_type,
                'x': patch.x,
                'y': patch.y,
                'content': patch.content,
            })

        # Gather neural connections
        connections = []
        for cell in self.cells:
            if cell.cell_type == CellType.NEURON and cell.alive:
                for connected_id in cell.synaptic_connections:
                    # Find connected cell position
                    for other in self.cells:
                        if other.id == connected_id and other.alive:
                            connections.append({
                                'from': {'x': cell.x, 'y': cell.y},
                                'to': {'x': other.x, 'y': other.y}
                            })
                            break

        # Bion awareness info
        # Count stats from cells_data to match what's rendered (avoid discrepancy)
        stats = {ct: 0 for ct in ['neuron', 'stem', 'wbc', 'rbc', 'cancer']}
        for cell_data in cells_data:
            stats[cell_data['type']] = stats.get(cell_data['type'], 0) + 1

        # Calculate environment stats
        alive_cells = [c for c in self.cells if c.alive]
        total_energy = sum(c.energy for c in alive_cells)
        avg_energy = total_energy / len(alive_cells) if alive_cells else 0
        patch_count = len(self.bion.patches)
        population = len(alive_cells)

        # Calculate population health (cells with good energy vs struggling)
        healthy_cells = sum(1 for c in alive_cells if c.energy > 60)
        starving_cells = sum(1 for c in alive_cells if c.energy < 30)
        health_ratio = healthy_cells / population if population > 0 else 0

        # Debug: log environment calculation
        if self.generation == 0 or self.generation % 100 == 0:
            energies = [c.energy for c in alive_cells[:5]]  # First 5 cells
            print(f"[ENV] Gen {self.generation}: pop={population}, healthy={healthy_cells}, starving={starving_cells}")
            print(f"[ENV] Sample energies: {energies}")

        # Determine environment state based on multiple factors
        # Consider: population size, health ratio, resource availability
        env_reason = []
        if population < 5:
            env_state = "Collapse 💀"
            env_color = "#8B0000"  # Dark red
            env_reason.append(f"Only {population} cells left")
        elif population < 15:
            env_state = "Dying 🚨"
            env_color = "#E74C3C"  # Red
            env_reason.append(f"Population crashed to {population}")
        elif starving_cells > population * 0.5:
            env_state = "Starving ⚠️"
            env_color = "#FF6B6B"  # Light red
            env_reason.append(f"{starving_cells}/{population} cells starving")
        elif health_ratio > 0.7 and patch_count > 5:
            env_state = "Thriving 🌱"
            env_color = "#50C878"  # Green
            env_reason.append(f"{int(health_ratio*100)}% cells healthy")
        elif health_ratio > 0.4:
            env_state = "Stable ⚖️"
            env_color = "#4A90E2"  # Blue
            env_reason.append(f"Balanced population")
        else:
            env_state = "Struggling 📉"
            env_color = "#F39C12"  # Orange
            env_reason.append(f"Low energy resources")

        # Add energy source info
        if patch_count == 0:
            env_reason.append("No AI patches available")
        elif patch_count < 5:
            env_reason.append(f"Low patches ({patch_count})")
        else:
            env_reason.append(f"{patch_count} AI patches")

        env_reason_text = " • ".join(env_reason)

        recent_events = self.bion.get_recent_events(count=5)
        events_data = [
            {'type': e['event_type'], 'cell': e['cell_id'], 'age': e.get('age', 0)}
            for e in recent_events[-3:]
        ]

        return {
            'generation': self.generation,
            'cells': cells_data,
            'patches': patches_data,
            'connections': connections,
            'attacks': self._get_attacks(),  # Add attack data
            'stats': stats,
            'environment': {
                'state': env_state,
                'state_color': env_color,
                'reason': env_reason_text,
                'patch_count': patch_count,
                'avg_energy': round(avg_energy, 1),
                'total_energy': round(total_energy, 1),
                'population': len(alive_cells),
                'healthy_cells': healthy_cells,
                'starving_cells': starving_cells,
            },
            'bion': {
                'cells_known': len(self.bion.cells_noticed),
                'neural_networks': len(self.bion.neural_networks),
                'synapse_count': len(connections),  # Actual connections being rendered
                'events': events_data,
            }
        }

    def get_html(self):
        """Generate the HTML page for visualization"""
        return '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Biotic Visualization</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, sans-serif;
            background: #1a1a2e;
            color: #eee;
            display: flex;
            flex-direction: column;
            height: 100vh;
        }
        #container {
            display: flex;
            flex: 1;
            overflow: hidden;
        }
        #canvas-container {
            flex: 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        #legend-bar {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 15px;
            padding: 10px 20px;
            background: #0f3460;
            border-top: 1px solid #1a1a2e;
        }
        .legend-bar-item {
            display: flex;
            align-items: center;
            font-size: 0.8em;
        }
        .legend-bar-item span:first-child {
            margin-right: 4px;
        }
        canvas {
            background: #16213e;
            border-radius: 8px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
            max-width: 100%;
            max-height: 80vh;
        }
        #sidebar {
            width: 300px;
            height: 100vh;
            background: #0f3460;
            padding: 15px;
            overflow-y: auto;
            box-sizing: border-box;
        }
        h1 { font-size: 1.3em; margin-bottom: 10px; color: #e94560; }
        h2 { font-size: 0.95em; margin-top: 12px; margin-bottom: 6px; color: #533483; }
        .stat { margin: 10px 0; padding: 10px; background: #1a1a2e; border-radius: 4px; }
        .stat-row { display: flex; justify-content: space-between; align-items: center; padding: 4px 0; font-size: 0.9em; }
        .stat-label { font-size: 0.85em; color: #aaa; }
        .stat-value { font-size: 1em; font-weight: bold; color: #fff; }
        .env-health-bar {
            height: 4px;
            background: #1a1a2e;
            border-radius: 2px;
            margin-top: 8px;
            overflow: hidden;
        }
        .env-health-fill {
            height: 100%;
            transition: width 0.3s ease, background 0.3s ease;
        }
        .event { font-size: 0.8em; padding: 4px; background: #16213e; margin: 2px 0; border-radius: 3px; word-wrap: break-word; }
        .controls { margin-bottom: 15px; }
        .control-buttons { display: flex; gap: 5px; margin-bottom: 10px; }
        .control-buttons button {
            flex: 1;
            padding: 6px 10px;
            margin: 0;
            font-size: 0.9em;
        }
        .info-box {
            font-size: 0.8em;
            padding: 8px;
            background: #1a1a2e;
            border-radius: 4px;
            margin-top: 10px;
            border-left: 3px solid #1ABC9C;
        }
        button {
            width: 100%;
            padding: 10px;
            margin: 5px 0;
            background: #e94560;
            border: none;
            color: white;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1em;
        }
        button:hover { background: #d63850; }
        button:disabled { background: #666; cursor: not-allowed; }
        .speed-control { margin-top: 15px; }
        .speed-control input { width: 100%; }
    </style>
</head>
<body>
    <div id="container">
        <div id="canvas-container">
            <canvas id="canvas" width="800" height="600"></canvas>
        </div>
        <div id="sidebar">
            <h1>Biotic</h1>

            <h2>Controls</h2>
            <div class="controls">
                <div class="control-buttons">
                    <button id="play-btn" onclick="togglePlay()">Start</button>
                    <button onclick="step()">Step</button>
                    <button onclick="restart()" style="background: #533483;">Restart</button>
                </div>
                <div class="speed-control">
                    <div class="stat-label">Speed</div>
                    <input type="range" id="speed" min="1" max="20" value="10">
                </div>
            </div>

            <h2>Stats</h2>
            <div class="stat-row">
                <div class="stat-label">Gen</div>
                <div class="stat-value" id="generation">0</div>
            </div>
            <div class="stat-row">
                <span style="color: #4A90E2">★</span> <span class="stat-label">Neuron</span>
                <div class="stat-value" id="neuron-count">0</div>
            </div>
            <div class="stat-row">
                <span style="color: #50C878">●</span> <span class="stat-label">Stem</span>
                <div class="stat-value" id="stem-count">0</div>
            </div>
            <div class="stat-row">
                <span style="color: #E74C3C">■</span> <span class="stat-label">WBC</span>
                <div class="stat-value" id="wbc-count">0</div>
            </div>
            <div class="stat-row">
                <span style="color: #FFA500">◎</span> <span class="stat-label">RBC</span>
                <div class="stat-value" id="rbc-count">0</div>
            </div>
            <div class="stat-row">
                <span style="color: #9B59B6">✕</span> <span class="stat-label">Cancer</span>
                <div class="stat-value" id="cancer-count">0</div>
            </div>

            <h2>Environment</h2>
            <div class="stat-row">
                <span class="stat-label">State</span>
                <div class="stat-value" id="env-state">—</div>
            </div>
            <div class="stat-row">
                <span class="stat-label">Why</span>
                <div class="stat-value" id="env-reason" style="font-size: 0.85em; text-align: right;">Waiting...</div>
            </div>
            <div class="env-health-bar">
                <div class="env-health-fill" id="env-health-fill" style="width: 0%; background: #666;"></div>
            </div>
            <div class="stat-row">
                <span class="stat-label">Resources</span>
                <div class="stat-value" id="patch-count">0</div>
            </div>
            <div class="stat-row">
                <span class="stat-label">Avg Energy</span>
                <div class="stat-value" id="avg-energy">0</div>
            </div>
            <div class="stat-row">
                <span class="stat-label">Healthy/Starving</span>
                <div class="stat-value"><span id="healthy-cells">0</span>/<span id="starving-cells">0</span></div>
            </div>

            <h2>Bion</h2>
            <div class="stat-row">
                <span class="stat-label">Cells</span>
                <div class="stat-value" id="cells-known">0</div>
            </div>
            <div class="stat-row">
                <span class="stat-label">Networks</span>
                <div class="stat-value" id="neural-networks">0</div>
            </div>
            <div class="stat-row">
                <span class="stat-label">Synapses</span>
                <div class="stat-value" id="synapse-count">0</div>
            </div>

            <h2>Events</h2>
            <div id="events"></div>

            <div class="info-box">
                <div style="margin-bottom: 5px;"><strong>⚡ Energy Flow:</strong></div>
                <div style="color: #aaa; font-size: 0.9em;">
                    • AI generates patches<br>
                    • Cells (cyan ring) consume patches<br>
                    • Energy used for: movement, division, attacks<br>
                    • Low energy = starvation, death
                </div>
            </div>
        </div>
    </div>

    <div id="legend-bar">
        <div class="legend-bar-item"><span style="color: #4A90E2">★</span> Neurons</div>
        <div class="legend-bar-item"><span style="color: #50C878">●</span> Stem Cells</div>
        <div class="legend-bar-item"><span style="color: #E74C3C">■</span> WBCs (attack cancer)</div>
        <div class="legend-bar-item"><span style="color: #FFA500">◎</span> RBCs (transport)</div>
        <div class="legend-bar-item"><span style="color: #9B59B6">✕</span> Cancer</div>
        <div class="legend-bar-item"><span style="color: #1ABC9C">○</span> Consuming patches</div>
        <div class="legend-bar-item"><span style="color: #FFD700">✦</span> Notable cells</div>
        <div class="legend-bar-item"><span style="color: #666">—</span> Synapses</div>
        <div class="legend-bar-item"><span style="color: #FF4444">⚡</span> WBC attacking</div>
    </div>

    <script>
        const canvas = document.getElementById('canvas');
        const ctx = canvas.getContext('2d');

        // Scale canvas for retina displays
        const dpr = window.devicePixelRatio || 1;
        canvas.width = 800 * dpr;
        canvas.height = 600 * dpr;
        canvas.style.width = '800px';
        canvas.style.height = '600px';
        ctx.scale(dpr, dpr);

        const WORLD_WIDTH = 1000;
        const WORLD_HEIGHT = 1000;

        const COLORS = {
            neuron: '#4A90E2',
            stem: '#50C878',
            wbc: '#E74C3C',       // Red (attackers)
            rbc: '#FFA500',       // Orange (transporters) - brighter orange
            cancer: '#9B59B6',
            patch: '#1ABC9C',
            notable: '#FFD700',
        };

        // Debug mode - set to true for development, false for production
        const DEBUG = false;

        let state = null;
        let playing = false;  // Don't auto-start - wait for user to click Start
        let started = false;  // Track if simulation has been started
        let speed = 10;
        let gameLoopTimeout = null;  // Track the timeout

        function worldToCanvas(x, y) {
            return {
                x: (x / WORLD_WIDTH) * 800,
                y: (y / WORLD_HEIGHT) * 600
            };
        }

        function drawCell(cell) {
            const pos = worldToCanvas(cell.x, cell.y);
            const color = COLORS[cell.type];
            const radius = cell.notable ? 8 : 5;

            // Get symbol for cell type
            const symbols = {
                'neuron': '★',
                'stem': '●',
                'wbc': '■',
                'rbc': '◎',
                'cancer': '✕'
            };
            const symbol = symbols[cell.type] || '●';

            // Draw colored circle background
            ctx.beginPath();
            ctx.arc(pos.x, pos.y, radius, 0, Math.PI * 2);
            ctx.fillStyle = color;
            ctx.fill();

            // Draw symbol on top
            ctx.fillStyle = cell.type === 'cancer' ? '#16213e' : '#fff';
            ctx.font = `${radius * 1.2}px Arial`;
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(symbol, pos.x, pos.y);

            // Notable glow
            if (cell.notable) {
                ctx.strokeStyle = COLORS.notable;
                ctx.lineWidth = 2;
                ctx.beginPath();
                ctx.arc(pos.x, pos.y, radius + 2, 0, Math.PI * 2);
                ctx.stroke();
            }

            // Consuming indicator (cell is near/using patches)
            if (cell.consuming) {
                ctx.strokeStyle = COLORS.patch;
                ctx.lineWidth = 2;
                ctx.beginPath();
                ctx.arc(pos.x, pos.y, radius + 4, 0, Math.PI * 2);
                ctx.stroke();
            }
        }

        function drawConnection(conn) {
            const from = worldToCanvas(conn.from.x, conn.from.y);
            const to = worldToCanvas(conn.to.x, conn.to.y);

            ctx.beginPath();
            ctx.moveTo(from.x, from.y);
            ctx.lineTo(to.x, to.y);
            ctx.strokeStyle = 'rgba(74, 144, 226, 0.6)';  // Made more visible
            ctx.lineWidth = 2;  // Thicker lines
            ctx.stroke();
        }

        function drawAttack(attack) {
            const from = worldToCanvas(attack.from.x, attack.from.y);
            const to = worldToCanvas(attack.to.x, attack.to.y);

            // Draw attack line (bright red, animated look)
            ctx.beginPath();
            ctx.moveTo(from.x, from.y);
            ctx.lineTo(to.x, to.y);
            ctx.strokeStyle = '#FF4444';
            ctx.lineWidth = 3;
            ctx.stroke();

            // Draw damage indicator
            ctx.fillStyle = '#FF4444';
            ctx.font = 'bold 12px Arial';
            ctx.textAlign = 'center';
            ctx.fillText(`-${Math.round(attack.damage)}`, (from.x + to.x) / 2, (from.y + to.y) / 2);
        }

        function render() {
            if (!state) return;

            // Clear canvas
            ctx.fillStyle = '#16213e';
            ctx.fillRect(0, 0, 800, 600);

            // Draw connections first (behind cells)
            if (state.connections && state.connections.length > 0) {
                state.connections.forEach(drawConnection);
            }

            // Draw WBC attacks on cancer (bright red lines)
            if (state.attacks && state.attacks.length > 0) {
                state.attacks.forEach(drawAttack);
            }

            // Patches now shown as cyan rings on consuming cells
            // state.patches.forEach(drawPatch);  // No longer drawing patches as triangles

            // Draw cells
            state.cells.forEach(drawCell);

            // Update stats
            document.getElementById('generation').textContent = state.generation;
            document.getElementById('neuron-count').textContent = state.stats.neuron || 0;
            document.getElementById('stem-count').textContent = state.stats.stem || 0;
            document.getElementById('wbc-count').textContent = state.stats.wbc || 0;
            document.getElementById('rbc-count').textContent = state.stats.rbc || 0;
            document.getElementById('cancer-count').textContent = state.stats.cancer || 0;
            document.getElementById('cells-known').textContent = state.bion.cells_known;
            document.getElementById('neural-networks').textContent = state.bion.neural_networks;
            document.getElementById('synapse-count').textContent = state.bion.synapse_count || 0;

            // Update environment stats
            if (state && state.environment) {
                const envState = document.getElementById('env-state');
                if (envState) {
                    envState.textContent = state.environment.state;
                    envState.style.color = state.environment.state_color;
                }

                // Update reason
                const envReason = document.getElementById('env-reason');
                if (envReason) {
                    envReason.textContent = state.environment.reason;
                    envReason.style.color = state.environment.state_color;
                }

                // Update health bar
                const healthPercent = Math.min(100, (state.environment.avg_energy / 100) * 100);
                const healthFill = document.getElementById('env-health-fill');
                healthFill.style.width = healthPercent + '%';
                healthFill.style.background = state.environment.state_color;

                document.getElementById('patch-count').textContent = state.environment.patch_count;
                document.getElementById('avg-energy').textContent = state.environment.avg_energy;
                document.getElementById('total-energy').textContent = state.environment.total_energy;

                // Update healthy/starving counts
                const healthyEl = document.getElementById('healthy-cells');
                const starvingEl = document.getElementById('starving-cells');
                if (healthyEl && starvingEl) {
                    healthyEl.textContent = state.environment.healthy_cells ?? 0;
                    starvingEl.textContent = state.environment.starving_cells ?? 0;
                } else {
                    console.error('Healthy/Starving elements not found!');
                }
            } else {
                console.warn('No environment data in state:', state);
            }

            // Update events
            const eventsDiv = document.getElementById('events');
            if (state.bion && state.bion.events && state.bion.events.length > 0) {
                eventsDiv.innerHTML = state.bion.events.map(e => {
                    const eventText = e.type.replace(/_/g, ' ');
                    const ageText = e.age !== undefined ? ` (age ${e.age})` : '';
                    return `<div class="event">${eventText}: ${e.cell}${ageText}</div>`;
                }).join('');
            } else {
                eventsDiv.innerHTML = '<div class="event" style="color: #666;">No recent events</div>';
            }

            // Check for extinction
            const totalCells = state.cells.length;
            const maxGenerations = 2000;  // Match Python GENERATIONS
            if (totalCells === 0 || state.generation >= maxGenerations) {
                // Draw extinction overlay
                ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
                ctx.fillRect(100, 200, 600, 150);

                // Extinction message
                ctx.fillStyle = '#fff';
                ctx.font = 'bold 28px Arial';
                ctx.textAlign = 'center';
                if (totalCells === 0) {
                    ctx.fillText('EXTINCTION - All cells have died', 400, 260);
                } else {
                    ctx.fillText('SIMULATION COMPLETE', 400, 260);
                }
                ctx.font = '18px Arial';
                ctx.fillText(`Final Generation: ${state.generation}`, 400, 300);

                // Stop auto-play
                if (playing) {
                    playing = false;
                    document.getElementById('play-btn').textContent = 'Play';
                }
            }
        }

        async function fetchState() {
            try {
                const response = await fetch('/api/state');
                state = await response.json();
                render();
            } catch (e) {
                console.error('Failed to fetch state:', e);
            }
        }

        async function step() {
            try {
                const response = await fetch('/api/step');
                state = await response.json();
                render();
            } catch (e) {
                console.error('Failed to step:', e);
            }
        }

        function togglePlay() {
            if (!started) {
                // First click - start the simulation
                started = true;
                playing = true;
                document.getElementById('play-btn').textContent = 'Pause';
                fetchState().then(() => {
                    if (DEBUG) console.log('=== SIMULATION STARTED ===');
                    gameLoop();
                });
            } else {
                // Toggle between play and pause
                playing = !playing;
                document.getElementById('play-btn').textContent = playing ? 'Pause' : 'Play';
            }
        }

        async function restart() {
            // Reset by calling the restart API
            try {
                const response = await fetch('/api/restart');
                state = await response.json();
                simulationEnded = false;  // Reset ended flag
                started = false;
                playing = false;
                document.getElementById('play-btn').textContent = 'Start';
                render();
                if (DEBUG) console.log('=== SIMULATION RESTARTED ===');
            } catch (e) {
                console.error('Failed to restart:', e);
            }
        }

        document.getElementById('speed').addEventListener('input', (e) => {
            speed = parseInt(e.target.value);
        });

        let simulationEnded = false;

        async function gameLoop() {
            if (DEBUG) console.log('Game loop tick, playing =', playing, 'simulationEnded =', simulationEnded);

            if (simulationEnded) {
                if (DEBUG) console.log('Game loop: simulation ended, stopping');
                return;  // Stop the loop if simulation has ended
            }

            try {
                if (playing) {
                    if (DEBUG) console.log('Game loop: stepping...');
                    const response = await fetch('/api/step');
                    if (!response.ok) {
                        throw new Error('Step response not ok: ' + response.status);
                    }
                    state = await response.json();
                    if (DEBUG) console.log('Game loop: step completed, gen =', state.generation, 'cells =', state.cells.length);
                    render();

                    // Check if simulation ended
                    if (state.cells.length === 0 || state.generation >= 2000) {
                        simulationEnded = true;
                        playing = false;
                        document.getElementById('play-btn').textContent = 'Play';
                        if (DEBUG) console.log('Game loop: simulation finished');
                        return;  // Stop loop, don't schedule next tick
                    }
                } else {
                    // Just fetch state when paused
                    const response = await fetch('/api/state');
                    state = await response.json();
                    render();
                }
            } catch (e) {
                console.error('Game loop error:', e);
            }

            // Always schedule next loop iteration (unless explicitly returned above)
            const delay = 1000 / (speed * 2);
            if (DEBUG) console.log('Game loop: scheduling next tick in', delay.toFixed(0), 'ms');
            gameLoopTimeout = setTimeout(() => gameLoop(), delay);
        }

        // Start
        fetchState().then(() => {
            if (DEBUG) {
                console.log('=== INITIAL STATE LOADED ===');
                console.log('State:', state);
                console.log('Environment:', state.environment);
                console.log('Healthy cells:', state.environment?.healthy_cells, 'Starving:', state.environment?.starving_cells);
                console.log('========================');
            }
            gameLoop();
        }).catch(err => {
            console.error('Failed to load initial state:', err);
        });
    </script>
</body>
</html>'''

    def run(self):
        """Start the web server and open browser"""
        # Create handler with visualization reference
        def handler_factory(*args, **kwargs):
            return VisualizationHandler(*args, visualization=self, **kwargs)

        server = ThreadedHTTPServer(('localhost', self.port), handler_factory)
        server_thread = threading.Thread(target=server.serve_forever)
        server_thread.daemon = True
        server_thread.start()

        url = f'http://localhost:{self.port}'
        print(f"\n{'='*60}")
        print("BIOTIC WEB VISUALIZATION")
        print('='*60)
        print(f"Running at: {url}")
        print(f"Generations: {self.GENERATIONS}")
        print(f"Mutation rate: {self.MUTATION_RATE_MULTIPLIER}x")
        print(f"Max population: {self.MAX_POPULATION}")
        print(f"Bion responds: Every {self.BION_RESPONSE_INTERVAL} generations")
        print()
        print("Open your browser to the URL above!")
        print("Press Ctrl+C to stop\n")

        if self.auto_open:
            time.sleep(1)
            webbrowser.open(url)

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nStopping visualization...")
            self.running = False
            server.shutdown()


def main():
    """Run the web visualization"""
    viz = WebVisualization(port=8080, auto_open=True)
    viz.run()


if __name__ == "__main__":
    main()
