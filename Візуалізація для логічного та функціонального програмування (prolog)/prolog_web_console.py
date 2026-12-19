import os
import re
import math
import tempfile
import webbrowser
from flask import Flask, request, jsonify, render_template_string
from swiplserver import PrologMQI

# Додаємо ваш індивідуальний шлях до SWI-Prolog у змінні оточення скрипта
os.environ["PATH"] += os.pathsep + r"C:\Users\TSS\swipl\bin" + os.pathsep + r"D:\swipl\bin"

app = Flask(__name__)

HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Prolog Web Console</title>
    <!-- Tailwind CSS CDN для гарного стильного інтерфейсу -->
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        code, textarea, input, pre { font-family: 'Courier New', Courier, monospace; }

        /* === Візуалізація Судоку та шахових задач === */
        .viz-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 0.75rem;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.08);
        }
        .viz-btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 0.25rem;
            padding: 0.4rem 0.75rem;
            border-radius: 0.5rem;
            font-size: 0.85rem;
            font-weight: 600;
            border: 1px solid #d1d5db;
            background: #f9fafb;
            color: #374151;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .viz-btn:hover:not(:disabled) {
            background: #eef2ff;
            border-color: #6366f1;
            color: #4338ca;
        }
        .viz-btn:disabled {
            opacity: 0.45;
            cursor: not-allowed;
        }
        .viz-btn-primary {
            background: #4f46e5;
            border-color: #4f46e5;
            color: #ffffff;
        }
        .viz-btn-primary:hover:not(:disabled) {
            background: #4338ca;
            color: #ffffff;
        }

        /* Шахова дошка */
        .chess-board-shell {
            position: relative;
            width: 100%;
            max-width: 480px;
            margin: 0 auto;
            user-select: none;
        }
        .chess-board-wrap {
            position: relative;
            width: 100%;
            border: 3px solid #312e81;
            border-radius: 0.5rem;
            overflow: hidden;
            box-shadow: 0 10px 25px -5px rgba(49, 46, 129, 0.2);
            background: #312e81;
        }
        .chess-grid {
            display: grid;
            width: 100%;
            position: relative;
        }
        .chess-sq {
            position: relative;
            aspect-ratio: 1 / 1;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: background-color 0.2s ease, box-shadow 0.2s ease;
            cursor: pointer;
        }
        .chess-sq.light { background-color: #f3e8d2; }
        .chess-sq.dark  { background-color: #b58863; }
        .chess-sq.obstacle {
            background: repeating-linear-gradient(45deg, #374151, #374151 6px, #1f2937 6px, #1f2937 12px);
        }
        .chess-sq.attacked {
            box-shadow: inset 0 0 0 999px rgba(99, 102, 241, 0.26);
        }
        .chess-sq.legal-move::after {
            content: '';
            width: 28%;
            height: 28%;
            border-radius: 9999px;
            background: rgba(16, 185, 129, 0.72);
            box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.25);
            position: absolute;
            z-index: 2;
        }
        .chess-sq.visited {
            box-shadow: inset 0 0 0 999px rgba(16, 185, 129, 0.22);
        }
        .chess-sq.active-sq {
            box-shadow: inset 0 0 0 3px #4f46e5, inset 0 0 0 999px rgba(99, 102, 241, 0.22);
        }
        .chess-sq.conflict-sq {
            box-shadow: inset 0 0 0 3px #dc2626, inset 0 0 0 999px rgba(239, 68, 68, 0.42);
        }
        .chess-sq.backtrack-sq {
            box-shadow: inset 0 0 0 3px #d97706, inset 0 0 0 999px rgba(245, 158, 11, 0.35);
        }
        .chess-sq.selected-sq {
            box-shadow: inset 0 0 0 3px #10b981, inset 0 0 0 999px rgba(16, 185, 129, 0.25);
        }
        .chess-coord-r {
            position: absolute;
            top: 2px;
            left: 3px;
            font-size: 10px;
            font-weight: 700;
            opacity: 0.65;
            pointer-events: none;
            line-height: 1;
        }
        .chess-coord-c {
            position: absolute;
            bottom: 2px;
            right: 3px;
            font-size: 10px;
            font-weight: 700;
            opacity: 0.65;
            pointer-events: none;
            line-height: 1;
        }
        .chess-sq.light .chess-coord-r, .chess-sq.light .chess-coord-c { color: #7c5838; }
        .chess-sq.dark .chess-coord-r, .chess-sq.dark .chess-coord-c { color: #f3e8d2; }
        .chess-step-badge {
            position: absolute;
            top: 3px;
            right: 3px;
            min-width: 18px;
            height: 18px;
            padding: 0 3px;
            border-radius: 9999px;
            background: rgba(30, 41, 59, 0.85);
            color: #fff;
            font-size: 10px;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 3;
            pointer-events: none;
        }
        .chess-overlay-svg {
            position: absolute;
            inset: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 4;
        }
        .chess-pieces-layer {
            position: absolute;
            inset: 0;
            pointer-events: none;
            z-index: 5;
        }
        .chess-piece-actor {
            position: absolute;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: left 0.32s cubic-bezier(0.22, 1, 0.36, 1),
                        top 0.32s cubic-bezier(0.22, 1, 0.36, 1),
                        transform 0.2s ease, opacity 0.2s ease;
            pointer-events: none;
            filter: drop-shadow(0 2px 3px rgba(0, 0, 0, 0.45));
        }
        .chess-piece-glyph {
            line-height: 1;
            font-weight: 700;
            color: #1e1b4b;
            text-shadow: 0 0 3px rgba(255, 255, 255, 0.92), 0 1px 2px rgba(0, 0, 0, 0.35);
        }
        .chess-piece-actor.conflict .chess-piece-glyph {
            color: #dc2626;
            transform: scale(1.12);
        }

        /* Дошка Судоку */
        .sudoku-grid {
            display: grid;
            width: 100%;
            max-width: 470px;
            margin: 0 auto;
            border: 3px solid #312e81;
            border-radius: 0.4rem;
            overflow: hidden;
            background: #ffffff;
            box-shadow: 0 10px 25px -5px rgba(49, 46, 129, 0.16);
            user-select: none;
        }
        .sudoku-cell {
            position: relative;
            aspect-ratio: 1 / 1;
            display: flex;
            align-items: center;
            justify-content: center;
            border-right: 1px solid #cbd5e1;
            border-bottom: 1px solid #cbd5e1;
            transition: background-color 0.2s ease, box-shadow 0.2s ease;
        }
        .sudoku-cell.box-right { border-right: 2.5px solid #312e81; }
        .sudoku-cell.box-bottom { border-bottom: 2.5px solid #312e81; }
        .sudoku-cell.last-col { border-right: none; }
        .sudoku-cell.last-row { border-bottom: none; }
        .sudoku-cell.given { background: #f1f5f9; color: #0f172a; font-weight: 800; }
        .sudoku-cell.deduced { background: #ecfdf5; color: #047857; font-weight: 700; }
        .sudoku-cell.assigned { background: #eef2ff; color: #4338ca; font-weight: 700; }
        .sudoku-cell.peer-hl { background: #f5f3ff; }
        .sudoku-cell.changed-dom { background: #fefce8; }
        .sudoku-cell.active-cell {
            background: #e0e7ff !important;
            box-shadow: inset 0 0 0 2.5px #4f46e5;
        }
        .sudoku-cell.backtrack-cell {
            background: #fef3c7 !important;
            box-shadow: inset 0 0 0 2.5px #d97706;
        }
        .sudoku-cell.conflict-cell {
            background: #fee2e2 !important;
            box-shadow: inset 0 0 0 2.5px #dc2626;
        }
        .sudoku-val {
            font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
            line-height: 1;
        }
        .sudoku-cands {
            display: grid;
            width: 92%;
            height: 92%;
            align-items: center;
            justify-items: center;
            font-size: 9px;
            line-height: 1;
            color: #64748b;
            font-family: 'Courier New', Courier, monospace;
            font-weight: 600;
        }
        .sudoku-cand-gone {
            color: #ef4444;
            text-decoration: line-through;
            opacity: 0.7;
        }

        /* Стрічка процесів */
        .viz-log-item {
            padding: 0.45rem 0.65rem;
            border-radius: 0.45rem;
            border: 1px solid #e5e7eb;
            background: #f9fafb;
            font-size: 0.8rem;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .viz-log-item:hover { border-color: #818cf8; background: #eef2ff; }
        .viz-log-item.active {
            border-color: #4f46e5;
            background: #e0e7ff;
            box-shadow: 0 0 0 1px #4f46e5;
        }
    </style>
</head>
<body class="bg-gray-100 min-h-screen text-gray-800">
    <div class="container mx-auto px-4 py-6 max-w-[1440px]">
        <header class="mb-5 text-center">
            <h1 class="text-2xl font-bold text-indigo-700 flex items-center justify-center gap-2">
                🧩 Prolog Interactive Web Console
            </h1>
            <p class="text-sm text-gray-600 mt-1">Аналог Jupyter Notebook для Prolog на базі Python (Flask + swiplserver)</p>
        </header>

        <!-- Єдиний робочий простір: Код + Візуалізація + Результат в одному місці -->
        <div class="bg-white p-5 rounded-xl shadow-md border border-gray-200 grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
            <!-- Ліва колонка: Код та запит -->
            <div class="lg:col-span-4 flex flex-col lg:border-r lg:border-gray-200 lg:pr-5">
                <h2 class="text-lg font-semibold mb-3 text-gray-700 border-b pb-2">📝 Редактор бази знань</h2>

                <div class="mb-3 flex-grow flex flex-col">
                    <label class="block text-sm font-medium text-gray-600 mb-1.5">Правила та факти Prolog:</label>
                    <textarea id="rules" class="w-full flex-grow min-h-[280px] p-3 bg-gray-50 border border-gray-300 rounded font-mono text-sm focus:ring-2 focus:ring-indigo-500 focus:outline-none" placeholder="% Введіть правила та факти Prolog сюди..."></textarea>
                </div>

                <div class="mb-4">
                    <label class="block text-sm font-medium text-gray-600 mb-1.5">Логічний запит (Query):</label>
                    <input type="text" id="query" class="w-full p-2.5 bg-gray-50 border border-gray-300 rounded font-mono text-sm font-bold text-indigo-900 focus:ring-2 focus:ring-indigo-500 focus:outline-none" placeholder="Введіть логічний запит...">
                </div>

                <button id="run-btn" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-semibold py-2.5 px-5 rounded-lg shadow-md transition duration-200 flex items-center justify-center gap-2">
                    ▶️ Виконати запит
                </button>
            </div>

            <!-- Центральна колонка: Візуалізація -->
            <div class="lg:col-span-4 flex flex-col lg:border-r lg:border-gray-200 lg:pr-5">
                <div class="flex items-center justify-between gap-2 mb-3 border-b pb-2">
                    <h2 id="viz-title" class="text-lg font-semibold text-gray-700 truncate">🎨 Візуалізація</h2>
                    <span id="viz-source-badge" class="hidden text-[11px] font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 truncate"></span>
                </div>

                <div id="viz-placeholder" class="flex-grow bg-gray-50 border border-gray-200 rounded-lg p-4 flex items-center justify-center min-h-[340px]">
                    <p class="text-gray-500 italic text-center text-sm">Тут з'явиться візуалізація Судоку або шахової дошки після виконання запиту...</p>
                </div>

                <div id="viz-section" class="hidden flex-grow flex flex-col items-center justify-start gap-3">
                    <div id="viz-note" class="hidden w-full text-xs bg-amber-50 border-l-4 border-amber-400 text-amber-800 px-2.5 py-1.5 rounded"></div>
                    <div id="viz-board-host" class="w-full max-w-[390px]"></div>
                    <div id="viz-current-step-card" class="w-full bg-indigo-50 border border-indigo-200 rounded-lg p-3">
                        <div class="flex items-center justify-between gap-2">
                            <span id="viz-step-badge" class="text-[11px] font-bold uppercase tracking-wide px-2 py-0.5 rounded bg-indigo-600 text-white">Процес</span>
                            <span id="viz-step-code" class="text-[11px] font-mono bg-white text-indigo-900 px-1.5 py-0.5 rounded border border-indigo-200 truncate max-w-[65%]"></span>
                        </div>
                        <p id="viz-step-title" class="font-bold text-gray-800 mt-1 text-xs"></p>
                        <p id="viz-step-detail" class="text-xs text-gray-700 mt-0.5 leading-snug"></p>
                    </div>
                </div>
            </div>

            <!-- Права колонка: Результати -->
            <div class="lg:col-span-4 flex flex-col">
                <h2 class="text-lg font-semibold mb-3 text-gray-700 border-b pb-2">📊 Результати обчислень</h2>
                <div id="results-container" class="flex-grow bg-gray-50 border border-gray-200 rounded-lg p-4 min-h-[340px] max-h-[520px] overflow-auto">
                    <p class="text-gray-500 italic text-center mt-12 text-sm">Тут з'являться результати логічного виведення...</p>
                </div>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('run-btn').addEventListener('click', async () => {
            const rules = document.getElementById('rules').value;
            const query = document.getElementById('query').value;
            const resultsContainer = document.getElementById('results-container');

            if (!query.trim()) {
                alert('Будь ласка, введіть запит!');
                return;
            }

            resultsContainer.innerHTML = `
                <div class="flex flex-col items-center justify-center h-full mt-12">
                    <div class="animate-spin rounded-full h-10 w-10 border-b-2 border-indigo-600"></div>
                    <span class="ml-3 mt-4 text-gray-600 font-medium">SWI-Prolog обчислює рішення...</span>
                </div>
            `;

            try {
                const response = await fetch('/query', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ rules, query })
                });
                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || 'Невідома помилка під час виконання');
                }

                renderResults(data.result);
                renderVisualization(data.viz);
            } catch (error) {
                hideVisualization();
                resultsContainer.innerHTML = `
                    <div class="bg-red-50 border-l-4 border-red-500 p-4 text-red-700 rounded shadow-sm">
                        <p class="font-bold">🚨 Помилка синтаксису або виконання:</p>
                        <pre class="mt-2 text-xs overflow-x-auto bg-red-100 p-3 rounded font-mono border border-red-200">${error.message}</pre>
                    </div>
                `;
            }
        });

        function renderResults(result) {
            const container = document.getElementById('results-container');
            container.innerHTML = '';

            if (result === true) {
                container.innerHTML = `
                    <div class="bg-green-100 border-l-4 border-green-500 p-4 text-green-800 rounded shadow-sm">
                        <p class="font-bold text-lg">✅ True (Yes)</p>
                        <p class="text-sm mt-1">Prolog підтвердив істинність запиту. Змінних для виведення немає.</p>
                    </div>
                `;
            } else if (result === false) {
                container.innerHTML = `
                    <div class="bg-amber-100 border-l-4 border-amber-500 p-4 text-amber-800 rounded shadow-sm">
                        <p class="font-bold text-lg">❌ False (No)</p>
                        <p class="text-sm mt-1">Prolog не зміг знайти логічних рішень для цього запиту (Fail).</p>
                    </div>
                `;
            } else if (Array.isArray(result)) {
                if (result.length === 0) {
                    container.innerHTML = `
                        <div class="bg-green-100 border-l-4 border-green-500 p-4 text-green-800 rounded shadow-sm">
                            <p class="font-bold text-lg">✅ True (Yes)</p>
                        </div>
                    `;
                } else {
                    // Конвертуємо кожне рішення в класичний рядок Prolog виду: Var = Value
                    const formattedSolutions = result.map(solution => {
                        return Object.entries(solution).map(([variable, val]) => {
                            let formattedVal = val;
                            if (Array.isArray(val)) {
                                // Робимо гарний список із пробілами після ком: [3, 1, 4, 2]
                                formattedVal = `[${val.join(', ')}]`;
                            } else if (typeof val === 'object' && val !== null) {
                                formattedVal = JSON.stringify(val);
                            }
                            return `<span class="text-indigo-700 font-bold">${variable}</span> = <span class="text-green-700">${formattedVal}</span>`;
                        }).join(', ');
                    });

                    // З'єднуємо крапкою з комою (Prolog-стиль) та ставимо крапку в кінці
                    const consoleText = formattedSolutions.join(' ;<br>') + '.';

                    let html = `
                        <div class="mb-4">
                            <p class="text-green-800 font-bold mb-3 text-lg">🎉 Знайдено рішень: ${result.length}</p>
                            
                            <!-- Стилізована під класичний термінал консоль Prolog -->
                            <div class="bg-white text-gray-800 p-4 rounded-lg font-mono text-sm border border-gray-300 shadow-sm overflow-x-auto leading-relaxed">
                                <span class="text-gray-400 select-none">?- </span>${document.getElementById('query').value}<br>
                                ${consoleText}
                            </div>
                        </div>
                    `;
                    container.innerHTML = html;
                }
            }
        }

        // =========================================================================
        // ІНТЕРАКТИВНА ВІЗУАЛІЗАЦІЯ СУДОКУ ТА ШАХОВИХ ЗАДАЧ
        // =========================================================================
        const vizState = {
            data: null,
            solIndex: 0,
            stepIndex: 0,
            timer: null,
            playing: false,
            selectedSq: null,
            showAttacks: true,
            showTrajectory: true,
            showDomains: true,
            chessBuiltKey: null,
            sudokuBuiltKey: null
        };

        function escapeHtml(str) {
            if (str === null || str === undefined) return '';
            return String(str)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;');
        }

        function stopVizPlayback() {
            if (vizState.timer) {
                clearInterval(vizState.timer);
                vizState.timer = null;
            }
            vizState.playing = false;
        }

        function hideVisualization() {
            stopVizPlayback();
            const sec = document.getElementById('viz-section');
            const ph = document.getElementById('viz-placeholder');
            const badge = document.getElementById('viz-source-badge');
            const title = document.getElementById('viz-title');
            if (sec) sec.classList.add('hidden');
            if (ph) ph.classList.remove('hidden');
            if (badge) badge.classList.add('hidden');
            if (title) title.textContent = '🎨 Візуалізація';
            vizState.data = null;
        }

        function getActiveSteps() {
            if (!vizState.data) return [];
            if (vizState.data.type === 'sudoku') {
                return vizState.data.steps || [];
            }
            if (vizState.data.type === 'chess') {
                const sols = vizState.data.solutions || [];
                const sol = sols[vizState.solIndex];
                return sol ? (sol.steps || []) : [];
            }
            return [];
        }

        function startVizPlayback() {
            stopVizPlayback();
            const steps = getActiveSteps();
            if (steps.length <= 1) return;
            vizState.playing = true;
            const speed = Math.max(150, Math.min(600, Math.floor(4200 / steps.length)));
            vizState.timer = setInterval(() => {
                const curSteps = getActiveSteps();
                if (vizState.stepIndex < curSteps.length - 1) {
                    vizState.stepIndex += 1;
                    renderCurrentVizStep();
                } else {
                    stopVizPlayback();
                }
            }, speed);
        }

        function renderVisualization(viz) {
            stopVizPlayback();
            const section = document.getElementById('viz-section');
            const placeholder = document.getElementById('viz-placeholder');
            if (!viz || (viz.type !== 'sudoku' && viz.type !== 'chess')) {
                hideVisualization();
                return;
            }

            vizState.data = viz;
            vizState.solIndex = 0;
            vizState.stepIndex = 0;
            vizState.selectedSq = null;
            vizState.chessBuiltKey = null;
            vizState.sudokuBuiltKey = null;

            if (placeholder) placeholder.classList.add('hidden');
            section.classList.remove('hidden');

            const noteEl = document.getElementById('viz-note');
            if (viz.note) {
                noteEl.textContent = viz.note;
                noteEl.classList.remove('hidden');
            } else {
                noteEl.classList.add('hidden');
            }

            if (viz.type === 'sudoku') {
                setupSudokuUI(viz);
            } else if (viz.type === 'chess') {
                setupChessUI(viz);
            }

            renderCurrentVizStep();

            const steps = getActiveSteps();
            if (steps.length > 1) {
                startVizPlayback();
            }
        }

        function updateStepBanner(step, idx, total) {
            const card = document.getElementById('viz-current-step-card');
            const badge = document.getElementById('viz-step-badge');
            const codeEl = document.getElementById('viz-step-code');
            const titleEl = document.getElementById('viz-step-title');
            const detailEl = document.getElementById('viz-step-detail');

            if (!step) return;

            card.className = 'w-full rounded-lg p-3 border ';
            badge.className = 'text-[11px] font-bold uppercase tracking-wide px-2 py-0.5 rounded text-white ';
            if (step.kind === 'conflict') {
                card.className += 'bg-red-50 border-red-200';
                badge.className += 'bg-red-600';
                badge.textContent = 'Конфлікт';
            } else if (step.kind === 'backtrack') {
                card.className += 'bg-amber-50 border-amber-200';
                badge.className += 'bg-amber-600';
                badge.textContent = 'Backtrack';
            } else if (step.kind === 'solved') {
                card.className += 'bg-green-50 border-green-200';
                badge.className += 'bg-green-600';
                badge.textContent = 'Рішення';
            } else {
                card.className += 'bg-indigo-50 border-indigo-200';
                badge.className += 'bg-indigo-600';
                badge.textContent = `Крок ${idx + 1} / ${Math.max(1, total)}`;
            }

            if (step.code) {
                codeEl.textContent = step.code;
                codeEl.classList.remove('hidden');
            } else {
                codeEl.classList.add('hidden');
            }
            titleEl.textContent = step.title || '';
            detailEl.textContent = step.detail || '';
        }

        // -------------------- SUDOKU VISUALIZER --------------------
        function setupSudokuUI(viz) {
            document.getElementById('viz-title').textContent = `🔢 Судоку (${viz.size}×${viz.size})`;
            const badge = document.getElementById('viz-source-badge');
            badge.textContent = viz.source_label || 'Аналіз коду';
            badge.classList.remove('hidden');
            buildSudokuDOM(viz);
        }

        function buildSudokuDOM(viz) {
            const host = document.getElementById('viz-board-host');
            const n = viz.size;
            const b = viz.box_size;
            const gridEl = document.createElement('div');
            gridEl.className = 'sudoku-grid';
            gridEl.id = 'sudoku-grid';
            gridEl.style.gridTemplateColumns = `repeat(${n}, 1fr)`;

            for (let r = 0; r < n; r++) {
                for (let c = 0; c < n; c++) {
                    const cell = document.createElement('div');
                    cell.className = 'sudoku-cell';
                    cell.dataset.r = r;
                    cell.dataset.c = c;
                    if ((c + 1) % b === 0 && c < n - 1) cell.classList.add('box-right');
                    if ((r + 1) % b === 0 && r < n - 1) cell.classList.add('box-bottom');
                    if (c === n - 1) cell.classList.add('last-col');
                    if (r === n - 1) cell.classList.add('last-row');
                    gridEl.appendChild(cell);
                }
            }
            host.innerHTML = '';
            host.appendChild(gridEl);
            vizState.sudokuBuiltKey = `${n}`;
        }

        function renderSudokuStep(viz, step, prevStep) {
            const gridEl = document.getElementById('sudoku-grid');
            if (!gridEl || !step) return;
            const n = viz.size;
            const b = viz.box_size;
            const initGrid = viz.initial_grid || [];
            const curGrid = step.grid || [];
            const curDoms = step.domains || [];
            const prevDoms = prevStep ? (prevStep.domains || []) : [];

            const changedSet = new Set((step.changed_cells || []).map(([r, c]) => `${r},${c}`));
            const deducedSet = new Set((step.deduced_cells || []).map(([r, c]) => `${r},${c}`));
            const active = step.active_cell;
            const fontSize = n <= 4 ? '1.8rem' : (n <= 9 ? '1.25rem' : '0.95rem');

            const cells = gridEl.children;
            for (let r = 0; r < n; r++) {
                for (let c = 0; c < n; c++) {
                    const cell = cells[r * n + c];
                    const baseClasses = ['sudoku-cell'];
                    if ((c + 1) % b === 0 && c < n - 1) baseClasses.push('box-right');
                    if ((r + 1) % b === 0 && r < n - 1) baseClasses.push('box-bottom');
                    if (c === n - 1) baseClasses.push('last-col');
                    if (r === n - 1) baseClasses.push('last-row');

                    const initVal = (initGrid[r] && initGrid[r][c]) ? initGrid[r][c] : 0;
                    const val = (curGrid[r] && curGrid[r][c]) ? curGrid[r][c] : 0;
                    const key = `${r},${c}`;

                    if (initVal > 0) {
                        baseClasses.push('given');
                    } else if (val > 0) {
                        baseClasses.push(deducedSet.has(key) ? 'deduced' : 'assigned');
                    }

                    if (active) {
                        const [ar, ac] = active;
                        const sameBox = Math.floor(r / b) === Math.floor(ar / b) && Math.floor(c / b) === Math.floor(ac / b);
                        if (r === ar && c === ac) {
                            if (step.kind === 'backtrack') baseClasses.push('backtrack-cell');
                            else if (step.kind === 'conflict') baseClasses.push('conflict-cell');
                            else baseClasses.push('active-cell');
                        } else if (r === ar || c === ac || sameBox) {
                            baseClasses.push('peer-hl');
                        }
                    } else if (changedSet.has(key)) {
                        baseClasses.push('changed-dom');
                    }

                    cell.className = baseClasses.join(' ');

                    if (val > 0) {
                        cell.innerHTML = `<span class="sudoku-val" style="font-size:${fontSize}">${val}</span>`;
                    } else if (vizState.showDomains && curDoms[r] && Array.isArray(curDoms[r][c]) && curDoms[r][c].length > 0) {
                        const dom = curDoms[r][c];
                        const prevDom = (prevDoms[r] && Array.isArray(prevDoms[r][c])) ? prevDoms[r][c] : null;
                        const domSet = new Set(dom);
                        const prevSet = prevDom ? new Set(prevDom) : null;
                        const subCols = b;
                        let html = `<div class="sudoku-cands" style="grid-template-columns:repeat(${subCols}, 1fr)">`;
                        for (let d = 1; d <= n; d++) {
                            if (domSet.has(d)) {
                                html += `<span>${d}</span>`;
                            } else if (prevSet && prevSet.has(d) && changedSet.has(key)) {
                                html += `<span class="sudoku-cand-gone">${d}</span>`;
                            } else {
                                html += `<span></span>`;
                            }
                        }
                        html += '</div>';
                        cell.innerHTML = html;
                    } else {
                        cell.innerHTML = '';
                    }
                }
            }
        }

        // -------------------- CHESSBOARD VISUALIZER --------------------
        function setupChessUI(viz) {
            const p = viz.piece || {};
            document.getElementById('viz-title').textContent =
                `${p.symbol || '♕'} ${p.name_uk || 'Шахи'} (${viz.rows}×${viz.cols})`;
            const badge = document.getElementById('viz-source-badge');
            badge.textContent = viz.move_source_label || 'Правила з коду';
            badge.classList.remove('hidden');
            buildChessDOM(viz);
        }

        function buildChessDOM(viz) {
            const host = document.getElementById('viz-board-host');
            const rows = viz.rows;
            const cols = viz.cols;
            const obsSet = new Set((viz.obstacles || []).map(([r, c]) => `${r},${c}`));
            const letters = 'abcdefghijklmnopqrstuvwxyz';

            const shell = document.createElement('div');
            shell.className = 'chess-board-shell';

            const wrap = document.createElement('div');
            wrap.className = 'chess-board-wrap';

            const grid = document.createElement('div');
            grid.className = 'chess-grid';
            grid.id = 'chess-grid';
            grid.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;

            for (let r = 0; r < rows; r++) {
                for (let c = 0; c < cols; c++) {
                    const sq = document.createElement('div');
                    const isDark = (r + c) % 2 === 1;
                    sq.className = `chess-sq ${isDark ? 'dark' : 'light'}`;
                    if (obsSet.has(`${r},${c}`)) sq.classList.add('obstacle');
                    sq.dataset.r = r;
                    sq.dataset.c = c;

                    const dispR = viz.zero_indexed ? r : (r + 1);
                    const dispC = viz.zero_indexed ? c : (c + 1);
                    const colLbl = c < letters.length ? `${letters[c]}/${dispC}` : `${dispC}`;
                    sq.title = `Координати Prolog: (${dispR}, ${dispC})`;

                    if (c === 0) {
                        const rLbl = document.createElement('span');
                        rLbl.className = 'chess-coord-r';
                        rLbl.textContent = dispR;
                        sq.appendChild(rLbl);
                    }
                    if (r === rows - 1) {
                        const cLbl = document.createElement('span');
                        cLbl.className = 'chess-coord-c';
                        cLbl.textContent = cols <= 10 ? colLbl : dispC;
                        sq.appendChild(cLbl);
                    }

                    sq.addEventListener('click', () => {
                        if (vizState.selectedSq && vizState.selectedSq[0] === r && vizState.selectedSq[1] === c) {
                            vizState.selectedSq = null;
                        } else {
                            vizState.selectedSq = [r, c];
                        }
                        renderCurrentVizStep();
                    });

                    grid.appendChild(sq);
                }
            }

            const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
            svg.setAttribute('class', 'chess-overlay-svg');
            svg.setAttribute('id', 'chess-overlay-svg');
            svg.setAttribute('viewBox', `0 0 ${cols * 100} ${rows * 100}`);

            const piecesLayer = document.createElement('div');
            piecesLayer.className = 'chess-pieces-layer';
            piecesLayer.id = 'chess-pieces-layer';

            wrap.appendChild(grid);
            wrap.appendChild(svg);
            wrap.appendChild(piecesLayer);
            shell.appendChild(wrap);

            host.innerHTML = '';
            host.appendChild(shell);
            vizState.chessBuiltKey = `${rows}x${cols}`;
        }

        function computePieceMovesJS(viz, r, c, pieceId) {
            const key = `${r},${c}`;
            if (viz.move_map && viz.move_map[key]) {
                return viz.move_map[key];
            }
            const rows = viz.rows, cols = viz.cols;
            const obs = new Set((viz.obstacles || []).map(([or, oc]) => `${or},${oc}`));
            const inBounds = (nr, nc) => nr >= 0 && nr < rows && nc >= 0 && nc < cols && !obs.has(`${nr},${nc}`);
            const out = [];

            if (viz.custom_deltas && viz.custom_deltas.length > 0 && pieceId === 'custom') {
                for (const [dr, dc] of viz.custom_deltas) {
                    if (inBounds(r + dr, c + dc)) out.push([r + dr, c + dc]);
                }
                return out;
            }

            const slide = (dirs) => {
                for (const [dr, dc] of dirs) {
                    let nr = r + dr, nc = c + dc;
                    while (inBounds(nr, nc)) {
                        out.push([nr, nc]);
                        nr += dr;
                        nc += dc;
                    }
                }
            };

            const p = pieceId || (viz.piece ? viz.piece.id : 'queen');
            if (p === 'queen') {
                slide([[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]);
            } else if (p === 'rook') {
                slide([[1,0],[-1,0],[0,1],[0,-1]]);
            } else if (p === 'bishop') {
                slide([[1,1],[1,-1],[-1,1],[-1,-1]]);
            } else if (p === 'knight') {
                const d = [[1,2],[2,1],[-1,2],[-2,1],[1,-2],[2,-1],[-1,-2],[-2,-1]];
                for (const [dr, dc] of d) if (inBounds(r + dr, c + dc)) out.push([r + dr, c + dc]);
            } else if (p === 'king') {
                for (let dr = -1; dr <= 1; dr++) {
                    for (let dc = -1; dc <= 1; dc++) {
                        if ((dr || dc) && inBounds(r + dr, c + dc)) out.push([r + dr, c + dc]);
                    }
                }
            } else if (p === 'pawn') {
                for (const [dr, dc] of [[-1, 0], [-1, -1], [-1, 1], [1, -1], [1, 1]]) {
                    if (inBounds(r + dr, c + dc)) out.push([r + dr, c + dc]);
                }
            } else {
                slide([[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]);
            }
            return out;
        }

        function renderChessStep(viz, step) {
            const grid = document.getElementById('chess-grid');
            const svg = document.getElementById('chess-overlay-svg');
            const piecesLayer = document.getElementById('chess-pieces-layer');
            if (!grid || !svg || !piecesLayer || !step) return;

            const rows = viz.rows, cols = viz.cols;
            const obsSet = new Set((viz.obstacles || []).map(([r, c]) => `${r},${c}`));
            const pieces = step.pieces || [];
            const visited = step.visited || [];
            const activeSq = step.active_sq;

            // Визначаємо підсвічені зони бою / доступні ходи
            const attackSet = new Set();
            const legalMoveSet = new Set();
            if (vizState.showAttacks) {
                let focusPieces = [];
                if (vizState.selectedSq) {
                    const [sr, sc] = vizState.selectedSq;
                    const found = pieces.find(p => p.r === sr && p.c === sc);
                    if (found) {
                        focusPieces = [found];
                    } else {
                        focusPieces = [{ r: sr, c: sc, piece: viz.piece ? viz.piece.id : 'queen' }];
                    }
                } else if (viz.mode === 'path' || viz.mode === 'moves') {
                    focusPieces = pieces.slice(-1);
                } else if (step.kind === 'place' || step.kind === 'conflict') {
                    focusPieces = pieces.filter(p => p.state === 'active' || p.state === 'conflict');
                    if (!focusPieces.length && pieces.length) focusPieces = [pieces[pieces.length - 1]];
                } else if (step.kind === 'solved') {
                    // На фінальному кроці розміщення показуємо підсвітку при кліку або легку для всіх
                    focusPieces = [];
                }

                for (const fp of focusPieces) {
                    const targets = computePieceMovesJS(viz, fp.r, fp.c, fp.piece);
                    for (const [tr, tc] of targets) {
                        if (viz.mode === 'path' || viz.mode === 'moves' || vizState.selectedSq) {
                            legalMoveSet.add(`${tr},${tc}`);
                        } else {
                            attackSet.add(`${tr},${tc}`);
                        }
                    }
                }
            }

            // Для режиму 'moves' підсвічуємо всі знайдені цільові клітинки
            const sol = (viz.solutions || [])[vizState.solIndex];
            if (viz.mode === 'moves' && sol && sol.targets) {
                for (const t of sol.targets) {
                    legalMoveSet.add(`${t.r},${t.c}`);
                }
            }

            const visitedMap = new Map();
            for (const v of visited) {
                visitedMap.set(`${v[0]},${v[1]}`, v[2]);
            }

            // Оновлюємо класи клітинок і бейджі кроків
            const sqs = grid.children;
            for (let r = 0; r < rows; r++) {
                for (let c = 0; c < cols; c++) {
                    const sq = sqs[r * cols + c];
                    const isDark = (r + c) % 2 === 1;
                    const key = `${r},${c}`;
                    const cls = ['chess-sq', isDark ? 'dark' : 'light'];

                    if (obsSet.has(key)) cls.push('obstacle');
                    if (attackSet.has(key)) cls.push('attacked');
                    if (legalMoveSet.has(key)) cls.push('legal-move');
                    if (vizState.showTrajectory && visitedMap.has(key)) cls.push('visited');
                    if (vizState.selectedSq && vizState.selectedSq[0] === r && vizState.selectedSq[1] === c) {
                        cls.push('selected-sq');
                    }
                    if (activeSq && activeSq[0] === r && activeSq[1] === c) {
                        if (step.kind === 'conflict') cls.push('conflict-sq');
                        else if (step.kind === 'backtrack') cls.push('backtrack-sq');
                        else cls.push('active-sq');
                    }
                    sq.className = cls.join(' ');

                    const oldBadge = sq.querySelector('.chess-step-badge');
                    if (oldBadge) oldBadge.remove();
                    if (vizState.showTrajectory && visitedMap.has(key)) {
                        const badge = document.createElement('span');
                        badge.className = 'chess-step-badge';
                        badge.textContent = visitedMap.get(key);
                        sq.appendChild(badge);
                    }
                }
            }

            // Малюємо SVG-траєкторію та промені конфлікту
            let svgContent = `
                <defs>
                    <marker id="viz-arrow-indigo" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
                        <path d="M0,0 L0,6 L7,3 z" fill="#4f46e5" />
                    </marker>
                    <marker id="viz-arrow-red" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
                        <path d="M0,0 L0,6 L7,3 z" fill="#dc2626" />
                    </marker>
                </defs>
            `;

            if (vizState.showTrajectory && visited.length > 1) {
                const pts = visited.map(([r, c]) => `${c * 100 + 50},${r * 100 + 50}`).join(' ');
                svgContent += `<polyline points="${pts}" fill="none" stroke="rgba(79,70,229,0.55)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" />`;
            }
            if (vizState.showTrajectory && step.from_sq && activeSq) {
                const [fr, fc] = step.from_sq;
                const [tr, tc] = activeSq;
                if (fr !== tr || fc !== tc) {
                    svgContent += `<line x1="${fc * 100 + 50}" y1="${fr * 100 + 50}" x2="${tc * 100 + 50}" y2="${tr * 100 + 50}" stroke="#4f46e5" stroke-width="6" stroke-linecap="round" marker-end="url(#viz-arrow-indigo)" />`;
                }
            }
            if (step.kind === 'conflict' && step.conflict_from && activeSq) {
                const [fr, fc] = step.conflict_from;
                const [tr, tc] = activeSq;
                svgContent += `<line x1="${fc * 100 + 50}" y1="${fr * 100 + 50}" x2="${tc * 100 + 50}" y2="${tr * 100 + 50}" stroke="#dc2626" stroke-width="7" stroke-dasharray="12 8" stroke-linecap="round" marker-end="url(#viz-arrow-red)" />`;
            }
            svg.innerHTML = svgContent;

            // Плавно оновлюємо позиції фігур (зберігаємо DOM-вузли за data-piece-id для CSS-анімації руху!)
            const keepIds = new Set(pieces.map(p => String(p.id)));
            Array.from(piecesLayer.children).forEach(node => {
                if (!keepIds.has(node.dataset.pieceId)) {
                    node.remove();
                }
            });

            const cellW = 100 / cols;
            const cellH = 100 / rows;
            const glyphSize = Math.max(16, Math.min(54, Math.floor(330 / Math.max(rows, cols))));

            for (const p of pieces) {
                const pid = String(p.id);
                let actor = piecesLayer.querySelector(`[data-piece-id="${CSS.escape(pid)}"]`);
                if (!actor) {
                    actor = document.createElement('div');
                    actor.className = 'chess-piece-actor';
                    actor.dataset.pieceId = pid;
                    actor.innerHTML = `<span class="chess-piece-glyph"></span>`;
                    piecesLayer.appendChild(actor);
                }
                actor.style.width = `${cellW}%`;
                actor.style.height = `${cellH}%`;
                actor.style.left = `${p.c * cellW}%`;
                actor.style.top = `${p.r * cellH}%`;
                actor.classList.toggle('conflict', p.state === 'conflict');

                const glyph = actor.querySelector('.chess-piece-glyph');
                glyph.textContent = p.symbol || (viz.piece ? viz.piece.symbol : '♕');
                glyph.style.fontSize = `${glyphSize}px`;
            }
        }

        function renderCurrentVizStep() {
            const viz = vizState.data;
            if (!viz) return;
            const steps = getActiveSteps();
            if (!steps.length) return;
            const idx = Math.max(0, Math.min(vizState.stepIndex, steps.length - 1));
            vizState.stepIndex = idx;
            const step = steps[idx];
            const prevStep = idx > 0 ? steps[idx - 1] : null;

            updateStepBanner(step, idx, steps.length);

            if (viz.type === 'sudoku') {
                renderSudokuStep(viz, step, prevStep);
            } else if (viz.type === 'chess') {
                renderChessStep(viz, step);
            }
        }
    </script>
</body>
</html>
"""

# =============================================================================
# МОДУЛЬ АНАЛІЗУ КОДУ PROLOG ТА ВІЗУАЛІЗАЦІЇ (СУДОКУ + ШАХОВІ ЗАДАЧІ)
# =============================================================================

PROLOG_VIZ_HELPERS = r"""
:- dynamic viz_pl_step_log/1.
:- dynamic viz_pl_step_cnt/1.

viz_pl_reset_log :-
    retractall(viz_pl_step_log(_)),
    retractall(viz_pl_step_cnt(_)),
    assertz(viz_pl_step_cnt(0)).

viz_pl_inc_cnt(Max, Next) :-
    retract(viz_pl_step_cnt(C)),
    Next is C + 1,
    assertz(viz_pl_step_cnt(Next)),
    Next =< Max.

viz_pl_dom_list('..'(A, B), L) :- !,
    ( integer(A), integer(B), B >= A, B - A =< 30 -> numlist(A, B, L) ; L = [] ).
viz_pl_dom_list('\\/'(D1, D2), L) :- !,
    viz_pl_dom_list(D1, L1),
    viz_pl_dom_list(D2, L2),
    append(L1, L2, L).
viz_pl_dom_list(N, [N]) :- integer(N), !.
viz_pl_dom_list(_, []).

viz_pl_snap_cell(V, Cell) :-
    ( integer(V) ->
        Cell = v(V)
    ; catch(clpfd:fd_dom(V, Dom), _, fail) ->
        viz_pl_dom_list(Dom, List),
        Cell = d(List)
    ;
        Cell = u
    ).

viz_pl_snap_row(Row, SnapRow) :-
    is_list(Row), !,
    maplist(viz_pl_snap_cell, Row, SnapRow).
viz_pl_snap_row(X, [Cell]) :-
    viz_pl_snap_cell(X, Cell).

viz_pl_snap_grid(Grid, Snap) :-
    is_list(Grid),
    Grid \= [],
    maplist(viz_pl_snap_row, Grid, Snap).

viz_pl_conj_list((A, B), [A|Rest]) :- !,
    viz_pl_conj_list(B, Rest).
viz_pl_conj_list(A, [A]).

viz_pl_is_label_goal(G) :-
    nonvar(G),
    ( G = label(_)
    ; G = labeling(_, _)
    ; G = clpfd:label(_)
    ; G = clpfd:labeling(_, _)
    ; G = maplist(label, _)
    ; G = maplist(clpfd:label, _)
    ; G = maplist(labeling(_), _)
    ; G = indomain(_)
    ; G = clpfd:indomain(_)
    ).

viz_pl_exec_goals([], _, []).
viz_pl_exec_goals([G|Gs], Grid, Stages) :-
    ( viz_pl_is_label_goal(G) ->
        viz_pl_exec_goals(Gs, Grid, Stages)
    ;
        catch(term_to_atom(G, CodeAtom), _, CodeAtom = goal),
        call(G),
        ( viz_pl_snap_grid(Grid, Snap) -> true ; Snap = [] ),
        Stages = [stage(CodeAtom, Snap)|Rest],
        viz_pl_exec_goals(Gs, Grid, Rest)
    ).

viz_pl_find_var_pos(Grid, Var, R, C) :-
    nth1(R, Grid, Row),
    is_list(Row),
    nth1(C, Row, Cell),
    Cell == Var, !.

viz_pl_pick_var(Vars, ff, Best, Rest) :- !,
    viz_pl_pick_ff(Vars, none, 999999, Best),
    Best \== none,
    viz_pl_remove_var(Vars, Best, Rest).
viz_pl_pick_var([V|Vs], _, V, Vs).

viz_pl_pick_ff([], Best, _, Best).
viz_pl_pick_ff([V|Vs], CurBest, CurMin, Best) :-
    ( integer(V) ->
        viz_pl_pick_ff(Vs, CurBest, CurMin, Best)
    ; catch(clpfd:fd_size(V, Sz), _, fail), integer(Sz) ->
        ( Sz < CurMin ->
            viz_pl_pick_ff(Vs, V, Sz, Best)
        ;
            viz_pl_pick_ff(Vs, CurBest, CurMin, Best)
        )
    ;
        ( CurBest == none ->
            viz_pl_pick_ff(Vs, V, CurMin, Best)
        ;
            viz_pl_pick_ff(Vs, CurBest, CurMin, Best)
        )
    ).

viz_pl_remove_var([], _, []).
viz_pl_remove_var([X|Xs], V, Rest) :-
    ( X == V -> Rest = Xs ; Rest = [X|R], viz_pl_remove_var(Xs, V, R) ).

viz_pl_all_bound([]).
viz_pl_all_bound([V|Vs]) :- integer(V), viz_pl_all_bound(Vs).

viz_pl_trace_label(Vars, Grid, Strategy, MaxSteps) :-
    ( viz_pl_all_bound(Vars) -> true
    ;
        viz_pl_pick_var(Vars, Strategy, V, Rest),
        ( integer(V) ->
            viz_pl_trace_label(Rest, Grid, Strategy, MaxSteps)
        ;
            catch(clpfd:fd_dom(V, Dom), _, fail),
            viz_pl_dom_list(Dom, Vals),
            Vals \= [],
            ( viz_pl_find_var_pos(Grid, V, R, C) -> true ; R = 0, C = 0 ),
            member(Val, Vals),
            ( catch(clpfd:'#='(V, Val), _, fail) ->
                ( viz_pl_inc_cnt(MaxSteps, _) ->
                    viz_pl_snap_grid(Grid, Snap),
                    assertz(viz_pl_step_log(step(assign, R, C, Val, Vals, Snap)))
                ; true ),
                ( viz_pl_trace_label(Rest, Grid, Strategy, MaxSteps) ->
                    true
                ;
                    ( viz_pl_inc_cnt(MaxSteps, _) ->
                        assertz(viz_pl_step_log(step(backtrack, R, C, Val, Vals, [])))
                    ; true ),
                    fail
                )
            ;
                ( viz_pl_inc_cnt(MaxSteps, _) ->
                    assertz(viz_pl_step_log(step(conflict, R, C, Val, Vals, [])))
                ; true ),
                fail
            )
        )
    ).

viz_pl_trace_sudoku(SetupGoal, MainGoal, GridVar, Strategy, MaxSteps, InitSnap, Stages, SearchSteps) :-
    viz_pl_reset_log,
    call(SetupGoal),
    ( viz_pl_snap_grid(GridVar, InitSnap) -> true ; InitSnap = [] ),
    ( clause(MainGoal, SingleBody) ->
        viz_pl_conj_list(SingleBody, BodyGoals),
        viz_pl_exec_goals(BodyGoals, GridVar, Stages)
    ;
        call(MainGoal),
        ( viz_pl_snap_grid(GridVar, PostSnap) -> true ; PostSnap = [] ),
        catch(term_to_atom(MainGoal, MainAtom), _, MainAtom = sudoku),
        Stages = [stage(MainAtom, PostSnap)]
    ),
    ( is_list(GridVar), GridVar = [FirstRow|_], is_list(FirstRow) ->
        append(GridVar, FlatVars),
        ( viz_pl_trace_label(FlatVars, GridVar, Strategy, MaxSteps) -> true ; true )
    ; true ),
    findall(S, viz_pl_step_log(S), SearchSteps),
    viz_pl_reset_log.
"""

CHESS_PIECES_META = {
    "queen": {
        "id": "queen",
        "name_uk": "Ферзь",
        "name_en": "Queen",
        "symbol": "♕",
        "rule_desc": "Рухається та атакує по горизонталі, вертикалі й діагоналях на будь-яку відстань."
    },
    "knight": {
        "id": "knight",
        "name_uk": "Кінь",
        "name_en": "Knight",
        "symbol": "♘",
        "rule_desc": "Стрибає літерою «Г» (±1, ±2) або (±2, ±1), перестрибуючи інші клітинки."
    },
    "rook": {
        "id": "rook",
        "name_uk": "Тура",
        "name_en": "Rook",
        "symbol": "♖",
        "rule_desc": "Рухається та атакує по горизонталі й вертикалі (рядки та стовпці)."
    },
    "bishop": {
        "id": "bishop",
        "name_uk": "Слон",
        "name_en": "Bishop",
        "symbol": "♗",
        "rule_desc": "Рухається та атакує виключно по діагоналях."
    },
    "king": {
        "id": "king",
        "name_uk": "Король",
        "name_en": "King",
        "symbol": "♔",
        "rule_desc": "Рухається на 1 клітинку в будь-якому з 8 напрямків."
    },
    "pawn": {
        "id": "pawn",
        "name_uk": "Пішак",
        "name_en": "Pawn",
        "symbol": "♙",
        "rule_desc": "Рухається вперед на 1 клітинку, атакує по діагоналі."
    },
    "custom": {
        "id": "custom",
        "name_uk": "Фігура (за правилами коду)",
        "name_en": "Custom Piece",
        "symbol": "★",
        "rule_desc": "Рухається строго за параметрами та предикатами, заданими у коді Prolog."
    },
}


def _strip_comments(code):
    no_block = re.sub(r'/\*.*?\*/', ' ', code, flags=re.S)
    return re.sub(r'%[^\n]*', '', no_block)


def _is_unbound_var_token(val):
    return isinstance(val, str) and bool(re.match(r'^(_|[A-Z])[A-Za-z0-9_]*$', val))


def _split_top_level_goals(expr):
    """Розбиває рядок запиту Prolog на цілі верхнього рівня за комами (ігноруючи дужки та лапки)."""
    s = expr.strip()
    if s.endswith('.'):
        s = s[:-1].strip()
    goals = []
    buf = []
    depth = 0
    in_sq = False
    in_dq = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            buf.append(ch)
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
            buf.append(ch)
        elif not in_sq and not in_dq:
            if ch in '([{':
                depth += 1
                buf.append(ch)
            elif ch in ')]}':
                depth = max(0, depth - 1)
                buf.append(ch)
            elif ch == ',' and depth == 0:
                g = ''.join(buf).strip()
                if g:
                    goals.append(g)
                buf = []
            else:
                buf.append(ch)
        else:
            buf.append(ch)
        i += 1
    last = ''.join(buf).strip()
    if last:
        goals.append(last)
    return goals


def _extract_code_metadata(rules, query):
    clean = _strip_comments(rules)
    combined_clean = clean + "\n" + query
    uses_clpfd = bool(re.search(r'\b(clpfd|all_distinct|all_different|labeling|label|indomain|ins|transpose)\b|#[=\\<>]', combined_clean))

    strategy = "leftmost"
    m_strat = re.search(r'labeling\s*\(\s*\[([^\]]*)\]', combined_clean)
    if m_strat:
        opts = [o.strip() for o in m_strat.group(1).split(',') if o.strip()]
        for opt in ("ff", "ffc", "min", "max", "down", "up", "leftmost"):
            if opt in opts:
                strategy = opt
                break

    predicates = []
    seen_preds = set()
    for m in re.finditer(r'(?m)^\s*([a-z][a-zA-Z0-9_]*)\s*\(([^)]*)\)\s*(?::-|\.)', clean):
        pname = m.group(1)
        if pname.startswith('__viz'):
            continue
        args = _split_top_level_goals(m.group(2))
        sig = f"{pname}/{len(args)}"
        if sig not in seen_preds:
            seen_preds.add(sig)
            predicates.append(sig)

    constraints = []
    seen_c = set()
    for line in (rules + "\n" + query).splitlines():
        st = re.sub(r'%.*$', '', line).strip().rstrip(',.')
        if not st or st.startswith(':-'):
            continue
        if re.search(r'(\bins\b|all_distinct|all_different|transpose|blocks|safe_|#\\=|#=|<|>|labeling|label\(|move|jump|attack|abs\()', st):
            if len(st) <= 80 and st not in seen_c:
                seen_c.add(st)
                constraints.append(st)
        if len(constraints) >= 12:
            break

    return {
        "uses_clpfd": uses_clpfd,
        "strategy": strategy,
        "predicates": predicates[:14],
        "constraints": constraints,
    }


def _parse_coord_term(item):
    """Парсить координату Prolog у (r, c, piece_override_or_None). Підтримує X/Y, X-Y, (X,Y), [X,Y], pos(X,Y), queen(X,Y), piece(Type,X,Y)."""
    if isinstance(item, list) and len(item) == 2 and all(isinstance(x, int) for x in item):
        return (item[0], item[1], None)
    if isinstance(item, dict) and 'functor' in item and 'args' in item:
        fn = str(item['functor']).lower()
        args = item['args']
        if isinstance(args, list) and len(args) == 2 and all(isinstance(x, int) for x in args):
            piece_alias = {
                'queen': 'queen', 'q': 'queen', 'ferz': 'queen',
                'knight': 'knight', 'n': 'knight', 'kon': 'knight',
                'rook': 'rook', 'r': 'rook', 'tura': 'rook',
                'bishop': 'bishop', 'b': 'bishop', 'slon': 'bishop',
                'king': 'king', 'k': 'king', 'korol': 'king',
                'pawn': 'pawn', 'pishak': 'pawn',
            }
            if fn in piece_alias:
                return (args[0], args[1], piece_alias[fn])
            if fn in ('/', '-', ',', 'pos', 'cell', 'sq', 'p', 'coord', 'point', 'at', 'square', 'xy'):
                return (args[0], args[1], None)
        if fn in ('piece', 'fig', 'figure') and isinstance(args, list) and len(args) == 3:
            if isinstance(args[0], str) and isinstance(args[1], int) and isinstance(args[2], int):
                ptype = _normalize_piece_name(args[0]) or 'custom'
                return (args[1], args[2], ptype)
    return None


def _normalize_piece_name(text):
    t = text.lower()
    if any(k in t for k in ('queen', 'ferz', 'ферз', 'королев')):
        return 'queen'
    if any(k in t for k in ('knight', 'horse', 'kon', 'кін', 'коня', 'конь', 'кінь')):
        return 'knight'
    if any(k in t for k in ('rook', 'castle', 'tura', 'тура', 'ладь', 'башт')):
        return 'rook'
    if any(k in t for k in ('bishop', 'slon', 'слон', 'офіцер')):
        return 'bishop'
    if any(k in t for k in ('king', 'korol', 'корол')):
        return 'king'
    if any(k in t for k in ('pawn', 'pishak', 'пішак', 'пешк')):
        return 'pawn'
    return None


def _is_square_int_matrix(val):
    if not isinstance(val, list) or len(val) < 4:
        return False
    n = len(val)
    if not all(isinstance(row, list) and len(row) == n for row in val):
        return False
    return all(isinstance(x, int) for row in val for x in row)


def _is_sudoku_matrix(val):
    if not _is_square_int_matrix(val):
        return False
    n = len(val)
    b = int(math.isqrt(n))
    if b * b != n or b < 2:
        return False
    expected = set(range(1, n + 1))
    return all(set(row) == expected for row in val)


def _detect_viz_domain(rules, query, result):
    text = (rules + "\n" + query).lower()

    # 1. Явна ознака Судоку
    if any(k in text for k in ('sudoku', 'судоку', 'судок')):
        return 'sudoku'

    # Перевірка структури результату на Судоку
    if isinstance(result, list) and result and isinstance(result[0], dict):
        for v in result[0].values():
            if _is_sudoku_matrix(v):
                if any(k in text for k in ('blocks', 'all_distinct', 'transpose', 'subgrid', 'box')):
                    return 'sudoku'

    # 2. Явні ознаки шахових задач
    chess_keywords = (
        'queen', 'queens', 'n_queens', 'nqueens', 'ferz', 'ферз',
        'knight', 'knights', 'tour', 'кін', 'конь', 'коня',
        'rook', 'rooks', 'тура', 'ладь',
        'bishop', 'bishops', 'слон',
        'king', 'kings', 'корол',
        'pawn', 'pawns', 'пішак', 'пешк',
        'chess', 'шах', 'шахів', 'safe_queens'
    )
    if any(k in text for k in chess_keywords):
        return 'chess'

    # Непрямі ознаки шахових рухів / діагональних обмежень у коді
    if re.search(r'Q0\s*-\s*Q\s*#\\=|abs\s*\([^)]+\)\s*\*.*=\:=\s*2|member\s*\(\s*\(?DX\s*,\s*DY\)?\s*,\s*\[\s*\(?\s*1\s*,\s*2', rules, flags=re.I):
        return 'chess'

    return None


def _consult_viz_helpers(prolog_thread):
    """Завантажує допоміжні предикати __viz_* у тимчасовий файл, не чіпаючи код користувача."""
    with tempfile.NamedTemporaryFile(suffix=".pl", delete=False, mode="w", encoding="utf-8") as hf:
        hf.write(PROLOG_VIZ_HELPERS)
        hpath = hf.name
    try:
        clean_hpath = hpath.replace("\\", "/")
        prolog_thread.query(f"consult('{clean_hpath}')")
        return hpath
    except Exception:
        if os.path.exists(hpath):
            try:
                os.remove(hpath)
            except Exception:
                pass
        return None


# =============================================================================
# SUDOKU: ЗЧИТУВАННЯ ПРОЦЕСІВ КОДУ ТА ТРАСУВАННЯ
# =============================================================================

def _parse_sudoku_grid_literal(text):
    """Знаходить у коді або запиті Prolog матрицю Судоку [[5,3,_,...], ...] -> список списків int (0 = порожня)."""
    candidates = []
    # Шукаємо вкладені списки [[...], [...], ...]
    i = 0
    n_len = len(text)
    while i < n_len - 1:
        if text[i] == '[':
            # Перевіримо, чи після пробілів одразу йде '['
            j = i + 1
            while j < n_len and text[j] in ' \t\r\n':
                j += 1
            if j < n_len and text[j] == '[':
                depth = 0
                k = i
                while k < n_len:
                    if text[k] == '[':
                        depth += 1
                    elif text[k] == ']':
                        depth -= 1
                        if depth == 0:
                            candidates.append(text[i:k + 1])
                            i = k
                            break
                    k += 1
        i += 1

    best_grid = None
    for cand in candidates:
        rows_raw = re.findall(r'\[([^\[\]]+)\]', cand)
        if len(rows_raw) < 4:
            continue
        size = len(rows_raw)
        b = int(math.isqrt(size))
        if b * b != size or b < 2:
            continue
        parsed = []
        valid = True
        for rr in rows_raw:
            toks = [t.strip() for t in rr.split(',') if t.strip()]
            if len(toks) != size:
                valid = False
                break
            row_vals = []
            for tok in toks:
                if re.match(r'^\d+$', tok):
                    v = int(tok)
                    if 0 <= v <= size:
                        row_vals.append(v)
                    else:
                        valid = False
                        break
                elif re.match(r'^(_|[A-Z][A-Za-z0-9_]*)$', tok):
                    row_vals.append(0)
                else:
                    valid = False
                    break
            if not valid:
                break
            parsed.append(row_vals)
        if valid and len(parsed) == size:
            # Віддаємо перевагу матриці, де є хоч одна підказка і хоч одна порожня клітинка
            clues = sum(1 for r in parsed for x in r if x > 0)
            if best_grid is None or clues > 0:
                best_grid = parsed
                if 0 < clues < size * size:
                    return best_grid
    return best_grid


def _extract_sudoku_initial_from_source(rules, query, target_size):
    # 1. Спочатку шукаємо прямо в запиті
    g = _parse_sudoku_grid_literal(_strip_comments(query))
    if g and len(g) == target_size:
        return g
    # 2. Якщо у запиті є problem(ID, ...) або puzzle(ID, ...), шукаємо саме цей ID у rules
    clean_rules = _strip_comments(rules)
    m_id = re.search(r'\b(problem|puzzle|board|grid|sudoku_problem)\s*\(\s*([a-zA-Z0-9_]+)\s*,', query)
    if m_id:
        pred, pid = m_id.group(1), m_id.group(2)
        m_clause = re.search(rf'\b{re.escape(pred)}\s*\(\s*{re.escape(pid)}\s*,(.*?)\)\s*\.', clean_rules, flags=re.S)
        if m_clause:
            g = _parse_sudoku_grid_literal(m_clause.group(1))
            if g and len(g) == target_size:
                return g
    # 3. Будь-яка матриця потрібного розміру в rules
    g = _parse_sudoku_grid_literal(clean_rules)
    if g and len(g) == target_size:
        return g
    return [[0] * target_size for _ in range(target_size)]


def _extract_sudoku_solutions(result):
    """Витягує всі матриці Судоку з result (підтримує 2D матриці та плоскі списки N*N)."""
    solutions = []
    var_name = None
    has_unbound = False
    if not isinstance(result, list):
        return solutions, var_name, has_unbound

    for sol in result[:30]:
        if not isinstance(sol, dict):
            continue
        for k, v in sol.items():
            if str(k).startswith('$'):
                continue
            if _is_sudoku_matrix(v):
                solutions.append(v)
                var_name = k
                break
            # Плоский список з N*N цілих
            if isinstance(v, list) and len(v) in (16, 81) and all(isinstance(x, int) for x in v):
                n = int(math.isqrt(len(v)))
                mat = [v[i * n:(i + 1) * n] for i in range(n)]
                if _is_sudoku_matrix(mat):
                    solutions.append(mat)
                    var_name = k
                    break
            # Незв'язана матриця (якщо не викликано label)
            if isinstance(v, list) and len(v) >= 4 and all(isinstance(r, list) and len(r) == len(v) for r in v):
                n = len(v)
                b = int(math.isqrt(n))
                if b * b == n:
                    if any(_is_unbound_var_token(x) for r in v for x in r):
                        has_unbound = True
                        var_name = k
    return solutions, var_name, has_unbound


def _decode_prolog_snap(snap, size):
    """Декодує знімок __viz_snap_grid у (grid, domains)."""
    if not isinstance(snap, list) or len(snap) != size:
        return None, None
    grid = []
    domains = []
    for row in snap:
        if not isinstance(row, list) or len(row) != size:
            return None, None
        g_row = []
        d_row = []
        for cell in row:
            if isinstance(cell, dict) and cell.get('functor') == 'v' and cell.get('args'):
                v = cell['args'][0]
                g_row.append(v if isinstance(v, int) else 0)
                d_row.append([])
            elif isinstance(cell, dict) and cell.get('functor') == 'd' and cell.get('args'):
                dom = cell['args'][0]
                g_row.append(0)
                d_row.append([x for x in dom if isinstance(x, int)] if isinstance(dom, list) else [])
            else:
                g_row.append(0)
                d_row.append([])
        grid.append(g_row)
        domains.append(d_row)
    return grid, domains


def _classify_sudoku_goal(goal_atom, user_constraints):
    low = goal_atom.lower()
    if 'ins' in low:
        code = next((c for c in user_constraints if 'ins' in c.lower()), 'Vs ins 1..N')
        return 'domain', 'Ініціалізація доменів CLP(FD)', code
    if 'transpose' in low:
        code = next((c for c in user_constraints if 'transpose' in c.lower()), 'transpose(Rows, Columns)')
        return 'cols', 'Транспонування матриці для стовпців', code
    if 'blocks' in low or 'box' in low or 'subgrid' in low or 'square' in low:
        code = next((c for c in user_constraints if any(w in c.lower() for w in ('blocks', 'box', 'subgrid'))), 'blocks(...)')
        return 'blocks', 'Обмеження блоків (квадратів)', code
    if 'all_distinct' in low or 'all_different' in low:
        return 'constraint', 'Накладання обмеження all_distinct', 'all_distinct(...)'
    return 'constraint', 'Застосування правила з коду', goal_atom[:60]


def _diff_sudoku_snapshots(prev_grid, prev_doms, cur_grid, cur_doms, init_grid):
    size = len(cur_grid)
    changed = []
    deduced = []
    for r in range(size):
        for c in range(size):
            if init_grid[r][c] == 0 and cur_grid[r][c] > 0:
                deduced.append([r, c])
            if prev_grid is not None:
                if prev_grid[r][c] != cur_grid[r][c]:
                    changed.append([r, c])
                elif prev_doms and cur_doms and prev_doms[r][c] != cur_doms[r][c]:
                    changed.append([r, c])
    return changed, deduced


def _try_live_sudoku_trace(rules, query, var_name, size, strategy, code_meta, prolog_thread):
    """Виконує живу покрокову трасу CLP(FD) Судоку безпосередньо в SWI-Prolog."""
    goals = _split_top_level_goals(query)
    if not goals:
        return None, None

    # Знаходимо головну ціль Судоку (sudoku(...), solve(...), тощо)
    main_idx = None
    for idx, g in enumerate(goals):
        if re.match(r'^(sudoku|solve|solve_sudoku|my_sudoku)\s*\(', g.strip()):
            main_idx = idx
            break
    if main_idx is None:
        return None, None

    setup_goals = goals[:main_idx]
    setup_str = ', '.join(setup_goals) if setup_goals else 'true'
    main_str = goals[main_idx]

    # Якщо GridVar не визначено, витягуємо аргумент з main_str
    gvar = var_name
    if not gvar:
        m_arg = re.search(r'\(([^,)]+)\)', main_str)
        if m_arg:
            gvar = m_arg.group(1).strip()
    if not gvar or not re.match(r'^[A-Z_][A-Za-z0-9_]*$', gvar):
        return None, None

    strat_atom = 'ff' if strategy in ('ff', 'ffc') else 'leftmost'
    trace_q = (
        f"viz_pl_trace_sudoku(({setup_str}), ({main_str}), {gvar}, "
        f"{strat_atom}, 160, VizInit, VizStages, VizSteps)."
    )
    res = prolog_thread.query(trace_q)
    if not isinstance(res, list) or not res or not isinstance(res[0], dict):
        return None, None

    row0 = res[0]
    init_grid, init_doms = _decode_prolog_snap(row0.get('VizInit'), size)
    if init_grid is None:
        return None, None

    steps = []
    clues = sum(1 for r in init_grid for x in r if x > 0)
    steps.append({
        "kind": "init",
        "title": "Початкова умова задачі",
        "code": setup_str if setup_str != 'true' else main_str,
        "detail": f"Зчитано {clues} початкових підказок і {size * size - clues} невідомих змінних (порожніх клітинок).",
        "grid": init_grid,
        "domains": init_doms,
        "active_cell": None,
        "active_value": None,
        "changed_cells": [],
        "deduced_cells": [],
        "highlight_scope": None,
    })

    prev_g, prev_d = init_grid, init_doms
    seen_all_distinct_count = 0
    raw_stages = row0.get('VizStages') or []
    for st in raw_stages:
        if not isinstance(st, dict) or st.get('functor') != 'stage':
            continue
        args = st.get('args', [])
        if len(args) != 2:
            continue
        g_atom, snap = str(args[0]), args[1]
        cur_g, cur_d = _decode_prolog_snap(snap, size)
        if cur_g is None:
            continue
        changed, deduced = _diff_sudoku_snapshots(prev_g, prev_d, cur_g, cur_d, init_grid)
        if not changed and prev_g is not None:
            continue

        kind, title, code_str = _classify_sudoku_goal(g_atom, code_meta.get("constraints", []))
        if 'all_distinct' in g_atom.lower() or 'all_different' in g_atom.lower():
            seen_all_distinct_count += 1
            if seen_all_distinct_count == 1:
                kind = 'rows'
                title = 'Обмеження рядків (all_distinct)'
                code_str = next((c for c in code_meta.get("constraints", []) if 'all_distinct' in c and 'Row' in c), 'maplist(all_distinct, Rows)')
            elif seen_all_distinct_count == 2:
                kind = 'cols'
                title = 'Обмеження стовпців (all_distinct)'
                code_str = next((c for c in code_meta.get("constraints", []) if 'all_distinct' in c and 'Col' in c), 'maplist(all_distinct, Columns)')

        new_deduced = sum(1 for r in range(size) for c in range(size) if prev_g[r][c] == 0 and cur_g[r][c] > 0)
        detail = f"Оновлено домени у {len(changed)} клітинках."
        if new_deduced > 0:
            detail += f" Автоматично виведено {new_deduced} однозначних клітинок (поширення обмежень)!"

        steps.append({
            "kind": kind,
            "title": title,
            "code": code_str,
            "detail": detail,
            "grid": cur_g,
            "domains": cur_d,
            "active_cell": None,
            "active_value": None,
            "changed_cells": changed,
            "deduced_cells": deduced,
            "highlight_scope": kind if kind in ('rows', 'cols', 'blocks') else None,
        })
        prev_g, prev_d = cur_g, cur_d

    # Кроки пошуку (labeling + backtracking)
    raw_steps = row0.get('VizSteps') or []
    for ev in raw_steps:
        if not isinstance(ev, dict) or ev.get('functor') != 'step':
            continue
        args = ev.get('args', [])
        if len(args) != 6:
            continue
        ev_kind, r1, c1, val, cand_vals, snap = args
        r0 = (r1 - 1) if isinstance(r1, int) and r1 > 0 else 0
        c0 = (c1 - 1) if isinstance(c1, int) and c1 > 0 else 0
        dom_str = '{' + ', '.join(str(x) for x in (cand_vals if isinstance(cand_vals, list) else [])) + '}'

        if ev_kind == 'assign':
            cur_g, cur_d = _decode_prolog_snap(snap, size)
            if cur_g is None:
                continue
            changed, deduced = _diff_sudoku_snapshots(prev_g, prev_d, cur_g, cur_d, init_grid)
            extra_deduced = max(0, sum(1 for r in range(size) for c in range(size) if prev_g[r][c] == 0 and cur_g[r][c] > 0) - 1)
            detail = f"Пошук ({strat_atom}): для комірки ({r1}, {c1}) з домену {dom_str} обрано значення {val}."
            if extra_deduced > 0:
                detail += f" Поширення обмежень CLP(FD) одразу вивело ще {extra_deduced} комірок!"
            steps.append({
                "kind": "assign",
                "title": f"Підбір ({r1}, {c1}) = {val}",
                "code": f"V({r1},{c1}) #= {val}",
                "detail": detail,
                "grid": cur_g,
                "domains": cur_d,
                "active_cell": [r0, c0],
                "active_value": val,
                "changed_cells": changed,
                "deduced_cells": deduced,
                "highlight_scope": "cell",
            })
            prev_g, prev_d = cur_g, cur_d
        elif ev_kind in ('backtrack', 'conflict'):
            steps.append({
                "kind": str(ev_kind),
                "title": f"Відкат (Backtrack) у ({r1}, {c1}) ≠ {val}" if ev_kind == 'backtrack' else f"Конфлікт ({r1}, {c1}) = {val}",
                "code": f"fail -> backtrack({r1}, {c1})",
                "detail": f"Гілка зі значенням {val} у комірці ({r1}, {c1}) зайшла в тупик. Prolog відкочується та перевіряє наступне значення з {dom_str}.",
                "grid": prev_g,
                "domains": prev_d,
                "active_cell": [r0, c0],
                "active_value": val,
                "changed_cells": [[r0, c0]],
                "deduced_cells": [[r, c] for r in range(size) for c in range(size) if init_grid[r][c] == 0 and prev_g[r][c] > 0],
                "highlight_scope": "cell",
            })

    return init_grid, steps


def _replay_sudoku_processes_python(init_grid, final_grid, code_meta):
    """Детерміноване відтворення процесів Судоку (домени -> рядки -> стовпці -> блоки -> пошук + backtracking)."""
    n = len(init_grid)
    b = int(math.isqrt(n))
    full_dom = list(range(1, n + 1))
    constraints = code_meta.get("constraints", [])
    strategy = code_meta.get("strategy", "leftmost")

    def copy_g(g):
        return [row[:] for row in g]

    def copy_d(d):
        return [[cell[:] for cell in row] for row in d]

    steps = []
    clues = sum(1 for r in init_grid for x in r if x > 0)
    empty_doms = [[[] for _ in range(n)] for _ in range(n)]
    steps.append({
        "kind": "init",
        "title": "Початкова умова задачі",
        "code": "Rows = [[...]]",
        "detail": f"Зчитано {clues} початкових цифр і {n * n - clues} порожніх клітинок з вашого коду.",
        "grid": copy_g(init_grid),
        "domains": copy_d(empty_doms),
        "active_cell": None,
        "active_value": None,
        "changed_cells": [],
        "deduced_cells": [],
        "highlight_scope": None,
    })

    # Етап 1: Домени ins 1..N
    cur_g = copy_g(init_grid)
    cur_d = [[([] if cur_g[r][c] > 0 else full_dom[:]) for c in range(n)] for r in range(n)]
    changed_all = [[r, c] for r in range(n) for c in range(n) if cur_g[r][c] == 0]
    steps.append({
        "kind": "domain",
        "title": f"Ініціалізація доменів (1..{n})",
        "code": next((c for c in constraints if 'ins' in c.lower()), f"Vs ins 1..{n}"),
        "detail": f"Кожна порожня клітинка отримує початковий домен кандидатів {{1..{n}}}.",
        "grid": copy_g(cur_g),
        "domains": copy_d(cur_d),
        "active_cell": None,
        "active_value": None,
        "changed_cells": changed_all,
        "deduced_cells": [],
        "highlight_scope": None,
    })

    # Етап 2: Обмеження рядків
    changed_rows = []
    for r in range(n):
        used = {cur_g[r][c] for c in range(n) if cur_g[r][c] > 0}
        for c in range(n):
            if cur_g[r][c] == 0:
                nd = [v for v in cur_d[r][c] if v not in used]
                if nd != cur_d[r][c]:
                    cur_d[r][c] = nd
                    changed_rows.append([r, c])
    if changed_rows:
        steps.append({
            "kind": "rows",
            "title": "Обмеження рядків (all_distinct)",
            "code": next((c for c in constraints if 'all_distinct' in c and 'Row' in c), "maplist(all_distinct, Rows)"),
            "detail": f"Виключено вже зайняті цифри у рядках — звужено домени у {len(changed_rows)} клітинках.",
            "grid": copy_g(cur_g),
            "domains": copy_d(cur_d),
            "active_cell": None,
            "active_value": None,
            "changed_cells": changed_rows,
            "deduced_cells": [],
            "highlight_scope": "rows",
        })

    # Етап 3: Обмеження стовпців
    changed_cols = []
    for c in range(n):
        used = {cur_g[r][c] for r in range(n) if cur_g[r][c] > 0}
        for r in range(n):
            if cur_g[r][c] == 0:
                nd = [v for v in cur_d[r][c] if v not in used]
                if nd != cur_d[r][c]:
                    cur_d[r][c] = nd
                    changed_cols.append([r, c])
    if changed_cols:
        steps.append({
            "kind": "cols",
            "title": "Обмеження стовпців (transpose + all_distinct)",
            "code": next((c for c in constraints if 'transpose' in c), "transpose(Rows, Columns), maplist(all_distinct, Columns)"),
            "detail": f"Виключено вже зайняті цифри у стовпцях — звужено домени у {len(changed_cols)} клітинках.",
            "grid": copy_g(cur_g),
            "domains": copy_d(cur_d),
            "active_cell": None,
            "active_value": None,
            "changed_cells": changed_cols,
            "deduced_cells": [],
            "highlight_scope": "cols",
        })

    # Етап 4: Обмеження блоків BxB
    changed_boxes = []
    for br in range(0, n, b):
        for bc in range(0, n, b):
            used = {cur_g[r][c] for r in range(br, br + b) for c in range(bc, bc + b) if cur_g[r][c] > 0}
            for r in range(br, br + b):
                for c in range(bc, bc + b):
                    if cur_g[r][c] == 0:
                        nd = [v for v in cur_d[r][c] if v not in used]
                        if nd != cur_d[r][c]:
                            cur_d[r][c] = nd
                            changed_boxes.append([r, c])
    if changed_boxes:
        box_detail = f"Виключено зайняті цифри у квадратах {b}×{b} — звужено домени у {len(changed_boxes)} клітинках."
    else:
        box_detail = f"Перевірено обмеження у квадратах {b}×{b} (усі конфліктні цифри вже були виключені рядками та стовпцями)."
    steps.append({
        "kind": "blocks",
        "title": f"Обмеження блоків {b}×{b} (blocks)",
        "code": next((c for c in constraints if 'blocks' in c.lower()), f"blocks(...) ({b}x{b})"),
        "detail": box_detail,
        "grid": copy_g(cur_g),
        "domains": copy_d(cur_d),
        "active_cell": None,
        "active_value": None,
        "changed_cells": changed_boxes,
        "deduced_cells": [],
        "highlight_scope": "blocks",
    })

    def propagate(g, d):
        """Поширення обмежень (Naked Singles) як у CLP(FD). Повертає (ok, deduced_list)."""
        ded = []
        while True:
            progressed = False
            for r in range(n):
                for c in range(n):
                    if g[r][c] == 0:
                        if len(d[r][c]) == 0:
                            return False, ded
                        if len(d[r][c]) == 1:
                            val = d[r][c][0]
                            g[r][c] = val
                            d[r][c] = []
                            ded.append([r, c])
                            progressed = True
                            # Видаляємо val з сусідів
                            br, bc = (r // b) * b, (c // b) * b
                            for k in range(n):
                                if g[r][k] == 0 and val in d[r][k]:
                                    d[r][k] = [x for x in d[r][k] if x != val]
                                    if not d[r][k]:
                                        return False, ded
                                if g[k][c] == 0 and val in d[k][c]:
                                    d[k][c] = [x for x in d[k][c] if x != val]
                                    if not d[k][c]:
                                        return False, ded
                            for rr in range(br, br + b):
                                for cc in range(bc, bc + b):
                                    if g[rr][cc] == 0 and val in d[rr][cc]:
                                        d[rr][cc] = [x for x in d[rr][cc] if x != val]
                                        if not d[rr][cc]:
                                            return False, ded
            if not progressed:
                return True, ded

    deduced_all = set()
    ok_prop, prop_ded = propagate(cur_g, cur_d)
    if ok_prop and prop_ded:
        for rc in prop_ded:
            deduced_all.add(tuple(rc))
        steps.append({
            "kind": "constraint",
            "title": f"Поширення обмежень: виведено {len(prop_ded)} клітинок",
            "code": "CLP(FD) propagation",
            "detail": f"Клітинки з єдиним кандидатом у домені автоматично заповнені без перебору ({len(prop_ded)} шт.).",
            "grid": copy_g(cur_g),
            "domains": copy_d(cur_d),
            "active_cell": None,
            "active_value": None,
            "changed_cells": prop_ded,
            "deduced_cells": [list(x) for x in deduced_all],
            "highlight_scope": None,
        })

    # Реальний пошук з backtracking (обмеження 140 кроків)
    max_search_steps = 140
    search_count = [0]

    def search(g, d):
        # Вибір наступної порожньої клітинки за стратегією коду
        empties = [(len(d[r][c]), r, c) for r in range(n) for c in range(n) if g[r][c] == 0]
        if not empties:
            return True
        if strategy in ('ff', 'ffc'):
            empties.sort(key=lambda x: (x[0], x[1], x[2]))
        else:
            empties.sort(key=lambda x: (x[1], x[2]))
        _, r, c = empties[0]
        cands = d[r][c][:]
        dom_str = '{' + ', '.join(str(x) for x in cands) + '}'

        for val in cands:
            ng, nd = copy_g(g), copy_d(d)
            ng[r][c] = val
            nd[r][c] = []
            br, bc = (r // b) * b, (c // b) * b
            conflict = False
            for k in range(n):
                if ng[r][k] == 0 and val in nd[r][k]:
                    nd[r][k] = [x for x in nd[r][k] if x != val]
                    if not nd[r][k]:
                        conflict = True
                if ng[k][c] == 0 and val in nd[k][c]:
                    nd[k][c] = [x for x in nd[k][c] if x != val]
                    if not nd[k][c]:
                        conflict = True
            for rr in range(br, br + b):
                for cc in range(bc, bc + b):
                    if ng[rr][cc] == 0 and val in nd[rr][cc]:
                        nd[rr][cc] = [x for x in nd[rr][cc] if x != val]
                        if not nd[rr][cc]:
                            conflict = True
            extra_ded = []
            if not conflict:
                ok_p, extra_ded = propagate(ng, nd)
                conflict = not ok_p

            if not conflict:
                if search_count[0] < max_search_steps:
                    search_count[0] += 1
                    detail = f"Пошук ({strategy}): у клітинку ({r + 1}, {c + 1}) підставлено {val} з домену {dom_str}."
                    if extra_ded:
                        detail += f" Поширення обмежень заповнило ще {len(extra_ded)} клітинок."
                    steps.append({
                        "kind": "assign",
                        "title": f"Підбір ({r + 1}, {c + 1}) = {val}",
                        "code": f"label: ({r + 1},{c + 1}) = {val}",
                        "detail": detail,
                        "grid": copy_g(ng),
                        "domains": copy_d(nd),
                        "active_cell": [r, c],
                        "active_value": val,
                        "changed_cells": [[r, c]] + extra_ded,
                        "deduced_cells": [list(x) for x in deduced_all] + extra_ded,
                        "highlight_scope": "cell",
                    })
                if search(ng, nd):
                    return True
                if search_count[0] < max_search_steps:
                    search_count[0] += 1
                    steps.append({
                        "kind": "backtrack",
                        "title": f"Відкат (Backtrack) у ({r + 1}, {c + 1}) ≠ {val}",
                        "code": f"fail -> backtrack({r + 1}, {c + 1})",
                        "detail": f"Значення {val} у ({r + 1}, {c + 1}) не веде до розв'язку — відкат до попередньої точки вибору.",
                        "grid": copy_g(g),
                        "domains": copy_d(d),
                        "active_cell": [r, c],
                        "active_value": val,
                        "changed_cells": [[r, c]],
                        "deduced_cells": [list(x) for x in deduced_all],
                        "highlight_scope": "cell",
                    })
            else:
                if search_count[0] < max_search_steps:
                    search_count[0] += 1
                    steps.append({
                        "kind": "conflict",
                        "title": f"Конфлікт ({r + 1}, {c + 1}) = {val}",
                        "code": f"domain_wipeout({r + 1}, {c + 1})",
                        "detail": f"Підстановка {val} обнуляє домен сусідньої клітинки — гілка відсічена.",
                        "grid": copy_g(g),
                        "domains": copy_d(d),
                        "active_cell": [r, c],
                        "active_value": val,
                        "changed_cells": [[r, c]],
                        "deduced_cells": [list(x) for x in deduced_all],
                        "highlight_scope": "cell",
                    })
        return False

    if ok_prop and any(cur_g[r][c] == 0 for r in range(n) for c in range(n)):
        search(cur_g, cur_d)

    # Фінальне рішення точно з SWI-Prolog
    if final_grid:
        steps.append({
            "kind": "solved",
            "title": "Судоку успішно розв'язано!",
            "code": "all_distinct OK",
            "detail": f"Усі {n} рядків, {n} стовпців та {n} блоків {b}×{b} містять унікальні числа від 1 до {n}.",
            "grid": final_grid,
            "domains": [[[] for _ in range(n)] for _ in range(n)],
            "active_cell": None,
            "active_value": None,
            "changed_cells": [],
            "deduced_cells": [list(x) for x in deduced_all],
            "highlight_scope": None,
        })
    return steps


def _build_sudoku_viz(rules, query, result, prolog_thread, code_meta):
    solutions, var_name, has_unbound = _extract_sudoku_solutions(result)
    note = None

    # Якщо користувач не викликав label(Rows), додатково отримуємо рішення для показу
    if not solutions and has_unbound and var_name and prolog_thread is not None:
        q_no_dot = query.strip().rstrip('.')
        try:
            extra = prolog_thread.query(f"once((({q_no_dot}), maplist(label, {var_name}))).")
            extra_sols, _, _ = _extract_sudoku_solutions(extra)
            if extra_sols:
                solutions = extra_sols
                note = f"У запиті не було викликано label — показано поширення обмежень CLP(FD) і розв'язання через maplist(label, {var_name})."
        except Exception:
            pass

    if not solutions:
        # Перевіримо, чи можна показати хоча б початкову сітку з коду
        init_guess = _parse_sudoku_grid_literal(_strip_comments(query)) or _parse_sudoku_grid_literal(_strip_comments(rules))
        if not init_guess:
            return None
        size = len(init_guess)
        b = int(math.isqrt(size))
        return {
            "type": "sudoku",
            "size": size,
            "box_size": b,
            "source": "code_replay",
            "source_label": "🔍 Аналіз коду (рішень не знайдено)",
            "note": "Prolog не повернув заповненого рішення для цього запиту — показано початкову дошку з коду.",
            "initial_grid": init_guess,
            "solutions": [],
            "total_solutions": 0,
            "code_params": code_meta,
            "steps": [{
                "kind": "init",
                "title": "Початкова умова Судоку",
                "code": query.strip(),
                "detail": "Рішення не знайдено (False / Fail).",
                "grid": init_guess,
                "domains": [[[] for _ in range(size)] for _ in range(size)],
                "active_cell": None,
                "active_value": None,
                "changed_cells": [],
                "deduced_cells": [],
                "highlight_scope": None,
            }],
        }

    final_grid = solutions[0]
    size = len(final_grid)
    b = int(math.isqrt(size))
    init_grid = _extract_sudoku_initial_from_source(rules, query, size)

    source = "code_replay"
    source_label = "🔍 Аналіз процесів із коду Prolog"
    steps = None

    if prolog_thread is not None and code_meta.get("uses_clpfd"):
        hpath = _consult_viz_helpers(prolog_thread)
        try:
            live_init, live_steps = _try_live_sudoku_trace(
                rules, query, var_name, size, code_meta.get("strategy", "leftmost"), code_meta, prolog_thread
            )
            if live_init is not None and live_steps and len(live_steps) >= 2:
                init_grid = live_init
                steps = live_steps
                # Додаємо фінальний крок, якщо останній ще не solved
                if steps[-1]["kind"] != "solved":
                    steps.append({
                        "kind": "solved",
                        "title": "Судоку успішно розв'язано!",
                        "code": "all_distinct OK",
                        "detail": f"Усі {size} рядків, {size} стовпців та {size} блоків {b}×{b} задовольняють обмеження.",
                        "grid": final_grid,
                        "domains": [[[] for _ in range(size)] for _ in range(size)],
                        "active_cell": None,
                        "active_value": None,
                        "changed_cells": [],
                        "deduced_cells": steps[-1].get("deduced_cells", []),
                        "highlight_scope": None,
                    })
                source = "live_prolog"
                source_label = "⚡ Жива траса процесів SWI-Prolog"
        except Exception:
            steps = None
        finally:
            if hpath and os.path.exists(hpath):
                try:
                    os.remove(hpath)
                except Exception:
                    pass

    if not steps:
        steps = _replay_sudoku_processes_python(init_grid, final_grid, code_meta)

    return {
        "type": "sudoku",
        "size": size,
        "box_size": b,
        "source": source,
        "source_label": source_label,
        "note": note,
        "initial_grid": init_grid,
        "solutions": solutions[:25],
        "total_solutions": len(result) if isinstance(result, list) else len(solutions),
        "code_params": code_meta,
        "steps": steps,
    }


# =============================================================================
# CHESS: ВИЗНАЧЕННЯ ФІГУРИ, ПАРАМЕТРІВ З КОДУ, ПРАВИЛ ХОДУ ТА АНІМАЦІЇ
# =============================================================================

def _detect_chess_piece(rules, query, result):
    """Визначає шахову фігуру з коду, запиту, коментарів або правил руху."""
    # 1. Зі самого запиту (найвищий пріоритет)
    p = _normalize_piece_name(query)
    if p:
        return p
    # 2. З термів результату (напр., knight(1,2), queen(2,4))
    if isinstance(result, list) and result and isinstance(result[0], dict):
        for v in result[0].values():
            if isinstance(v, list):
                for item in v[:10]:
                    parsed = _parse_coord_term(item)
                    if parsed and parsed[2]:
                        return parsed[2]
    # 3. З коду та коментарів rules
    p = _normalize_piece_name(rules)
    if p:
        return p
    # 4. За математичною формулою руху/атаки у коді
    clean = _strip_comments(rules)
    if re.search(r'\(\s*1\s*,\s*2\s*\)|abs\s*\([^)]+\)\s*\*\s*abs\s*\([^)]+\)\s*=:=?\s*2', clean):
        return 'knight'
    if re.search(r'Q0\s*-\s*Q\s*#\\=|abs\s*\([^)]+\)\s*=\\=\s*abs\s*\(', clean):
        if re.search(r'all_distinct|all_different|=\s*\\=', clean):
            return 'queen'
        return 'bishop'
    if re.search(r'abs\s*\([^)]+\)\s*=<\s*1', clean):
        return 'king'
    if re.search(r'all_distinct', clean):
        return 'rook'
    return 'custom'


def _extract_custom_deltas(rules):
    """Шукає у коді явні списки зсувів [(DX, DY), ...] або факти кроку."""
    clean = _strip_comments(rules)
    deltas = []
    # Формат [(1,2), (2,1), ...] або [1/2, 2/1, ...] або [1-2, ...]
    for m in re.finditer(r'\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)', clean):
        dr, dc = int(m.group(1)), int(m.group(2))
        if (dr != 0 or dc != 0) and abs(dr) <= 8 and abs(dc) <= 8:
            if [dr, dc] not in deltas:
                deltas.append([dr, dc])
    return deltas if len(deltas) >= 2 else []


def _extract_board_dims_from_code(rules, query):
    """Зчитує розмір дошки (rows, cols) із запиту або коду Prolog."""
    clean = _strip_comments(rules)
    # board(R, C, ...) або size(R, C)
    m2 = re.search(r'\b(?:board|size|dim|grid)\s*\(\s*(\d+)\s*,\s*(\d+)', query + "\n" + clean)
    if m2:
        r, c = int(m2.group(1)), int(m2.group(2))
        if 2 <= r <= 16 and 2 <= c <= 16:
            return r, c
    # queens(N, ...), knight_tour(N, ...), rooks(N, ...), bishops(N, ...)
    m1 = re.search(r'\b(?:queens|n_queens|nqueens|knight_tour|knights_tour|knights|rooks|bishops|kings|pawns|tour|chess|board_size|size)\s*\(\s*(\d+)', query + "\n" + clean)
    if m1:
        n = int(m1.group(1))
        if 2 <= n <= 16:
            return n, n
    # ins 1..N або between(1, N, ...)
    m_ins = re.search(r'\bins\s+1\.\.(\d+)|between\s*\(\s*1\s*,\s*(\d+)\s*,', clean)
    if m_ins:
        n = int(m_ins.group(1) or m_ins.group(2))
        if 2 <= n <= 16:
            return n, n
    # X =< N, Y =< M
    bounds = [int(x) for x in re.findall(r'[XYRC]\d?\s*=<\s*(\d+)', clean) if 2 <= int(x) <= 16]
    if bounds:
        n = max(bounds)
        return n, n
    return None, None


def _probe_user_move_predicate(rules, rows, cols, zero_indexed, prolog_thread):
    """Якщо у коді є предикат ходу/атаки (move/2, jump/2, move/4, knight_move/4 тощо),
    запитує його напряму у SWI-Prolog для побудови точної карти ходів move_map."""
    if prolog_thread is None or rows * cols > 144:
        return None, None

    clean = _strip_comments(rules)
    move_names = (
        'move', 'jump', 'step', 'knight_move', 'queen_move', 'rook_move',
        'bishop_move', 'king_move', 'pawn_move', 'chess_move', 'can_move',
        'valid_move', 'next_move', 'next_pos', 'attack', 'attacks', 'threat',
        'move_knight', 'move_rook', 'move_bishop', 'move_king', 'move_queen', 'move_pawn'
    )
    candidates = []
    for m in re.finditer(r'(?m)^\s*([a-z][a-zA-Z0-9_]*)\s*\(([^)]*)\)\s*(?::-|\.)', clean):
        pname = m.group(1)
        if pname.lower() in move_names or any(k in pname.lower() for k in ('move', 'jump', 'attack', 'step')):
            raw_args = _split_top_level_goals(m.group(2))
            arity = len(raw_args)
            if arity in (2, 3, 4, 5):
                candidates.append((pname, arity, raw_args))

    if not candidates:
        return None, None

    min_v = 0 if zero_indexed else 1
    max_r = rows - 1 if zero_indexed else rows
    max_c = cols - 1 if zero_indexed else cols

    def detect_pair_fmt(arg_str):
        a = arg_str.strip()
        if '/' in a:
            return lambda x, y: f"{x}/{y}"
        if '-' in a:
            return lambda x, y: f"{x}-{y}"
        if a.startswith('(') and ',' in a:
            return lambda x, y: f"({x}, {y})"
        if a.startswith('[') and ',' in a:
            return lambda x, y: f"[{x}, {y}]"
        mf = re.match(r'^([a-z][a-zA-Z0-9_]*)\s*\(', a)
        if mf:
            fn = mf.group(1)
            return lambda x, y: f"{fn}({x}, {y})"
        return None

    seen_sig = set()
    for pname, arity, raw_args in candidates:
        sig = f"{pname}/{arity}"
        if sig in seen_sig:
            continue
        seen_sig.add(sig)

        goal_variants = []
        if arity == 4:
            goal_variants.append(f"{pname}(__X1, __Y1, __X2, __Y2)")
        elif arity == 5:
            goal_variants.append(f"{pname}({rows}, __X1, __Y1, __X2, __Y2)")
        elif arity == 2:
            fmt = detect_pair_fmt(raw_args[0]) or detect_pair_fmt(raw_args[1])
            if fmt:
                goal_variants.append(f"{pname}({fmt('__X1', '__Y1')}, {fmt('__X2', '__Y2')})")
            else:
                for fn in (
                    lambda x, y: f"{x}/{y}",
                    lambda x, y: f"({x},{y})",
                    lambda x, y: f"[{x},{y}]",
                    lambda x, y: f"{x}-{y}",
                    lambda x, y: f"pos({x},{y})",
                ):
                    goal_variants.append(f"{pname}({fn('__X1', '__Y1')}, {fn('__X2', '__Y2')})")
        elif arity == 3:
            fmt = detect_pair_fmt(raw_args[1]) or detect_pair_fmt(raw_args[2])
            if fmt:
                goal_variants.append(f"{pname}({rows}, {fmt('__X1', '__Y1')}, {fmt('__X2', '__Y2')})")

        for g_expr in goal_variants:
            probe_q = (
                f"findall([__X1, __Y1, __Ts], ("
                f"between({min_v}, {max_r}, __X1), "
                f"between({min_v}, {max_c}, __Y1), "
                f"findall([__X2, __Y2], ("
                f"catch(({g_expr}), _, fail), "
                f"integer(__X2), integer(__Y2), "
                f"__X2 >= {min_v}, __X2 =< {max_r}, "
                f"__Y2 >= {min_v}, __Y2 =< {max_c}"
                f"), __RawTs), "
                f"sort(__RawTs, __Ts), __Ts \\= []"
                f"), __VizMoveMap)."
            )
            try:
                res = prolog_thread.query(probe_q)
                if isinstance(res, list) and res and isinstance(res[0], dict):
                    raw_map = res[0].get('__VizMoveMap')
                    if isinstance(raw_map, list) and len(raw_map) > 0:
                        move_map = {}
                        for entry in raw_map:
                            if isinstance(entry, list) and len(entry) == 3:
                                x1, y1, ts = entry
                                r1 = x1 if zero_indexed else x1 - 1
                                c1 = y1 if zero_indexed else y1 - 1
                                targets = []
                                for t in ts:
                                    if isinstance(t, list) and len(t) == 2:
                                        r2 = t[0] if zero_indexed else t[0] - 1
                                        c2 = t[1] if zero_indexed else t[1] - 1
                                        if 0 <= r2 < rows and 0 <= c2 < cols:
                                            targets.append([r2, c2])
                                if targets:
                                    move_map[f"{r1},{c1}"] = targets
                        if move_map:
                            return move_map, sig
            except Exception:
                continue

    return None, None


def _probe_user_obstacles(rules, rows, cols, zero_indexed, prolog_thread):
    if prolog_thread is None:
        return []
    clean = _strip_comments(rules)
    obs = []
    for pname in ('blocked', 'obstacle', 'wall', 'forbidden'):
        if re.search(rf'\b{pname}\s*\(', clean):
            try:
                res = prolog_thread.query(f"findall([__X, __Y], catch({pname}(__X, __Y), _, fail), __Obs).")
                if isinstance(res, list) and res and isinstance(res[0], dict):
                    for item in res[0].get('__Obs', []):
                        if isinstance(item, list) and len(item) == 2 and all(isinstance(v, int) for v in item):
                            r = item[0] if zero_indexed else item[0] - 1
                            c = item[1] if zero_indexed else item[1] - 1
                            if 0 <= r < rows and 0 <= c < cols and [r, c] not in obs:
                                obs.append([r, c])
            except Exception:
                pass
    return obs


def _piece_attacks_py(r1, c1, r2, c2, piece_id, move_map=None, custom_deltas=None):
    if move_map is not None:
        return [r2, c2] in move_map.get(f"{r1},{c1}", [])
    dr, dc = abs(r1 - r2), abs(c1 - c2)
    if piece_id == 'queen':
        return r1 == r2 or c1 == c2 or dr == dc
    if piece_id == 'rook':
        return r1 == r2 or c1 == c2
    if piece_id == 'bishop':
        return dr == dc and dr > 0
    if piece_id == 'knight':
        return (dr == 1 and dc == 2) or (dr == 2 and dc == 1)
    if piece_id == 'king':
        return max(dr, dc) == 1
    if piece_id == 'pawn':
        return dr == 1 and dc == 1
    if custom_deltas:
        return [r2 - r1, c2 - c1] in custom_deltas
    return r1 == r2 or c1 == c2 or dr == dc


def _conflict_reason_text(r1, c1, r2, c2, piece_id, code_meta):
    dr, dc = abs(r1 - r2), abs(c1 - c2)
    constraints = code_meta.get("constraints", [])
    if c1 == c2:
        code = next((c for c in constraints if 'all_distinct' in c or 'all_different' in c), "all_distinct(Qs)")
        return code, f"Конфлікт по вертикалі (стовпець {c2 + 1} вже зайнятий фігурою на ({r1 + 1}, {c1 + 1}))."
    if r1 == r2:
        return "row_distinct", f"Конфлікт по горизонталі (рядок {r2 + 1} вже зайнятий фігурою на ({r1 + 1}, {c1 + 1}))."
    if dr == dc:
        code = next((c for c in constraints if '#\\=' in c or 'abs' in c), "Q0 - Q #\\= D0")
        return code, f"Конфлікт по діагоналі: фігура на ({r1 + 1}, {c1 + 1}) атакує ({r2 + 1}, {c2 + 1}) (|Δr| = |Δc| = {dr})."
    if (dr == 1 and dc == 2) or (dr == 2 and dc == 1):
        return "knight_attack", f"Конфлікт: кінь на ({r1 + 1}, {c1 + 1}) б'є клітинку ({r2 + 1}, {c2 + 1}) ходом «Г»."
    return "attack_constraint", f"Клітинка ({r2 + 1}, {c2 + 1}) знаходиться під боєм фігури на ({r1 + 1}, {c1 + 1})."


def _build_placement_trace(rows, cols, piece_id, piece_symbol, target_pieces, zero_indexed, move_map, custom_deltas, code_meta, run_backtrack_search=True):
    """Будує анімовану трасу розміщення фігур (із реальним пошуком + backtracking для N<=8 або покроковим розміщенням)."""
    steps = [{
        "kind": "init",
        "title": f"Порожня шахова дошка {rows}×{cols}",
        "code": f"length(Qs, {rows}), ins 1..{cols}",
        "detail": f"Починаємо розміщення фігур ({CHESS_PIECES_META.get(piece_id, CHESS_PIECES_META['custom'])['name_uk']}) згідно з обмеженнями вашого коду.",
        "pieces": [],
        "active_sq": None,
        "from_sq": None,
        "conflict_from": None,
        "visited": [],
    }]

    # Перевіряємо, чи це класична задача "по одній фігурі в рядок" (N-Queens, N-Rooks тощо)
    is_one_per_row = (
        run_backtrack_search
        and len(target_pieces) == rows
        and rows <= 8
        and sorted(p["r"] for p in target_pieces) == list(range(rows))
        and all(p["piece"] == piece_id for p in target_pieces)
    )

    if is_one_per_row:
        placed = []  # [(r, c)]
        max_steps = 120
        target_cols = [p["c"] for p in sorted(target_pieces, key=lambda x: x["r"])]

        def snapshot_pieces(extra=None):
            arr = []
            for r, c in placed:
                arr.append({
                    "id": f"row-{r}",
                    "r": r,
                    "c": c,
                    "piece": piece_id,
                    "symbol": piece_symbol,
                    "state": "ok",
                })
            if extra is not None:
                arr.append(extra)
            return arr

        def dfs(r):
            if r == rows:
                return [c for _, c in placed] == target_cols
            for c in range(cols):
                if len(steps) >= max_steps:
                    return False
                disp_r = r if zero_indexed else r + 1
                disp_c = c if zero_indexed else c + 1
                attacker = None
                for pr, pc in placed:
                    if _piece_attacks_py(pr, pc, r, c, piece_id, move_map, custom_deltas):
                        attacker = (pr, pc)
                        break

                if attacker is not None:
                    code_c, detail_c = _conflict_reason_text(attacker[0], attacker[1], r, c, piece_id, code_meta)
                    steps.append({
                        "kind": "conflict",
                        "title": f"Перевірка ({disp_r}, {disp_c}) — під боєм!",
                        "code": code_c,
                        "detail": detail_c,
                        "pieces": snapshot_pieces({
                            "id": f"row-{r}",
                            "r": r,
                            "c": c,
                            "piece": piece_id,
                            "symbol": piece_symbol,
                            "state": "conflict",
                        }),
                        "active_sq": [r, c],
                        "from_sq": None,
                        "conflict_from": [attacker[0], attacker[1]],
                        "visited": [],
                    })
                    continue

                placed.append((r, c))
                steps.append({
                    "kind": "place",
                    "title": f"Фігура {r + 1} поставлена на ({disp_r}, {disp_c})",
                    "code": f"Q{r + 1} = {disp_c}",
                    "detail": f"Клітинка ({disp_r}, {disp_c}) безпечна — жодна з попередніх фігур її не атакує.",
                    "pieces": snapshot_pieces(),
                    "active_sq": [r, c],
                    "from_sq": None,
                    "conflict_from": None,
                    "visited": [],
                })
                if dfs(r + 1):
                    return True
                placed.pop()
                if len(steps) < max_steps:
                    steps.append({
                        "kind": "backtrack",
                        "title": f"Відкат (Backtrack) з ({disp_r}, {disp_c})",
                        "code": f"backtrack(row={disp_r})",
                        "detail": f"Для наступних рядків немає безпечних клітинок — прибираємо фігуру з ({disp_r}, {disp_c}) і пробуємо далі.",
                        "pieces": snapshot_pieces(),
                        "active_sq": [r, c],
                        "from_sq": None,
                        "conflict_from": None,
                        "visited": [],
                    })
            return False

        if dfs(0):
            final_pieces = [{
                "id": f"row-{p['r']}",
                "r": p["r"],
                "c": p["c"],
                "piece": p["piece"],
                "symbol": p["symbol"],
                "state": "ok",
            } for p in target_pieces]
            steps.append({
                "kind": "solved",
                "title": "Знайдено коректне розміщення!",
                "code": "safe OK",
                "detail": f"Усі {len(final_pieces)} фігур розміщені на дошці {rows}×{cols} без жодного конфлікту. Натисніть на будь-яку фігуру, щоб перевірити її зону бою.",
                "pieces": final_pieces,
                "active_sq": None,
                "from_sq": None,
                "conflict_from": None,
                "visited": [],
            })
            return steps

    # Фолбек / для великих N або довільного набору фігур: покрокове розміщення кожної фігури рішення
    steps = [steps[0]]
    cur = []
    for idx, p in enumerate(target_pieces):
        cur.append({
            "id": p["id"],
            "r": p["r"],
            "c": p["c"],
            "piece": p["piece"],
            "symbol": p["symbol"],
            "state": "active",
        })
        disp = [dict(x, state=("active" if i == len(cur) - 1 else "ok")) for i, x in enumerate(cur)]
        steps.append({
            "kind": "place",
            "title": f"Розміщення {p['symbol']} на {p['coord_label']}",
            "code": f"pos({p['coord_label']})",
            "detail": f"Фігура #{idx + 1} займає клітинку {p['coord_label']} відповідно до рішення Prolog.",
            "pieces": disp,
            "active_sq": [p["r"], p["c"]],
            "from_sq": None,
            "conflict_from": None,
            "visited": [],
        })
    steps.append({
        "kind": "solved",
        "title": "Рішення побудовано!",
        "code": "solution OK",
        "detail": f"Усі {len(target_pieces)} фігур на своїх позиціях. Натисніть на фігуру для перегляду її ходів/бою.",
        "pieces": [dict(x, state="ok") for x in cur],
        "active_sq": None,
        "from_sq": None,
        "conflict_from": None,
        "visited": [],
    })
    return steps


def _build_path_steps(path_pts, piece_id, piece_symbol, move_pred_sig):
    """Будує плавну анімацію руху однієї фігури по маршруту (напр., хід коня / пошук шляху)."""
    steps = []
    visited = []
    for idx, pt in enumerate(path_pts):
        r, c = pt["r"], pt["c"]
        visited.append([r, c, idx + 1])
        prev_pt = path_pts[idx - 1] if idx > 0 else None
        from_sq = [prev_pt["r"], prev_pt["c"]] if prev_pt else None
        if idx == 0:
            title = f"Старт фігури {piece_symbol} на {pt['coord_label']}"
            detail = f"Початкова позиція маршруту: {pt['coord_label']} (крок 1 з {len(path_pts)})."
            code = f"start = {pt['coord_label']}"
            kind = "init"
        else:
            dr = r - prev_pt["r"]
            dc = c - prev_pt["c"]
            title = f"Хід {idx}: {prev_pt['coord_label']} → {pt['coord_label']}"
            detail = f"Фігура {piece_symbol} переміщується на {pt['coord_label']} (зсув Δr={dr:+d}, Δc={dc:+d})."
            code = f"{move_pred_sig or 'move'}: {prev_pt['coord_label']} -> {pt['coord_label']}"
            kind = "solved" if idx == len(path_pts) - 1 else "move"

        steps.append({
            "kind": kind,
            "title": title,
            "code": code,
            "detail": detail,
            "pieces": [{
                "id": "mover",
                "r": r,
                "c": c,
                "piece": piece_id,
                "symbol": piece_symbol,
                "state": "active",
            }],
            "active_sq": [r, c],
            "from_sq": from_sq,
            "conflict_from": None,
            "visited": [v[:] for v in visited],
        })
    return steps


def _build_moves_steps(start_pt, targets, piece_id, piece_symbol, move_pred_sig):
    """Анімація демонстрації всіх знайдених можливих ходів фігури зі стартової клітинки."""
    sr, sc = start_pt["r"], start_pt["c"]
    steps = [{
        "kind": "init",
        "title": f"Позиція фігури {piece_symbol} на {start_pt['coord_label']}",
        "code": f"start = {start_pt['coord_label']}",
        "detail": f"Prolog знайшов {len(targets)} доступних ходів із клітинки {start_pt['coord_label']}.",
        "pieces": [{
            "id": "mover",
            "r": sr,
            "c": sc,
            "piece": piece_id,
            "symbol": piece_symbol,
            "state": "active",
        }],
        "active_sq": [sr, sc],
        "from_sq": None,
        "conflict_from": None,
        "visited": [[sr, sc, 0]],
    }]
    for idx, t in enumerate(targets):
        dr, dc = t["r"] - sr, t["c"] - sc
        steps.append({
            "kind": "solved" if idx == len(targets) - 1 else "try_move",
            "title": f"Можливий хід #{idx + 1}: {start_pt['coord_label']} → {t['coord_label']}",
            "code": f"{move_pred_sig or 'move'}({start_pt['coord_label']}, {t['coord_label']})",
            "detail": f"Дозволений кодом хід зі зсувом (Δr={dr:+d}, Δc={dc:+d}).",
            "pieces": [{
                "id": "mover",
                "r": t["r"],
                "c": t["c"],
                "piece": piece_id,
                "symbol": piece_symbol,
                "state": "active",
            }],
            "active_sq": [t["r"], t["c"]],
            "from_sq": [sr, sc],
            "conflict_from": None,
            "visited": [[sr, sc, 0], [t["r"], t["c"], idx + 1]],
        })
    return steps


def _extract_start_from_query(query):
    """Витягує початкову координату (r, c) з запиту типу knight_move(4, 4, X, Y) або move(4/4, Next)."""
    m_pair = re.search(r'\(\s*(\d+)\s*[/\-]\s*(\d+)\s*,', query)
    if m_pair:
        return int(m_pair.group(1)), int(m_pair.group(2))
    m_tuple = re.search(r'\(\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)\s*,', query)
    if m_tuple:
        return int(m_tuple.group(1)), int(m_tuple.group(2))
    m_pos = re.search(r'(?:pos|cell|sq|p)\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)', query)
    if m_pos:
        return int(m_pos.group(1)), int(m_pos.group(2))
    m_args = re.search(r'[a-z][a-zA-Z0-9_]*\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*[A-Z_]', query)
    if m_args:
        return int(m_args.group(1)), int(m_args.group(2))
    return None


def _build_chess_viz(rules, query, result, prolog_thread, code_meta):
    piece_id = _detect_chess_piece(rules, query, result)
    piece_meta = dict(CHESS_PIECES_META.get(piece_id, CHESS_PIECES_META["custom"]))
    custom_deltas = _extract_custom_deltas(rules)
    code_rows, code_cols = _extract_board_dims_from_code(rules, query)
    note = None

    working_result = result
    # Якщо запит CLP(FD) повернув незв'язаний список змінних (як-от queens(4, Qs). без label(Qs))
    if isinstance(result, list) and result and isinstance(result[0], dict) and prolog_thread is not None:
        unbound_list_var = None
        for k, v in result[0].items():
            if str(k).startswith('$'):
                continue
            if isinstance(v, list) and len(v) >= 2 and all(_is_unbound_var_token(x) for x in v):
                unbound_list_var = k
                break
        if unbound_list_var and code_meta.get("uses_clpfd"):
            q_no_dot = query.strip().rstrip('.')
            try:
                labeled = prolog_thread.query(f"({q_no_dot}), label({unbound_list_var}).")
                if isinstance(labeled, list) and labeled:
                    working_result = labeled
                    note = f"У запиті не вказано label({unbound_list_var}) — для візуалізації додатково застосовано label({unbound_list_var}), щоб показати рішення на дошці."
            except Exception:
                pass

    if not isinstance(working_result, list) or not working_result:
        return None

    # Класифікуємо формат рішень:
    # A) Список координат (шлях / розміщення): [(1,1), (2,3), ...] або [1/1, 2/3, ...] або [queen(1,2), ...]
    # B) Матриця кроків (хід коня): [[1, 14, 9, ...], ...]
    # C) Перестановка цілих: [2, 4, 1, 3] (N-Queens, N-Rooks тощо)
    # D) Одиночні ходи по рішеннях: [{'X': 2, 'Y': 3}, {'X': 3, 'Y': 2}] або [{'Next': 2/3}, ...]
    mode = None
    parsed_solutions = []  # кожен елемент: (label, list_of_(r, c, piece_override))
    all_raw_r = []
    all_raw_c = []

    # Перевірка D: кожне рішення є однією координатою (напр., knight_move(4, 4, X, Y))
    single_targets = []
    for sol in working_result[:80]:
        if not isinstance(sol, dict):
            continue
        # Варіант 1: дві цілі змінні (X, Y) або (R, C)
        clean_sol = {k: v for k, v in sol.items() if not str(k).startswith('$')}
        int_items = [(k, v) for k, v in clean_sol.items() if isinstance(v, int)]
        if len(int_items) == 2 and len(clean_sol) == 2:
            single_targets.append((int_items[0][1], int_items[1][1], None))
            continue
        # Варіант 2: одна змінна-координата Next = 2/3 або pos(2,3)
        if len(clean_sol) == 1:
            only_val = next(iter(clean_sol.values()))
            pt = _parse_coord_term(only_val)
            if pt:
                single_targets.append(pt)

    start_from_q = _extract_start_from_query(query)
    if single_targets and len(single_targets) == len(working_result[:80]) and start_from_q is not None:
        mode = 'moves'
        all_raw_r.append(start_from_q[0])
        all_raw_c.append(start_from_q[1])
        for r, c, _ in single_targets:
            all_raw_r.append(r)
            all_raw_c.append(c)
    else:
        for sol in working_result[:60]:
            if not isinstance(sol, dict):
                continue
            for var_k, val in sol.items():
                if str(var_k).startswith('$'):
                    continue
                # Варіант B: Матриця номерів кроків (напр., Knight's Tour 5x5)
                if _is_square_int_matrix(val):
                    n_m = len(val)
                    flat = [x for row in val for x in row]
                    if sorted(flat) == list(range(1, n_m * n_m + 1)) or sorted(flat) == list(range(0, n_m * n_m)):
                        step_pos = {}
                        for rr in range(n_m):
                            for cc in range(n_m):
                                step_pos[val[rr][cc]] = (rr + 1, cc + 1, None)
                        ordered = [step_pos[s] for s in sorted(step_pos.keys())]
                        parsed_solutions.append((f"{var_k} ({n_m}×{n_m} маршрут)", ordered))
                        for r, c, _ in ordered:
                            all_raw_r.append(r)
                            all_raw_c.append(c)
                        mode = 'path'
                        break

                # Варіант A: Список координатних термів [1/1, 2/3, ...] або [queen(1,2), ...]
                if isinstance(val, list) and len(val) >= 2:
                    pts = [_parse_coord_term(item) for item in val]
                    if all(p is not None for p in pts):
                        parsed_solutions.append((f"{var_k} ({len(pts)} позицій)", pts))
                        for r, c, _ in pts:
                            all_raw_r.append(r)
                            all_raw_c.append(c)
                        # Визначаємо, чи це маршрут (path) чи розміщення (placement)
                        q_low = (query + "\n" + rules).lower()
                        has_piece_functors = any(p[2] is not None for p in pts)
                        if not has_piece_functors and any(k in q_low for k in ('tour', 'path', 'route', 'move', 'jump', 'шлях', 'маршрут', 'хід')):
                            mode = 'path'
                        elif mode is None:
                            mode = 'placement'
                        break

                # Варіант C: Список-перестановка цілих [2, 4, 1, 3] (N-Queens, N-Rooks...)
                if isinstance(val, list) and 2 <= len(val) <= 20 and all(isinstance(x, int) for x in val):
                    pts = [(idx + 1, col_val, None) for idx, col_val in enumerate(val)]
                    parsed_solutions.append((f"{var_k} = {val}", pts))
                    for r, c, _ in pts:
                        all_raw_r.append(r)
                        all_raw_c.append(c)
                    mode = 'placement'
                    break

    if mode is None or (mode != 'moves' and not parsed_solutions):
        return None

    zero_indexed = bool(all_raw_r and all_raw_c and (min(all_raw_r) == 0 or min(all_raw_c) == 0))
    max_r_val = (max(all_raw_r) + 1) if zero_indexed else max(all_raw_r)
    max_c_val = (max(all_raw_c) + 1) if zero_indexed else max(all_raw_c)

    rows = max(code_rows or 0, max_r_val, 4)
    cols = max(code_cols or 0, max_c_val, 4)
    if mode in ('moves', 'path') and code_rows is None and max(rows, cols) <= 8:
        side = 8 if max(max_r_val, max_c_val) > 5 else max(rows, cols)
        rows = cols = side

    # Живе зондування предиката руху та перешкод у SWI-Prolog
    move_map, move_pred_sig = _probe_user_move_predicate(rules, rows, cols, zero_indexed, prolog_thread)
    obstacles = _probe_user_obstacles(rules, rows, cols, zero_indexed, prolog_thread)

    if move_map:
        move_source = "prolog_predicate"
        move_source_label = f"⚡ Ходи зчитано з предиката {move_pred_sig} у SWI-Prolog"
        if piece_id == "custom":
            piece_meta["rule_desc"] = f"Рух і зона бою обчислені напряму через предикат {move_pred_sig} вашого коду."
    elif custom_deltas and piece_id == "custom":
        move_source = "code_deltas"
        move_source_label = "🔍 Вектори руху зчитано з коду Prolog"
        piece_meta["rule_desc"] = f"Зсуви з коду: {', '.join(f'({dr:+d},{dc:+d})' for dr, dc in custom_deltas[:8])}."
    else:
        move_source = "piece_rules"
        move_source_label = f"♟️ Фігура {piece_meta['name_uk']} + обмеження з коду"

    def norm_coord(raw_r, raw_c):
        r0 = raw_r if zero_indexed else raw_r - 1
        c0 = raw_c if zero_indexed else raw_c - 1
        return r0, c0, f"({raw_r}, {raw_c})"

    solutions_payload = []
    if mode == 'moves':
        sr0, sc0, slbl = norm_coord(start_from_q[0], start_from_q[1])
        start_pt = {"r": sr0, "c": sc0, "coord_label": slbl}
        target_pts = []
        for tr, tc, _ in single_targets:
            tr0, tc0, tlbl = norm_coord(tr, tc)
            if 0 <= tr0 < rows and 0 <= tc0 < cols:
                target_pts.append({"r": tr0, "c": tc0, "coord_label": tlbl})
        steps = _build_moves_steps(start_pt, target_pts, piece_id, piece_meta["symbol"], move_pred_sig)
        solutions_payload.append({
            "label": f"Ходи з {slbl} ({len(target_pts)} шт.)",
            "pieces": [],
            "start": start_pt,
            "targets": target_pts,
            "steps": steps,
        })
    elif mode == 'path':
        for sol_label, pts in parsed_solutions[:20]:
            path_pts = []
            for idx, (rr, cc, p_ov) in enumerate(pts):
                r0, c0, clbl = norm_coord(rr, cc)
                if 0 <= r0 < rows and 0 <= c0 < cols:
                    path_pts.append({"r": r0, "c": c0, "step": idx + 1, "coord_label": clbl})
            if not path_pts:
                continue
            steps = _build_path_steps(path_pts, piece_id, piece_meta["symbol"], move_pred_sig)
            solutions_payload.append({
                "label": sol_label,
                "pieces": [],
                "path": path_pts,
                "steps": steps,
            })
    else:
        for s_idx, (sol_label, pts) in enumerate(parsed_solutions[:50]):
            placed_pts = []
            for idx, (rr, cc, p_ov) in enumerate(pts):
                r0, c0, clbl = norm_coord(rr, cc)
                if 0 <= r0 < rows and 0 <= c0 < cols:
                    pid_item = p_ov or piece_id
                    sym_item = CHESS_PIECES_META.get(pid_item, piece_meta)["symbol"]
                    placed_pts.append({
                        "id": f"p-{idx}",
                        "r": r0,
                        "c": c0,
                        "piece": pid_item,
                        "symbol": sym_item,
                        "step": idx + 1,
                        "coord_label": clbl,
                    })
            if not placed_pts:
                continue
            steps = _build_placement_trace(
                rows, cols, piece_id, piece_meta["symbol"], placed_pts,
                zero_indexed, move_map, custom_deltas, code_meta,
                run_backtrack_search=(s_idx == 0)
            )
            solutions_payload.append({
                "label": sol_label,
                "pieces": placed_pts,
                "steps": steps,
            })

    if not solutions_payload:
        return None

    return {
        "type": "chess",
        "mode": mode,
        "rows": rows,
        "cols": cols,
        "zero_indexed": zero_indexed,
        "note": note,
        "piece": piece_meta,
        "obstacles": obstacles,
        "move_map": move_map or {},
        "move_source": move_source,
        "move_source_label": move_source_label,
        "custom_deltas": custom_deltas,
        "code_params": code_meta,
        "solutions": solutions_payload,
        "total_solutions": len(working_result),
    }


def build_visualization(rules, query, result, prolog_thread=None):
    """Головна точка входу: аналізує код/запит і повертає дані візуалізації для Судоку або шахових задач."""
    domain = _detect_viz_domain(rules, query, result)
    if not domain:
        return None
    code_meta = _extract_code_metadata(rules, query)
    if domain == 'sudoku':
        return _build_sudoku_viz(rules, query, result, prolog_thread, code_meta)
    if domain == 'chess':
        return _build_chess_viz(rules, query, result, prolog_thread, code_meta)
    return None


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/query', methods=['POST'])
def run_query():
    data = request.json
    rules = data.get('rules', '')
    query = data.get('query', '')

    # Створюємо тимчасовий файл для бази знань
    with tempfile.NamedTemporaryFile(suffix=".pl", delete=False, mode="w", encoding="utf-8") as temp_file:
        temp_file.write(rules)
        temp_filepath = temp_file.name

    clean_path = temp_filepath.replace("\\", "/")

    try:
        # Виконуємо запит через swiplserver (Thread-Safe сокет)
        with PrologMQI() as mqi:
            with mqi.create_thread() as prolog_thread:
                prolog_thread.query(f"consult('{clean_path}')")
                result = prolog_thread.query(query)
                viz = None
                try:
                    viz = build_visualization(rules, query, result, prolog_thread)
                except Exception:
                    viz = None
                return jsonify({"result": result, "viz": viz})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        # Видаляємо тимчасовий файл
        if os.path.exists(temp_filepath):
            try:
                os.remove(temp_filepath)
            except Exception:
                pass

if __name__ == '__main__':
    print("*" * 60)
    print("Запуск Prolog Interactive Web Console...")
    print("Браузер відкриється автоматично.")
    print("Якщо ні, перейдіть вручну за посиланням: http://127.0.0.1:5000")
    print("*" * 60)
    
    # Автоматично відкриваємо браузер
    webbrowser.open("http://127.0.0.1:5000")
    
    # Запуск Flask без режиму debug, щоб уникнути подвійного запуску потоків і сокетів
    app.run(host="127.0.0.1", port=5000, debug=False)
