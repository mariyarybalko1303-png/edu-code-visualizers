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
        /* === Стилі для інших тем (Графи, Уніфікація, Списки/Рекурсія, SLD/Cut, Рюкзак, Розклад, Планування) === */
        .viz-svg-box {
            width: 100%;
            background: #f8fafc;
            border: 1.5px solid #e2e8f0;
            border-radius: 0.65rem;
            overflow: hidden;
        }
        .viz-chip {
            display: inline-flex;
            align-items: center;
            padding: 0.15rem 0.5rem;
            border-radius: 9999px;
            font-size: 11px;
            font-weight: 700;
            font-family: 'Courier New', Courier, monospace;
        }
        .list-cell {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 34px;
            height: 34px;
            padding: 0 8px;
            border-radius: 0.45rem;
            border: 2px solid #cbd5e1;
            background: #ffffff;
            font-family: 'Courier New', Courier, monospace;
            font-weight: 700;
            font-size: 13px;
            transition: all 0.25s ease;
        }
        .list-cell.head {
            background: #e0e7ff;
            border-color: #4f46e5;
            color: #312e81;
            transform: translateY(-3px);
            box-shadow: 0 4px 10px rgba(79, 70, 229, 0.22);
        }
        .list-cell.tail {
            background: #ecfdf5;
            border-color: #10b981;
            color: #065f46;
        }
        .list-cell.out {
            background: #fef3c7;
            border-color: #f59e0b;
            color: #92400e;
        }
        .stack-frame {
            border-radius: 0.45rem;
            padding: 0.35rem 0.6rem;
            font-family: 'Courier New', Courier, monospace;
            font-size: 12px;
            font-weight: 600;
            border: 1.5px solid #cbd5e1;
            background: #ffffff;
            transition: all 0.2s ease;
        }
        .stack-frame.active { border-color: #4f46e5; background: #e0e7ff; color: #312e81; }
        .stack-frame.base { border-color: #f59e0b; background: #fef3c7; color: #92400e; }
        .stack-frame.done { border-color: #10b981; background: #ecfdf5; color: #065f46; }
        .knap-card {
            border: 1.5px solid #e2e8f0;
            border-radius: 0.5rem;
            padding: 0.45rem 0.55rem;
            background: #ffffff;
            transition: all 0.25s ease;
        }
        .knap-card.taken { border-color: #10b981; background: #ecfdf5; }
        .knap-card.skipped { opacity: 0.55; background: #f8fafc; }
        .knap-card.testing { border-color: #4f46e5; background: #eef2ff; transform: scale(1.03); }
        .sched-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 11px;
        }
        .sched-table th, .sched-table td {
            border: 1px solid #cbd5e1;
            padding: 4px 5px;
            text-align: center;
        }
        .sched-table th { background: #eef2ff; color: #312e81; font-weight: 700; }
        .plan-step-card {
            border: 1.5px solid #e2e8f0;
            border-radius: 0.5rem;
            padding: 0.45rem 0.6rem;
            background: #ffffff;
            font-size: 12px;
            transition: all 0.2s ease;
        }
        .plan-step-card.active { border-color: #4f46e5; background: #eef2ff; }
        .plan-step-card.done { border-color: #10b981; background: #f0fdf4; }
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
                    <p class="text-gray-500 italic text-center text-sm">Тут з'явиться візуалізація після виконання запиту...</p>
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
            if (vizState.data.type === 'chess') {
                const sols = vizState.data.solutions || [];
                const sol = sols[vizState.solIndex];
                return sol ? (sol.steps || []) : [];
            }
            return vizState.data.steps || [];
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

        const SUPPORTED_VIZ_TYPES = new Set([
            'sudoku', 'chess', 'graph', 'unification',
            'list_recursion', 'sld_tree', 'knapsack', 'schedule', 'planning'
        ]);

        function renderVisualization(viz) {
            stopVizPlayback();
            const section = document.getElementById('viz-section');
            const placeholder = document.getElementById('viz-placeholder');
            if (!viz || !SUPPORTED_VIZ_TYPES.has(viz.type)) {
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
            } else {
                setupGenericTopicUI(viz);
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
            } else if (viz.type === 'graph') {
                renderGraphStep(viz, step);
            } else if (viz.type === 'unification') {
                renderUnificationStep(viz, step);
            } else if (viz.type === 'list_recursion') {
                renderListRecursionStep(viz, step);
            } else if (viz.type === 'sld_tree') {
                renderSldTreeStep(viz, step);
            } else if (viz.type === 'knapsack') {
                renderKnapsackStep(viz, step);
            } else if (viz.type === 'schedule') {
                renderScheduleStep(viz, step);
            } else if (viz.type === 'planning') {
                renderPlanningStep(viz, step);
            }
        }

        // -------------------- GENERIC HEADER SETUP --------------------
        function setupGenericTopicUI(viz) {
            document.getElementById('viz-title').textContent = viz.title || '🎨 Візуалізація';
            const badge = document.getElementById('viz-source-badge');
            if (viz.source_label) {
                badge.textContent = viz.source_label;
                badge.classList.remove('hidden');
            } else {
                badge.classList.add('hidden');
            }
            document.getElementById('viz-board-host').innerHTML = '';
        }

        // -------------------- 1. GRAPH (FACTS / FAMILY / ROUTING / COLORING) --------------------
        function renderGraphStep(viz, step) {
            const host = document.getElementById('viz-board-host');
            const nodes = viz.nodes || [];
            const edges = viz.edges || [];
            const W = 380, H = 310;
            const nodeColors = step.node_colors || {};
            const hlNodes = new Set(step.highlight_nodes || []);
            const activeNode = step.active_node || null;
            const hlEdges = new Set((step.highlight_edges || []).map(([u, v]) => `${u}->${v}`));

            // Позиції вузлів
            const pos = {};
            if (viz.layout === 'tree') {
                const levels = {};
                let maxLvl = 0;
                for (const n of nodes) {
                    const lvl = n.level || 0;
                    if (!levels[lvl]) levels[lvl] = [];
                    levels[lvl].push(n.id);
                    if (lvl > maxLvl) maxLvl = lvl;
                }
                for (const [lvlStr, ids] of Object.entries(levels)) {
                    const lvl = parseInt(lvlStr, 10);
                    const y = maxLvl === 0 ? H / 2 : 42 + (lvl * (H - 84)) / Math.max(1, maxLvl);
                    ids.forEach((id, i) => {
                        const x = ((i + 1) * W) / (ids.length + 1);
                        pos[id] = { x, y };
                    });
                }
            } else {
                const cx = W / 2, cy = H / 2;
                const rad = Math.min(W, H) * 0.36;
                nodes.forEach((n, i) => {
                    const ang = (2 * Math.PI * i) / Math.max(1, nodes.length) - Math.PI / 2;
                    pos[n.id] = {
                        x: cx + rad * Math.cos(ang),
                        y: cy + rad * Math.sin(ang)
                    };
                });
            }

            const nodeR = nodes.length > 9 ? 16 : 21;
            let svg = `<svg viewBox="0 0 ${W} ${H}" class="viz-svg-box">
                <defs>
                    <marker id="g-arr" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">
                        <path d="M0,0 L0,6 L6,3 z" fill="#94a3b8"/>
                    </marker>
                    <marker id="g-arr-hl" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
                        <path d="M0,0 L0,6 L7,3 z" fill="#4f46e5"/>
                    </marker>
                </defs>`;

            // Ребра
            for (const e of edges) {
                const p1 = pos[e.u], p2 = pos[e.v];
                if (!p1 || !p2) continue;
                const isHl = hlEdges.has(`${e.u}->${e.v}`) || (!viz.directed && hlEdges.has(`${e.v}->${e.u}`));
                const dx = p2.x - p1.x, dy = p2.y - p1.y;
                const dist = Math.hypot(dx, dy) || 1;
                const x1 = p1.x + (dx / dist) * nodeR;
                const y1 = p1.y + (dy / dist) * nodeR;
                const x2 = p2.x - (dx / dist) * (nodeR + (viz.directed ? 4 : 0));
                const y2 = p2.y - (dy / dist) * (nodeR + (viz.directed ? 4 : 0));
                const stroke = isHl ? '#4f46e5' : '#94a3b8';
                const sw = isHl ? 3.2 : 1.7;
                const marker = viz.directed ? `marker-end="url(#${isHl ? 'g-arr-hl' : 'g-arr'})"` : '';
                svg += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${stroke}" stroke-width="${sw}" ${marker}/>`;
                if (e.label) {
                    const mx = (p1.x + p2.x) / 2;
                    const my = (p1.y + p2.y) / 2 - 5;
                    svg += `<rect x="${(mx - 15).toFixed(1)}" y="${(my - 9).toFixed(1)}" width="30" height="14" rx="4" fill="#ffffff" fill-opacity="0.9"/>`;
                    svg += `<text x="${mx.toFixed(1)}" y="${(my + 1).toFixed(1)}" text-anchor="middle" font-size="9.5" font-weight="700" fill="${isHl ? '#4338ca' : '#475569'}">${escapeHtml(e.label)}</text>`;
                }
            }

            // Вузли
            for (const n of nodes) {
                const p = pos[n.id];
                if (!p) continue;
                const customCol = nodeColors[n.id];
                const isAct = activeNode === n.id;
                const isHl = hlNodes.has(n.id);
                let fill = customCol || (isAct ? '#4f46e5' : (isHl ? '#10b981' : '#ffffff'));
                let stroke = isAct ? '#312e81' : (isHl ? '#047857' : '#64748b');
                let textFill = (customCol || isAct || isHl) ? '#ffffff' : '#1e293b';
                if (customCol === '#facc15' || customCol === '#fde047' || customCol === '#ffffff') {
                    textFill = '#1e293b';
                }
                const sw = isAct ? 3.5 : (isHl ? 2.5 : 1.8);
                if (isAct) {
                    svg += `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${nodeR + 5}" fill="none" stroke="#6366f1" stroke-width="2" stroke-dasharray="4 3"/>`;
                }
                svg += `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${nodeR}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;
                const lbl = String(n.label || n.id);
                const shortLbl = lbl.length > 8 ? lbl.slice(0, 7) + '…' : lbl;
                svg += `<text x="${p.x.toFixed(1)}" y="${(p.y + 3.5).toFixed(1)}" text-anchor="middle" font-size="${shortLbl.length > 5 ? 9 : 11}" font-weight="700" fill="${textFill}">${escapeHtml(shortLbl)}</text>`;
            }
            svg += '</svg>';

            let extra = '';
            if (step.legend && step.legend.length) {
                extra = `<div class="mt-2 flex flex-wrap gap-1.5 justify-center">` +
                    step.legend.map(it => `<span class="viz-chip border border-gray-200 bg-white text-gray-700"><span class="w-2.5 h-2.5 rounded-full inline-block mr-1" style="background:${it.color}"></span>${escapeHtml(it.label)}</span>`).join('') +
                    `</div>`;
            }
            host.innerHTML = svg + extra;
        }

        // -------------------- 2. UNIFICATION & TERM AST --------------------
        function layoutAstTree(node, xMin, xMax, y, yStep, outNodes, outEdges, pathPrefix) {
            if (!node) return;
            const cx = (xMin + xMax) / 2;
            const myPath = pathPrefix || '0';
            outNodes.push({ path: myPath, x: cx, y, label: node.label, kind: node.kind });
            const args = node.args || [];
            if (args.length > 0) {
                const span = (xMax - xMin) / args.length;
                args.forEach((child, idx) => {
                    const cPath = `${myPath}.${idx}`;
                    const cXMin = xMin + idx * span;
                    const cXMax = cXMin + span;
                    const childCx = (cXMin + cXMax) / 2;
                    outEdges.push({ x1: cx, y1: y + 13, x2: childCx, y2: y + yStep - 13 });
                    layoutAstTree(child, cXMin, cXMax, y + yStep, yStep, outNodes, outEdges, cPath);
                });
            }
        }

        function treeDepthAst(node) {
            if (!node || !node.args || !node.args.length) return 1;
            return 1 + Math.max(...node.args.map(treeDepthAst));
        }

        function renderUnificationStep(viz, step) {
            const host = document.getElementById('viz-board-host');
            const W = 380;
            const trees = step.trees || [];
            const activePaths = new Set(step.active_paths || []);
            const conflictPaths = new Set(step.conflict_paths || []);
            const maxDepth = Math.max(1, ...trees.map(treeDepthAst));
            const yStep = Math.min(58, Math.max(38, Math.floor(220 / maxDepth)));
            const H = Math.max(180, maxDepth * yStep + 40);

            let svg = `<svg viewBox="0 0 ${W} ${H}" class="viz-svg-box">`;
            const colW = W / Math.max(1, trees.length);

            trees.forEach((t, tIdx) => {
                const nodes = [], edges = [];
                layoutAstTree(t, tIdx * colW + 8, (tIdx + 1) * colW - 8, 28, yStep, nodes, edges, `t${tIdx}`);
                if (tIdx === 1 && trees.length === 2) {
                    svg += `<line x1="${W / 2}" y1="12" x2="${W / 2}" y2="${H - 12}" stroke="#cbd5e1" stroke-dasharray="4 4"/>`;
                    svg += `<text x="${W / 2}" y="22" text-anchor="middle" font-size="14" font-weight="800" fill="${step.kind === 'conflict' ? '#dc2626' : '#4f46e5'}">${step.kind === 'conflict' ? '≠' : '='}</text>`;
                }
                for (const e of edges) {
                    svg += `<line x1="${e.x1.toFixed(1)}" y1="${e.y1.toFixed(1)}" x2="${e.x2.toFixed(1)}" y2="${e.y2.toFixed(1)}" stroke="#94a3b8" stroke-width="1.6"/>`;
                }
                for (const n of nodes) {
                    const isConf = conflictPaths.has(n.path);
                    const isAct = activePaths.has(n.path);
                    let fill = '#ffffff', stroke = '#64748b', tCol = '#1e293b';
                    if (n.kind === 'functor') { fill = '#eef2ff'; stroke = '#4f46e5'; tCol = '#312e81'; }
                    else if (n.kind === 'var') { fill = '#fef3c7'; stroke = '#d97706'; tCol = '#92400e'; }
                    else if (n.kind === 'atom' || n.kind === 'num') { fill = '#ecfdf5'; stroke = '#10b981'; tCol = '#065f46'; }
                    if (isAct) { stroke = '#4f46e5'; fill = '#c7d2fe'; }
                    if (isConf) { stroke = '#dc2626'; fill = '#fee2e2'; tCol = '#991b1b'; }

                    const lbl = String(n.label);
                    const shortLbl = lbl.length > 10 ? lbl.slice(0, 9) + '…' : lbl;
                    const pw = Math.max(30, shortLbl.length * 7.2 + 12);
                    svg += `<rect x="${(n.x - pw / 2).toFixed(1)}" y="${(n.y - 12).toFixed(1)}" width="${pw.toFixed(1)}" height="24" rx="${n.kind === 'var' ? 12 : 6}" fill="${fill}" stroke="${stroke}" stroke-width="${(isAct || isConf) ? 2.6 : 1.5}"/>`;
                    svg += `<text x="${n.x.toFixed(1)}" y="${(n.y + 4).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" font-family="Courier New, monospace" fill="${tCol}">${escapeHtml(shortLbl)}</text>`;
                }
            });
            svg += '</svg>';

            const subs = step.substitutions || [];
            let subsHtml = '';
            if (subs.length) {
                subsHtml = `<div class="mt-2 flex flex-wrap gap-1.5 justify-center">` +
                    subs.map(([k, v]) => `<span class="viz-chip bg-amber-50 border border-amber-300 text-amber-900">${escapeHtml(k)} ↦ ${escapeHtml(v)}</span>`).join('') +
                    `</div>`;
            }
            host.innerHTML = svg + subsHtml;
        }

        // -------------------- 3. LIST [H|T] & RECURSION STACK --------------------
        function renderListRecursionStep(viz, step) {
            const host = document.getElementById('viz-board-host');
            let html = `<div class="w-full bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-3">`;

            if (step.list_view) {
                const lv = step.list_view;
                html += `<div>
                    <div class="text-[11px] font-bold uppercase text-slate-500 mb-1.5">Розбиття списку [Head | Tail]</div>
                    <div class="flex flex-wrap items-center gap-1.5">`;
                if (lv.head !== null && lv.head !== undefined) {
                    html += `<span class="list-cell head" title="Голова (Head)">${escapeHtml(lv.head)}</span>`;
                    html += `<span class="text-slate-400 font-bold">|</span>`;
                }
                (lv.tail || []).forEach(el => {
                    html += `<span class="list-cell tail">${escapeHtml(el)}</span>`;
                });
                html += `<span class="text-xs font-mono text-slate-400 font-bold">[]</span>`;
                html += `</div></div>`;

                if (lv.output && lv.output.length) {
                    html += `<div>
                        <div class="text-[11px] font-bold uppercase text-amber-700 mb-1">Побудований результат</div>
                        <div class="flex flex-wrap items-center gap-1.5">` +
                        lv.output.map(el => `<span class="list-cell out">${escapeHtml(el)}</span>`).join('') +
                        `</div></div>`;
                }
            }

            const frames = step.stack || [];
            if (frames.length) {
                html += `<div>
                    <div class="text-[11px] font-bold uppercase text-slate-500 mb-1.5">Стек рекурсивних викликів</div>
                    <div class="space-y-1 max-h-[220px] overflow-y-auto pr-1">`;
                frames.forEach(f => {
                    const indent = Math.min(6, f.depth || 0) * 12;
                    const cls = f.state === 'base' ? 'base' : (f.state === 'done' ? 'done' : (f.state === 'active' ? 'active' : ''));
                    const ret = f.result ? ` <span class="text-emerald-700 font-bold">⇒ ${escapeHtml(f.result)}</span>` : '';
                    html += `<div class="stack-frame ${cls}" style="margin-left:${indent}px">${escapeHtml(f.call)}${ret}</div>`;
                });
                html += `</div></div>`;
            }

            html += `</div>`;
            host.innerHTML = html;
        }

        // -------------------- 4. SLD SEARCH TREE / BACKTRACKING / CUT (!) --------------------
        function renderSldTreeStep(viz, step) {
            const host = document.getElementById('viz-board-host');
            const nodes = step.nodes || [];
            const activeId = step.active_id;
            if (!nodes.length) {
                host.innerHTML = '';
                return;
            }

            // Побудова дерева координат за рівнями глибини
            const byDepth = {};
            const byId = {};
            let maxDepth = 0;
            for (const n of nodes) {
                byId[n.id] = n;
                const d = n.depth || 0;
                if (!byDepth[d]) byDepth[d] = [];
                byDepth[d].push(n);
                if (d > maxDepth) maxDepth = d;
            }

            const maxRow = Math.max(1, ...Object.values(byDepth).map(arr => arr.length));
            const W = Math.max(380, maxRow * 105);
            const yStep = 54;
            const H = Math.max(200, (maxDepth + 1) * yStep + 26);

            const pos = {};
            for (const [dStr, arr] of Object.entries(byDepth)) {
                const d = parseInt(dStr, 10);
                const y = 26 + d * yStep;
                arr.forEach((n, i) => {
                    const x = ((i + 1) * W) / (arr.length + 1);
                    pos[n.id] = { x, y };
                });
            }

            let svg = `<svg viewBox="0 0 ${W} ${H}" class="viz-svg-box">`;
            for (const n of nodes) {
                if (n.parent !== null && n.parent !== undefined && pos[n.parent] && pos[n.id]) {
                    const p1 = pos[n.parent], p2 = pos[n.id];
                    const dashed = n.status === 'pruned' ? 'stroke-dasharray="4 3"' : '';
                    const stroke = n.status === 'exit' ? '#10b981' : (n.status === 'fail' ? '#ef4444' : (n.status === 'pruned' ? '#f59e0b' : '#94a3b8'));
                    svg += `<line x1="${p1.x.toFixed(1)}" y1="${(p1.y + 13).toFixed(1)}" x2="${p2.x.toFixed(1)}" y2="${(p2.y - 13).toFixed(1)}" stroke="${stroke}" stroke-width="1.8" ${dashed}/>`;
                }
            }

            for (const n of nodes) {
                const p = pos[n.id];
                const isAct = n.id === activeId;
                let fill = '#ffffff', stroke = '#64748b', tCol = '#1e293b', dash = '';
                if (n.status === 'exit') { fill = '#ecfdf5'; stroke = '#10b981'; tCol = '#065f46'; }
                else if (n.status === 'fail') { fill = '#fee2e2'; stroke = '#ef4444'; tCol = '#991b1b'; }
                else if (n.status === 'cut') { fill = '#fef3c7'; stroke = '#d97706'; tCol = '#92400e'; }
                else if (n.status === 'pruned') { fill = '#f8fafc'; stroke = '#f59e0b'; tCol = '#94a3b8'; dash = 'stroke-dasharray="4 3"'; }
                if (isAct) { stroke = '#4f46e5'; fill = '#e0e7ff'; tCol = '#312e81'; }

                const icon = n.status === 'exit' ? '✓ ' : (n.status === 'fail' ? '✗ ' : (n.status === 'cut' || n.status === 'pruned' ? '✂ ' : ''));
                const rawLbl = icon + String(n.label || '');
                const shortLbl = rawLbl.length > 18 ? rawLbl.slice(0, 17) + '…' : rawLbl;
                const pw = Math.max(46, shortLbl.length * 6.4 + 14);
                svg += `<rect x="${(p.x - pw / 2).toFixed(1)}" y="${(p.y - 13).toFixed(1)}" width="${pw.toFixed(1)}" height="26" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="${isAct ? 2.6 : 1.6}" ${dash}/>`;
                svg += `<text x="${p.x.toFixed(1)}" y="${(p.y + 4).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="700" font-family="Courier New, monospace" fill="${tCol}">${escapeHtml(shortLbl)}</text>`;
            }
            svg += '</svg>';
            host.innerHTML = svg;
        }

        // -------------------- 5. KNAPSACK (РЮКЗАК) --------------------
        function renderKnapsackStep(viz, step) {
            const host = document.getElementById('viz-board-host');
            const cap = viz.capacity || 1;
            const curW = step.current_weight || 0;
            const curV = step.current_value || 0;
            const pct = Math.min(100, Math.round((curW / cap) * 100));
            const items = step.items || [];

            let html = `<div class="w-full bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-3">
                <div>
                    <div class="flex justify-between text-xs font-bold text-slate-700 mb-1">
                        <span>🎒 Вага: ${curW} / ${cap}</span>
                        <span class="text-emerald-700">💎 Цінність: ${curV}</span>
                    </div>
                    <div class="w-full h-4 bg-slate-200 rounded-full overflow-hidden">
                        <div class="h-full bg-indigo-600 transition-all duration-300" style="width:${pct}%"></div>
                    </div>
                </div>
                <div class="grid grid-cols-2 gap-2">`;

            for (const it of items) {
                const cls = it.status === 'taken' ? 'taken' : (it.status === 'testing' ? 'testing' : (it.status === 'skipped' ? 'skipped' : ''));
                const badge = it.status === 'taken'
                    ? '<span class="text-emerald-700 font-bold">✓ Взято</span>'
                    : (it.status === 'skipped'
                        ? '<span class="text-slate-400">✗ Ні</span>'
                        : (it.status === 'testing' ? '<span class="text-indigo-700 font-bold">? Перевірка</span>' : ''));
                html += `<div class="knap-card ${cls}">
                    <div class="flex items-center justify-between text-xs font-bold text-slate-800">
                        <span class="truncate">${escapeHtml(it.name)}</span>
                        <span>${badge}</span>
                    </div>
                    <div class="text-[11px] text-slate-600 mt-1 font-mono">w=${it.weight} · v=${it.value}</div>
                </div>`;
            }
            html += `</div></div>`;
            host.innerHTML = html;
        }

        // -------------------- 6. SCHEDULE / SHIFTS / GANTT --------------------
        function renderScheduleStep(viz, step) {
            const host = document.getElementById('viz-board-host');
            const palette = ['#4f46e5', '#10b981', '#f59e0b', '#ec4899', '#06b6d4', '#8b5cf6', '#ef4444', '#14b8a6'];

            if (viz.mode === 'gantt') {
                const bars = step.bars || [];
                const maxT = Math.max(1, viz.max_time || 10);
                let html = `<div class="w-full bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-2">`;
                bars.forEach((b, i) => {
                    const left = (b.start / maxT) * 100;
                    const width = Math.max(6, (b.duration / maxT) * 100);
                    const col = palette[i % palette.length];
                    html += `<div class="flex items-center gap-2 text-xs">
                        <span class="w-20 font-mono font-bold text-slate-700 truncate">${escapeHtml(b.name)}</span>
                        <div class="flex-grow h-6 bg-white border border-slate-200 rounded relative overflow-hidden">
                            <div class="h-full rounded text-white text-[10px] font-bold flex items-center justify-center transition-all duration-300"
                                 style="position:absolute; left:${left}%; width:${width}%; background:${col}; opacity:${b.visible ? 1 : 0.15}">
                                ${b.start}–${b.start + b.duration}
                            </div>
                        </div>
                    </div>`;
                });
                html += `<div class="flex justify-between text-[10px] font-mono text-slate-400 pl-22"><span>0</span><span>${Math.round(maxT / 2)}</span><span>${maxT}</span></div></div>`;
                host.innerHTML = html;
                return;
            }

            // Таблиця розкладу / змін
            const cols = viz.columns || [];
            const rows = step.rows || [];
            const activeCell = step.active_cell;
            const colorMap = {};
            let cIdx = 0;
            const getColor = (val) => {
                const k = String(val);
                if (!k || k === '-' || k === '0') return null;
                if (!colorMap[k]) {
                    colorMap[k] = palette[cIdx % palette.length];
                    cIdx++;
                }
                return colorMap[k];
            };

            let html = `<div class="w-full bg-white border border-slate-200 rounded-lg p-2 overflow-x-auto"><table class="sched-table"><thead><tr><th></th>`;
            for (const c of cols) html += `<th>${escapeHtml(c)}</th>`;
            html += `</tr></thead><tbody>`;
            rows.forEach((row, rIdx) => {
                html += `<tr><th class="text-left px-2">${escapeHtml(row.label)}</th>`;
                (row.cells || []).forEach((val, colIdx) => {
                    const bg = getColor(val);
                    const isAct = activeCell && activeCell[0] === rIdx && activeCell[1] === colIdx;
                    const style = bg ? `background:${bg}22; color:${bg}; font-weight:700;` : 'color:#94a3b8;';
                    const ring = isAct ? 'outline:2px solid #4f46e5;' : '';
                    html += `<td style="${style}${ring}">${escapeHtml(val === '' || val === null ? '—' : val)}</td>`;
                });
                html += `</tr>`;
            });
            html += `</tbody></table></div>`;
            host.innerHTML = html;
        }

        // -------------------- 7. DECLARATIVE PLANNING (BLOCKS / RIVER / TIMELINE) --------------------
        function renderPlanningStep(viz, step) {
            const host = document.getElementById('viz-board-host');
            const palette = ['#4f46e5', '#10b981', '#f59e0b', '#ec4899', '#06b6d4', '#8b5cf6'];

            if (viz.mode === 'blocks' && step.stacks) {
                const stacks = step.stacks;
                const W = 380, H = 240;
                const colW = W / Math.max(1, stacks.length);
                const bw = Math.min(54, colW - 14), bh = 34;
                let svg = `<svg viewBox="0 0 ${W} ${H}" class="viz-svg-box">`;
                svg += `<rect x="14" y="${H - 28}" width="${W - 28}" height="12" rx="4" fill="#475569"/>`;
                const colorFor = (name) => {
                    let h = 0;
                    for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) % palette.length;
                    return palette[h];
                };
                stacks.forEach((st, sIdx) => {
                    const cx = sIdx * colW + colW / 2;
                    st.forEach((blk, hIdx) => {
                        const x = cx - bw / 2;
                        const y = H - 28 - (hIdx + 1) * (bh + 3);
                        const isMoved = step.moved_block === blk;
                        svg += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw}" height="${bh}" rx="6" fill="${colorFor(String(blk))}" stroke="${isMoved ? '#1e1b4b' : '#ffffff'}" stroke-width="${isMoved ? 3 : 1.5}"/>`;
                        svg += `<text x="${cx.toFixed(1)}" y="${(y + bh / 2 + 4).toFixed(1)}" text-anchor="middle" font-size="13" font-weight="800" fill="#ffffff">${escapeHtml(blk)}</text>`;
                    });
                });
                svg += `</svg>`;
                host.innerHTML = svg;
                return;
            }

            if (viz.mode === 'river' && step.left && step.right) {
                const W = 380, H = 220;
                let svg = `<svg viewBox="0 0 ${W} ${H}" class="viz-svg-box">
                    <rect x="0" y="0" width="125" height="${H}" fill="#dcfce7"/>
                    <rect x="125" y="0" width="130" height="${H}" fill="#bae6fd"/>
                    <rect x="255" y="0" width="125" height="${H}" fill="#dcfce7"/>
                    <text x="62" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="#166534">Лівий берег</text>
                    <text x="190" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="#0369a1">Річка</text>
                    <text x="317" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="#166534">Правий берег</text>`;
                const boatX = step.boat === 'right' ? 215 : 165;
                svg += `<rect x="${boatX - 24}" y="${H / 2 - 14}" width="48" height="28" rx="10" fill="#92400e" stroke="#451a03" stroke-width="2"/>`;
                svg += `<text x="${boatX}" y="${H / 2 + 5}" text-anchor="middle" font-size="14">🚣</text>`;
                step.left.forEach((a, i) => {
                    svg += `<rect x="16" y="${38 + i * 38}" width="92" height="28" rx="6" fill="#ffffff" stroke="#16a34a" stroke-width="1.5"/>`;
                    svg += `<text x="62" y="${56 + i * 38}" text-anchor="middle" font-size="11" font-weight="700" fill="#14532d">${escapeHtml(a)}</text>`;
                });
                step.right.forEach((a, i) => {
                    svg += `<rect x="272" y="${38 + i * 38}" width="92" height="28" rx="6" fill="#ffffff" stroke="#16a34a" stroke-width="1.5"/>`;
                    svg += `<text x="318" y="${56 + i * 38}" text-anchor="middle" font-size="11" font-weight="700" fill="#14532d">${escapeHtml(a)}</text>`;
                });
                svg += `</svg>`;
                host.innerHTML = svg;
                return;
            }

            // Загальний таймлайн дій плану
            const actions = step.timeline || [];
            let html = `<div class="w-full bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-1.5 max-h-[260px] overflow-y-auto">`;
            actions.forEach((act, idx) => {
                const cls = idx === step.active_idx ? 'active' : (idx < step.active_idx ? 'done' : '');
                html += `<div class="plan-step-card ${cls}">
                    <span class="font-bold text-indigo-700 mr-1">${idx + 1}.</span>
                    <span class="font-mono font-semibold text-slate-800">${escapeHtml(act)}</span>
                </div>`;
            });
            html += `</div>`;
            host.innerHTML = html;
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

% --- Живий мета-трасувальник SLD-дерева, рекурсії, backtracking і cut (!) ---
:- dynamic viz_pl_sld_ev/1.
:- dynamic viz_pl_sld_id/1.
:- dynamic viz_pl_cut_hit/1.

viz_pl_sld_reset :-
    retractall(viz_pl_sld_ev(_)),
    retractall(viz_pl_sld_id(_)),
    retractall(viz_pl_cut_hit(_)),
    assertz(viz_pl_sld_id(0)).

viz_pl_next_id(Max, Id) :-
    retract(viz_pl_sld_id(C)),
    Id is C + 1,
    assertz(viz_pl_sld_id(Id)),
    Id =< Max.

viz_pl_term_str(T, Atom) :-
    catch(term_to_atom(T, Atom), _, Atom = term).

viz_pl_sld_run(Goal, MaxNodes, MaxDepth, Events) :-
    viz_pl_sld_reset,
    ( catch(viz_pl_eval(Goal, 0, 0, MaxNodes, MaxDepth), _, fail) -> true ; true ),
    findall(E, viz_pl_sld_ev(E), Events),
    viz_pl_sld_reset.

viz_pl_eval(true, _, _, _, _) :- !.
viz_pl_eval(!, ParentId, Depth, MaxNodes, _) :- !,
    assertz(viz_pl_cut_hit(ParentId)),
    ( viz_pl_next_id(MaxNodes, Id) ->
        assertz(viz_pl_sld_ev(ev(cut, Id, ParentId, Depth, '!')))
    ; true ).
viz_pl_eval((A, B), ParentId, Depth, MaxNodes, MaxDepth) :- !,
    viz_pl_eval(A, ParentId, Depth, MaxNodes, MaxDepth),
    viz_pl_eval(B, ParentId, Depth, MaxNodes, MaxDepth).
viz_pl_eval((C -> T ; E), ParentId, Depth, MaxNodes, MaxDepth) :- !,
    ( viz_pl_eval(C, ParentId, Depth, MaxNodes, MaxDepth) ->
        viz_pl_eval(T, ParentId, Depth, MaxNodes, MaxDepth)
    ;
        viz_pl_eval(E, ParentId, Depth, MaxNodes, MaxDepth)
    ).
viz_pl_eval((A ; B), ParentId, Depth, MaxNodes, MaxDepth) :- !,
    ( viz_pl_eval(A, ParentId, Depth, MaxNodes, MaxDepth)
    ; viz_pl_eval(B, ParentId, Depth, MaxNodes, MaxDepth)
    ).
viz_pl_eval(\\+(G), ParentId, Depth, MaxNodes, MaxDepth) :- !,
    ( viz_pl_next_id(MaxNodes, Id) ->
        viz_pl_term_str(\\+(G), Lbl),
        assertz(viz_pl_sld_ev(ev(call, Id, ParentId, Depth, Lbl))),
        D1 is Depth + 1,
        ( viz_pl_eval(G, Id, D1, MaxNodes, MaxDepth) ->
            assertz(viz_pl_sld_ev(ev(fail, Id, ParentId, Depth, Lbl))),
            fail
        ;
            assertz(viz_pl_sld_ev(ev(exit, Id, ParentId, Depth, Lbl)))
        )
    ; \\+(G) ).
viz_pl_eval(G, ParentId, Depth, MaxNodes, MaxDepth) :-
    ( Depth >= MaxDepth
    ; predicate_property(G, built_in)
    ; predicate_property(G, imported_from(_))
    ), !,
    ( viz_pl_next_id(MaxNodes, Id) ->
        viz_pl_term_str(G, CallLbl),
        assertz(viz_pl_sld_ev(ev(call, Id, ParentId, Depth, CallLbl))),
        ( call(G) ->
            viz_pl_term_str(G, ExitLbl),
            assertz(viz_pl_sld_ev(ev(exit, Id, ParentId, Depth, ExitLbl)))
        ;
            assertz(viz_pl_sld_ev(ev(fail, Id, ParentId, Depth, CallLbl))),
            fail
        )
    ; call(G) ).
viz_pl_eval(G, ParentId, Depth, MaxNodes, MaxDepth) :-
    ( viz_pl_next_id(MaxNodes, Id) ->
        viz_pl_term_str(G, CallLbl),
        assertz(viz_pl_sld_ev(ev(call, Id, ParentId, Depth, CallLbl))),
        functor(G, F, Ar),
        functor(Template, F, Ar),
        findall((Template :- Body), clause(Template, Body), Clauses),
        D1 is Depth + 1,
        ( viz_pl_try_clauses(Clauses, G, Id, D1, MaxNodes, MaxDepth) ->
            viz_pl_term_str(G, ExitLbl),
            assertz(viz_pl_sld_ev(ev(exit, Id, ParentId, Depth, ExitLbl)))
        ;
            assertz(viz_pl_sld_ev(ev(fail, Id, ParentId, Depth, CallLbl))),
            fail
        )
    ; call(G) ).

viz_pl_try_clauses([], _, _, _, _, _) :- fail.
viz_pl_try_clauses([Clause|Rest], Goal, MyId, Depth, MaxNodes, MaxDepth) :-
    ( viz_pl_cut_hit(MyId) ->
        ( viz_pl_next_id(MaxNodes, PId) ->
            assertz(viz_pl_sld_ev(ev(pruned, PId, MyId, Depth, 'відсічено (!)')))
        ; true ),
        !, fail
    ;
        copy_term(Clause, (Head :- Body)),
        ( Goal = Head,
          viz_pl_eval(Body, MyId, Depth, MaxNodes, MaxDepth) ->
            ( viz_pl_cut_hit(MyId), Rest \= [] ->
                ( viz_pl_next_id(MaxNodes, PId) ->
                    assertz(viz_pl_sld_ev(ev(pruned, PId, MyId, Depth, 'відсічено (!)')))
                ; true )
            ; true )
        ;
            viz_pl_try_clauses(Rest, Goal, MyId, Depth, MaxNodes, MaxDepth)
        )
    ).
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


def _has_top_level_unification(query):
    """Перевіряє, чи запит є явною уніфікацією вигляду Term1 = Term2 (без #= / == / =:=)."""
    s = query.strip().rstrip('.').strip()
    if not s or ',' in _strip_brackets_for_top_check(s):
        return False
    return bool(re.search(r'(?<![=#\\<>!:])=(?![=\\<>:])', _strip_brackets_for_top_check(s)))


def _strip_brackets_for_top_check(s):
    out = []
    depth = 0
    in_sq = False
    for ch in s:
        if ch == "'":
            in_sq = not in_sq
            continue
        if in_sq:
            continue
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append(ch)
    return ''.join(out)


def _has_structured_term_in_result(result):
    if not isinstance(result, list) or not result or not isinstance(result[0], dict):
        return False
    for k, v in result[0].items():
        if str(k).startswith('$'):
            continue
        if isinstance(v, dict) and 'functor' in v and 'args' in v:
            fn = str(v['functor']).lower()
            if fn not in ('/', '-', ','):
                return True
    return False


def _detect_viz_domain(rules, query, result):
    text = (rules + "\n" + query).lower()
    clean_rules = _strip_comments(rules)
    clean_text = (clean_rules + "\n" + query).lower()

    # 1. Явна ознака Судоку
    if any(k in text for k in ('sudoku', 'судоку', 'судок')):
        return 'sudoku'
    if isinstance(result, list) and result and isinstance(result[0], dict):
        for k, v in result[0].items():
            if not str(k).startswith('$') and _is_sudoku_matrix(v):
                if any(w in text for w in ('blocks', 'all_distinct', 'transpose', 'subgrid', 'box')):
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
    if re.search(r'Q0\s*-\s*Q\s*#\\=|abs\s*\([^)]+\)\s*\*.*=\:=\s*2|member\s*\(\s*\(?DX\s*,\s*DY\)?\s*,\s*\[\s*\(?\s*1\s*,\s*2', rules, flags=re.I):
        return 'chess'

    # 3. Задача про рюкзак (Knapsack)
    if any(k in text for k in ('knapsack', 'рюкзак', 'backpack')) or (
        any(k in text for k in ('capacity', 'місткіст', 'max_weight'))
        and any(k in text for k in ('weight', 'вага', 'scalar_product'))
        and any(k in text for k in ('value', 'цінніст', 'profit'))
    ):
        return 'knapsack'

    # 4. Розклад занять / Призначення працівників на зміни
    if any(k in text for k in (
        'schedule', 'timetable', 'розклад', 'shift', 'змін', 'worker', 'працівн',
        'employee', 'nurse', 'lesson', 'занят', 'cumulative', 'serialized', 'gantt', 'аудитор'
    )):
        return 'schedule'

    # 5. Декларативне планування (Лаб 14: Blocks World, Переправа, STRIPS, Плани)
    if any(k in text for k in (
        'planning', 'strips', 'blocks_world', 'block_world', 'unstack', 'putdown',
        'pickup', 'river', 'wolf', 'goat', 'cabbage', 'вовк', 'коза', 'капуста',
        'переправ', 'плануван', 'plan(', 'solve_plan', 'make_plan', 'find_plan'
    )) or re.search(r'\bplan\s*\(', clean_text):
        return 'planning'

    # 6. Уніфікація (=) та складні структури/терми (Лаб 3, Лаб 7)
    if _has_top_level_unification(query) or any(k in text for k in ('unify', 'уніфікац')):
        return 'unification'

    # 7. Графи: розфарбування, маршрутизація, факти та родинні дерева (Лаб 1-2, Лаб 12)
    graph_keywords = (
        'coloring', 'colouring', 'map_color', 'color(', 'розфарб', 'adjacent', 'neighbor', 'neighbour', 'border',
        'edge(', 'arc(', 'road(', 'flight(', 'connected(', 'link(', 'route(', 'shortest_path', 'маршрут', 'дорог',
        'parent(', 'father(', 'mother(', 'child(', 'ancestor(', 'grandparent(', 'sibling(', 'батьк', 'мат(', 'предок',
        'likes(', 'friend(', 'loves(', 'knows('
    )
    if any(k in clean_text for k in graph_keywords) or any(k in text for k in ('розфарб', 'маршрутиз', 'генеалог', 'родинн', 'граф')):
        return 'graph'

    # 8. Керування пошуком cut (!) — пріоритет для демонстрації відсічення (Лаб 9)
    has_cut = bool(re.search(r'(?:^|[,;\s(:-])!(?:$|[,;.\s)])', clean_rules))
    if any(k in text for k in ('cut', 'відсіч', 'зелений cut', 'червоний cut')):
        return 'sld_tree'

    # 9. Списки [H|T] та числова рекурсія (Лаб 5-6, Лекція 5)
    list_rec_keywords = (
        'append', 'reverse', 'member', 'length', 'sum_list', 'max_list', 'min_list',
        'my_append', 'my_reverse', 'my_member', 'my_length', 'list_sum', 'flatten',
        'delete', 'select', 'filter', 'quicksort', 'mergesort', 'msort', 'permutation',
        'factorial', 'fact(', 'fib(', 'fibonacci', 'power(', 'gcd(', 'hanoi', 'sum_n', 'рекурс', 'списк'
    )
    if any(k in clean_text for k in list_rec_keywords) or any(k in text for k in ('рекурс', 'списк')):
        return 'list_recursion'
    if re.search(r'\[\s*[A-Z_][A-Za-z0-9_]*\s*\|\s*[A-Z_][A-Za-z0-9_]*\s*\]', clean_rules):
        return 'list_recursion'

    # 10. Структуровані терми у відповіді (дерева, записи — Лаб 7)
    if _has_structured_term_in_result(result):
        return 'unification'

    # 11. База бінарних фактів (Лаб 1-2) -> Граф фактів
    bin_facts = re.findall(r'(?m)^\s*([a-z][a-zA-Z0-9_]*)\s*\(\s*([a-z0-9_]+)\s*,\s*([a-z0-9_]+)\s*\)\s*\.', clean_rules)
    if len(bin_facts) >= 2 and not has_cut:
        return 'graph'

    # 12. SLD-дерево пошуку, backtracking, cut (!), заперечення (\+) (Лаб 4, 8, 9)
    if has_cut or ':-' in clean_rules or '\\+' in clean_text:
        return 'sld_tree'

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


# =============================================================================
# ДОДАТКОВІ ВІЗУАЛІЗАТОРИ: ГРАФИ, УНІФІКАЦІЯ/ТЕРМИ, СПИСКИ/РЕКУРСІЯ,
# SLD-ДЕРЕВО/CUT, РЮКЗАК, РОЗКЛАД/ЗМІНИ, ДЕКЛАРАТИВНЕ ПЛАНУВАННЯ
# =============================================================================

COLOR_PALETTE_MAP = {
    'red': '#ef4444', 'червоний': '#ef4444', 'красный': '#ef4444', 'r': '#ef4444',
    'green': '#10b981', 'зелений': '#10b981', 'зеленый': '#10b981', 'g': '#10b981',
    'blue': '#3b82f6', 'синій': '#3b82f6', 'синий': '#3b82f6', 'b': '#3b82f6',
    'yellow': '#facc15', 'жовтий': '#facc15', 'желтый': '#facc15', 'y': '#facc15',
    'orange': '#f97316', 'оранжевий': '#f97316', 'помаранчевий': '#f97316',
    'purple': '#8b5cf6', 'violet': '#8b5cf6', 'фіолетовий': '#8b5cf6',
    'pink': '#ec4899', 'рожевий': '#ec4899',
    'cyan': '#06b6d4', 'блакитний': '#06b6d4',
    'white': '#ffffff', 'білий': '#ffffff',
    'black': '#1e293b', 'чорний': '#1e293b',
}
INT_COLOR_PALETTE = ['#ef4444', '#10b981', '#3b82f6', '#facc15', '#8b5cf6', '#f97316', '#ec4899', '#06b6d4']


def _fmt_swipl_term(val):
    """Форматує будь-яке значення swiplserver у читабельний вигляд Prolog."""
    if isinstance(val, list):
        return '[' + ', '.join(_fmt_swipl_term(x) for x in val) + ']'
    if isinstance(val, dict) and 'functor' in val and 'args' in val:
        fn = str(val['functor'])
        args = val['args']
        if fn in ('-', '/', '+', '*', ':') and len(args) == 2:
            return f"{_fmt_swipl_term(args[0])}{fn}{_fmt_swipl_term(args[1])}"
        if fn == ',' and len(args) == 2:
            return f"({_fmt_swipl_term(args[0])}, {_fmt_swipl_term(args[1])})"
        return f"{fn}({', '.join(_fmt_swipl_term(a) for a in args)})"
    return str(val)


def _run_live_sld_trace(query, prolog_thread, max_nodes=42, max_depth=9):
    """Виконує живий мета-трасувальник viz_pl_sld_run у SWI-Prolog."""
    if prolog_thread is None:
        return []
    q_clean = query.strip().rstrip('.').strip()
    if not q_clean:
        return []
    hpath = _consult_viz_helpers(prolog_thread)
    if not hpath:
        return []
    try:
        res = prolog_thread.query(f"viz_pl_sld_run(({q_clean}), {max_nodes}, {max_depth}, VizEvents).")
        if not isinstance(res, list) or not res or not isinstance(res[0], dict):
            return []
        raw_evs = res[0].get('VizEvents') or []
        events = []
        for ev in raw_evs:
            if isinstance(ev, dict) and ev.get('functor') == 'ev':
                args = ev.get('args', [])
                if len(args) == 5:
                    events.append({
                        "kind": str(args[0]),
                        "id": int(args[1]) if isinstance(args[1], int) else len(events) + 1,
                        "parent": int(args[2]) if isinstance(args[2], int) else 0,
                        "depth": int(args[3]) if isinstance(args[3], int) else 0,
                        "label": str(args[4]),
                    })
        return events
    except Exception:
        return []
    finally:
        if os.path.exists(hpath):
            try:
                os.remove(hpath)
            except Exception:
                pass


# ------------------------- 1. GRAPH VISUALIZER -------------------------

def _resolve_color_hex(val):
    if isinstance(val, int):
        return INT_COLOR_PALETTE[(val - 1) % len(INT_COLOR_PALETTE)]
    s = str(val).strip().lower()
    if s in COLOR_PALETTE_MAP:
        return COLOR_PALETTE_MAP[s]
    if re.match(r'^#[0-9a-f]{6}$', s):
        return s
    # Детермінований колір за хешем назви
    h = sum(ord(ch) for ch in s)
    return INT_COLOR_PALETTE[h % len(INT_COLOR_PALETTE)]


def _build_graph_viz(rules, query, result, prolog_thread, code_meta):
    clean = _strip_comments(rules)
    text_low = (rules + "\n" + query).lower()

    # Збираємо ребра з бінарних та зважених тернарних фактів
    edges = []
    node_order = []
    seen_nodes = set()
    pred_names = set()

    def add_node(nid):
        s = str(nid).strip()
        if s and s not in seen_nodes:
            seen_nodes.add(s)
            node_order.append(s)

    # Тернарні факти: edge(a, b, 5). road(kyiv, lviv, 540).
    for m in re.finditer(r'(?m)^\s*([a-z][a-zA-Z0-9_]*)\s*\(\s*([a-zA-Z0-9_\']+?)\s*,\s*([a-zA-Z0-9_\']+?)\s*,\s*([0-9.]+)\s*\)\s*\.', clean):
        pn, u, v, w = m.group(1), m.group(2).strip("'"), m.group(3).strip("'"), m.group(4)
        if pn in ('item', 'task', 'shift'):
            continue
        pred_names.add(pn)
        add_node(u)
        add_node(v)
        edges.append({"u": u, "v": v, "label": w, "pred": pn})

    # Бінарні факти: parent(ivan, petro). edge(a, b). adjacent(wa, nt).
    for m in re.finditer(r'(?m)^\s*([a-z][a-zA-Z0-9_]*)\s*\(\s*([a-z0-9_\']+?)\s*,\s*([a-z0-9_\']+?)\s*\)\s*\.', clean):
        pn, u, v = m.group(1), m.group(2).strip("'"), m.group(3).strip("'")
        if pn in ('color', 'colour', 'колір', 'different', 'diff', 'blocked', 'wall'):
            continue
        pred_names.add(pn)
        add_node(u)
        add_node(v)
        edges.append({"u": u, "v": v, "label": "" if pn in ('edge', 'arc', 'adjacent', 'neighbor', 'neighbour', 'border', 'connected', 'link', 'parent') else pn, "pred": pn})

    # Для розфарбування графа: витягуємо пари обмежень A \= B, A #\= B, different(A, B)
    is_coloring = any(k in text_low for k in ('color', 'colour', 'розфарб', 'adjacent', 'neighbor', 'neighbour', 'border', 'different'))
    if is_coloring and not edges:
        for m in re.finditer(r'\b([A-Z][A-Za-z0-9_]*)\s*(?:\\=|#\\=)\s*([A-Z][A-Za-z0-9_]*)\b', clean):
            u, v = m.group(1), m.group(2)
            add_node(u)
            add_node(v)
            edges.append({"u": u, "v": v, "label": "", "pred": "neq"})
        for m in re.finditer(r'\b(?:different|diff|neq|adjacent)\s*\(\s*([A-Z][A-Za-z0-9_]*)\s*,\s*([A-Z][A-Za-z0-9_]*)\s*\)', clean):
            u, v = m.group(1), m.group(2)
            add_node(u)
            add_node(v)
            edges.append({"u": u, "v": v, "label": "", "pred": "neq"})

    if not node_order:
        return None

    # Визначаємо підрежим: coloring / routing / relations
    sol0 = {}
    if isinstance(result, list) and result and isinstance(result[0], dict):
        sol0 = {k: v for k, v in result[0].items() if not str(k).startswith('$')}

    # --- Підрежим A: Розфарбування графа ---
    if is_coloring and sol0:
        color_assign = {}
        # Варіант 1: змінні відповідають вузлам {WA: red, NT: green, ...}
        for k, v in sol0.items():
            if k in seen_nodes or k.lower() in {n.lower() for n in seen_nodes}:
                match_n = next((n for n in node_order if n.lower() == k.lower()), k)
                color_assign[match_n] = v
        # Варіант 2: список пар [a-red, b-blue] або [color(a, red), ...] або список кольорів [1, 2, 3]
        if not color_assign:
            for k, v in sol0.items():
                if isinstance(v, list) and v:
                    if all(isinstance(x, dict) and 'functor' in x and len(x.get('args', [])) == 2 for x in v):
                        for item in v:
                            nd, col = str(item['args'][0]), item['args'][1]
                            add_node(nd)
                            color_assign[nd] = col
                        break
                    if len(v) == len(node_order) and all(isinstance(x, (int, str)) for x in v):
                        for nd, col in zip(node_order, v):
                            color_assign[nd] = col
                        break

        if color_assign:
            nodes_payload = [{"id": n, "label": n, "level": 0} for n in node_order]
            steps = [{
                "kind": "init",
                "title": f"Граф ({len(node_order)} вершин, {len(edges)} ребер)",
                "code": "color_graph",
                "detail": "Починаємо розфарбування вершин так, щоб сусідні вершини мали різні кольори.",
                "node_colors": {},
                "highlight_nodes": [],
                "highlight_edges": [],
                "active_node": None,
                "legend": [],
            }]
            assigned_hex = {}
            legend_seen = {}
            for nd in node_order:
                if nd not in color_assign:
                    continue
                raw_col = color_assign[nd]
                hx = _resolve_color_hex(raw_col)
                assigned_hex[nd] = hx
                legend_seen[str(raw_col)] = hx
                nbr_edges = [[e["u"], e["v"]] for e in edges if e["u"] == nd or e["v"] == nd]
                steps.append({
                    "kind": "assign",
                    "title": f"Вершина {nd} ← {raw_col}",
                    "code": f"{nd} = {raw_col}",
                    "detail": f"Перевірено {len(nbr_edges)} суміжних ребер — конфліктів кольорів немає.",
                    "node_colors": dict(assigned_hex),
                    "highlight_nodes": [],
                    "highlight_edges": nbr_edges,
                    "active_node": nd,
                    "legend": [{"label": lbl, "color": c} for lbl, c in legend_seen.items()],
                })
            steps.append({
                "kind": "solved",
                "title": f"Граф розфарбовано ({len(legend_seen)} кольорів)!",
                "code": "coloring OK",
                "detail": "Усі суміжні вершини мають різні кольори згідно з обмеженнями коду.",
                "node_colors": dict(assigned_hex),
                "highlight_nodes": [],
                "highlight_edges": [],
                "active_node": None,
                "legend": [{"label": lbl, "color": c} for lbl, c in legend_seen.items()],
            })
            return {
                "type": "graph",
                "title": f"🎨 Розфарбування графа ({len(node_order)} вершин)",
                "source_label": "Граф + обмеження коду",
                "layout": "circle",
                "directed": False,
                "nodes": nodes_payload,
                "edges": edges,
                "steps": steps,
            }

    # --- Підрежим B: Маршрутизація (шлях у графі) ---
    path_nodes = None
    path_cost = None
    for k, v in sol0.items():
        if isinstance(v, list) and len(v) >= 2 and all(isinstance(x, (str, int)) for x in v):
            str_v = [str(x) for x in v]
            if sum(1 for x in str_v if x in seen_nodes) >= 2:
                path_nodes = str_v
        elif isinstance(v, (int, float)):
            path_cost = v

    if path_nodes:
        nodes_payload = [{"id": n, "label": n, "level": 0} for n in node_order]
        directed = not any(k in text_low for k in ('undirected', 'bidirectional'))
        steps = [{
            "kind": "init",
            "title": f"Пошук маршруту: {path_nodes[0]} → {path_nodes[-1]}",
            "code": query.strip().rstrip('.'),
            "detail": f"Граф із {len(node_order)} вузлів та {len(edges)} зв'язків.",
            "node_colors": {},
            "highlight_nodes": [path_nodes[0]],
            "highlight_edges": [],
            "active_node": path_nodes[0],
            "legend": [],
        }]
        hl_n = [path_nodes[0]]
        hl_e = []
        for idx in range(1, len(path_nodes)):
            u, v = path_nodes[idx - 1], path_nodes[idx]
            hl_n.append(v)
            hl_e.append([u, v])
            w_edge = next((e["label"] for e in edges if (e["u"] == u and e["v"] == v) or (e["u"] == v and e["v"] == u)), "")
            w_txt = f" (вага: {w_edge})" if w_edge else ""
            steps.append({
                "kind": "solved" if idx == len(path_nodes) - 1 else "move",
                "title": f"Перехід {idx}: {u} → {v}{w_txt}",
                "code": f"{u} -> {v}",
                "detail": (
                    f"Маршрут завершено: {' → '.join(path_nodes)}" + (f" · Загальна вартість: {path_cost}" if path_cost is not None else "")
                    if idx == len(path_nodes) - 1
                    else f"Крок маршруту до вершини {v}."
                ),
                "node_colors": {},
                "highlight_nodes": list(hl_n),
                "highlight_edges": list(hl_e),
                "active_node": v,
                "legend": [],
            })
        return {
            "type": "graph",
            "title": f"🗺️ Маршрутизація ({path_nodes[0]} → {path_nodes[-1]})",
            "source_label": "Граф бази знань",
            "layout": "circle",
            "directed": directed,
            "nodes": nodes_payload,
            "edges": edges,
            "steps": steps,
        }

    # --- Підрежим C: Граф фактів / Родинне дерево (Лаб 1-2) ---
    is_family = any(p in ('parent', 'father', 'mother', 'child', 'батько', 'мати') for p in pred_names)
    layout = "tree" if is_family else "circle"
    levels = {n: 0 for n in node_order}
    if layout == "tree":
        children_set = {e["v"] for e in edges}
        roots = [n for n in node_order if n not in children_set] or [node_order[0]]
        queue = [(r, 0) for r in roots]
        visited_bfs = set(roots)
        while queue:
            cur, lv = queue.pop(0)
            levels[cur] = max(levels[cur], lv)
            for e in edges:
                if e["u"] == cur and e["v"] not in visited_bfs:
                    visited_bfs.add(e["v"])
                    queue.append((e["v"], lv + 1))

    nodes_payload = [{"id": n, "label": n, "level": levels[n]} for n in node_order]
    # Знаходимо всі атоми-відповіді з усіх рішень
    ans_nodes = []
    if isinstance(result, list):
        for s in result:
            if isinstance(s, dict):
                for k, v in s.items():
                    if not str(k).startswith('$') and str(v) in seen_nodes and str(v) not in ans_nodes:
                        ans_nodes.append(str(v))
    # Атоми зі самого запиту
    q_atoms = [tok for tok in re.findall(r'\b[a-z][a-zA-Z0-9_]*\b', query) if tok in seen_nodes]

    steps = [{
        "kind": "init",
        "title": f"База фактів ({len(node_order)} об'єктів, {len(edges)} зв'язків)",
        "code": query.strip().rstrip('.'),
        "detail": f"Побудовано {'ієрархічне дерево' if layout == 'tree' else 'граф зв’язків'} з фактів вашої бази знань.",
        "node_colors": {},
        "highlight_nodes": list(q_atoms),
        "highlight_edges": [],
        "active_node": q_atoms[0] if q_atoms else None,
        "legend": [],
    }]
    hl_acc = list(q_atoms)
    hl_e_acc = []
    for a in ans_nodes:
        hl_acc.append(a)
        for e in edges:
            if (e["u"] in hl_acc and e["v"] == a) or (e["v"] in hl_acc and e["u"] == a):
                hl_e_acc.append([e["u"], e["v"]])
        steps.append({
            "kind": "assign",
            "title": f"Знайдено відповідність: {a}",
            "code": f"match -> {a}",
            "detail": f"Логічне виведення підтвердило зв'язок із вузлом {a}.",
            "node_colors": {},
            "highlight_nodes": list(hl_acc),
            "highlight_edges": list(hl_e_acc),
            "active_node": a,
            "legend": [],
        })
    if result is True or ans_nodes:
        steps.append({
            "kind": "solved",
            "title": f"Результат виведення ({len(ans_nodes)} знайдених вузлів)" if ans_nodes else "Запит істинний (True)",
            "code": query.strip().rstrip('.'),
            "detail": ("Знайдені вузли: " + ", ".join(ans_nodes)) if ans_nodes else "Prolog підтвердив істинність відношення у графі.",
            "node_colors": {},
            "highlight_nodes": list(hl_acc),
            "highlight_edges": list(hl_e_acc),
            "active_node": None,
            "legend": [],
        })
    elif result is False:
        steps.append({
            "kind": "conflict",
            "title": "Зв'язок не знайдено (False)",
            "code": "fail",
            "detail": "У базі знань немає шляху/фактів, що задовольняють запит.",
            "node_colors": {},
            "highlight_nodes": list(q_atoms),
            "highlight_edges": [],
            "active_node": None,
            "legend": [],
        })

    return {
        "type": "graph",
        "title": "🌳 Родинне дерево" if is_family else "🕸️ Граф бази знань",
        "source_label": "Факти та правила Prolog",
        "layout": layout,
        "directed": True,
        "nodes": nodes_payload,
        "edges": edges,
        "steps": steps,
    }


# ------------------------- 2. UNIFICATION & TERM AST -------------------------

def _tokenize_prolog_term(s):
    tokens = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch.isspace():
            i += 1
        elif ch == "'":
            j = i + 1
            while j < n and s[j] != "'":
                j += 1
            tokens.append(('ATOM', s[i + 1:j]))
            i = j + 1
        elif ch in '()[],|':
            tokens.append((ch, ch))
            i += 1
        elif ch in '+-*/':
            tokens.append(('OP', ch))
            i += 1
        elif ch.isdigit():
            j = i
            while j < n and (s[j].isdigit() or s[j] == '.'):
                j += 1
            tokens.append(('NUM', s[i:j]))
            i = j
        elif ch.isupper() or ch == '_':
            j = i
            while j < n and (s[j].isalnum() or s[j] == '_'):
                j += 1
            tokens.append(('VAR', s[i:j]))
            i = j
        elif ch.islower():
            j = i
            while j < n and (s[j].isalnum() or s[j] == '_'):
                j += 1
            tokens.append(('ATOM', s[i:j]))
            i = j
        else:
            i += 1
    return tokens


def _parse_prolog_term_ast(s):
    tokens = _tokenize_prolog_term(s)
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else (None, None)

    def eat(expected=None):
        tk = peek()
        if expected and tk[0] != expected:
            return tk
        pos[0] += 1
        return tk

    def parse_expr():
        left = parse_primary()
        while peek()[0] == 'OP':
            op = eat()[1]
            right = parse_primary()
            left = {"label": op, "kind": "functor", "args": [left, right]}
        return left

    def parse_primary():
        tk_type, tk_val = peek()
        if tk_type == 'VAR':
            eat()
            return {"label": tk_val, "kind": "var", "args": []}
        if tk_type == 'NUM':
            eat()
            return {"label": tk_val, "kind": "num", "args": []}
        if tk_type == 'ATOM':
            eat()
            if peek()[0] == '(':
                eat('(')
                args = []
                if peek()[0] != ')':
                    args.append(parse_expr())
                    while peek()[0] == ',':
                        eat(',')
                        args.append(parse_expr())
                eat(')')
                return {"label": tk_val, "kind": "functor", "args": args}
            return {"label": tk_val, "kind": "atom", "args": []}
        if tk_type == '[':
            eat('[')
            if peek()[0] == ']':
                eat(']')
                return {"label": "[]", "kind": "atom", "args": []}
            elems = [parse_expr()]
            while peek()[0] == ',':
                eat(',')
                elems.append(parse_expr())
            tail = {"label": "[]", "kind": "atom", "args": []}
            if peek()[0] == '|':
                eat('|')
                tail = parse_expr()
            eat(']')
            node = tail
            for el in reversed(elems):
                node = {"label": "[|]", "kind": "functor", "args": [el, node]}
            return node
        if tk_type == '(':
            eat('(')
            inner = parse_expr()
            eat(')')
            return inner
        eat()
        return {"label": str(tk_val or '?'), "kind": "atom", "args": []}

    if not tokens:
        return None
    return parse_expr()


def _swipl_val_to_ast(val):
    if isinstance(val, dict) and 'functor' in val and 'args' in val:
        return {
            "label": str(val['functor']),
            "kind": "functor",
            "args": [_swipl_val_to_ast(a) for a in val['args']],
        }
    if isinstance(val, list):
        if not val:
            return {"label": "[]", "kind": "atom", "args": []}
        node = {"label": "[]", "kind": "atom", "args": []}
        for el in reversed(val):
            node = {"label": "[|]", "kind": "functor", "args": [_swipl_val_to_ast(el), node]}
        return node
    if isinstance(val, (int, float)):
        return {"label": str(val), "kind": "num", "args": []}
    s = str(val)
    if _is_unbound_var_token(s):
        return {"label": s, "kind": "var", "args": []}
    return {"label": s, "kind": "atom", "args": []}


def _ast_to_str(node):
    if not node.get("args"):
        return node["label"]
    if node["label"] == "[|]" and len(node["args"]) == 2:
        return f"[{_ast_to_str(node['args'][0])}|{_ast_to_str(node['args'][1])}]"
    return f"{node['label']}({', '.join(_ast_to_str(a) for a in node['args'])})"


def _apply_ast_subs(node, subs):
    if node["kind"] == "var" and node["label"] in subs:
        return _apply_ast_subs(subs[node["label"]], subs)
    return {
        "label": node["label"],
        "kind": node["kind"],
        "args": [_apply_ast_subs(a, subs) for a in node.get("args", [])],
    }


def _build_unification_viz(rules, query, result, prolog_thread, code_meta):
    # Випадок A: Явна уніфікація Term1 = Term2
    if _has_top_level_unification(query):
        q_clean = query.strip().rstrip('.').strip()
        # Знаходимо позицію верхньорівневого '='
        depth = 0
        in_sq = False
        eq_idx = -1
        for i, ch in enumerate(q_clean):
            if ch == "'":
                in_sq = not in_sq
            elif not in_sq:
                if ch in '([{':
                    depth += 1
                elif ch in ')]}':
                    depth = max(0, depth - 1)
                elif ch == '=' and depth == 0:
                    eq_idx = i
                    break
        if eq_idx > 0:
            left_s = q_clean[:eq_idx].strip()
            right_s = q_clean[eq_idx + 1:].strip()
            t_left = _parse_prolog_term_ast(left_s)
            t_right = _parse_prolog_term_ast(right_s)
            if t_left and t_right:
                subs = {}
                steps = [{
                    "kind": "init",
                    "title": "Початкові дерева термів",
                    "code": f"{left_s} = {right_s}",
                    "detail": "Порівнюємо два терми від кореня до листків (алгоритм уніфікації Робінсона).",
                    "trees": [t_left, t_right],
                    "active_paths": [],
                    "conflict_paths": [],
                    "substitutions": [],
                }]

                def subs_list():
                    return [[k, _ast_to_str(_apply_ast_subs(v, subs))] for k, v in subs.items()]

                ok = [True]

                def unify_step(n1, n2, p1, p2):
                    a1 = _apply_ast_subs(n1, subs)
                    a2 = _apply_ast_subs(n2, subs)
                    if a1["kind"] == "var":
                        if a1["label"] != "_" and a1["label"] != a2["label"]:
                            subs[a1["label"]] = a2
                            steps.append({
                                "kind": "assign",
                                "title": f"Зв'язування змінної {a1['label']} ↦ {_ast_to_str(a2)}",
                                "code": f"{a1['label']} = {_ast_to_str(a2)}",
                                "detail": f"Змінна {a1['label']} уніфікується з термом {_ast_to_str(a2)}.",
                                "trees": [_apply_ast_subs(t_left, subs), _apply_ast_subs(t_right, subs)],
                                "active_paths": [p1, p2],
                                "conflict_paths": [],
                                "substitutions": subs_list(),
                            })
                        return True
                    if a2["kind"] == "var":
                        if a2["label"] != "_" and a2["label"] != a1["label"]:
                            subs[a2["label"]] = a1
                            steps.append({
                                "kind": "assign",
                                "title": f"Зв'язування змінної {a2['label']} ↦ {_ast_to_str(a1)}",
                                "code": f"{a2['label']} = {_ast_to_str(a1)}",
                                "detail": f"Змінна {a2['label']} уніфікується з термом {_ast_to_str(a1)}.",
                                "trees": [_apply_ast_subs(t_left, subs), _apply_ast_subs(t_right, subs)],
                                "active_paths": [p1, p2],
                                "conflict_paths": [],
                                "substitutions": subs_list(),
                            })
                        return True
                    if a1["label"] == a2["label"] and len(a1.get("args", [])) == len(a2.get("args", [])):
                        if a1.get("args"):
                            steps.append({
                                "kind": "constraint",
                                "title": f"Збіг функтора {a1['label']}/{len(a1['args'])}",
                                "code": f"{a1['label']}/{len(a1['args'])} == {a2['label']}/{len(a2['args'])}",
                                "detail": "Функтор і арність збігаються — спускаємось до порівняння аргументів.",
                                "trees": [_apply_ast_subs(t_left, subs), _apply_ast_subs(t_right, subs)],
                                "active_paths": [p1, p2],
                                "conflict_paths": [],
                                "substitutions": subs_list(),
                            })
                            for idx, (c1, c2) in enumerate(zip(a1["args"], a2["args"])):
                                if not unify_step(c1, c2, f"{p1}.{idx}", f"{p2}.{idx}"):
                                    return False
                        return True
                    ok[0] = False
                    steps.append({
                        "kind": "conflict",
                        "title": f"Конфлікт уніфікації: {a1['label']} ≠ {a2['label']}",
                        "code": "unification failed",
                        "detail": f"Неможливо уніфікувати {a1['label']}/{len(a1.get('args', []))} із {a2['label']}/{len(a2.get('args', []))} — результат False.",
                        "trees": [_apply_ast_subs(t_left, subs), _apply_ast_subs(t_right, subs)],
                        "active_paths": [],
                        "conflict_paths": [p1, p2],
                        "substitutions": subs_list(),
                    })
                    return False

                unify_step(t_left, t_right, "t0", "t1")
                if ok[0] and result is not False:
                    unified_tree = _apply_ast_subs(t_left, subs)
                    steps.append({
                        "kind": "solved",
                        "title": "Уніфікація успішна!",
                        "code": _ast_to_str(unified_tree),
                        "detail": "Обидва терми зведені до спільного дерева після застосування всіх підстановок.",
                        "trees": [unified_tree],
                        "active_paths": [],
                        "conflict_paths": [],
                        "substitutions": subs_list(),
                    })
                return {
                    "type": "unification",
                    "title": "🔗 Уніфікація термів",
                    "source_label": "Покрокова уніфікація",
                    "steps": steps,
                }

    # Випадок B: Дерево структури / терму з результату (Лаб 7)
    if isinstance(result, list) and result and isinstance(result[0], dict):
        for k, v in result[0].items():
            if str(k).startswith('$'):
                continue
            if isinstance(v, dict) and 'functor' in v and 'args' in v:
                ast = _swipl_val_to_ast(v)
                steps = [{
                    "kind": "solved",
                    "title": f"Дерево структури {k} = {ast['label']}/{len(ast['args'])}",
                    "code": _ast_to_str(ast)[:60],
                    "detail": "Відображення складеного терму Prolog у вигляді дерева (функтор → аргументи).",
                    "trees": [ast],
                    "active_paths": ["t0"],
                    "conflict_paths": [],
                    "substitutions": [],
                }]
                return {
                    "type": "unification",
                    "title": f"🌲 Дерево структури ({ast['label']})",
                    "source_label": "Структура терму Prolog",
                    "steps": steps,
                }
    return None


# ------------------------- 3. LIST [H|T] & RECURSION STACK -------------------------

def _extract_first_list_from_atom(atom_str):
    m = re.search(r'\[([^\[\]]*)\]', atom_str)
    if not m:
        return None
    inner = m.group(1).strip()
    if not inner:
        return []
    return [x.strip() for x in inner.split(',') if x.strip()]


def _build_list_recursion_viz(rules, query, result, prolog_thread, code_meta):
    events = _run_live_sld_trace(query, prolog_thread, max_nodes=36, max_depth=10)
    steps = []

    # Якщо SWI-Prolog дав живу трасу рекурсивних викликів (глибина >= 1)
    max_d = max((e["depth"] for e in events), default=0)
    if events and max_d >= 1:
        stack_frames = []
        id_to_idx = {}
        has_lists = any('[' in e["label"] for e in events)
        for ev in events:
            if ev["kind"] == "call":
                frame = {"id": ev["id"], "depth": ev["depth"], "call": ev["label"], "state": "active", "result": ""}
                for f in stack_frames:
                    if f["state"] == "active":
                        f["state"] = ""
                id_to_idx[ev["id"]] = len(stack_frames)
                stack_frames.append(frame)
                lv = None
                if has_lists:
                    lst = _extract_first_list_from_atom(ev["label"])
                    if lst is not None:
                        lv = {"head": lst[0] if lst else None, "tail": lst[1:] if lst else [], "output": []}
                steps.append({
                    "kind": "move",
                    "title": f"Рекурсивний виклик (глибина {ev['depth']})",
                    "code": ev["label"][:55],
                    "detail": (
                        f"Розбиття списку: Head = {lv['head']}, Tail = [{', '.join(lv['tail'])}]"
                        if lv and lv["head"] is not None
                        else ("Досягнуто базового випадку []!" if lv is not None else f"Спуск рекурсії: {ev['label']}")
                    ),
                    "list_view": lv,
                    "stack": [dict(f) for f in stack_frames],
                })
            elif ev["kind"] == "exit" and ev["id"] in id_to_idx:
                idx = id_to_idx[ev["id"]]
                is_base = (ev["depth"] == max_d)
                stack_frames[idx]["state"] = "base" if is_base else "done"
                stack_frames[idx]["result"] = ev["label"]
                lv = None
                if has_lists:
                    lists_found = re.findall(r'\[([^\[\]]*)\]', ev["label"])
                    if lists_found:
                        out_el = [x.strip() for x in lists_found[-1].split(',') if x.strip()]
                        in_el = [x.strip() for x in lists_found[0].split(',') if x.strip()]
                        lv = {"head": in_el[0] if in_el else None, "tail": in_el[1:] if in_el else [], "output": out_el}
                steps.append({
                    "kind": "assign",
                    "title": f"{'Базовий випадок' if is_base else 'Повернення з рекурсії'} (рівень {ev['depth']})",
                    "code": ev["label"][:55],
                    "detail": f"Успішний вихід із виклику: {ev['label']}",
                    "list_view": lv,
                    "stack": [dict(f) for f in stack_frames],
                })
        if steps:
            steps[-1]["kind"] = "solved"
            steps[-1]["title"] = "Рекурсія завершена!"
            return {
                "type": "list_recursion",
                "title": "📦 Списки [H|T] та стек" if has_lists else "🌀 Стек рекурсії",
                "source_label": "⚡ Жива траса SWI-Prolog",
                "steps": steps[:40],
            }

    # Фолбек для вбудованих предикатів списків (append, reverse, member, length, sum_list, sort)
    lists_in_q = re.findall(r'\[([^\[\]]+)\]', query)
    if lists_in_q:
        elems = [x.strip() for x in lists_in_q[0].split(',') if x.strip()]
        out_res = ""
        out_list = []
        if isinstance(result, list) and result and isinstance(result[0], dict):
            for k, v in result[0].items():
                if not str(k).startswith('$'):
                    out_res = f"{k} = {_fmt_swipl_term(v)}"
                    if isinstance(v, list):
                        out_list = [str(x) for x in v]
                    break
        stack = []
        for i in range(len(elems) + 1):
            cur = elems[i:]
            head = cur[0] if cur else None
            tail = cur[1:] if cur else []
            call_s = f"step([{', '.join(cur)}])"
            stack.append({"depth": i, "call": call_s, "state": "base" if not cur else "active", "result": ""})
            steps.append({
                "kind": "move" if cur else "assign",
                "title": f"Розбір [H|T]: H = {head}" if cur else "Базовий випадок: порожній список []",
                "code": f"[{head} | [{', '.join(tail)}]]" if cur else "[]",
                "detail": f"Відокремлено голову {head} і передано хвіст довжиною {len(tail)} у рекурсію." if cur else "Рекурсивний спуск завершено — переходимо до формування результату.",
                "list_view": {"head": head, "tail": tail, "output": out_list[:i] if out_list else []},
                "stack": [dict(f) for f in stack],
            })
        steps.append({
            "kind": "solved",
            "title": f"Готово: {out_res or 'True'}",
            "code": query.strip().rstrip('.'),
            "detail": f"Отримано результат обробки списку: {out_res or 'True'}.",
            "list_view": {"head": None, "tail": [], "output": out_list},
            "stack": [dict(f, state="done") for f in stack],
        })
        return {
            "type": "list_recursion",
            "title": "📦 Обробка списку [H|T]",
            "source_label": "Розкладання [Head | Tail]",
            "steps": steps,
        }

    return None


# ------------------------- 4. SLD SEARCH TREE / BACKTRACKING / CUT -------------------------

def _build_sld_tree_viz(rules, query, result, prolog_thread, code_meta):
    events = _run_live_sld_trace(query, prolog_thread, max_nodes=36, max_depth=8)
    if not events:
        return None

    nodes_map = {}
    nodes_order = []
    steps = []
    has_cut = False

    for ev in events:
        eid = ev["id"]
        kind = ev["kind"]
        if kind == "call":
            node = {"id": eid, "parent": ev["parent"] if ev["parent"] > 0 else None, "depth": ev["depth"], "label": ev["label"], "status": "call"}
            nodes_map[eid] = node
            nodes_order.append(eid)
            steps.append({
                "kind": "move",
                "title": f"Виклик цілі: {ev['label'][:36]}",
                "code": ev["label"][:50],
                "detail": f"Prolog намагається довести підціль на глибині {ev['depth']}.",
                "nodes": [dict(nodes_map[i]) for i in nodes_order],
                "active_id": eid,
            })
        elif kind == "exit" and eid in nodes_map:
            nodes_map[eid]["status"] = "exit"
            nodes_map[eid]["label"] = ev["label"]
            steps.append({
                "kind": "assign",
                "title": f"Успіх: {ev['label'][:36]}",
                "code": ev["label"][:50],
                "detail": "Підціль успішно доведена — повернення до батьківської цілі.",
                "nodes": [dict(nodes_map[i]) for i in nodes_order],
                "active_id": eid,
            })
        elif kind == "fail" and eid in nodes_map:
            nodes_map[eid]["status"] = "fail"
            steps.append({
                "kind": "backtrack",
                "title": f"Відкат (Fail): {ev['label'][:34]}",
                "code": "fail -> backtrack",
                "detail": "Довести підціль не вдалося — Prolog виконує backtracking до попередньої точки вибору.",
                "nodes": [dict(nodes_map[i]) for i in nodes_order],
                "active_id": eid,
            })
        elif kind == "cut":
            has_cut = True
            node = {"id": eid, "parent": ev["parent"] if ev["parent"] > 0 else None, "depth": ev["depth"], "label": "!", "status": "cut"}
            nodes_map[eid] = node
            nodes_order.append(eid)
            steps.append({
                "kind": "constraint",
                "title": "Спрацювало відсічення Cut (!)",
                "code": "!",
                "detail": "Оператор ! зафіксував поточний вибір і заборонив перебір альтернативних правил.",
                "nodes": [dict(nodes_map[i]) for i in nodes_order],
                "active_id": eid,
            })
        elif kind == "pruned":
            has_cut = True
            node = {"id": eid, "parent": ev["parent"] if ev["parent"] > 0 else None, "depth": ev["depth"], "label": ev["label"], "status": "pruned"}
            nodes_map[eid] = node
            nodes_order.append(eid)
            steps.append({
                "kind": "conflict",
                "title": "Альтернативна гілка відсічена (!)",
                "code": "pruned by !",
                "detail": "Наступні правила предиката не розглядаються завдяки оператору cut (!).",
                "nodes": [dict(nodes_map[i]) for i in nodes_order],
                "active_id": eid,
            })

    if not steps:
        return None
    if result is not False:
        steps[-1]["kind"] = "solved"
    return {
        "type": "sld_tree",
        "title": "✂️ SLD-дерево та Cut (!)" if has_cut else "🌳 SLD-дерево пошуку",
        "source_label": "⚡ Жива траса SWI-Prolog",
        "steps": steps[:40],
    }


# ------------------------- 5. KNAPSACK (РЮКЗАК) -------------------------

def _build_knapsack_viz(rules, query, result, prolog_thread, code_meta):
    clean = _strip_comments(rules)
    items = []

    # 1. Факти item(Name, Weight, Value).
    for m in re.finditer(r'(?m)^\s*(?:item|obj|thing|предмет)\s*\(\s*([a-zA-Z0-9_\']+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)\s*\.', clean):
        items.append({"name": m.group(1).strip("'"), "weight": int(m.group(2)), "value": int(m.group(3))})

    # 2. Або списки Weights = [2,3,4], Values = [3,4,5]
    if not items:
        mw = re.search(r'(?:weights?|ваг[аи]?)\s*(?:=|\()\s*\[([0-9,\s]+)\]', clean + "\n" + query, flags=re.I)
        mv = re.search(r'(?:values?|profits?|цінн[а-яі]*)\s*(?:=|\()\s*\[([0-9,\s]+)\]', clean + "\n" + query, flags=re.I)
        if mw and mv:
            ws = [int(x) for x in re.findall(r'\d+', mw.group(1))]
            vs = [int(x) for x in re.findall(r'\d+', mv.group(1))]
            for i, (w, v) in enumerate(zip(ws, vs)):
                items.append({"name": f"Предмет {i + 1}", "weight": w, "value": v})

    # Місткість рюкзака
    cap = None
    mc = re.search(r'(?:capacity|max_w|max_weight|limit|місткіст[а-яі]*)\s*(?:=|\()\s*(\d+)', clean + "\n" + query, flags=re.I)
    if mc:
        cap = int(mc.group(1))
    if cap is None:
        ms = re.search(r'#=<\s*(\d+)|=<\s*(\d+)', clean)
        if ms:
            cap = int(ms.group(1) or ms.group(2))
    if cap is None:
        mq = re.search(r'knapsack\s*\(\s*(\d+)', query, flags=re.I)
        if mq:
            cap = int(mq.group(1))

    if not items or not isinstance(result, list) or not result:
        return None

    # Визначаємо взяті предмети з найкращого/першого рішення
    sol0 = {k: v for k, v in result[0].items() if not str(k).startswith('$')}
    taken_flags = [False] * len(items)
    for k, v in sol0.items():
        if isinstance(v, list):
            if len(v) == len(items) and all(x in (0, 1) for x in v):
                taken_flags = [bool(x) for x in v]
                break
            names_set = {str(x).strip("'") for x in v}
            if any(it["name"] in names_set for it in items):
                taken_flags = [it["name"] in names_set for it in items]
                break

    total_w = sum(it["weight"] for it, tk in zip(items, taken_flags) if tk)
    if cap is None:
        cap = max(total_w, 1)

    steps = [{
        "kind": "init",
        "title": f"Порожній рюкзак (місткість: {cap})",
        "code": f"capacity = {cap}",
        "detail": f"Доступно {len(items)} предметів. Підбираємо набір з максимальною цінністю в межах ваги {cap}.",
        "current_weight": 0,
        "current_value": 0,
        "items": [dict(it, status="pending") for it in items],
    }]
    cur_w = 0
    cur_v = 0
    statuses = ["pending"] * len(items)
    for i, it in enumerate(items):
        statuses[i] = "taken" if taken_flags[i] else "skipped"
        if taken_flags[i]:
            cur_w += it["weight"]
            cur_v += it["value"]
        steps.append({
            "kind": "assign" if taken_flags[i] else "move",
            "title": f"{'Взято' if taken_flags[i] else 'Пропущено'}: {it['name']} (w={it['weight']}, v={it['value']})",
            "code": f"take({it['name']}) = {1 if taken_flags[i] else 0}",
            "detail": f"Поточна вага: {cur_w} / {cap}, сумарна цінність: {cur_v}.",
            "current_weight": cur_w,
            "current_value": cur_v,
            "items": [dict(items[j], status=statuses[j]) for j in range(len(items))],
        })
    steps.append({
        "kind": "solved",
        "title": f"Рюкзак зібрано! Цінність: {cur_v}, Вага: {cur_w}/{cap}",
        "code": f"value = {cur_v}",
        "detail": "Обрані предмети: " + (", ".join(it["name"] for it, tk in zip(items, taken_flags) if tk) or "немає"),
        "current_weight": cur_w,
        "current_value": cur_v,
        "items": [dict(items[j], status=statuses[j]) for j in range(len(items))],
    })
    return {
        "type": "knapsack",
        "title": "🎒 Задача про рюкзак",
        "source_label": "Комбінаторна оптимізація",
        "capacity": cap,
        "steps": steps,
    }


# ------------------------- 6. SCHEDULE / SHIFTS / GANTT -------------------------

def _build_schedule_viz(rules, query, result, prolog_thread, code_meta):
    if not isinstance(result, list) or not result or not isinstance(result[0], dict):
        return None
    sol0 = {k: v for k, v in result[0].items() if not str(k).startswith('$')}
    clean = _strip_comments(rules)

    # Варіант A: Gantt (task(Name, Start, Dur) або Starts = [...], Durations = [...])
    bars = []
    for k, v in sol0.items():
        if isinstance(v, list) and v and all(isinstance(x, dict) and x.get('functor') in ('task', 'job', 'lesson', 'slot') and len(x.get('args', [])) >= 3 for x in v):
            for idx, item in enumerate(v):
                args = item['args']
                if isinstance(args[0], int) and isinstance(args[1], int):
                    # SWI-Prolog cumulative task(Start, Dur, End, Res, Name)
                    nm = str(args[4]) if len(args) >= 5 else f"T{idx + 1}"
                    bars.append({"name": nm, "start": args[0], "duration": args[1]})
                elif isinstance(args[1], int) and isinstance(args[2], int):
                    bars.append({"name": str(args[0]), "start": args[1], "duration": args[2]})
            break

    if not bars:
        # Перевіримо чи є список початків Starts = [0, 3, 5] і тривалості в коді
        m_dur = re.search(r'(?:durations?|durs?|тривал[а-яі]*)\s*(?:=|\()\s*\[([0-9,\s]+)\]', clean + "\n" + query, flags=re.I)
        if m_dur:
            durs = [int(x) for x in re.findall(r'\d+', m_dur.group(1))]
            for k, v in sol0.items():
                if isinstance(v, list) and len(v) == len(durs) and all(isinstance(x, int) for x in v):
                    for idx, (st, du) in enumerate(zip(v, durs)):
                        bars.append({"name": f"Завдання {idx + 1}", "start": st, "duration": du})
                    break

    if bars:
        max_t = max(b["start"] + b["duration"] for b in bars)
        steps = []
        for i in range(len(bars)):
            steps.append({
                "kind": "solved" if i == len(bars) - 1 else "assign",
                "title": f"Призначено {bars[i]['name']}: [{bars[i]['start']}..{bars[i]['start'] + bars[i]['duration']}]",
                "code": f"{bars[i]['name']}: t={bars[i]['start']}, d={bars[i]['duration']}",
                "detail": f"Часовий інтервал без накладання обмежень ресурсів (горизонт: {max_t}).",
                "bars": [dict(bars[j], visible=(j <= i)) for j in range(len(bars))],
            })
        return {
            "type": "schedule",
            "mode": "gantt",
            "title": "📅 Діаграма розкладу (Gantt)",
            "source_label": "Розклад / CLP(FD)",
            "max_time": max_t,
            "steps": steps,
        }

    # Варіант B: Таблиця розкладу / змін
    columns = []
    rows_data = []  # [{"label": ..., "cells": [...]}]

    # B1: 2D матриця у результаті (працівники × дні)
    for k, v in sol0.items():
        if isinstance(v, list) and len(v) >= 2 and all(isinstance(r, list) and len(r) >= 2 for r in v):
            n_cols = len(v[0])
            columns = [f"День {i + 1}" for i in range(n_cols)]
            for r_i, row in enumerate(v):
                rows_data.append({"label": f"#{r_i + 1}", "cells": [str(x) for x in row]})
            break

    # B2: Список пар/термів [mon-ivan, tue-olga] або [shift(ivan, mon, day), ...]
    if not rows_data:
        for k, v in sol0.items():
            if isinstance(v, list) and v and all(isinstance(x, dict) and 'functor' in x for x in v):
                first_args = v[0].get('args', [])
                if len(first_args) == 2:
                    columns = [str(x['args'][0]) for x in v]
                    rows_data = [{"label": k, "cells": [str(x['args'][1]) for x in v]}]
                    break
                if len(first_args) == 3:
                    row_lbls = []
                    col_lbls = []
                    grid_map = {}
                    for x in v:
                        a0, a1, a2 = str(x['args'][0]), str(x['args'][1]), str(x['args'][2])
                        if a0 not in row_lbls:
                            row_lbls.append(a0)
                        if a1 not in col_lbls:
                            col_lbls.append(a1)
                        grid_map[(a0, a1)] = a2
                    columns = col_lbls
                    rows_data = [{"label": rl, "cells": [grid_map.get((rl, cl), "") for cl in col_lbls]} for rl in row_lbls]
                    break

    # B3: Список значень або словник змінних {Mon: ivan, Tue: olga, ...}
    if not rows_data:
        if len(sol0) >= 2 and all(isinstance(v, (str, int)) for v in sol0.values()):
            columns = list(sol0.keys())
            rows_data = [{"label": "Призначення", "cells": [str(v) for v in sol0.values()]}]
        else:
            for k, v in sol0.items():
                if isinstance(v, list) and 2 <= len(v) <= 14 and all(isinstance(x, (str, int)) for x in v):
                    columns = [f"Слот {i + 1}" for i in range(len(v))]
                    rows_data = [{"label": k, "cells": [str(x) for x in v]}]
                    break

    if not rows_data or not columns:
        return None

    steps = []
    cur_rows = [{"label": r["label"], "cells": ["" for _ in r["cells"]]} for r in rows_data]
    for r_i, r in enumerate(rows_data):
        for c_i, val in enumerate(r["cells"]):
            cur_rows[r_i]["cells"][c_i] = val
            steps.append({
                "kind": "assign",
                "title": f"{r['label']} · {columns[c_i]} → {val}",
                "code": f"{columns[c_i]} = {val}",
                "detail": f"Призначено значення {val} для {r['label']} ({columns[c_i]}).",
                "rows": [{"label": x["label"], "cells": x["cells"][:]} for x in cur_rows],
                "active_cell": [r_i, c_i],
            })
    if steps:
        steps[-1]["kind"] = "solved"
        steps[-1]["title"] = "Розклад сформовано!"
        steps[-1]["active_cell"] = None
    return {
        "type": "schedule",
        "mode": "table",
        "title": "🗓️ Розклад / Зміни",
        "source_label": "Обмеження розкладу",
        "columns": columns,
        "steps": steps[:40],
    }


# ------------------------- 7. DECLARATIVE PLANNING (LAB 14) -------------------------

def _build_planning_viz(rules, query, result, prolog_thread, code_meta):
    if not isinstance(result, list) or not result or not isinstance(result[0], dict):
        return None
    sol0 = {k: v for k, v in result[0].items() if not str(k).startswith('$')}
    text_low = (rules + "\n" + query).lower()

    # Знаходимо список кроків плану (дій або станів)
    plan_list = None
    for k, v in sol0.items():
        if isinstance(v, list) and len(v) >= 1:
            plan_list = v
            break
    if not plan_list:
        return None

    # Підрежим A: Переправа через річку (Вовк, Коза, Капуста / state(F,W,G,C))
    is_river = any(w in text_low for w in ('wolf', 'goat', 'cabbage', 'вовк', 'коза', 'капуста', 'river', 'переправ', 'ferry'))
    if is_river:
        actors = ['Фермер', 'Вовк', 'Коза', 'Капуста']
        # Якщо елементи списку — state(L/R, L/R, L/R, L/R)
        state_items = [x for x in plan_list if isinstance(x, dict) and len(x.get('args', [])) == 4]
        if state_items:
            steps = []
            for idx, st in enumerate(state_items):
                sides = [str(a).lower() for a in st['args']]
                left = [actors[i] for i in range(4) if sides[i] in ('left', 'l', 'w', 'west', '0', 'лівий')]
                right = [actors[i] for i in range(4) if actors[i] not in left]
                boat = 'right' if actors[0] in right else 'left'
                steps.append({
                    "kind": "init" if idx == 0 else ("solved" if idx == len(state_items) - 1 else "move"),
                    "title": "Початковий берег" if idx == 0 else (f"Переправа виконана!" if idx == len(state_items) - 1 else f"Крок {idx}: переправа човном"),
                    "code": _fmt_swipl_term(st),
                    "detail": f"Лівий берег: {', '.join(left) or 'порожньо'} | Правий берег: {', '.join(right) or 'порожньо'}.",
                    "left": left,
                    "right": right,
                    "boat": boat,
                })
            return {
                "type": "planning",
                "mode": "river",
                "title": "🚣 Планування переправи",
                "source_label": "Простір станів Prolog",
                "steps": steps,
            }

    # Підрежим B: Blocks World (кубики на столі + дії move(B, From, To))
    is_blocks = any(w in text_low for w in ('blocks', 'table', 'unstack', 'stack', 'putdown', 'pickup')) and any(
        isinstance(x, dict) and str(x.get('functor', '')).lower() in ('move', 'move_block', 'stack', 'unstack', 'putdown', 'pickup')
        for x in plan_list
    )
    if is_blocks:
        # Зчитуємо початкове розташування on(X, Y) з коду або запиту, або виводимо з дій move(B, From, To)
        on_pairs = re.findall(r'\bon\s*\(\s*([a-z0-9_]+)\s*,\s*([a-z0-9_]+)\s*\)', rules + "\n" + query)
        blocks_pos = {}
        for x, y in on_pairs:
            if x not in blocks_pos:
                blocks_pos[x] = y
        if not blocks_pos:
            for act in plan_list:
                if isinstance(act, dict) and str(act.get('functor', '')).lower() in ('move', 'move_block') and len(act.get('args', [])) == 3:
                    b_blk, b_from, b_to = str(act['args'][0]), str(act['args'][1]), str(act['args'][2])
                    if b_blk not in blocks_pos:
                        blocks_pos[b_blk] = b_from
                    if b_from not in ('table', 'floor', 'стіл') and b_from not in blocks_pos:
                        blocks_pos[b_from] = 'table'
                    if b_to not in ('table', 'floor', 'стіл') and b_to not in blocks_pos:
                        blocks_pos[b_to] = 'table'
        if blocks_pos:
            def build_stacks(bmap):
                bases = sorted([b for b, under in bmap.items() if under in ('table', 'floor', 'стіл')])
                stacks = []
                for base in bases:
                    st = [base]
                    while True:
                        above = [k for k, v in bmap.items() if v == st[-1]]
                        if not above:
                            break
                        st.append(above[0])
                    stacks.append(st)
                while len(stacks) < max(3, len(bmap)):
                    stacks.append([])
                return stacks[:max(3, len(bases) + 1)]

            cur_map = dict(blocks_pos)
            steps = [{
                "kind": "init",
                "title": "Початковий стан кубиків",
                "code": "init_state",
                "detail": "Кубики розташовані на столі згідно з початковим станом у коді.",
                "stacks": build_stacks(cur_map),
                "moved_block": None,
            }]
            for idx, act in enumerate(plan_list):
                act_s = _fmt_swipl_term(act)
                moved = None
                if isinstance(act, dict):
                    fn = str(act.get('functor', '')).lower()
                    args = act.get('args', [])
                    if fn in ('move', 'move_block') and len(args) == 3:
                        moved, _, dst = str(args[0]), str(args[1]), str(args[2])
                        cur_map[moved] = dst
                    elif fn == 'stack' and len(args) == 2:
                        moved, dst = str(args[0]), str(args[1])
                        cur_map[moved] = dst
                    elif fn in ('putdown', 'unstack') and len(args) >= 1:
                        moved = str(args[0])
                        cur_map[moved] = 'table'
                steps.append({
                    "kind": "solved" if idx == len(plan_list) - 1 else "move",
                    "title": f"Дія {idx + 1}: {act_s}",
                    "code": act_s,
                    "detail": f"Переміщено кубик {moved} → {cur_map.get(moved, '')}." if moved else f"Виконано дію {act_s}.",
                    "stacks": build_stacks(cur_map),
                    "moved_block": moved,
                })
            return {
                "type": "planning",
                "mode": "blocks",
                "title": "🧱 Планування (Blocks World)",
                "source_label": "Послідовність дій плану",
                "steps": steps,
            }

    # Підрежим C: Загальний таймлайн дій / станів плану
    timeline_strs = [_fmt_swipl_term(x) for x in plan_list]
    steps = []
    for idx, act_s in enumerate(timeline_strs):
        steps.append({
            "kind": "init" if idx == 0 else ("solved" if idx == len(timeline_strs) - 1 else "move"),
            "title": f"Крок плану {idx + 1} з {len(timeline_strs)}",
            "code": act_s[:55],
            "detail": f"Виконання: {act_s}",
            "timeline": timeline_strs,
            "active_idx": idx,
        })
    return {
        "type": "planning",
        "mode": "timeline",
        "title": f"🧭 Декларативний план ({len(timeline_strs)} кроків)",
        "source_label": "План дій Prolog",
        "steps": steps,
    }


def build_visualization(rules, query, result, prolog_thread=None):
    """Головна точка входу: аналізує код/запит і повертає дані візуалізації під тему курсу."""
    domain = _detect_viz_domain(rules, query, result)
    if not domain:
        return None
    code_meta = _extract_code_metadata(rules, query)

    builders = {
        'sudoku': _build_sudoku_viz,
        'chess': _build_chess_viz,
        'knapsack': _build_knapsack_viz,
        'schedule': _build_schedule_viz,
        'planning': _build_planning_viz,
        'unification': _build_unification_viz,
        'graph': _build_graph_viz,
        'list_recursion': _build_list_recursion_viz,
        'sld_tree': _build_sld_tree_viz,
    }
    builder = builders.get(domain)
    viz = builder(rules, query, result, prolog_thread, code_meta) if builder else None
    if viz is not None:
        return viz
    # Якщо спеціалізований візуалізатор не підійшов до формату, показуємо живе SLD-дерево
    if domain != 'sld_tree' and ':-' in _strip_comments(rules):
        return _build_sld_tree_viz(rules, query, result, prolog_thread, code_meta)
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
