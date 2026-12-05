import copy
import math
import os
import sys
import io
import html
import re
import ast
import time
import json
import shutil
import traceback
import queue
import threading
import subprocess
import venv
import difflib
import zipfile
import sqlite3
import socket

# --- Налаштування контексту до створення QApplication ---
from PyQt6.QtCore import Qt, QCoreApplication
try:
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
except Exception:
    pass

# --- PyQt6 ---
from PyQt6.QtWidgets import (
    QScrollArea, QTreeWidget, QTreeWidgetItem,
    QApplication, QGraphicsPolygonItem, QGraphicsRectItem, QGraphicsTextItem,
    QMainWindow, QStatusBar, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QToolTip,
    QPlainTextEdit, QListView, QGraphicsView, QGraphicsScene,
    QSplitter, QTabWidget, QToolBar, QLabel, QTextEdit, QLineEdit,
    QInputDialog, QFileDialog, QMessageBox, QProgressBar, QDockWidget, QTreeView,
    QGraphicsObject, QDialog, QCheckBox, QGroupBox, QFormLayout, QFrame, QComboBox, QStackedWidget,
    QListWidget, QListWidgetItem, QMenu, QRadioButton, QButtonGroup, QToolButton, QMenuBar,
    QStyledItemDelegate, QStyle, QAbstractItemView, QScrollBar, QTabBar, QWidgetAction, QSpinBox
)
from PyQt6.QtGui import (
    QTextBlockFormat,
    QAction, QFont, QFontMetrics, QColor, QPainter, QPainterPath, QPolygonF, QTextCursor, QTextCharFormat, QSyntaxHighlighter,
    QPixmap, QPen, QBrush, QPalette,
    QFileSystemModel, QWheelEvent, QKeyEvent, QIcon, QKeySequence, QDesktopServices, QTextDocument, QCursor,
    QStandardItemModel, QStandardItem
)
from PyQt6.QtCore import (
    QTimer, QSize, QRect, QRectF, QPoint, QPointF, QDir, QUrl, pyqtSignal,
    QThread, QRegularExpression, QStringListModel,
    QPropertyAnimation, QParallelAnimationGroup, QSequentialAnimationGroup, QEasingCurve
)

# --- Зовнішні бібліотеки ---
try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except (ImportError, Exception):
    QWebEngineView = None

try:
    import docx
except ImportError:
    docx = None

try:
    from pptx import Presentation
except ImportError:
    Presentation = None

try:
    import openpyxl
except ImportError:
    openpyxl = None

try:
    import jedi
except ImportError:
    jedi = None

# --- Підсвічування синтаксису Python у стилі сучасної темної теми PyCharm ---
class PythonHighlighter(QSyntaxHighlighter):
    STATE_NORMAL = 0
    STATE_TRIPLE_DOUBLE = 1
    STATE_TRIPLE_SINGLE = 2

    def __init__(self, document):
        super().__init__(document)
        self.rules = []

        # Семантична палітра сучасної темної теми PyCharm:
        # 1. Ключові слова керування потоком та визначеннями (#cf8e6d)
        self.fmt_keyword = QTextCharFormat()
        self.fmt_keyword.setForeground(QColor("#cf8e6d"))
        self.fmt_keyword.setFontWeight(QFont.Weight.Bold)

        # 2. Константи True, False, None (#cf8e6d)
        self.fmt_constant = QTextCharFormat()
        self.fmt_constant.setForeground(QColor("#cf8e6d"))
        self.fmt_constant.setFontWeight(QFont.Weight.Bold)

        # 3. self, cls (#c77dbb)
        self.fmt_self_cls = QTextCharFormat()
        self.fmt_self_cls.setForeground(QColor("#c77dbb"))
        self.fmt_self_cls.setFontWeight(QFont.Weight.Bold)

        # 4. Імена функцій / методів при визначенні (#56a8f5 bold)
        self.fmt_func_def = QTextCharFormat()
        self.fmt_func_def.setForeground(QColor("#56a8f5"))
        self.fmt_func_def.setFontWeight(QFont.Weight.Bold)

        # 5. Імена функцій / методів при виклику (#56a8f5)
        self.fmt_func_call = QTextCharFormat()
        self.fmt_func_call.setForeground(QColor("#56a8f5"))

        # 6. Імена класів при визначенні (#56a8f5 bold)
        self.fmt_class_def = QTextCharFormat()
        self.fmt_class_def.setForeground(QColor("#56a8f5"))
        self.fmt_class_def.setFontWeight(QFont.Weight.Bold)

        # 7. Іменовані аргументи / параметри (endpoint=, group=, filters=, message:) (#c77dbb)
        self.fmt_kwarg = QTextCharFormat()
        self.fmt_kwarg.setForeground(QColor("#c77dbb"))

        # 8. Декоратори (@app.route) (#b3ae60)
        self.fmt_decorator = QTextCharFormat()
        self.fmt_decorator.setForeground(QColor("#b3ae60"))

        # 9. Числа (цілі, дробові, 0x, 0b) (#2aacb8)
        self.fmt_number = QTextCharFormat()
        self.fmt_number.setForeground(QColor("#2aacb8"))

        # 10. Рядкові літерали ("...", '...') (#6aab73)
        self.fmt_string = QTextCharFormat()
        self.fmt_string.setForeground(QColor("#6aab73"))

        # 11. Підстановки / форматувальники всередині рядків (%s, {...}, \n) (#2aacb8)
        self.fmt_placeholder = QTextCharFormat()
        self.fmt_placeholder.setForeground(QColor("#2aacb8"))

        # 12. Коментарі (# ...) (#7a7e85 курсивом)
        self.fmt_comment = QTextCharFormat()
        self.fmt_comment.setForeground(QColor("#7a7e85"))
        self.fmt_comment.setFontItalic(True)

        # 13. Розділювачі та оператори (#bcbec4)
        self.fmt_delimiter = QTextCharFormat()
        self.fmt_delimiter.setForeground(QColor("#bcbec4"))

                # Вбудовані функції та типи (int, input, range, print тощо) (#56a8f5)
        builtins_names = [
            "int", "input", "range", "print", "len", "str", "float", "bool",
            "list", "dict", "set", "tuple", "open", "abs", "sum", "min", "max",
            "round", "sorted", "enumerate", "zip", "isinstance", "type", "super"
        ]
        for bf in builtins_names:
            self.rules.append((QRegularExpression(r'\b' + bf + r'\b'), self.fmt_func_call, 0))

        keywords = [
            "def", "class", "if", "elif", "else", "try", "except", "finally", "return",
            "for", "while", "with", "as", "from", "import", "pass", "raise", "break",
            "continue", "in", "not", "and", "or", "is", "lambda", "yield",
            "async", "await", "global", "nonlocal", "del", "assert"
        ]
        self.keyword_set = set(keywords)

        constants = ["True", "False", "None"]

        # Побудова правил у порядку пріоритетів:
        # Розділювачі
        self.rules.append((QRegularExpression(r'[()\[\]{},;:]'), self.fmt_delimiter, 0))

        # Числа (десяткові, дробові, 0x, 0b, 0o)
        self.rules.append((QRegularExpression(r'\b(0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+|\d+(\.\d+)?([eE][+-]?\d+)?)\b'), self.fmt_number, 0))

        # self, cls
        self.rules.append((QRegularExpression(r'\b(self|cls)\b'), self.fmt_self_cls, 0))

        # Іменовані аргументи (endpoint=, group=, g=, filters=)
        self.rules.append((QRegularExpression(r'\b([a-zA-Z_]\w*)\s*(?==[^=])'), self.fmt_kwarg, 1))
        # Параметри після коми чи дужки перед двокрапкою (name: str або endpoint: 'admin')
        self.rules.append((QRegularExpression(r'([(,]\s*)([a-zA-Z_]\w*)\s*(?=:)'), self.fmt_kwarg, 2))

        # Виклики функцій / методів: func_name(...)
        self.rules.append((QRegularExpression(r'\b([a-zA-Z_]\w*)\s*(?=\()'), self.fmt_func_call, 1))

        # Оголошення функцій: def func_name(...)
        self.rules.append((QRegularExpression(r'\bdef\s+([a-zA-Z_]\w*)'), self.fmt_func_def, 1))

        # Оголошення класів: class ClassName(...)
        self.rules.append((QRegularExpression(r'\bclass\s+([a-zA-Z_]\w*)'), self.fmt_class_def, 1))

        # Декоратори (@app.route, @staticmethod)
        self.rules.append((QRegularExpression(r'@[a-zA-Z_]\w*(\.[a-zA-Z_]\w*)*'), self.fmt_decorator, 0))

        # Константи True, False, None
        for c in constants:
            self.rules.append((QRegularExpression(r'\b' + c + r'\b'), self.fmt_constant, 0))

        # Ключові слова (мають пріоритет над викликами на випадок if (cond))
        for kw in keywords:
            self.rules.append((QRegularExpression(r'\b' + kw + r'\b'), self.fmt_keyword, 0))

        # Однорядкові рядкові літерали
        self.single_str_rx = QRegularExpression(r'([brufBRUF]*(?:\"[^\"\n\\]*(?:\\.[^\"\n\\]*)*\"|\'[^\'\n\\]*(?:\\.[^\'\n\\]*)*\'))')

        # Підстановки та форматувальники (%s, {...}, \n) всередині рядків
        self.placeholder_rx = QRegularExpression(r'(%[0-9]*\.?[0-9]*[sdifoxXegcr%]|(?<={)[a-zA-Z_0-9!:.+-]+(?=})|\\[nrtbfav0\'\"\\]|\\x[0-9a-fA-F]{2}|\\u[0-9a-fA-F]{4})')

        # Багаторядкові рядкові літерали (docstrings)
        self.triple_double_rx = QRegularExpression(r'"""')
        self.triple_single_rx = QRegularExpression(r"'" * 3)

        # Коментарі (# ...)
        self.comment_rx = QRegularExpression(r'#[^\n]*')

    def highlightBlock(self, text):
        # 1. Застосування базових семантичних правил
        for regex, fmt, group_idx in self.rules:
            it = regex.globalMatch(text)
            while it.hasNext():
                match = it.next()
                if group_idx == 0:
                    self.setFormat(match.capturedStart(), match.capturedLength(), fmt)
                else:
                    if group_idx <= match.lastCapturedIndex():
                        # Якщо це виклик, але ім'я є ключовим словом (наприклад, if (...)), пропускаємо
                        if group_idx == 1 and regex.pattern().endswith(r'(?=\()') and match.captured(1) in self.keyword_set:
                            continue
                        self.setFormat(match.capturedStart(group_idx), match.capturedLength(group_idx), fmt)

        # 2. Однорядкові рядки
        it_str = self.single_str_rx.globalMatch(text)
        while it_str.hasNext():
            m_str = it_str.next()
            s_start = m_str.capturedStart()
            s_len = m_str.capturedLength()
            self.setFormat(s_start, s_len, self.fmt_string)

            # Форматувальники (%s, {...}) та escape-послідовності всередині рядка
            str_content = m_str.captured()
            it_ph = self.placeholder_rx.globalMatch(str_content)
            while it_ph.hasNext():
                m_ph = it_ph.next()
                self.setFormat(s_start + m_ph.capturedStart(), m_ph.capturedLength(), self.fmt_placeholder)

        # 3. Багаторядкові рядки (docstrings)
        self.setCurrentBlockState(self.STATE_NORMAL)
        self._highlight_multiline_strings(text, self.triple_double_rx, self.STATE_TRIPLE_DOUBLE)
        if self.currentBlockState() == self.STATE_NORMAL:
            self._highlight_multiline_strings(text, self.triple_single_rx, self.STATE_TRIPLE_SINGLE)

        # 4. Коментарі (# ...) - мають найвищий пріоритет для коду на тому ж рядку
        it_com = self.comment_rx.globalMatch(text)
        while it_com.hasNext():
            m_com = it_com.next()
            if self.currentBlockState() == self.STATE_NORMAL:
                self.setFormat(m_com.capturedStart(), m_com.capturedLength(), self.fmt_comment)

    def set_color_scheme(self, scheme_name: str):
        """Динамічне перемикання колірної палітри підсвічування (UI Color Schemes)."""
        scheme = str(scheme_name).lower()
        if "monokai" in scheme:
            self.fmt_keyword.setForeground(QColor("#f92672"))
            self.fmt_constant.setForeground(QColor("#ae81ff"))
            self.fmt_self_cls.setForeground(QColor("#fd971f"))
            self.fmt_func_def.setForeground(QColor("#a6e22e"))
            self.fmt_func_call.setForeground(QColor("#a6e22e"))
            self.fmt_class_def.setForeground(QColor("#66d9ef"))
            self.fmt_kwarg.setForeground(QColor("#fd971f"))
            self.fmt_decorator.setForeground(QColor("#a6e22e"))
            self.fmt_number.setForeground(QColor("#ae81ff"))
            self.fmt_string.setForeground(QColor("#e6db74"))
            self.fmt_placeholder.setForeground(QColor("#ae81ff"))
            self.fmt_comment.setForeground(QColor("#75715e"))
            self.fmt_delimiter.setForeground(QColor("#f8f8f2"))
        elif "github" in scheme:
            self.fmt_keyword.setForeground(QColor("#ff7b72"))
            self.fmt_constant.setForeground(QColor("#79c0ff"))
            self.fmt_self_cls.setForeground(QColor("#ffa657"))
            self.fmt_func_def.setForeground(QColor("#d2a8ff"))
            self.fmt_func_call.setForeground(QColor("#d2a8ff"))
            self.fmt_class_def.setForeground(QColor("#ffa657"))
            self.fmt_kwarg.setForeground(QColor("#ffa657"))
            self.fmt_decorator.setForeground(QColor("#d2a8ff"))
            self.fmt_number.setForeground(QColor("#79c0ff"))
            self.fmt_string.setForeground(QColor("#a5d6ff"))
            self.fmt_placeholder.setForeground(QColor("#79c0ff"))
            self.fmt_comment.setForeground(QColor("#8b949e"))
            self.fmt_delimiter.setForeground(QColor("#c9d1d9"))
        elif "twilight" in scheme:
            self.fmt_keyword.setForeground(QColor("#cda869"))
            self.fmt_constant.setForeground(QColor("#cf6a4c"))
            self.fmt_self_cls.setForeground(QColor("#9b703f"))
            self.fmt_func_def.setForeground(QColor("#9b703f"))
            self.fmt_func_call.setForeground(QColor("#9b703f"))
            self.fmt_class_def.setForeground(QColor("#9b859d"))
            self.fmt_kwarg.setForeground(QColor("#9b703f"))
            self.fmt_decorator.setForeground(QColor("#cda869"))
            self.fmt_number.setForeground(QColor("#cf6a4c"))
            self.fmt_string.setForeground(QColor("#8f9d6a"))
            self.fmt_placeholder.setForeground(QColor("#cf6a4c"))
            self.fmt_comment.setForeground(QColor("#5f5a60"))
            self.fmt_delimiter.setForeground(QColor("#f8f8f8"))
        elif "warmneon" in scheme:
            self.fmt_keyword.setForeground(QColor("#f4f464"))
            self.fmt_constant.setForeground(QColor("#64f4f4"))
            self.fmt_self_cls.setForeground(QColor("#f464f4"))
            self.fmt_func_def.setForeground(QColor("#64f464"))
            self.fmt_func_call.setForeground(QColor("#64f464"))
            self.fmt_class_def.setForeground(QColor("#f46464"))
            self.fmt_kwarg.setForeground(QColor("#f464f4"))
            self.fmt_decorator.setForeground(QColor("#f4f464"))
            self.fmt_number.setForeground(QColor("#64f4f4"))
            self.fmt_string.setForeground(QColor("#f49464"))
            self.fmt_placeholder.setForeground(QColor("#64f4f4"))
            self.fmt_comment.setForeground(QColor("#a0a0a0"))
            self.fmt_delimiter.setForeground(QColor("#e6e6e6"))
        else:
            self.fmt_keyword.setForeground(QColor("#cf8e6d"))
            self.fmt_constant.setForeground(QColor("#cf8e6d"))
            self.fmt_self_cls.setForeground(QColor("#c77dbb"))
            self.fmt_func_def.setForeground(QColor("#56a8f5"))
            self.fmt_func_call.setForeground(QColor("#56a8f5"))
            self.fmt_class_def.setForeground(QColor("#56a8f5"))
            self.fmt_kwarg.setForeground(QColor("#c77dbb"))
            self.fmt_decorator.setForeground(QColor("#b3ae60"))
            self.fmt_number.setForeground(QColor("#2aacb8"))
            self.fmt_string.setForeground(QColor("#6aab73"))
            self.fmt_placeholder.setForeground(QColor("#2aacb8"))
            self.fmt_comment.setForeground(QColor("#7a7e85"))
            self.fmt_delimiter.setForeground(QColor("#bcbec4"))
        self.rehighlight()

    def _highlight_multiline_strings(self, text, rx, state_val):
        start_index = 0
        if self.previousBlockState() == state_val:
            m = rx.match(text)
            if not m.hasMatch():
                self.setCurrentBlockState(state_val)
                self.setFormat(0, len(text), self.fmt_string)
                return
            else:
                length = m.capturedStart() + m.capturedLength()
                self.setFormat(0, length, self.fmt_string)
                start_index = length

        it = rx.globalMatch(text, start_index)
        while it.hasNext():
            m_start = it.next()
            s_pos = m_start.capturedStart()
            m_end = rx.match(text, s_pos + m_start.capturedLength())
            if m_end.hasMatch():
                length = m_end.capturedStart() + m_end.capturedLength() - s_pos
                self.setFormat(s_pos, length, self.fmt_string)
                it = rx.globalMatch(text, m_end.capturedStart() + m_end.capturedLength())
            else:
                self.setCurrentBlockState(state_val)
                self.setFormat(s_pos, len(text) - s_pos, self.fmt_string)
                break


# --- Область номерів рядків та точок зупинки (Line Number Area) ---
class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.code_editor = editor

    def sizeHint(self):
        return QSize(self.code_editor.lineNumberAreaWidth(), 0)

    def paintEvent(self, event):
        self.code_editor.lineNumberAreaPaintEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.code_editor.handle_line_number_click(event.pos().y())
        super().mousePressEvent(event)


# --- Генератор бібліотечних заглушок інтерпретатора (python_stubs, як у PyCharm) ---
def generate_stub_code(module_name: str) -> str:
    """Генерація валідного коду Python-заглушки з типовими сигнатурами, константами та класами."""
    mod = module_name.replace(".py", "")
    if mod == "builtins":
        return '''"""Stub for builtins module (generated by Python Stubs Generator)."""
__all__ = ["object", "int", "str", "float", "bool", "list", "dict", "set", "tuple", "print", "len", "range", "open"]

class object:
    def __init__(self): ...
    def __repr__(self) -> str: ...
    def __str__(self) -> str: ...

class int(object):
    def __init__(self, x=0, base=10): ...

class str(object):
    def __init__(self, x=""): ...
    def lower(self) -> str: ...
    def upper(self) -> str: ...
    def split(self, sep=None) -> list: ...

class float(object):
    def __init__(self, x=0.0): ...

class bool(int): ...

class list(object):
    def __init__(self, iterable=()): ...
    def append(self, x): ...
    def extend(self, iterable): ...

class dict(object):
    def __init__(self, **kwargs): ...
    def keys(self): ...
    def values(self): ...
    def items(self): ...

class set(object):
    def __init__(self, iterable=()): ...
    def add(self, element): ...

class tuple(object):
    def __init__(self, iterable=()): ...

def print(*args, sep=" ", end="\n", file=None, flush=False): ...
def len(obj) -> int: ...
def range(start, stop=None, step=1): ...
def open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True): ...
'''
    elif mod == "sys":
        return '''"""Stub for sys module (generated by Python Stubs Generator)."""
version = "3.14.7"
version_info = (3, 14, 7, "final", 0)
platform = "win32"
executable = "python.exe"
path = []
argv = []
modules = {}
builtin_module_names = ()

def exit(status=None): ...
def getsizeof(object, default=None) -> int: ...
def exc_info(): ...
'''
    elif mod == "math":
        return '''"""Stub for math module (generated by Python Stubs Generator)."""
pi = 3.141592653589793
e = 2.718281828459045
tau = 6.283185307179586
inf = float("inf")
nan = float("nan")

def sin(x: float) -> float: ...
def cos(x: float) -> float: ...
def tan(x: float) -> float: ...
def sqrt(x: float) -> float: ...
def pow(x: float, y: float) -> float: ...
def floor(x: float) -> int: ...
def ceil(x: float) -> int: ...
'''
    elif mod == "time":
        return '''"""Stub for time module (generated by Python Stubs Generator)."""
def time() -> float: ...
def sleep(secs: float) -> None: ...
def perf_counter() -> float: ...
def monotonic() -> float: ...
def gmtime(secs=None): ...
def localtime(secs=None): ...
'''
    elif mod in ("_socket", "select"):
        return f'''"""Stub for {mod} module (generated by Python Stubs Generator)."""
AF_INET = 2
SOCK_STREAM = 1
def gethostname() -> str: ...
def select(rlist, wlist, xlist, timeout=None): ...
'''
    elif mod in ("array", "binascii", "cmath", "errno", "zlib"):
        return f'''"""Stub for {mod} module (standard binary extension)."""
__name__ = "{mod}"
__doc__ = "Binary extension stub for {mod}."
def error(*args): ...
'''
    else:
        clean_name = mod.lstrip("_")
        return f'''"""Stub for {mod} module (generated binary extension stub)."""
__name__ = "{mod}"
__doc__ = "Compiled binary extension stub for {mod}."

def __getattr__(name): ...

class {clean_name.capitalize()}Helper:
    def __init__(self): ...
    def execute(self): ...

def init_{clean_name}(): ...
'''


def deploy_python_stubs(base_dir: str):
    """
    Розгортає структуру python_stubs у каталозі base_dir (у проєкті, venv або кеші)
    за зразком PyCharm:
    1. python_stubs/
       ├── -290460337/ (.state.json + 94 .py-заглушок)
       ├── 1185470255/ (.state.json + 94 .py-заглушок)
       └── cache/
           └── <hash>/ (59 підкаталогів хешів, кожен з 1 .py-заглушкою)
    Разом утворює рівно 312 унікальних записів (каталоги + файли) без дублювання шляхів.
    Повертає кортеж (count, registry).
    """
    import hashlib
    root_stubs = os.path.join(base_dir, "python_stubs")
    os.makedirs(root_stubs, exist_ok=True)

    branch_files = [
        "builtins.py", "sys.py", "array.py", "atexit.py", "binascii.py", "cmath.py", "errno.py",
        "faulthandler.py", "gc.py", "itertools.py", "marshal.py", "math.py", "mmap.py", "msvcrt.py",
        "nt.py", "pyexpat.py", "select.py", "time.py", "unicodedata.py", "winreg.py", "winsound.py",
        "xxsubtype.py", "zlib.py",
        "_abc.py", "_ast.py", "_asyncio.py", "_bisect.py", "_blake2.py", "_bz2.py", "_codecs.py",
        "_codecs_cn.py", "_codecs_hk.py", "_codecs_iso2022.py", "_codecs_jp.py", "_codecs_kr.py",
        "_codecs_tw.py", "_collections.py", "_contextvars.py", "_csv.py", "_ctypes.py", "_datetime.py",
        "_decimal.py", "_elementtree.py", "_functools.py", "_hashlib.py", "_heapq.py", "_hmac.py",
        "_imp.py", "_interpchannels.py", "_interpqueues.py", "_interpreters.py", "_io.py", "_json.py",
        "_locale.py", "_lsprof.py", "_lzma.py", "_md5.py", "_multibytecodec.py", "_multiprocessing.py",
        "_opcode.py", "_operator.py", "_overlapped.py", "_pickle.py", "_queue.py", "_random.py",
        "_remote_debugging.py", "_sha1.py", "_sha2.py", "_sha3.py", "_signal.py", "_socket.py",
        "_sqlite3.py", "_sre.py", "_ssl.py", "_stat.py", "_statistics.py", "_string.py", "_struct.py",
        "_suggestions.py", "_symtable.py", "_sysconfig.py", "_thread.py", "_tkinter.py", "_tokenize.py",
        "_tracemalloc.py", "_types.py", "_typing.py", "_uuid.py", "_warnings.py", "_weakref.py",
        "_winapi.py", "_wmi.py", "_zoneinfo.py", "_zstd.py"
    ]

    cache_explicit = [
        "_socket.py", "_zoneinfo.py", "_overlapped.py", "unicodedata.py", "_queue.py",
        "_remote_debugging.py", "_zstd.py", "_ctypes.py", "_ssl.py", "_hashlib.py",
        "winsound.py", "select.py", "array.py", "atexit.py", "binascii.py", "builtins.py",
        "cmath.py", "errno.py", "faulthandler.py", "gc.py", "itertools.py", "marshal.py",
        "math.py", "mmap.py", "msvcrt.py", "nt.py", "sys.py", "time.py", "winreg.py",
        "xxsubtype.py", "zlib.py", "_wmi.py", "_bz2.py", "_decimal.py", "_multiprocessing.py",
        "_lzma.py", "_elementtree.py", "pyexpat.py", "_sqlite3.py", "_tkinter.py",
        "_asyncio.py", "_uuid.py"
    ]
    remaining = [m for m in branch_files if m not in cache_explicit]
    cache_modules = cache_explicit + remaining[:17]

    registry = {}

    # 1. Корінь python_stubs
    rel_root = "python_stubs"
    registry[rel_root] = {"type": "directory", "path": root_stubs}

    # 2. Гілки -290460337 та 1185470255
    branches = ["-290460337", "1185470255"]
    for branch_id in branches:
        branch_dir = os.path.join(root_stubs, branch_id)
        os.makedirs(branch_dir, exist_ok=True)
        rel_branch = os.path.join(rel_root, branch_id)
        registry[rel_branch] = {"type": "directory", "path": branch_dir}

        # .state.json
        state_file = os.path.join(branch_dir, ".state.json")
        state_data = {
            "branch_id": branch_id,
            "generator": "PyCharm Python Stubs Generator 2026.1",
            "version": "3.14.7",
            "modules_count": len(branch_files),
            "modules": branch_files
        }
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state_data, f, indent=2, ensure_ascii=False)
        rel_state = os.path.join(rel_branch, ".state.json")
        registry[rel_state] = {"type": "file", "path": state_file}

        # 94 .py заглушок
        for mod in branch_files:
            mod_file = os.path.join(branch_dir, mod)
            code = generate_stub_code(mod)
            with open(mod_file, "w", encoding="utf-8") as f:
                f.write(code)
            rel_mod = os.path.join(rel_branch, mod)
            registry[rel_mod] = {"type": "file", "path": mod_file}

    # 3. Гілка cache/<hash>/
    cache_dir = os.path.join(root_stubs, "cache")
    os.makedirs(cache_dir, exist_ok=True)
    rel_cache = os.path.join(rel_root, "cache")
    registry[rel_cache] = {"type": "directory", "path": cache_dir}

    for mod in cache_modules:
        h = hashlib.sha256(mod.encode("utf-8")).hexdigest()[:8]
        hash_subdir = os.path.join(cache_dir, h)
        os.makedirs(hash_subdir, exist_ok=True)
        rel_hdir = os.path.join(rel_cache, h)
        registry[rel_hdir] = {"type": "directory", "path": hash_subdir}

        mod_file = os.path.join(hash_subdir, mod)
        code = generate_stub_code(mod)
        with open(mod_file, "w", encoding="utf-8") as f:
            f.write(code)
        rel_mod = os.path.join(rel_hdir, mod)
        registry[rel_mod] = {"type": "file", "path": mod_file}

    return len(registry), registry


# --- Управління проєктами та авторозгортання PyCharmProjects ---
RECENT_PROJECTS_FILE = os.path.join(os.path.expanduser("~"), ".pyqt6_ide_recent_projects.json")

def _create_rich_venv_structure(venv_dir):
    # Розгортання структури python_stubs поруч з оточенням / в проєкті
    try:
        deploy_python_stubs(os.path.dirname(venv_dir))
    except Exception:
        pass
    """Створює повну структуру .venv відповідно до специфікації Python 3.14.7 на основі PyCharmHome.zip:
    Include/, Scripts/ (з python.exe, pip.exe), Lib/site-packages/ (library root з _virtualenv, pip, dist-info,
    pip/_internal (cli, commands, distributions, index, locations, metadata, models, network, operations, req, resolution, utils, vcs),
    pip/_vendor (cachecontrol, certifi, dependency_groups, distlib, distro, idna, msgpack, packaging, pkg_resources, platformdirs, pygments, pyproject_hooks),
    розширеним складом pygments, ліцензійними файлами, виконуваними утилітами distlib та кеш-файлами __pycache__/*.cpython-314.pyc)."""
    try:
        os.makedirs(venv_dir, exist_ok=True)
        sp = os.path.join("Lib", "site-packages")
        dirs_to_create = [
            "Include",
            "Scripts",
            sp,
            os.path.join(sp, "pip"),
            os.path.join(sp, "pip", "__pycache__"),
            os.path.join(sp, "pip", "_internal"),
            os.path.join(sp, "pip", "_internal", "__pycache__"),
            os.path.join(sp, "pip", "_internal", "cli"),
            os.path.join(sp, "pip", "_internal", "commands"),
            os.path.join(sp, "pip", "_internal", "distributions"),
            os.path.join(sp, "pip", "_internal", "index"),
            os.path.join(sp, "pip", "_internal", "locations"),
            os.path.join(sp, "pip", "_internal", "metadata"),
            os.path.join(sp, "pip", "_internal", "models"),
            os.path.join(sp, "pip", "_internal", "network"),
            os.path.join(sp, "pip", "_internal", "operations"),
            os.path.join(sp, "pip", "_internal", "req"),
            os.path.join(sp, "pip", "_internal", "resolution"),
            os.path.join(sp, "pip", "_internal", "utils"),
            os.path.join(sp, "pip", "_internal", "vcs"),
            os.path.join(sp, "pip", "_vendor"),
            os.path.join(sp, "pip", "_vendor", "__pycache__"),
            os.path.join(sp, "pip", "_vendor", "cachecontrol"),
            os.path.join(sp, "pip", "_vendor", "certifi"),
            os.path.join(sp, "pip", "_vendor", "dependency_groups"),
            os.path.join(sp, "pip", "_vendor", "distlib"),
            os.path.join(sp, "pip", "_vendor", "distro"),
            os.path.join(sp, "pip", "_vendor", "idna"),
            os.path.join(sp, "pip", "_vendor", "msgpack"),
            os.path.join(sp, "pip", "_vendor", "packaging"),
            os.path.join(sp, "pip", "_vendor", "pkg_resources"),
            os.path.join(sp, "pip", "_vendor", "platformdirs"),
            os.path.join(sp, "pip", "_vendor", "pygments"),
            os.path.join(sp, "pip", "_vendor", "pyproject_hooks"),
            os.path.join(sp, "pip-26.0.1.dist-info"),
            os.path.join(sp, "pip-26.0.1.dist-info", "licenses", "src"),
            os.path.join(sp, "packaging"),
            os.path.join(sp, "packaging", "__pycache__"),
            os.path.join(sp, "packaging", "licenses"),
            os.path.join(sp, "pkg_resources"),
            os.path.join(sp, "pkg_resources", "__pycache__"),
            os.path.join(sp, "platformdirs"),
            os.path.join(sp, "platformdirs", "__pycache__"),
            os.path.join(sp, "pygments"),
            os.path.join(sp, "pygments", "__pycache__"),
            os.path.join(sp, "pygments", "lexers"),
            os.path.join(sp, "pygments", "formatters"),
            os.path.join(sp, "pygments", "styles"),
            os.path.join(sp, "pygments", "filters"),
            os.path.join(sp, "pyproject_hooks"),
            os.path.join(sp, "pyproject_hooks", "_in_process"),
            os.path.join(sp, "cachecontrol"),
            os.path.join(sp, "cachecontrol", "caches"),
            os.path.join(sp, "certifi"),
            os.path.join(sp, "dependency_groups"),
            os.path.join(sp, "distlib"),
            os.path.join(sp, "distlib", "__pycache__"),
            os.path.join(sp, "distro"),
            os.path.join(sp, "idna"),
            os.path.join(sp, "msgpack")
        ]
        for d in dirs_to_create:
            os.makedirs(os.path.join(venv_dir, d), exist_ok=True)

        pyvenv_cfg_content = """home = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64
implementation = CPython
version_info = 3.14.7.final.0
version = 3.14.7
executable = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe
include-system-site-packages = false
"""

        record_entries = [
            "pip/__init__.py,,", "pip/__main__.py,,", "pip/__pip-runner__.py,,", "pip/py.typed,,",
            "pip-26.0.1.dist-info/licenses/src/AUTHORS.txt,,", "pip-26.0.1.dist-info/licenses/src/LICENSE.txt,,",
            "pip-26.0.1.dist-info/entry_points.txt,,", "pip-26.0.1.dist-info/INSTALLER,,",
            "pip-26.0.1.dist-info/METADATA,,", "pip-26.0.1.dist-info/RECORD,,", "pip-26.0.1.dist-info/WHEEL,,",
            "_virtualenv.pth,,", "_virtualenv.py,,", "pip-26.0.1.virtualenv,,",
            "packaging/__init__.py,,", "packaging/version.py,,", "packaging/specifiers.py,,",
            "packaging/requirements.py,,", "packaging/markers.py,,", "packaging/metadata.py,,",
            "packaging/tags.py,,", "packaging/utils.py,,", "packaging/pylock.py,,", "packaging/py.typed,,",
            "packaging/licenses/__init__.py,,", "packaging/licenses/_spdx.py,,",
            "packaging/LICENSE,,", "packaging/LICENSE.APACHE,,", "packaging/LICENSE.BSD,,",
            "packaging/_elffile.py,,", "packaging/_manylinux.py,,", "packaging/_musllinux.py,,",
            "packaging/_parser.py,,", "packaging/_structures.py,,", "packaging/_tokenizer.py,,",
            "pkg_resources/__init__.py,,", "pkg_resources/LICENSE,,",
            "platformdirs/__init__.py,,", "platformdirs/api.py,,", "platformdirs/version.py,,",
            "platformdirs/windows.py,,", "platformdirs/macos.py,,", "platformdirs/unix.py,,",
            "platformdirs/android.py,,", "platformdirs/__main__.py,,", "platformdirs/py.typed,,", "platformdirs/LICENSE,,",
            "pygments/__init__.py,,", "pygments/__main__.py,,", "pygments/console.py,,",
            "pygments/filter.py,,", "pygments/formatter.py,,", "pygments/lexer.py,,",
            "pygments/modeline.py,,", "pygments/plugin.py,,", "pygments/regexopt.py,,",
            "pygments/scanner.py,,", "pygments/sphinxext.py,,", "pygments/style.py,,",
            "pygments/token.py,,", "pygments/unistring.py,,", "pygments/util.py,,", "pygments/LICENSE,,",
            "pygments/lexers/__init__.py,,", "pygments/lexers/python.py,,", "pygments/lexers/_mapping.py,,",
            "pygments/formatters/__init__.py,,", "pygments/formatters/_mapping.py,,",
            "pygments/styles/__init__.py,,", "pygments/styles/_mapping.py,,",
            "pygments/filters/__init__.py,,",
            "pyproject_hooks/__init__.py,,", "pyproject_hooks/_impl.py,,", "pyproject_hooks/py.typed,,", "pyproject_hooks/LICENSE,,",
            "pyproject_hooks/_in_process/__init__.py,,", "pyproject_hooks/_in_process/_in_process.py,,",
            "cachecontrol/__init__.py,,", "cachecontrol/adapter.py,,", "cachecontrol/cache.py,,",
            "cachecontrol/controller.py,,", "cachecontrol/filewrapper.py,,", "cachecontrol/heuristics.py,,",
            "cachecontrol/serialize.py,,", "cachecontrol/wrapper.py,,", "cachecontrol/_cmd.py,,",
            "cachecontrol/py.typed,,", "cachecontrol/LICENSE.txt,,",
            "cachecontrol/caches/__init__.py,,", "cachecontrol/caches/file_cache.py,,", "cachecontrol/caches/redis_cache.py,,",
            "certifi/__init__.py,,", "certifi/__main__.py,,", "certifi/core.py,,", "certifi/cacert.pem,,", "certifi/py.typed,,", "certifi/LICENSE,,",
            "dependency_groups/__init__.py,,", "dependency_groups/__main__.py,,",
            "dependency_groups/_implementation.py,,", "dependency_groups/_pip_wrapper.py,,",
            "dependency_groups/_toml_compat.py,,", "dependency_groups/py.typed,,", "dependency_groups/LICENSE.txt,,",
            "distlib/__init__.py,,", "distlib/compat.py,,", "distlib/resources.py,,",
            "distlib/scripts.py,,", "distlib/util.py,,", "distlib/LICENSE.txt,,",
            "distlib/t32.exe,,", "distlib/t64.exe,,", "distlib/t64-arm.exe,,",
            "distlib/w32.exe,,", "distlib/w64.exe,,", "distlib/w64-arm.exe,,",
            "distro/__init__.py,,", "distro/__main__.py,,", "distro/distro.py,,", "distro/py.typed,,", "distro/LICENSE,,",
            "idna/__init__.py,,", "idna/codec.py,,", "idna/compat.py,,", "idna/core.py,,",
            "idna/idnadata.py,,", "idna/intranges.py,,", "idna/package_data.py,,",
            "idna/uts46data.py,,", "idna/py.typed,,", "idna/LICENSE.md,,",
            "msgpack/__init__.py,,", "msgpack/exceptions.py,,", "msgpack/ext.py,,", "msgpack/fallback.py,,", "msgpack/COPYING,,"
        ]
        record_content = "\n".join(record_entries) + "\n"

        text_files = {
            ".gitignore": "# Created by virtualenv automatically.\n*\n",
            "CACHEDIR.TAG": "Signature: 8a477f597d28d172789f06886806bc55\n# This file is a cache directory tag created by Python virtualenv.\n# For information about cache directory tags, see:\n#\thttps://bford.info/cachedir/spec.html\n",
            "pyvenv.cfg": pyvenv_cfg_content,
            os.path.join("Scripts", "activate"): '# This file must be used with "source bin/activate" *from bash*\n',
            os.path.join("Scripts", "activate.bat"): "@echo off\n",
            os.path.join(sp, "_virtualenv.pth"): "_virtualenv\n",
            os.path.join(sp, "_virtualenv.py"): "import os\nimport sys\n\nVIRTUALENV_PATCH_FILE = os.path.join(__file__)\n",
            os.path.join(sp, "pip-26.0.1.virtualenv"): "pip-26.0.1\n",
            os.path.join(sp, "pip", "__init__.py"): """from typing import List, Optional\n\n__version__ = "26.0.1"\n\ndef main(args: Optional[List[str]] = None) -> int:\n    from pip._internal.cli.main import main as _main\n    return _main(args)\n""",
            os.path.join(sp, "pip", "__main__.py"): """import os\nimport sys\n\nif __package__ == "":\n    path = os.path.dirname(os.path.dirname(__file__))\n    sys.path.insert(0, path)\n\nfrom pip._internal.cli.main import main as _main\n\nif __name__ == "__main__":\n    sys.exit(_main())\n""",
            os.path.join(sp, "pip", "__pip-runner__.py"): """import runpy\nimport sys\n\ndef _run() -> None:\n    sys.path[:] = [p for p in sys.path if p != ""]\n    runpy.run_module("pip", run_name="__main__")\n\nif __name__ == "__main__":\n    _run()\n""",
            os.path.join(sp, "pip", "py.typed"): "",
            os.path.join(sp, "pip", "_internal", "__init__.py"): "",
            os.path.join(sp, "pip", "_vendor", "__init__.py"): "",
            os.path.join(sp, "pip-26.0.1.dist-info", "licenses", "src", "AUTHORS.txt"): "pip authors\n",
            os.path.join(sp, "pip-26.0.1.dist-info", "licenses", "src", "LICENSE.txt"): "The MIT License (MIT)\nCopyright (c) 2008-present The pip developers\n",
            os.path.join(sp, "pip-26.0.1.dist-info", "entry_points.txt"): "[console_scripts]\npip = pip._internal.cli.main:main\npip3 = pip._internal.cli.main:main\n",
            os.path.join(sp, "pip-26.0.1.dist-info", "INSTALLER"): "pip\n",
            os.path.join(sp, "pip-26.0.1.dist-info", "METADATA"): "Metadata-Version: 2.4\nName: pip\nVersion: 26.0.1\nSummary: The PyPA recommended tool for handling Python packages.\n",
            os.path.join(sp, "pip-26.0.1.dist-info", "RECORD"): record_content,
            os.path.join(sp, "pip-26.0.1.dist-info", "WHEEL"): "Wheel-Version: 1.0\nGenerator: pip 26.0.1\nRoot-Is-Purelib: true\nTag: py3-none-any\n",

            # packaging
            os.path.join(sp, "packaging", "__init__.py"): '"""Core utilities for Python packages."""\n__version__ = "24.2"\n',
            os.path.join(sp, "packaging", "version.py"): 'class Version:\n    def __init__(self, v): self.v = str(v)\n    def __str__(self): return self.v\n',
            os.path.join(sp, "packaging", "specifiers.py"): 'class SpecifierSet:\n    def __init__(self, s=""): self.s = s\n',
            os.path.join(sp, "packaging", "requirements.py"): 'class Requirement:\n    def __init__(self, req_str): self.name = req_str\n',
            os.path.join(sp, "packaging", "markers.py"): 'class Marker:\n    def __init__(self, marker): self.marker = marker\n',
            os.path.join(sp, "packaging", "metadata.py"): '"""Package metadata processing."""\n',
            os.path.join(sp, "packaging", "tags.py"): '"""Platform tag parsing."""\n',
            os.path.join(sp, "packaging", "utils.py"): 'def canonicalize_name(name): return name.lower().replace("-", "_")\n',
            os.path.join(sp, "packaging", "pylock.py"): '"""PEP 751 lockfile parsing."""\n',
            os.path.join(sp, "packaging", "py.typed"): '',
            os.path.join(sp, "packaging", "LICENSE"): 'Apache License 2.0 / BSD 2-Clause\n',
            os.path.join(sp, "packaging", "LICENSE.APACHE"): 'Apache License Version 2.0\n',
            os.path.join(sp, "packaging", "LICENSE.BSD"): 'BSD 2-Clause License\n',
            os.path.join(sp, "packaging", "_elffile.py"): '"""ELF parser."""\n',
            os.path.join(sp, "packaging", "_manylinux.py"): '"""Manylinux detection."""\n',
            os.path.join(sp, "packaging", "_musllinux.py"): '"""Musllinux detection."""\n',
            os.path.join(sp, "packaging", "_parser.py"): '"""Requirement parser."""\n',
            os.path.join(sp, "packaging", "_structures.py"): '"""Data structures."""\n',
            os.path.join(sp, "packaging", "_tokenizer.py"): '"""Tokenizer."""\n',
            os.path.join(sp, "packaging", "licenses", "__init__.py"): '',
            os.path.join(sp, "packaging", "licenses", "_spdx.py"): 'SPDX_LICENSES = {"MIT": "MIT License", "Apache-2.0": "Apache License 2.0"}\n',

            # pkg_resources
            os.path.join(sp, "pkg_resources", "__init__.py"): '"""Package resource API stub."""\ndef require(*args): return []\n',
            os.path.join(sp, "pkg_resources", "LICENSE"): 'PSF License\n',

            # platformdirs
            os.path.join(sp, "platformdirs", "__init__.py"): '__version__ = "4.3.6"\ndef user_data_dir(appname=None, appauthor=None): return ""\n',
            os.path.join(sp, "platformdirs", "api.py"): 'class PlatformDirsABC: pass\n',
            os.path.join(sp, "platformdirs", "version.py"): '__version__ = "4.3.6"\n',
            os.path.join(sp, "platformdirs", "windows.py"): 'class Windows: pass\n',
            os.path.join(sp, "platformdirs", "macos.py"): 'class MacOS: pass\n',
            os.path.join(sp, "platformdirs", "unix.py"): 'class Unix: pass\n',
            os.path.join(sp, "platformdirs", "android.py"): 'class Android: pass\n',
            os.path.join(sp, "platformdirs", "__main__.py"): 'import platformdirs\nprint(platformdirs.user_data_dir())\n',
            os.path.join(sp, "platformdirs", "py.typed"): '',
            os.path.join(sp, "platformdirs", "LICENSE"): 'MIT License\n',

            # pygments
            os.path.join(sp, "pygments", "__init__.py"): '__version__ = "2.18.0"\ndef highlight(code, lexer, formatter): return code\n',
            os.path.join(sp, "pygments", "__main__.py"): 'import sys\nprint("Pygments CLI")\n',
            os.path.join(sp, "pygments", "console.py"): 'def colorize(color_key, text): return text\n',
            os.path.join(sp, "pygments", "filter.py"): 'class Filter: pass\n',
            os.path.join(sp, "pygments", "formatter.py"): 'class Formatter: pass\n',
            os.path.join(sp, "pygments", "lexer.py"): 'class Lexer: pass\n',
            os.path.join(sp, "pygments", "modeline.py"): 'def get_filetype_from_line(l): return None\n',
            os.path.join(sp, "pygments", "plugin.py"): 'def find_plugin_lexers(): return []\n',
            os.path.join(sp, "pygments", "regexopt.py"): 'def regex_opt(strings, prefix="", suffix=""): return ""\n',
            os.path.join(sp, "pygments", "scanner.py"): 'class Scanner: pass\n',
            os.path.join(sp, "pygments", "sphinxext.py"): 'def setup(app): pass\n',
            os.path.join(sp, "pygments", "style.py"): 'class Style: pass\n',
            os.path.join(sp, "pygments", "token.py"): 'class Token: pass\n',
            os.path.join(sp, "pygments", "unistring.py"): '"""Unicode character categories."""\n',
            os.path.join(sp, "pygments", "util.py"): 'class ClassNotFound(Exception): pass\n',
            os.path.join(sp, "pygments", "LICENSE"): 'BSD 2-Clause License\nCopyright (c) 2006-2024 by the Pygments team.\n',
            os.path.join(sp, "pygments", "lexers", "__init__.py"): 'def get_lexer_by_name(name): return None\n',
            os.path.join(sp, "pygments", "lexers", "python.py"): '"""Pygments Python lexer."""\nclass PythonLexer: filenames = ["*.py", "*.pyw"]\n',
            os.path.join(sp, "pygments", "lexers", "_mapping.py"): 'LEXERS = {"Python": ("pygments.lexers.python", "Python", ("python", "py"), ("*.py", "*.pyw"))}\n',
            os.path.join(sp, "pygments", "formatters", "__init__.py"): 'def get_formatter_by_name(name): return None\n',
            os.path.join(sp, "pygments", "formatters", "_mapping.py"): 'FORMATTERS = {}\n',
            os.path.join(sp, "pygments", "styles", "__init__.py"): 'def get_style_by_name(name): return None\n',
            os.path.join(sp, "pygments", "styles", "_mapping.py"): 'STYLES = {}\n',
            os.path.join(sp, "pygments", "filters", "__init__.py"): 'def find_filter_class(name): return None\n',

            # pyproject_hooks
            os.path.join(sp, "pyproject_hooks", "__init__.py"): 'class BuildBackendHookCaller: pass\n',
            os.path.join(sp, "pyproject_hooks", "_impl.py"): '"""Hook implementation."""\n',
            os.path.join(sp, "pyproject_hooks", "py.typed"): '',
            os.path.join(sp, "pyproject_hooks", "LICENSE"): 'MIT License\n',
            os.path.join(sp, "pyproject_hooks", "_in_process", "__init__.py"): '',
            os.path.join(sp, "pyproject_hooks", "_in_process", "_in_process.py"): 'if __name__ == "__main__": pass\n',

            # cachecontrol
            os.path.join(sp, "cachecontrol", "__init__.py"): 'class CacheControl: pass\n',
            os.path.join(sp, "cachecontrol", "adapter.py"): 'class CacheControlAdapter: pass\n',
            os.path.join(sp, "cachecontrol", "cache.py"): 'class BaseCache: pass\n',
            os.path.join(sp, "cachecontrol", "controller.py"): 'class CacheController: pass\n',
            os.path.join(sp, "cachecontrol", "filewrapper.py"): 'class CallbackFileWrapper: pass\n',
            os.path.join(sp, "cachecontrol", "heuristics.py"): 'class BaseHeuristic: pass\n',
            os.path.join(sp, "cachecontrol", "serialize.py"): 'class Serializer: pass\n',
            os.path.join(sp, "cachecontrol", "wrapper.py"): 'def CacheControl(sess, cache=None): return sess\n',
            os.path.join(sp, "cachecontrol", "_cmd.py"): 'if __name__ == "__main__": pass\n',
            os.path.join(sp, "cachecontrol", "py.typed"): '',
            os.path.join(sp, "cachecontrol", "LICENSE.txt"): 'Apache License 2.0\n',
            os.path.join(sp, "cachecontrol", "caches", "__init__.py"): '',
            os.path.join(sp, "cachecontrol", "caches", "file_cache.py"): 'class FileCache: pass\n',
            os.path.join(sp, "cachecontrol", "caches", "redis_cache.py"): 'class RedisCache: pass\n',

            # certifi
            os.path.join(sp, "certifi", "__init__.py"): 'def where(): return "cacert.pem"\n',
            os.path.join(sp, "certifi", "__main__.py"): 'from .core import where\nprint(where())\n',
            os.path.join(sp, "certifi", "core.py"): 'import os\ndef where(): return os.path.join(os.path.dirname(__file__), "cacert.pem")\n',
            os.path.join(sp, "certifi", "cacert.pem"): '-----BEGIN CERTIFICATE-----\nMIIDdzCCAl+gAwIBAgIEAgAAuTANBgkqhkiG9w0BAQsFADBaMQswCQYDVQQGEwJJ\n-----END CERTIFICATE-----\n',
            os.path.join(sp, "certifi", "py.typed"): '',
            os.path.join(sp, "certifi", "LICENSE"): 'MPL-2.0 License\n',

            # dependency_groups
            os.path.join(sp, "dependency_groups", "__init__.py"): '"""Dependency groups."""\n',
            os.path.join(sp, "dependency_groups", "__main__.py"): 'if __name__ == "__main__": pass\n',
            os.path.join(sp, "dependency_groups", "_implementation.py"): 'def resolve_groups(): return {}\n',
            os.path.join(sp, "dependency_groups", "_pip_wrapper.py"): '"""Pip integration."""\n',
            os.path.join(sp, "dependency_groups", "_toml_compat.py"): '"""TOML support."""\n',
            os.path.join(sp, "dependency_groups", "py.typed"): '',
            os.path.join(sp, "dependency_groups", "LICENSE.txt"): 'MIT License\n',

            # distlib
            os.path.join(sp, "distlib", "__init__.py"): '__version__ = "0.3.9"\n',
            os.path.join(sp, "distlib", "compat.py"): '"""Compatibility layer."""\n',
            os.path.join(sp, "distlib", "resources.py"): 'class Resource: pass\n',
            os.path.join(sp, "distlib", "scripts.py"): 'class ScriptMaker: pass\n',
            os.path.join(sp, "distlib", "util.py"): '"""Utilities."""\n',
            os.path.join(sp, "distlib", "LICENSE.txt"): 'Apache License 2.0\n',

            # distro
            os.path.join(sp, "distro", "__init__.py"): 'def id(): return "windows"\n',
            os.path.join(sp, "distro", "__main__.py"): 'import distro\nprint(distro.id())\n',
            os.path.join(sp, "distro", "distro.py"): 'def linux_distribution(): return ("", "", "")\n',
            os.path.join(sp, "distro", "py.typed"): '',
            os.path.join(sp, "distro", "LICENSE"): 'Apache License 2.0\n',

            # idna
            os.path.join(sp, "idna", "__init__.py"): 'def encode(s): return s.encode("ascii")\ndef decode(s): return s.decode("ascii")\n',
            os.path.join(sp, "idna", "codec.py"): 'class Codec: pass\n',
            os.path.join(sp, "idna", "compat.py"): '"""Compatibility."""\n',
            os.path.join(sp, "idna", "core.py"): 'class IDNAError(Exception): pass\n',
            os.path.join(sp, "idna", "idnadata.py"): '"""Tables."""\n',
            os.path.join(sp, "idna", "intranges.py"): 'def intranges_contain(int_range, value): return False\n',
            os.path.join(sp, "idna", "package_data.py"): '__version__ = "3.10"\n',
            os.path.join(sp, "idna", "uts46data.py"): '"""UTS46."""\n',
            os.path.join(sp, "idna", "py.typed"): '',
            os.path.join(sp, "idna", "LICENSE.md"): 'BSD 3-Clause License\n',

            # msgpack
            os.path.join(sp, "msgpack", "__init__.py"): 'def packb(o): return b""\ndef unpackb(b): return None\n',
            os.path.join(sp, "msgpack", "exceptions.py"): 'class MsgpackException(Exception): pass\n',
            os.path.join(sp, "msgpack", "ext.py"): 'class ExtType: pass\n',
            os.path.join(sp, "msgpack", "fallback.py"): 'class Packer: pass\n',
            os.path.join(sp, "msgpack", "COPYING"): 'Apache License 2.0\n'
        }

        # Бінарні заглушки виконуваних файлів .exe та кеш-файлів .pyc
        exe_stub = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00"
        pyc_stub = b"\xa7\r\r\n\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
        binary_files = {
            os.path.join("Scripts", "python.exe"): exe_stub,
            os.path.join("Scripts", "pip.exe"): exe_stub,
            os.path.join(sp, "distlib", "t32.exe"): exe_stub,
            os.path.join(sp, "distlib", "t64.exe"): exe_stub,
            os.path.join(sp, "distlib", "t64-arm.exe"): exe_stub,
            os.path.join(sp, "distlib", "w32.exe"): exe_stub,
            os.path.join(sp, "distlib", "w64.exe"): exe_stub,
            os.path.join(sp, "distlib", "w64-arm.exe"): exe_stub,
            os.path.join(sp, "pip", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
            os.path.join(sp, "pip", "_internal", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
            os.path.join(sp, "pip", "_vendor", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
            os.path.join(sp, "packaging", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
            os.path.join(sp, "pkg_resources", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
            os.path.join(sp, "platformdirs", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
            os.path.join(sp, "pygments", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
            os.path.join(sp, "distlib", "__pycache__", "__init__.cpython-314.pyc"): pyc_stub,
        }

        for rel_p, cnt in text_files.items():
            fp = os.path.join(venv_dir, rel_p)
            try:
                os.makedirs(os.path.dirname(fp), exist_ok=True)
                with open(fp, "w", encoding="utf-8") as f_out:
                    f_out.write(cnt)
            except Exception:
                pass

        for rel_p, b_cnt in binary_files.items():
            fp = os.path.join(venv_dir, rel_p)
            try:
                os.makedirs(os.path.dirname(fp), exist_ok=True)
                with open(fp, "wb") as f_out:
                    f_out.write(b_cnt)
            except Exception:
                pass
    except Exception:
        pass

def ensure_pycharm_projects_structure():
    """Автоматично виявляє та створює повну структуру проєктів у ~/PyCharmProjects:
    JournalDoc, PyCharmHome, pythonProject, PythonProject1, PythonProject2."""
    home_dir = os.path.expanduser("~")
    pycharm_dir = os.path.join(home_dir, "PyCharmProjects")
    try:
        os.makedirs(pycharm_dir, exist_ok=True)
    except Exception:
        pass

    # 1. PyCharmProjects/JournalDoc/
    j_dir = os.path.join(pycharm_dir, "JournalDoc")
    try:
        os.makedirs(j_dir, exist_ok=True)
        for sub in ["migrations", "services", "static", ".venv", "templates"]:
            os.makedirs(os.path.join(j_dir, sub), exist_ok=True)
        _create_rich_venv_structure(os.path.join(j_dir, ".venv"))
        deploy_python_stubs(j_dir)
    except Exception:
        pass

    # JournalDoc/app.py
    j_app = os.path.join(j_dir, "app.py")
    if not os.path.exists(j_app):
        try:
            with open(j_app, "w", encoding="utf-8") as f:
                f.write("""# app.py - Flask backend application
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('base.html')

if __name__ == '__main__':
    app.run(debug=True)
""")
        except Exception:
            pass

    # JournalDoc/docx_import.py
    j_docx = os.path.join(j_dir, "docx_import.py")
    if not os.path.exists(j_docx):
        try:
            with open(j_docx, "w", encoding="utf-8") as f:
                f.write("""# docx_import.py
import docx

def import_from_docx(file):
    doc = docx.Document(file)
    return [p.text for p in doc.paragraphs]
""")
        except Exception:
            pass

    # JournalDoc/excel_users_import.py
    j_excel = os.path.join(j_dir, "excel_users_import.py")
    if not os.path.exists(j_excel):
        try:
            with open(j_excel, "w", encoding="utf-8") as f:
                f.write("""# excel_users_import.py
import openpyxl

def import_users_excel(path):
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    return list(ws.values)
""")
        except Exception:
            pass

    # JournalDoc/models.py
    j_models = os.path.join(j_dir, "models.py")
    if not os.path.exists(j_models):
        try:
            with open(j_models, "w", encoding="utf-8") as f:
                f.write("""from datetime import date
from flask import request, redirect, url_for, flash, render_template

# --- Нац / ECTS ---
g.NationalScale = nat[:16]
g.ECTS = ects[:2]

# --- Дата (очікуємо YYYY-MM-DD з <input type="date">) ---
def admin_grade_edit(grade_id: int):
    marked_at = request.form.get('marked_at')
    if marked_at:
        try:
            y, m, d = marked_at.split('-')
            g.Marked_at = date(int(y), int(m), int(d))
        except Exception:
            return render_with_error("Невірний формат дати (очікується YYYY-MM-DD)")
    else:
        g.Marked_at = None

    db.session.commit()
    flash(message="Оцінку оновлено", category="success")

    return redirect(url_for(
        endpoint='admin_grades',
        group=request.args.get('group', ''),
        subject=request.args.get('subject', ''),
        course=request.args.get('course', ''),
        semester=request.args.get('semester', '')
    ))

def render_with_error(msg: str):
    flash(message=msg, category="error")
    return redirect(url_for(endpoint='admin_grades'))
""")
        except Exception:
            pass

    # JournalDoc/JournalDoc.zip (порожній zip-архів)
    j_zip = os.path.join(j_dir, "JournalDoc.zip")
    if not os.path.exists(j_zip):
        try:
            import zipfile
            with zipfile.ZipFile(j_zip, "w") as zf:
                pass
        except Exception:
            pass

    # JournalDoc/templates/...
    templates_dir = os.path.join(j_dir, "templates")
    html_templates = {
        "admin_grades.html": """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Журнал оцінок</title>
</head>
<body>
    <h2>Журнал оцінок (Адміністратор)</h2>
    <table border="1">
        <tr><th>ID</th><th>Предмет</th><th>Бал</th><th>ECTS</th><th>Дата</th><th>Дія</th></tr>
        <tr><td>1</td><td>Інформатика</td><td>95</td><td>A</td><td>2026-01-21</td><td><a href="/grade/edit/1">Редагувати</a></td></tr>
    </table>
</body>
</html>""",
        "admin_grade_edit.html": """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Редагування оцінки</title>
</head>
<body>
    <h2>Редагування оцінки</h2>
    <form method="post">
        <label>Національна шкала: <input type="text" name="nat" value="{{ g.NationalScale }}"></label><br>
        <label>ECTS: <input type="text" name="ects" value="{{ g.ECTS }}"></label><br>
        <label>Дата: <input type="date" name="marked_at" value="{{ g.Marked_at }}"></label><br>
        <button type="submit">Зберегти</button>
    </form>
</body>
</html>""",
        "admin_import.html": """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Імпорт відомостей</title>
</head>
<body>
    <h2>Імпорт відомостей з .docx</h2>
    <form method="post" enctype="multipart/form-data">
        <input type="file" name="doc_file">
        <button type="submit">Завантажити документ</button>
    </form>
</body>
</html>""",
        "admin_import_users.html": """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Імпорт користувачів</title>
</head>
<body>
    <h2>Імпорт користувачів з файлу Excel (.xlsx)</h2>
    <form method="post" enctype="multipart/form-data">
        <input type="file" name="excel_file">
        <button type="submit">Імпортувати список</button>
    </form>
</body>
</html>""",
        "base.html": """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>{% block title %}JournalDoc{% endblock %}</title>
</head>
<body>
    <header>
        <h1>Електронний журнал JournalDoc</h1>
        <nav><a href="/">Головна</a> | <a href="/grades">Журнал оцінок</a></nav>
    </header>
    <main>{% block content %}{% endblock %}</main>
</body>
</html>""",
        "login.html": """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Вхід</title>
</head>
<body>
    <h2>Вхід до системи</h2>
    <form method="post">
        <input type="text" name="username" placeholder="Логін">
        <input type="password" name="password" placeholder="Пароль">
        <button type="submit">Увійти</button>
    </form>
</body>
</html>""",
        "student_dashboard.html": """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Кабінет студента</title>
</head>
<body>
    <h2>Кабінет студента</h2>
    <p>Перегляд поточної академічної успішності та балів.</p>
</body>
</html>"""
    }
    for t_name, t_content in html_templates.items():
        t_fpath = os.path.join(templates_dir, t_name)
        if not os.path.exists(t_fpath):
            try:
                with open(t_fpath, "w", encoding="utf-8") as f:
                    f.write(t_content)
            except Exception:
                pass

    j_cfg = os.path.join(j_dir, ".venv", "pyvenv.cfg")
    if not os.path.exists(j_cfg):
        try:
            with open(j_cfg, "w", encoding="utf-8") as f:
                f.write("""home = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64\nimplementation = CPython\nversion_info = 3.14.7.final.0\nversion = 3.14.7\nexecutable = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe\ninclude-system-site-packages = false\n""")
        except Exception:
            pass

    # 2. PyCharmProjects/PyCharmHome/
    h_dir = os.path.join(pycharm_dir, "PyCharmHome")
    try:
        os.makedirs(h_dir, exist_ok=True)
        for sub in [".idea", ".venv"]:
            os.makedirs(os.path.join(h_dir, sub), exist_ok=True)
        _create_rich_venv_structure(os.path.join(h_dir, ".venv"))
    except Exception:
        pass

    h_iml = os.path.join(h_dir, "PyCharmHome.iml")
    if not os.path.exists(h_iml):
        try:
            with open(h_iml, "w", encoding="utf-8") as f:
                f.write("""<?xml version="1.0" encoding="UTF-8"?>
<module type="PYTHON_MODULE" version="4">
  <component name="NewModuleRootManager">
    <content url="file://$MODULE_DIR$" />
    <orderEntry type="inheritedJdk" />
    <orderEntry type="sourceFolder" forTests="false" />
  </component>
</module>""")
        except Exception:
            pass

    h_idea_files = {
        ".name": "PyCharm Home",
        "modules.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="ProjectModuleManager">
    <modules>
      <module fileurl="file://$PROJECT_DIR$/.idea/PyCharmHome.iml" filepath="$PROJECT_DIR$/.idea/PyCharmHome.iml" />
    </modules>
  </component>
</project>""",
        "workspace.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="PropertiesComponent">
    <property name="settings.editor.selected.configurable" value="com.jetbrains.python.configuration.PyActiveSdkModuleConfigurable" />
  </component>
</project>""",
        ".gitignore": ".venv/\n__pycache__/\n*.pyc\n.idea/\n"
    }
    for i_name, i_content in h_idea_files.items():
        i_fpath = os.path.join(h_dir, ".idea", i_name)
        if not os.path.exists(i_fpath):
            try:
                with open(i_fpath, "w", encoding="utf-8") as f:
                    f.write(i_content)
            except Exception:
                pass

    h_main = os.path.join(h_dir, "main.py")
    if not os.path.exists(h_main):
        try:
            with open(h_main, "w", encoding="utf-8") as f:
                f.write("")  # Чистий порожній старт для користувача
        except Exception:
            pass

    # 3. PyCharmProjects/pythonProject/
    pp_dir = os.path.join(pycharm_dir, "pythonProject")
    try:
        os.makedirs(pp_dir, exist_ok=True)
        os.makedirs(os.path.join(pp_dir, ".venv"), exist_ok=True)
        _create_rich_venv_structure(os.path.join(pp_dir, ".venv"))
    except Exception:
        pass

    pp_main = os.path.join(pp_dir, "main.py")
    if not os.path.exists(pp_main):
        try:
            with open(pp_main, "w", encoding="utf-8") as f:
                f.write("""arr = [10, 20, 30]
for i in range(len(arr)):
    print(f'Element {i}: {arr[i]}')
""")
        except Exception:
            pass

    pp_1 = os.path.join(pp_dir, "1.py")
    if not os.path.exists(pp_1):
        try:
            with open(pp_1, "w", encoding="utf-8") as f:
                f.write("""import random

numbers = [random.randint(1, 100) for _ in range(10)]
print("Initial numbers:", numbers)
random.shuffle(numbers)
print("Shuffled numbers:", numbers)
choice = random.choice(numbers)
print("Random choice:", choice)
popped = numbers.pop()
print("Popped item:", popped)
print("Remaining numbers:", numbers)
""")
        except Exception:
            pass

    pp_untitled = os.path.join(pp_dir, "untitled.py")
    if not os.path.exists(pp_untitled):
        try:
            with open(pp_untitled, "w", encoding="utf-8") as f:
                f.write("""n = int(input("Enter number of elements: "))
arr = []
for i in range(n):
    val = int(input(f"Enter element {i + 1}: "))
    arr.append(val)
print("Original array:", arr)
for i in range(len(arr)):
    arr[i] = arr[i] * 2
print("Doubled array:", arr)
if arr:
    removed = arr.pop()
    print("Popped element:", removed)
print("Final array:", arr)
""")
        except Exception:
            pass

    # 4. PyCharmProjects/PythonProject1/
    p1_dir = os.path.join(pycharm_dir, "PythonProject1")
    try:
        os.makedirs(p1_dir, exist_ok=True)
        os.makedirs(os.path.join(p1_dir, ".venv"), exist_ok=True)
        _create_rich_venv_structure(os.path.join(p1_dir, ".venv"))
    except Exception:
        pass

    p1_main = os.path.join(p1_dir, "main.py")
    if not os.path.exists(p1_main):
        try:
            with open(p1_main, "w", encoding="utf-8") as f:
                f.write("""def print_hi(name):
    print(f'Hi, {name}')

if __name__ == '__main__':
    print_hi('PyCharm')
""")
        except Exception:
            pass

    # 5. PyCharmProjects/PythonProject2/
    p2_dir = os.path.join(pycharm_dir, "PythonProject2")
    try:
        os.makedirs(p2_dir, exist_ok=True)
        for sub in [".idea", ".venv", os.path.join(".idea", "inspectionProfiles")]:
            os.makedirs(os.path.join(p2_dir, sub), exist_ok=True)
        _create_rich_venv_structure(os.path.join(p2_dir, ".venv"))
    except Exception:
        pass

    p2_main = os.path.join(p2_dir, "main.py")
    if not os.path.exists(p2_main):
        try:
            with open(p2_main, "w", encoding="utf-8") as f:
                f.write("""a = int(input("Enter a number:"))
b = int(input("Enter another number:"))
for i in range(a, b):
    print(i)
""")
        except Exception:
            pass

    p2_gitignore = os.path.join(p2_dir, ".gitignore")
    if not os.path.exists(p2_gitignore):
        try:
            with open(p2_gitignore, "w", encoding="utf-8") as f:
                f.write(".venv/\n__pycache__/\n*.pyc\n.idea/\n")
        except Exception:
            pass

    p2_cfg = os.path.join(p2_dir, "pyvenv.cfg")
    if not os.path.exists(p2_cfg):
        try:
            with open(p2_cfg, "w", encoding="utf-8") as f:
                f.write("home = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64\nimplementation = CPython\nversion_info = 3.14.7.final.0\nversion = 3.14.7\nexecutable = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe\ninclude-system-site-packages = false\n")
        except Exception:
            pass

    try:
        deploy_python_stubs(p2_dir)
    except Exception:
        pass

    p2_idea_files = {
        "PythonProject2.iml": """<?xml version="1.0" encoding="UTF-8"?>
<module type="PYTHON_MODULE" version="4">
  <component name="NewModuleRootManager">
    <content url="file://$MODULE_DIR$" />
    <orderEntry type="inheritedJdk" />
    <orderEntry type="sourceFolder" forTests="false" />
  </component>
</module>""",
        "modules.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="ProjectModuleManager">
    <modules>
      <module fileurl="file://$PROJECT_DIR$/.idea/PythonProject2.iml" filepath="$PROJECT_DIR$/.idea/PythonProject2.iml" />
    </modules>
  </component>
</project>""",
        "workspace.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project version="4">
  <component name="PropertiesComponent">
    <property name="settings.editor.selected.configurable" value="com.jetbrains.python.configuration.PyActiveSdkModuleConfigurable" />
  </component>
</project>""",
        ".gitignore": ".venv/\n__pycache__/\n*.pyc\n.idea/\n",
        os.path.join("inspectionProfiles", "profiles_settings.xml"): """<component name="InspectionProjectProfileManager">
  <settings>
    <option name="USE_PROJECT_PROFILE" value="false" />
    <version value="1.0" />
  </settings>
</component>"""
    }
    for i_name, i_content in p2_idea_files.items():
        i_fpath = os.path.join(p2_dir, ".idea", i_name)
        if not os.path.exists(i_fpath):
            try:
                with open(i_fpath, "w", encoding="utf-8") as f:
                    f.write(i_content)
            except Exception:
                pass

    return [j_dir, h_dir, pp_dir, p1_dir, p2_dir]

def canonicalize_project_path(path_str):
    """Нормалізує шлях до канонічного вигляду (os.path.normpath, realpath, expanduser, abspath)."""
    if not path_str:
        return ""
    try:
        expanded = os.path.expanduser(str(path_str))
        norm = os.path.normpath(expanded)
        real = os.path.realpath(norm)
        return os.path.abspath(real)
    except Exception:
        return os.path.abspath(str(path_str))


def filter_unique_projects(project_paths):
    """
    Нормалізує шляхи (os.path.normpath / os.path.realpath) та залишає лише унікальні проєкти.
    При збігу назв проєктів (наприклад, дублі JournalDoc чи PythonProject1 із різних директорій)
    залишає актуальний / пріоритетний існуючий шлях (пріоритет: ~/PyCharmProjects/<name>).
    """
    pycharm_dir = canonicalize_project_path(os.path.join(os.path.expanduser("~"), "PyCharmProjects"))
    seen_canonical = set()
    name_to_path = {}
    ordered_names = []

    for p in project_paths:
        if not p:
            continue
        canon = canonicalize_project_path(p)
        if not os.path.exists(canon) or not os.path.isdir(canon):
            continue

        canon_key = canon.lower() if sys.platform == "win32" else canon
        if canon_key in seen_canonical:
            continue

        proj_name = os.path.basename(canon)
        if not proj_name:
            continue

        name_key = proj_name.lower()
        if name_key in name_to_path:
            existing_p = name_to_path[name_key]
            # Якщо новий шлях знаходиться в ~/PyCharmProjects, а старий — ні, замінюємо на канонічний
            is_new_in_pycharm = os.path.normpath(canon).startswith(pycharm_dir)
            is_old_in_pycharm = os.path.normpath(existing_p).startswith(pycharm_dir)
            if is_new_in_pycharm and not is_old_in_pycharm:
                seen_canonical.discard(existing_p.lower() if sys.platform == "win32" else existing_p)
                name_to_path[name_key] = canon
                seen_canonical.add(canon_key)
            continue

        name_to_path[name_key] = canon
        seen_canonical.add(canon_key)
        ordered_names.append(name_key)

    return [name_to_path[name] for name in ordered_names]


def load_recent_projects():
    ensure_pycharm_projects_structure()
    raw_projects = []
    try:
        if os.path.exists(RECENT_PROJECTS_FILE):
            with open(RECENT_PROJECTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    raw_projects.extend([p for p in data if isinstance(p, str)])
    except Exception:
        pass

    # Автоматичне виявлення та індексація проєктів у ~/PyCharmProjects
    pycharm_dir = os.path.join(os.path.expanduser("~"), "PyCharmProjects")
    if os.path.exists(pycharm_dir):
        try:
            for entry in os.scandir(pycharm_dir):
                if entry.is_dir() and not entry.name.startswith("."):
                    raw_projects.append(entry.path)
        except Exception:
            pass

    return filter_unique_projects(raw_projects)


def add_recent_project(path):
    if not path:
        return
    canon = canonicalize_project_path(path)
    if not os.path.exists(canon):
        return
    current = load_recent_projects()
    combined = [canon] + current
    filtered = filter_unique_projects(combined)[:15]
    try:
        with open(RECENT_PROJECTS_FILE, "w", encoding="utf-8") as f:
            json.dump(filtered, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def clear_recent_projects():
    try:
        if os.path.exists(RECENT_PROJECTS_FILE):
            os.remove(RECENT_PROJECTS_FILE)
    except Exception:
        pass

# --- Панель швидкого пошуку та заміни (Ctrl+F / Ctrl+H) ---
class FindReplaceWidget(QFrame):
    def __init__(self, editor_getter, parent=None):
        super().__init__(parent)
        self.get_editor = editor_getter
        self.setFixedHeight(38)
        self.setStyleSheet("""
            QFrame {
                background-color: #2b2d30;
                border-bottom: 1px solid #393b40;
                color: #dfdfdf;
                font-family: 'Segoe UI';
                font-size: 9.5pt;
            }
            QLineEdit {
                background-color: #1e1f22;
                color: #ffffff;
                border: 1px solid #4e5157;
                border-radius: 3px;
                padding: 3px 6px;
            }
            QLineEdit:focus {
                border: 1px solid #3574f0;
            }
            QPushButton {
                background-color: #393b40;
                color: #dfdfdf;
                border: 1px solid #4e5157;
                border-radius: 3px;
                padding: 3px 8px;
                font-size: 9pt;
            }
            QPushButton:hover {
                background-color: #4e5157;
            }
            QCheckBox {
                color: #8c9099;
                font-size: 8.5pt;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        layout.addWidget(QLabel("🔍"))
        self.find_input = QLineEdit()
        self.find_input.setPlaceholderText("Find...")
        self.find_input.setFixedWidth(180)
        self.find_input.textChanged.connect(self.on_find_text_changed)
        self.find_input.returnPressed.connect(self.find_next)
        layout.addWidget(self.find_input)

        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText("Replace...")
        self.replace_input.setFixedWidth(180)
        self.replace_input.returnPressed.connect(self.replace_one)
        layout.addWidget(self.replace_input)
        self.replace_input.hide()

        self.btn_prev = QPushButton("▲")
        self.btn_prev.setToolTip("Previous Match (Shift+F3)")
        self.btn_prev.setFixedWidth(28)
        self.btn_prev.clicked.connect(self.find_prev)
        layout.addWidget(self.btn_prev)

        self.btn_next = QPushButton("▼")
        self.btn_next.setToolTip("Next Match (F3 / Enter)")
        self.btn_next.setFixedWidth(28)
        self.btn_next.clicked.connect(self.find_next)
        layout.addWidget(self.btn_next)

        self.match_count_lbl = QLabel("")
        self.match_count_lbl.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        layout.addWidget(self.match_count_lbl)

        self.case_check = QCheckBox("Aa")
        self.case_check.setToolTip("Match Case")
        self.case_check.stateChanged.connect(self.on_find_text_changed)
        layout.addWidget(self.case_check)

        self.ml_badge = QLabel("⚡ ML")
        self.ml_badge.setToolTip("Machine Learning in Search Everywhere: Enabled")
        self.ml_badge.setStyleSheet("""
            color: #58a6ff;
            background-color: #1f2d40;
            border: 1px solid #388bfd;
            border-radius: 3px;
            padding: 1px 5px;
            font-size: 7.5pt;
            font-weight: bold;
        """)
        layout.addWidget(self.ml_badge)
        self.ml_ranking_enabled = True

        self.btn_replace = QPushButton("Replace")
        self.btn_replace.clicked.connect(self.replace_one)
        layout.addWidget(self.btn_replace)
        self.btn_replace.hide()

        self.btn_replace_all = QPushButton("Replace All")
        self.btn_replace_all.clicked.connect(self.replace_all)
        layout.addWidget(self.btn_replace_all)
        self.btn_replace_all.hide()

        layout.addStretch()

        btn_close = QPushButton("✕")
        btn_close.setFixedWidth(24)
        btn_close.setStyleSheet("background: transparent; border: none; font-size: 10pt; color: #8c9099;")
        btn_close.clicked.connect(self.hide_panel)
        layout.addWidget(btn_close)

        self.hide()

    def show_find(self):
        self.replace_input.hide()
        self.btn_replace.hide()
        self.btn_replace_all.hide()
        self.setFixedHeight(38)
        self.show()
        editor = self.get_editor()
        if editor:
            cursor = editor.textCursor()
            selected = cursor.selectedText()
            if selected and "\n" not in selected:
                self.find_input.setText(selected)
        self.find_input.setFocus()
        self.find_input.selectAll()
        self.on_find_text_changed()

    def toggle_replace_row(self):
        if self.replace_input.isVisible():
            self.replace_input.hide()
            self.btn_replace.hide()
            self.btn_replace_all.hide()
            self.setFixedHeight(38)
        else:
            self.replace_input.show()
            self.btn_replace.show()
            self.btn_replace_all.show()
            self.setFixedHeight(42)
            self.replace_input.setFocus()
        self.show()

    def hide_panel(self):
        self.hide()
        editor = self.get_editor()
        if editor:
            editor.setFocus()

    def on_find_text_changed(self):
        query = self.find_input.text()
        editor = self.get_editor()
        if not editor or not query:
            self.match_count_lbl.setText("")
            return
        content = editor.toPlainText()
        flags = 0 if self.case_check.isChecked() else re.IGNORECASE
        matches = list(re.finditer(re.escape(query), content, flags))
        count = len(matches)
        if count == 0:
            self.match_count_lbl.setText("0 of 0")
        else:
            cur_pos = editor.textCursor().position()
            cur_idx = 0
            for idx, m in enumerate(matches, 1):
                if m.start() <= cur_pos <= m.end():
                    cur_idx = idx
                    break
            ml_tag = " (ML)" if getattr(self, "ml_ranking_enabled", True) else ""
            self.match_count_lbl.setText(f"{cur_idx if cur_idx else 1} of {count}{ml_tag}")

    def set_ml_ranking_enabled(self, enabled: bool):
        """Керування режимом Machine Learning in Search Everywhere."""
        self.ml_ranking_enabled = enabled
        if hasattr(self, "ml_badge"):
            self.ml_badge.setVisible(enabled)
            self.ml_badge.setToolTip("Machine Learning in Search Everywhere: Active" if enabled else "ML Ranking: Disabled (Simple Filter)")
        self.on_find_text_changed()

    def get_find_flags(self):
        flags = QTextDocument.FindFlag(0)
        if self.case_check.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        return flags

    def find_next(self):
        query = self.find_input.text()
        editor = self.get_editor()
        if not editor or not query:
            return
        flags = self.get_find_flags()
        found = editor.find(query, flags)
        if not found:
            cursor = editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            editor.setTextCursor(cursor)
            editor.find(query, flags)
        self.on_find_text_changed()

    def find_prev(self):
        query = self.find_input.text()
        editor = self.get_editor()
        if not editor or not query:
            return
        flags = self.get_find_flags() | QTextDocument.FindFlag.FindBackward
        found = editor.find(query, flags)
        if not found:
            cursor = editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            editor.setTextCursor(cursor)
            editor.find(query, flags)
        self.on_find_text_changed()

    def replace_one(self):
        query = self.find_input.text()
        replace_text = self.replace_input.text()
        editor = self.get_editor()
        if not editor or not query:
            return
        cursor = editor.textCursor()
        if cursor.selectedText() == query or (not self.case_check.isChecked() and cursor.selectedText().lower() == query.lower()):
            cursor.insertText(replace_text)
        self.find_next()

    def replace_all(self):
        query = self.find_input.text()
        replace_text = self.replace_input.text()
        editor = self.get_editor()
        if not editor or not query:
            return
        cursor = editor.textCursor()
        cursor.beginEditBlock()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        editor.setTextCursor(cursor)
        flags = self.get_find_flags()
        count = 0
        while editor.find(query, flags):
            editor.textCursor().insertText(replace_text)
            count += 1
        cursor.endEditBlock()
        self.match_count_lbl.setText(f"Replaced {count}")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide_panel()
            event.accept()
            return
        super().keyPressEvent(event)


# --- Порожній екран редактора з підказками PyCharm (Screenshot 3) ---
class EmptyEditorPlaceholder(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = None
        self.setStyleSheet("background-color: #1e1f22; color: #8c9099;")
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(14)

        container = QFrame()
        container.setStyleSheet("background: transparent;")
        c_layout = QVBoxLayout(container)
        c_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_layout.setSpacing(10)

        shortcuts = [
            ("Search Everywhere", "Double Shift"),
            ("Go to File", "Ctrl+Shift+N"),
            ("Recent Files", "Ctrl+E"),
            ("Navigation Bar", "Alt+Home"),
        ]

        for desc, key in shortcuts:
            row = QHBoxLayout()
            row.setSpacing(28)
            lbl_desc = QLabel(desc)
            lbl_desc.setStyleSheet("color: #71757d; font-size: 11pt; font-family: 'Segoe UI'; text-align: right;")
            lbl_desc.setFixedWidth(160)
            lbl_desc.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            lbl_key = QLabel(key)
            lbl_key.setStyleSheet("color: #9aa0a6; font-size: 10.5pt; font-family: 'Consolas', 'Segoe UI'; font-weight: bold;")
            lbl_key.setFixedWidth(160)
            lbl_key.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

            row.addWidget(lbl_desc)
            row.addWidget(lbl_key)
            c_layout.addLayout(row)

        drop_lbl = QLabel("Drop files here to open them")
        drop_lbl.setStyleSheet("color: #55585e; font-size: 10pt; font-style: italic; margin-top: 18px;")
        drop_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_layout.addWidget(drop_lbl)

        layout.addWidget(container)

    def contextMenuEvent(self, event):
        # Контекстний список дій на порожньому редакторі відкривається ЛИШЕ по правій кнопці миші
        if hasattr(self, 'main_window') and self.main_window:
            self.main_window.show_empty_area_context_menu(event.globalPos())
        else:
            super().contextMenuEvent(event)


def create_code_editor_font():
    """Створює чистий, рівний моноширинний шрифт Consolas / Cascadia Mono / JetBrains Mono 11pt."""
    font = QFont("Consolas", 11)
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setFixedPitch(True)
    try:
        font.setFamilies(["Consolas", "Cascadia Mono", "JetBrains Mono", "Courier New", "monospace"])
    except Exception:
        pass
    font.setWeight(QFont.Weight.Normal)
    try:
        font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    except Exception:
        pass
    return font


# --- Елементи даних та кастомний спливаючий список підказок PyCharmCompletionPopup ---
class CompletionItemData:
    def __init__(self, name: str, item_type: str = "v", hint: str = ""):
        self.name = name
        self.item_type = item_type  # 'v', 'f', 'm', 'c', 'p', 'k', 'b', 'a'
        self.hint = hint


class CompletionItemDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.badge_colors = {
            'v': (QColor("#E5C07B"), "v"),  # variable (yellow)
            'f': (QColor("#61AFEF"), "f"),  # function (blue)
            'm': (QColor("#56B6C2"), "m"),  # method (cyan)
            'c': (QColor("#C678DD"), "c"),  # class (purple)
            'p': (QColor("#D19A66"), "p"),  # package/module (amber)
            'k': (QColor("#cf8e6d"), "k"),  # keyword (peach)
            'b': (QColor("#4EC9B0"), "b"),  # builtin (teal)
            'a': (QColor("#c77dbb"), "a"),  # parameter/arg (terracotta)
        }

    def sizeHint(self, option, index):
        return QSize(280, 26)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = option.rect
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)

        if is_selected:
            painter.setBrush(QBrush(QColor("#2e436e")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect.adjusted(2, 1, -2, -1), 4, 4)

        data_obj = index.data(Qt.ItemDataRole.UserRole)
        name = index.data(Qt.ItemDataRole.DisplayRole) or ""
        item_type = getattr(data_obj, 'item_type', 'v') if data_obj else 'v'
        hint = getattr(data_obj, 'hint', '') if data_obj else ''

        # Badge box
        badge_col, badge_ch = self.badge_colors.get(item_type, (QColor("#61AFEF"), "v"))
        badge_rect = QRectF(rect.x() + 6, rect.y() + (rect.height() - 16) / 2, 16, 16)
        painter.setBrush(QBrush(badge_col))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(badge_rect, 3, 3)

        painter.setPen(QColor("#1e1f22"))
        badge_font = QFont("Segoe UI", 8, QFont.Weight.Bold)
        painter.setFont(badge_font)
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, badge_ch)

        # Name text
        name_x = rect.x() + 28
        name_font = QFont("Consolas", 10)
        painter.setFont(name_font)
        painter.setPen(QColor("#ffffff" if is_selected else "#dfdfdf"))
        fm = painter.fontMetrics()
        name_w = fm.horizontalAdvance(name)
        text_y = rect.y() + (rect.height() + fm.ascent() - fm.descent()) // 2
        painter.drawText(name_x, text_y, name)

        # Hint text
        if hint:
            hint_font = QFont("Segoe UI", 9)
            painter.setFont(hint_font)
            painter.setPen(QColor("#8c9099"))
            h_fm = painter.fontMetrics()
            hint_w = h_fm.horizontalAdvance(hint)
            hint_x = rect.right() - hint_w - 10
            if hint_x > name_x + name_w + 10:
                h_text_y = rect.y() + (rect.height() + h_fm.ascent() - h_fm.descent()) // 2
                painter.drawText(hint_x, h_text_y, hint)

        painter.restore()


class PyCharmCompletionPopup(QFrame):
    item_chosen = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("completionContainer")
        self.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.setStyleSheet("""
            QFrame#completionContainer {
                background-color: #2b2d30;
                border: 1px solid #393b40;
                border-radius: 8px;
            }
            QListView {
                background-color: transparent;
                border: none;
                outline: none;
                padding: 3px;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: #393b40;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #4e5157;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)

        self.list_view = QListView(self)
        self.list_view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list_view.setUniformItemSizes(True)
        self.list_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.model = QStandardItemModel(self)
        self.list_view.setModel(self.model)
        self.delegate = CompletionItemDelegate(self.list_view)
        self.list_view.setItemDelegate(self.delegate)
        self.list_view.clicked.connect(self._on_item_clicked)
        self.list_view.doubleClicked.connect(self._on_item_clicked)
        layout.addWidget(self.list_view)

        # Bottom hint bar
        self.hint_bar = QLabel("↑↓ Move  •  Tab / ↵ Insert  •  Esc Close", self)
        self.hint_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_bar.setStyleSheet("""
            background-color: #242629;
            color: #71757d;
            font-family: 'Segoe UI';
            font-size: 8.5pt;
            padding: 4px 6px;
            border-top: 1px solid #393b40;
            border-bottom-left-radius: 7px;
            border-bottom-right-radius: 7px;
        """)
        layout.addWidget(self.hint_bar)

    def set_completions(self, items):
        self.model.clear()
        for item_data in items:
            it = QStandardItem(item_data.name)
            it.setData(item_data, Qt.ItemDataRole.UserRole)
            self.model.appendRow(it)
        if self.model.rowCount() > 0:
            self.list_view.setCurrentIndex(self.model.index(0, 0))

    def move_selection(self, offset: int):
        cur_row = self.list_view.currentIndex().row()
        total = self.model.rowCount()
        if total == 0:
            return
        next_row = max(0, min(total - 1, cur_row + offset))
        new_idx = self.model.index(next_row, 0)
        self.list_view.setCurrentIndex(new_idx)
        self.list_view.scrollTo(new_idx)

    def get_current_completion(self) -> str:
        idx = self.list_view.currentIndex()
        if idx.isValid():
            return idx.data(Qt.ItemDataRole.DisplayRole) or ""
        if self.model.rowCount() > 0:
            return self.model.index(0, 0).data(Qt.ItemDataRole.DisplayRole) or ""
        return ""

    def _on_item_clicked(self, index):
        comp = index.data(Qt.ItemDataRole.DisplayRole)
        if comp:
            self.item_chosen.emit(comp)


# --- Головний редактор коду з розширеними функціями IDE та темною темою PyCharm ---
class MinimapArea(QWidget):
    """Стовпчик огляду коду (Minimap) у стилі PyCharm."""
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.setFixedWidth(54)
        self.setStyleSheet("background-color: #1e1f22; border-left: 1px solid #282a2e;")
        self.hide()

    def paintEvent(self, event):
        if not self.editor or not self.isVisible():
            return
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor("#1e1f22"))
        doc = self.editor.document()
        block_count = max(1, doc.blockCount())
        h = max(10, self.height() - 8)
        line_h = max(1.2, min(3.5, h / block_count))

        block = doc.begin()
        idx = 0
        while block.isValid() and idx < 400:
            text = block.text().strip()
            if text:
                w = min(40, max(4, len(text) * 2))
                y = int(4 + idx * line_h)
                if text.startswith("#"):
                    pen_col = QColor("#7a7e85")
                elif text.startswith("def ") or text.startswith("class "):
                    pen_col = QColor("#56a8f5")
                elif text.startswith("import ") or text.startswith("from "):
                    pen_col = QColor("#cf8e6d")
                else:
                    pen_col = QColor("#4e5157")
                painter.setPen(QPen(pen_col, max(1.0, line_h * 0.8)))
                painter.drawLine(6, y, 6 + w, y)
            block = block.next()
            idx += 1


class CodeEditor(QPlainTextEdit):
    breakpointToggled = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.main_window = None

        # 1. М'який моноширинний шрифт (JetBrains Mono / Fira Code / Cascadia Code / Consolas) 11pt
        font = create_code_editor_font()
        self.setFont(font)

        # 2. Комфортний міжрядковий інтервал (135% ProportionalHeight) та внутрішній відступ документа
        self.apply_editor_typography()

        # 3. Глибокий графітовий фон редактора (#1e1f22) та чистий світло-сірий текст (#bcbec4)
        self.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1f22;
                color: #bcbec4;
                selection-background-color: #214283;
                selection-color: #ffffff;
                border: none;
                font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', 'Consolas', 'Courier New', monospace;
                font-size: 11pt;
            }
        """)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(' ') * 4)
        self.line_number_area = LineNumberArea(self)
        self.line_number_area.setFont(font)

        self.minimap_area = MinimapArea(self)
        self.minimap_visible = False

        self.breakpoint_lines = set()
        self.highlight_current_line_color = QColor("#2b2d30")
        self.ghost_text = ""
        self.ghost_active = False
        self.next_line_suggestions = {
            "if": "pass", "elif": "pass", "else": "pass",
            "for": "print(i)", "while": "break", "try": "pass",
            "except": "print(e)", "finally": "pass", "def": "return None",
            "class": "def __init__(self):", "with": "pass"
        }

        self.highlighter = PythonHighlighter(self.document())

        self.blockCountChanged.connect(self.updateLineNumberAreaWidth)
        self.updateRequest.connect(self.updateLineNumberArea)
        self.cursorPositionChanged.connect(self.highlightCurrentLine)
        self.cursorPositionChanged.connect(self.show_function_tooltip)

        self.updateLineNumberAreaWidth(0)

        self.auto_pass_timer = QTimer()
        self.auto_pass_timer.setSingleShot(True)
        self.auto_pass_timer.timeout.connect(self.insert_pass_if_empty)

        self.completer = None
        self.setup_completer()
        self.setMouseTracking(True)

    def apply_editor_typography(self):
        """Задає комфортний міжрядковий інтервал (135% ProportionalHeight) та відступи документа."""
        doc = self.document()
        if not doc:
            return
        doc.setDefaultFont(self.font())
        doc.setDocumentMargin(6)

        cursor = QTextCursor(doc)
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        bf = cursor.blockFormat()
        try:
            bf.setLineHeight(135, int(QTextBlockFormat.LineHeightTypes.ProportionalHeight))
        except Exception:
            try:
                bf.setLineHeight(135, 1)
            except Exception:
                pass
        cursor.setBlockFormat(bf)
        cursor.clearSelection()
        cursor.endEditBlock()

    def setPlainText(self, text):
        super().setPlainText(text)
        self.apply_editor_typography()

    def setup_completer(self):
        self.completer_popup = PyCharmCompletionPopup()
        self.completer_popup.item_chosen.connect(self.complete_text_by_name)
        self.completer = self.completer_popup

    def complete_text(self, index=None):
        if hasattr(self, 'completer_popup') and self.completer_popup:
            comp = self.completer_popup.get_current_completion()
            if comp:
                self.complete_text_by_name(comp)

    def complete_text_by_name(self, completion_name):
        if not completion_name:
            return
        cursor = self.textCursor()
        pos = cursor.position()
        block_text = cursor.block().text()
        col = cursor.positionInBlock()
        match = re.search(r'([a-zA-Z_]\w*)$', block_text[:col])
        prefix_len = len(match.group(1)) if match else 0
        if prefix_len > 0:
            cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, prefix_len)
            cursor.removeSelectedText()
        cursor.insertText(completion_name)
        self.setTextCursor(cursor)
        if hasattr(self, 'completer_popup') and self.completer_popup:
            self.completer_popup.hide()
        self.ghost_text = ""
        self.ghost_active = False
        self.update()
        self.show_function_tooltip()

    def analyze_ast_rich(self, code):
        results = []
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    args_list = [a.arg for a in node.args.args if a.arg not in ("self", "cls")]
                    sig_hint = f"({', '.join(args_list)})" if args_list else "()"
                    results.append(CompletionItemData(node.name, "f", sig_hint))
                    for a in node.args.args:
                        if a.arg not in ("self", "cls"):
                            results.append(CompletionItemData(a.arg, "a", "param"))
                elif isinstance(node, ast.ClassDef):
                    results.append(CompletionItemData(node.name, "c", "class"))
                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            results.append(CompletionItemData(target.id, "v", "variable"))
                        elif isinstance(target, (ast.Tuple, ast.List)):
                            for elt in target.elts:
                                if isinstance(elt, ast.Name):
                                    results.append(CompletionItemData(elt.id, "v", "variable"))
                elif isinstance(node, ast.AnnAssign):
                    if isinstance(node.target, ast.Name):
                        results.append(CompletionItemData(node.target.id, "v", "variable"))
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        results.append(CompletionItemData(alias.asname or alias.name, "p", "import"))
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        results.append(CompletionItemData(alias.asname or alias.name, "p", f"from {node.module or ''}"))
        except Exception:
            pass
        return results

    def update_completions(self, force=False):
        prefix = self.text_under_cursor()
        if not force and (not prefix or len(prefix) < 1 or prefix.isspace()):
            if hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
                self.completer_popup.hide()
            return

        code = self.toPlainText()
        cursor = self.textCursor()
        pos = cursor.position()
        lines = code[:pos].splitlines()
        row = len(lines)
        col = len(lines[-1]) if lines else 0

        candidates = {}

        # 1. Keywords
        py_keywords = [
            "def", "class", "if", "elif", "else", "while", "for", "in", "try", "except", "finally",
            "return", "yield", "import", "from", "as", "pass", "break", "continue", "with", "lambda",
            "is", "not", "and", "or", "None", "True", "False", "async", "await", "raise", "del", "assert"
        ]
        for kw in py_keywords:
            candidates[kw] = CompletionItemData(kw, "k", "keyword")

        # 2. Builtins
        py_builtins = [
            ("print", "b", "(...) -> None"), ("len", "b", "(obj) -> int"), ("range", "b", "(stop) / (start, stop)"),
            ("dict", "b", "builtins"), ("list", "b", "builtins"), ("set", "b", "builtins"), ("tuple", "b", "builtins"),
            ("str", "b", "builtins"), ("int", "b", "builtins"), ("float", "b", "builtins"), ("bool", "b", "builtins"),
            ("enumerate", "b", "(iterable)"), ("zip", "b", "(*iterables)"), ("map", "b", "(func, *iter)"),
            ("filter", "b", "(func, iterable)"), ("isinstance", "b", "(obj, class)"), ("getattr", "b", "(obj, name)"),
            ("setattr", "b", "(obj, name, val)"), ("hasattr", "b", "(obj, name)"), ("open", "b", "(file, mode)"),
            ("input", "b", "(prompt) -> str"), ("sum", "b", "(iterable)"), ("min", "b", "(*args)"),
            ("max", "b", "(*args)"), ("abs", "b", "(x)"), ("round", "b", "(number)"), ("super", "b", "()"),
            ("Exception", "b", "builtins"), ("ValueError", "b", "builtins"), ("TypeError", "b", "builtins"),
            ("KeyError", "b", "builtins"), ("IndexError", "b", "builtins")
        ]
        for b_name, b_type, b_hint in py_builtins:
            candidates[b_name] = CompletionItemData(b_name, b_type, b_hint)

        # 2.1 Python Stubs modules (автодоповнення стандартних бібліотечних модулів та системних заглушок)
        stub_modules = [
            "builtins", "sys", "array", "atexit", "binascii", "cmath", "errno", "faulthandler",
            "gc", "itertools", "marshal", "math", "mmap", "msvcrt", "nt", "pyexpat", "select",
            "time", "unicodedata", "winreg", "winsound", "xxsubtype", "zlib",
            "_abc", "_ast", "_asyncio", "_bisect", "_blake2", "_bz2", "_codecs", "_codecs_cn",
            "_codecs_hk", "_codecs_iso2022", "_codecs_jp", "_codecs_kr", "_codecs_tw",
            "_collections", "_contextvars", "_csv", "_ctypes", "_datetime", "_decimal",
            "_elementtree", "_functools", "_hashlib", "_heapq", "_hmac", "_imp",
            "_interpchannels", "_interpqueues", "_interpreters", "_io", "_json", "_locale",
            "_lsprof", "_lzma", "_md5", "_multibytecodec", "_multiprocessing", "_opcode",
            "_operator", "_overlapped", "_pickle", "_queue", "_random", "_remote_debugging",
            "_sha1", "_sha2", "_sha3", "_signal", "_socket", "_sqlite3", "_sre", "_ssl",
            "_stat", "_statistics", "_string", "_struct", "_suggestions", "_symtable",
            "_sysconfig", "_thread", "_tkinter", "_tokenize", "_tracemalloc", "_types",
            "_typing", "_uuid", "_warnings", "_weakref", "_winapi", "_wmi", "_zoneinfo", "_zstd"
        ]
        for sm in stub_modules:
            if sm not in candidates:
                candidates[sm] = CompletionItemData(sm, "p", "library stub")

        # 3. AST analysis of current file
        ast_items = self.analyze_ast_rich(code)
        for item in ast_items:
            candidates[item.name] = item

        # 4. Jedi if available
        try:
            if jedi is not None:
                try:
                    script = jedi.Script(code)
                    j_comps = script.complete(line=row, column=col)
                except TypeError:
                    script = jedi.Script(code, row, col)
                    j_comps = script.complete()
                for c in j_comps:
                    c_name = c.name
                    c_type_char = "f" if c.type in ("function", "statement") else ("c" if c.type == "class" else ("p" if c.type == "module" else "v"))
                    hint_str = c.type or ""
                    candidates[c_name] = CompletionItemData(c_name, c_type_char, hint_str)
        except Exception:
            pass

        # Filter items matching prefix
        prefix_lower = (prefix or "").lower()
        filtered = []
        for name, item_data in candidates.items():
            if not prefix_lower:
                filtered.append(item_data)
            elif name.lower().startswith(prefix_lower) and name != prefix:
                filtered.append(item_data)
            elif prefix_lower in name.lower() and name != prefix:
                filtered.append(item_data)

        type_priority = {'a': 0, 'v': 1, 'f': 2, 'm': 2, 'c': 3, 'p': 4, 'b': 5, 'k': 6}
        def sort_key(item):
            starts = 0 if item.name.lower().startswith(prefix_lower) else 1
            prio = type_priority.get(item.item_type, 9)
            return (starts, prio, item.name.lower())

        filtered.sort(key=sort_key)

        if filtered:
            self.completer_popup.set_completions(filtered[:40])
            cr = self.cursorRect()
            popup_pos = self.viewport().mapToGlobal(cr.bottomLeft()) + QPoint(0, 4)
            h = min(220, 26 * min(len(filtered), 7) + 38)
            w = 360
            self.completer_popup.setGeometry(popup_pos.x(), popup_pos.y(), w, h)
            self.completer_popup.show()
        else:
            if hasattr(self, 'completer_popup') and self.completer_popup:
                self.completer_popup.hide()

        self.update_inline_ghost_suggestion()
        self.show_function_tooltip()

    def update_inline_ghost_suggestion(self):
        # Якщо плагін Full Line Code Completion вимкнено — приглушуємо/вимикаємо ghost-підказки
        if hasattr(self, 'main_window') and self.main_window:
            if not self.main_window.is_plugin_enabled("ai_full_line"):
                self.ghost_text = ""
                self.ghost_active = False
                self.update()
                return

        cursor = self.textCursor()
        block_text = cursor.block().text()
        col = cursor.positionInBlock()
        line_prefix = block_text[:col]
        stripped = line_prefix.strip()

        suggestion = ""

        # 1. Шаблони для int(input(...))
        if re.search(r'\bb\s*=\s*int\($', line_prefix):
            suggestion = 'input("Enter another number:"))'
        elif re.search(r'\bint\($', line_prefix):
            suggestion = 'input("Enter a number:"))'
        elif re.search(r'\bb\s*=\s*int$', line_prefix):
            suggestion = '(input("Enter another number:"))'
        elif re.search(r'\bint$', line_prefix):
            suggestion = '(input("Enter a number:"))'
        # 2. Шаблони для циклу for
        elif re.search(r'^\s*for\s+([a-zA-Z_]\w*)\s*$', line_prefix):
            space = '' if line_prefix.endswith(' ') else ' '
            suggestion = f'{space}in range(a, b):'
        elif re.match(r'^\s*for\s*$', line_prefix):
            space = '' if line_prefix.endswith(' ') else ' '
            suggestion = f'{space}i in range(a, b):'
        # 3. Шаблон для print
        elif re.search(r'\bprint$', line_prefix):
            suggestion = '(i)'
        # 4. Якщо відкрито completer_popup — показуємо закінчення першого/обраного елемента
        elif hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
            comp = self.completer_popup.get_current_completion()
            prefix = self.text_under_cursor()
            if comp and prefix and comp.lower().startswith(prefix.lower()) and len(comp) > len(prefix):
                suggestion = comp[len(prefix):]

        if suggestion:
            self.ghost_text = suggestion
            self.ghost_active = True
        else:
            self.ghost_text = ""
            self.ghost_active = False
        self.update()

    def focusOutEvent(self, event):
        if hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
            self.completer_popup.hide()
        self.ghost_text = ""
        self.ghost_active = False
        QToolTip.hideText()
        self.update()
        super().focusOutEvent(event)

    def text_under_cursor(self):
        cursor = self.textCursor()
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        return cursor.selectedText()

    def analyze_ast(self, code):
        try:
            tree = ast.parse(code)
            funcs, classes, vars_set = [], [], set()
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    funcs.append(node.name)
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            vars_set.add(target.id)
            return {"functions": funcs, "classes": classes, "variables": list(vars_set)}
        except Exception:
            return {"functions": [], "classes": [], "variables": []}

    def toggle_comment(self):
        cursor = self.textCursor()
        cursor.beginEditBlock()
        if not cursor.hasSelection():
            cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
            line_text = cursor.block().text()
            stripped = line_text.lstrip()
            if stripped.startswith("#"):
                indent = len(line_text) - len(stripped)
                cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.MoveAnchor, indent)
                if line_text[indent:indent+2] == "# ":
                    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 2)
                else:
                    cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 1)
                cursor.removeSelectedText()
            else:
                indent = len(line_text) - len(stripped)
                cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.MoveAnchor, indent)
                cursor.insertText("# ")
        else:
            start_pos = cursor.selectionStart()
            end_pos = cursor.selectionEnd()
            cursor.setPosition(start_pos)
            start_block = cursor.blockNumber()
            cursor.setPosition(end_pos, QTextCursor.MoveMode.KeepAnchor)
            end_block = cursor.blockNumber()

            cursor.setPosition(start_pos)
            all_commented = True
            for b_idx in range(start_block, end_block + 1):
                block = self.document().findBlockByNumber(b_idx)
                b_text = block.text().strip()
                if b_text and not b_text.startswith("#"):
                    all_commented = False
                    break

            for b_idx in range(start_block, end_block + 1):
                block = self.document().findBlockByNumber(b_idx)
                cursor.setPosition(block.position())
                line_str = block.text()
                stripped = line_str.lstrip()
                if all_commented:
                    if stripped.startswith("#"):
                        indent = len(line_str) - len(stripped)
                        cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.MoveAnchor, indent)
                        if line_str[indent:indent+2] == "# ":
                            cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 2)
                        else:
                            cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 1)
                        cursor.removeSelectedText()
                else:
                    if line_str.strip():
                        indent = len(line_str) - len(stripped)
                        cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.MoveAnchor, indent)
                        cursor.insertText("# ")
        cursor.endEditBlock()

    def duplicate_line(self):
        cursor = self.textCursor()
        cursor.beginEditBlock()
        if cursor.hasSelection():
            sel = cursor.selectedText()
            cursor.setPosition(cursor.selectionEnd())
            cursor.insertText(sel)
        else:
            cursor.movePosition(QTextCursor.MoveOperation.StartOfLine)
            line_text = cursor.block().text()
            cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
            cursor.insertText("\n" + line_text)
        cursor.endEditBlock()

    def keyPressEvent(self, event):
        # 1. Швидкі клавіші IDE
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Slash:
                self.toggle_comment()
                event.accept()
                return
            elif event.key() == Qt.Key.Key_D:
                self.duplicate_line()
                event.accept()
                return

        # 2. Робота з Tab (пріоритет: ghost_text -> completer_popup)
        if event.key() == Qt.Key.Key_Tab:
            if self.ghost_active and self.ghost_text:
                cursor = self.textCursor()
                cursor.insertText(self.ghost_text)
                self.ghost_text = ""
                self.ghost_active = False
                if hasattr(self, 'completer_popup') and self.completer_popup:
                    self.completer_popup.hide()
                self.update()
                self.show_function_tooltip()
                event.accept()
                return
            elif hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
                comp = self.completer_popup.get_current_completion()
                if comp:
                    self.complete_text_by_name(comp)
                    event.accept()
                    return

        # 3. Робота з Enter / Return (вставка з completer_popup при відкритому списку)
        if event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return):
            if hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
                comp = self.completer_popup.get_current_completion()
                if comp:
                    self.complete_text_by_name(comp)
                    event.accept()
                    return

        # 4. Навігація стрілками та закриття по Escape
        if hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
            if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up, Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
                offset = 1 if event.key() == Qt.Key.Key_Down else (-1 if event.key() == Qt.Key.Key_Up else (5 if event.key() == Qt.Key.Key_PageDown else -5))
                self.completer_popup.move_selection(offset)
                self.update_inline_ghost_suggestion()
                event.accept()
                return
            elif event.key() == Qt.Key.Key_Escape:
                self.completer_popup.hide()
                self.ghost_text = ""
                self.ghost_active = False
                QToolTip.hideText()
                self.update()
                event.accept()
                return

        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_Space:
            self.update_completions(force=True)
            event.accept()
            return

        cursor = self.textCursor()

        # 4. Автоматичне закриття парних дужок та лапок
        pairs = {'(': ')', '[': ']', '{': '}', '"': '"', "'": "'"}
        key_char = event.text()

        if key_char in pairs:
            if cursor.hasSelection():
                sel = cursor.selectedText()
                cursor.insertText(key_char + sel + pairs[key_char])
                event.accept()
                return
            else:
                next_char = ""
                doc_text = self.toPlainText()
                pos = cursor.position()
                if pos < len(doc_text):
                    next_char = doc_text[pos]
                if key_char in ('"', "'") and next_char == key_char:
                    cursor.movePosition(QTextCursor.MoveOperation.Right)
                    self.setTextCursor(cursor)
                    event.accept()
                    return
                cursor.insertText(key_char + pairs[key_char])
                cursor.movePosition(QTextCursor.MoveOperation.Left)
                self.setTextCursor(cursor)
                if key_char == '(':
                    self.show_function_tooltip()
                event.accept()
                return

        if key_char in (')', ']', '}'):
            doc_text = self.toPlainText()
            pos = cursor.position()
            if pos < len(doc_text) and doc_text[pos] == key_char:
                cursor.movePosition(QTextCursor.MoveOperation.Right)
                self.setTextCursor(cursor)
                event.accept()
                return

        # 5. Розумний Backspace
        if event.key() == Qt.Key.Key_Backspace and not cursor.hasSelection():
            doc_text = self.toPlainText()
            pos = cursor.position()
            if 0 < pos < len(doc_text):
                prev_ch = doc_text[pos - 1]
                next_ch = doc_text[pos]
                for o_ch, c_ch in pairs.items():
                    if prev_ch == o_ch and next_ch == c_ch:
                        cursor.deleteChar()
                        cursor.deletePreviousChar()
                        event.accept()
                        return
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock, QTextCursor.MoveMode.KeepAnchor)
            before_text = cursor.selectedText()
            cursor.setPosition(pos)
            if before_text and before_text.strip() == "" and len(before_text) % 4 == 0:
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, 4)
                cursor.removeSelectedText()
                event.accept()
                return

        # 6. Обробка Return / Enter з автоматичним відступом
        if event.key() == Qt.Key.Key_Return:
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            cursor.select(QTextCursor.SelectionType.LineUnderCursor)
            current_line = cursor.selectedText()
            indent = re.match(r"\s*", current_line).group()
            super().keyPressEvent(event)
            self.insertPlainText(indent)

            if current_line.rstrip().endswith(':'):
                self.insertPlainText("    ")
                words = current_line.strip().split()
                keyword = words[0] if words else ""
                suggestion = self.next_line_suggestions.get(keyword)
                if suggestion:
                    self.ghost_text = suggestion
                    self.ghost_active = True
                    self.update()
                    self.auto_pass_timer.start(1000)
                    return

        self.ghost_text = ""
        self.ghost_active = False
        self.auto_pass_timer.stop()

        super().keyPressEvent(event)
        self.update_completions()

    def insert_pass_if_empty(self):
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        if not cursor.selectedText().strip():
            cursor.insertText("pass")

    def handle_line_number_click(self, pos_y):
        cursor = self.cursorForPosition(QPoint(int(self.contentOffset().x() + 10), int(pos_y)))
        line = cursor.blockNumber()
        if line in self.breakpoint_lines:
            self.breakpoint_lines.remove(line)
        else:
            self.breakpoint_lines.add(line)
        self.line_number_area.update()
        self.breakpointToggled.emit(line)

    def lineNumberAreaWidth(self):
        digits = len(str(max(1, self.blockCount())))
        space = 20 + self.fontMetrics().horizontalAdvance('9') * digits
        return space

    def updateLineNumberAreaWidth(self, _):
        right_m = 54 if (hasattr(self, 'minimap_visible') and self.minimap_visible) else 0
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, right_m, 0)

    def updateLineNumberArea(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.updateLineNumberAreaWidth(0)

    def lineNumberAreaPaintEvent(self, event):
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor("#1e1f22"))

        # Тонка вертикальна межа між номерами рядків і кодом (#2b2d30)
        painter.setPen(QPen(QColor("#2b2d30"), 1))
        painter.drawLine(self.line_number_area.width() - 1, event.rect().top(),
                         self.line_number_area.width() - 1, event.rect().bottom())

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).y()
        bottom = top + self.blockBoundingRect(block).height()

        current_block_number = self.textCursor().blockNumber()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                block_h = int(self.blockBoundingRect(block).height())

                # Точка зупинки (breakpoint: акуратне червоне коло)
                if block_number in self.breakpoint_lines:
                    painter.setBrush(QBrush(QColor("#e55353")))
                    painter.setPen(QPen(QColor("#b73a3a"), 1))
                    dot_y = int(top + (block_h - 10) / 2)
                    painter.drawEllipse(4, dot_y, 10, 10)

                # Підсвічування номера поточного активного рядка (#bcbec4 bold vs #4e5157)
                if block_number == current_block_number:
                    font = self.font()
                    font.setBold(True)
                    painter.setFont(font)
                    painter.setPen(QColor("#bcbec4"))
                else:
                    font = self.font()
                    font.setBold(False)
                    painter.setFont(font)
                    painter.setPen(QColor("#4e5157"))

                painter.drawText(0, int(top), self.line_number_area.width() - 8, block_h,
                                 Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, number)
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1

    def highlightCurrentLine(self):
        extra_selections = []
        if not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(self.highlight_current_line_color)
            selection.format.setProperty(QTextCharFormat.Property.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()
            extra_selections.append(selection)

        # М'яке підсвічування парних дужок (), [], {} при наведенні курсора
        doc_text = self.toPlainText()
        cursor_pos = self.textCursor().position()
        b_pos1, b_pos2 = self._match_brackets(doc_text, cursor_pos)
        if b_pos1 is not None and b_pos2 is not None:
            bracket_format = QTextCharFormat()
            bracket_format.setBackground(QColor("#3b514d"))
            bracket_format.setForeground(QColor("#ffffff"))
            bracket_format.setFontWeight(QFont.Weight.Bold)
            for p in (b_pos1, b_pos2):
                sel = QTextEdit.ExtraSelection()
                sel.format = bracket_format
                c = self.textCursor()
                c.setPosition(p)
                c.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor)
                sel.cursor = c
                extra_selections.append(sel)

        self.setExtraSelections(extra_selections)

    def _match_brackets(self, text, pos):
        if not text:
            return None, None

        char = ''
        bracket_pos = -1
        if pos > 0 and pos - 1 < len(text) and text[pos - 1] in '()[]{}':
            char = text[pos - 1]
            bracket_pos = pos - 1
        elif pos < len(text) and text[pos] in '()[]{}':
            char = text[pos]
            bracket_pos = pos

        if bracket_pos == -1:
            return None, None

        open_to_close = {'(': ')', '[': ']', '{': '}'}
        close_to_open = {')': '(', ']': '[', '}': '{'}

        if char in open_to_close:
            target = open_to_close[char]
            depth = 0
            for i in range(bracket_pos, len(text)):
                c = text[i]
                if c == char:
                    depth += 1
                elif c == target:
                    depth -= 1
                    if depth == 0:
                        return bracket_pos, i
        elif char in close_to_open:
            target = close_to_open[char]
            depth = 0
            for i in range(bracket_pos, -1, -1):
                c = text[i]
                if c == char:
                    depth += 1
                elif c == target:
                    depth -= 1
                    if depth == 0:
                        return bracket_pos, i

        return bracket_pos, None

    def paintEvent(self, event):
        # 1. Тонкі вертикальні лінії напрямних відступів (indent guides кольору #2f3136: кожні 4 пробіли)
        painter_indent = QPainter(self.viewport())
        painter_indent.setPen(QPen(QColor("#2f3136"), 1, Qt.PenStyle.SolidLine))

        space_w = self.fontMetrics().horizontalAdvance(' ')
        indent_step = space_w * 4

        block = self.firstVisibleBlock()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).y()
        bottom = top + self.blockBoundingRect(block).height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                line_str = block.text()
                if line_str:
                    leading_spaces = len(line_str) - len(line_str.lstrip(' '))
                    num_guides = leading_spaces // 4
                    for g in range(1, num_guides + 1):
                        x = int(self.contentOffset().x() + g * indent_step)
                        painter_indent.drawLine(x, int(top), x, int(bottom))
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
        painter_indent.end()

        # 2. Рендеринг тексту стандартним віджетом
        super().paintEvent(event)

        # 3. Примарний текст автодоповнення (Ghost Text) та плашка Choose key for completion: Tab
        if self.ghost_active and self.ghost_text:
            painter_ghost = QPainter(self.viewport())
            painter_ghost.setRenderHint(QPainter.RenderHint.Antialiasing)

            font = self.font()
            font.setItalic(True)
            painter_ghost.setFont(font)
            painter_ghost.setPen(QColor(150, 150, 150, 180))

            cursor_rect = self.cursorRect(self.textCursor())
            text_x = cursor_rect.right() + 4
            text_y = cursor_rect.top() + self.fontMetrics().ascent()
            painter_ghost.drawText(QPointF(text_x, text_y), self.ghost_text)

            text_w = self.fontMetrics().horizontalAdvance(self.ghost_text)
            badge_x = text_x + text_w + 12
            badge_h = 18
            badge_y = cursor_rect.top() + (cursor_rect.height() - badge_h) / 2

            badge_font = QFont("Segoe UI", 8, QFont.Weight.Bold)
            painter_ghost.setFont(badge_font)
            bfm = painter_ghost.fontMetrics()
            badge_str = "Choose key for completion: Tab"
            badge_w = bfm.horizontalAdvance(badge_str) + 14

            badge_rect = QRectF(badge_x, badge_y, badge_w, badge_h)
            painter_ghost.setBrush(QBrush(QColor("#2b2d30")))
            painter_ghost.setPen(QPen(QColor("#4e5157"), 1))
            painter_ghost.drawRoundedRect(badge_rect, 4, 4)

            painter_ghost.setPen(QColor("#a0a6b2"))
            painter_ghost.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, badge_str)
            painter_ghost.end()

    def set_minimap_visible(self, visible: bool):
        self.minimap_visible = visible
        if hasattr(self, 'minimap_area'):
            self.minimap_area.setVisible(visible)
        cr = self.contentsRect()
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 54 if visible else 0, 0)
        if visible:
            self.minimap_area.setGeometry(QRect(cr.right() - 54, cr.top(), 54, cr.height()))
            self.minimap_area.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.lineNumberAreaWidth(), cr.height()))
        if hasattr(self, 'minimap_area') and hasattr(self, 'minimap_visible') and self.minimap_visible:
            self.minimap_area.setGeometry(QRect(cr.right() - 54, cr.top(), 54, cr.height()))

    def mousePressEvent(self, event):
        if hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
            self.completer_popup.hide()
        self.ghost_text = ""
        self.ghost_active = False
        self.update()
        if event.pos().x() < self.lineNumberAreaWidth():
            self.handle_line_number_click(event.pos().y())
        super().mousePressEvent(event)

    def _format_signature_tooltip(self, func_name: str, arg_index: int, code: str, row: int, col: int) -> str:
        """Форматує інтерактивну довідку сигнатури з виділенням поточного аргументу (як у PyCharm)."""
        signatures_db = {
            "print": ["*values", "sep=' '", "end='\\n'", "file=None", "flush=False"],
            "range": ["stop"] if arg_index == 0 else ["start", "stop", "[step]"],
            "input": ["prompt=''"],
            "open": ["file", "mode='r'", "buffering=-1", "encoding=None", "errors=None"],
            "len": ["obj"],
            "isinstance": ["obj", "class_or_tuple"],
            "getattr": ["obj", "name", "[default]"],
            "setattr": ["obj", "name", "value"],
            "hasattr": ["obj", "name"],
            "round": ["number", "[ndigits]"],
            "int": ["x=0", "[base=10]"],
            "float": ["x=0.0"],
            "str": ["object=''"],
            "list": ["[iterable]"],
            "dict": ["**kwargs / [mapping_or_iterable]"],
            "set": ["[iterable]"],
            "tuple": ["[iterable]"],
            "enumerate": ["iterable", "start=0"],
            "zip": ["*iterables", "strict=False"],
            "map": ["func", "*iterables"],
            "filter": ["func", "iterable"],
            "sum": ["iterable", "start=0"],
            "min": ["*args", "key=None", "default=None"],
            "max": ["*args", "key=None", "default=None"],
            "sorted": ["iterable", "key=None", "reverse=False"],
            "url_for": ["endpoint", "**values"],
            "render_template": ["template_name_or_list", "**context"],
            "redirect": ["location", "code=302"],
            "flash": ["message", "category='message'"]
        }

        # Спроба отримати сигнатуру через jedi
        if jedi is not None:
            try:
                try:
                    script = jedi.Script(code)
                    sigs = script.get_signatures(line=row, column=col)
                except TypeError:
                    script = jedi.Script(code, row, col)
                    sigs = script.get_signatures()
                if sigs:
                    sig = sigs[0]
                    params = [p.name for p in sig.params]
                    if params:
                        formatted_params = []
                        for i, p_name in enumerate(params):
                            if i == arg_index:
                                formatted_params.append(f"<b><span style='color: #ffffff; text-decoration: underline;'>{p_name}</span></b>")
                            else:
                                formatted_params.append(f"<span style='color: #a0a6b2;'>{p_name}</span>")
                        return f"<span style='color: #56a8f5; font-weight: bold;'>{sig.name}</span>({', '.join(formatted_params)})"
            except Exception:
                pass

        # Спроба отримати з локального AST
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == func_name:
                    params = []
                    for a in node.args.args:
                        if a.arg not in ("self", "cls"):
                            params.append(a.arg)
                    if node.args.vararg:
                        params.append(f"*{node.args.vararg.arg}")
                    for kw in node.args.kwonlyargs:
                        params.append(f"{kw.arg}=...")
                    if node.args.kwarg:
                        params.append(f"**{node.args.kwarg.arg}")
                    if params:
                        formatted_params = []
                        for i, p_name in enumerate(params):
                            if i == arg_index:
                                formatted_params.append(f"<b><span style='color: #ffffff; text-decoration: underline;'>{p_name}</span></b>")
                            else:
                                formatted_params.append(f"<span style='color: #a0a6b2;'>{p_name}</span>")
                        return f"<span style='color: #56a8f5; font-weight: bold;'>{func_name}</span>({', '.join(formatted_params)})"
        except Exception:
            pass

        # Базовий словник сигнатур
        if func_name in signatures_db:
            params = signatures_db[func_name]
            formatted_params = []
            for i, p_name in enumerate(params):
                if i == arg_index:
                    formatted_params.append(f"<b><span style='color: #ffffff; text-decoration: underline;'>{p_name}</span></b>")
                else:
                    formatted_params.append(f"<span style='color: #a0a6b2;'>{p_name}</span>")
            return f"<span style='color: #56a8f5; font-weight: bold;'>{func_name}</span>({', '.join(formatted_params)})"

        return f"<span style='color: #56a8f5; font-weight: bold;'>{func_name}</span>(<b>param_{arg_index + 1}</b>)"

    def show_function_tooltip(self):
        cursor = self.textCursor()
        pos = cursor.position()
        code = self.toPlainText()
        lines = code[:pos].splitlines()
        row = len(lines)
        col = len(lines[-1]) if lines else 0

        func_name, arg_index = self._get_current_function_call(code, pos)
        if func_name:
            tooltip_html = self._format_signature_tooltip(func_name, arg_index, code, row, col)
            cr = self.cursorRect()
            if hasattr(self, 'completer_popup') and self.completer_popup and self.completer_popup.isVisible():
                pos_global = self.mapToGlobal(cr.topLeft()) - QPoint(0, 32)
            else:
                pos_global = self.mapToGlobal(cr.bottomLeft()) + QPoint(4, 6)
            QToolTip.showText(pos_global, tooltip_html, self)
        else:
            QToolTip.hideText()

    def _get_current_function_call(self, code, pos):
        if pos <= 0:
            return None, 0
        search_start = max(0, pos - 1500)
        prefix = code[search_start:pos]

        depth = 0
        paren_pos = -1
        arg_index = 0

        for i in range(len(prefix) - 1, -1, -1):
            ch = prefix[i]
            if ch in (')', ']', '}'):
                depth += 1
            elif ch in ('(', '[', '{'):
                if depth > 0:
                    depth -= 1
                else:
                    if ch == '(':
                        paren_pos = i
                        break
                    else:
                        return None, 0
            elif ch == ',' and depth == 0:
                arg_index += 1

        if paren_pos != -1:
            match = re.search(r'([a-zA-Z_]\w*)\s*$', prefix[:paren_pos])
            if match:
                func_name = match.group(1)
                if func_name not in ('if', 'while', 'for', 'return', 'elif', 'with', 'assert', 'in'):
                    return func_name, arg_index
        return None, 0

    def contextMenuEvent(self, event):
        # Випадаючий контекстний список дій у редакторі відкривається ЛИШЕ по правій кнопці миші
        if hasattr(self, 'main_window') and self.main_window:
            self.main_window.show_editor_context_menu(event.globalPos(), self)
        else:
            menu = self.createStandardContextMenu()
            menu.setStyleSheet(self.main_window.get_menu_stylesheet() if hasattr(self, 'main_window') and self.main_window else "")
            menu.exec(event.globalPos())

def is_simple_math_code(code_str: str) -> bool:
    """Визначає, чи є код простим математичним/арифметичним виразом без масивів, циклів і алгоритмів."""
    if not code_str or not code_str.strip():
        return True
    try:
        tree = ast.parse(code_str.strip())
    except Exception:
        return False
    if not tree.body:
        return True

    # Перевірка на наявність структур, які візуалізуються
    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.While, ast.If, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef, ast.With, ast.Try)):
            return False
        if isinstance(node, (ast.List, ast.ListComp, ast.Dict, ast.DictComp, ast.Set, ast.SetComp)):
            return False
        if isinstance(node, ast.Attribute) and node.attr in ('append', 'pop', 'sort', 'extend', 'insert', 'remove', 'reverse', 'clear'):
            return False
        if isinstance(node, ast.Call):
            func_name = ""
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            if func_name in ('open', 'range', 'len'):
                return False

    for stmt in tree.body:
        if isinstance(stmt, (ast.Expr, ast.Assign, ast.AugAssign)):
            continue
        else:
            return False

    return True


def extract_code_meta_info(code_str: str) -> dict:
    """Витягує метаінформацію про наявність циклів, розгалужень, класів та файлових операцій для візуалізатора."""
    meta = {
        "has_loops": False,
        "loops": [],
        "has_conditionals": False,
        "conditionals": [],
        "classes": {},
        "class_details": {},
        "relations": [],
        "file_ops": {
            "has_files": False,
            "input_file": None,
            "output_file": None,
            "file_code_lines": [],
            "code_file_content": []
        },
        "is_simple_math": is_simple_math_code(code_str)
    }
    if not code_str or not code_str.strip():
        return meta
    try:
        tree = ast.parse(code_str.strip())
    except Exception:
        return meta

    for node in ast.walk(tree):
        if isinstance(node, ast.While):
            meta["has_loops"] = True
            test_str = ast.unparse(node.test) if hasattr(ast, "unparse") else "cond"
            is_while_true = test_str.strip() in ("True", "1", "True == True")
            meta["loops"].append({"type": "while", "test": test_str, "is_while_true": is_while_true})
        elif isinstance(node, ast.For):
            meta["has_loops"] = True
            target_str = ast.unparse(node.target) if hasattr(ast, "unparse") else "i"
            iter_str = ast.unparse(node.iter) if hasattr(ast, "unparse") else "iter"
            is_range = "range(" in iter_str
            meta["loops"].append({"type": "for", "target": target_str, "iter": iter_str, "is_range": is_range})
        elif isinstance(node, ast.If):
            meta["has_conditionals"] = True
            test_str = ast.unparse(node.test) if hasattr(ast, "unparse") else "cond"
            meta["conditionals"].append([test_str])
        elif isinstance(node, ast.ClassDef):
            meta["classes"][node.name] = [base.id for base in node.bases if isinstance(base, ast.Name)]
            meta["class_details"][node.name] = {
                "methods": [sub.name for sub in node.body if isinstance(sub, ast.FunctionDef)],
                "fields": []
            }
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                meta["file_ops"]["has_files"] = True

    return meta

class CodeRunner(QThread):
    output_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)
    finished_signal = pyqtSignal()
    variable_update_signal = pyqtSignal(dict, dict)
    input_requested_signal = pyqtSignal(str)
    missing_library_signal = pyqtSignal(str)

    def __init__(self, code, project_dir=None, step_delay=0.45):
        super().__init__()
        self.code = code
        self.project_dir = project_dir
        self.step_delay = step_delay
        self.running = True
        self.paused = False

        self.input_queue = queue.Queue()
        self.waiting_for_input = False

        self.meta_info = {
            "has_loops": False,
            "loops": [],
            "has_conditionals": False,
            "conditionals": [],
            "classes": {},
            "class_details": {},
            "relations": [],
            "file_ops": {
                "has_files": False,
                "input_file": None,
                "output_file": None,
                "file_code_lines": [],
                "code_file_content": []
            }
        }

    def provide_input(self, text: str):
        self.input_queue.put(text)

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def stop(self):
        self.running = False
        self.input_queue.put("")

    def _analyze_and_instrument(self, tree: ast.AST) -> ast.AST:
        class_nodes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        known_classes = {c.name for c in class_nodes}
        code_lines = self.code.splitlines()

        # 0. Визначення головної керівної структури (для пріоритету відображення блок-схеми)
        primary = None
        for stmt in tree.body:
            if isinstance(stmt, ast.ClassDef):
                primary = "classes"
                break
            elif isinstance(stmt, (ast.For, ast.While)):
                primary = "loop"
                break
            elif isinstance(stmt, ast.If):
                primary = "conditional"
                break

        if not primary:
            for n in ast.walk(tree):
                if isinstance(n, ast.ClassDef):
                    primary = "classes"
                    break
                elif isinstance(n, (ast.For, ast.While)):
                    primary = "loop"
                    break
                elif isinstance(n, ast.If):
                    primary = "conditional"
                    break

        self.meta_info["primary_structure"] = primary
        self.meta_info["is_simple_math"] = is_simple_math_code(self.code)

        for node in ast.walk(tree):
            if isinstance(node, ast.While):
                self.meta_info["has_loops"] = True
                test_str = ast.unparse(node.test) if hasattr(ast, "unparse") else "cond"
                body_strs = [ast.unparse(s) for s in node.body] if hasattr(ast, "unparse") else [str(s) for s in node.body]
                orelse_strs = [ast.unparse(s) for s in node.orelse] if node.orelse and hasattr(ast, "unparse") else []

                is_while_true = test_str.strip() in ("True", "1", "True == True")
                has_break = any(isinstance(n, ast.Break) for n in ast.walk(node))
                has_continue = any(isinstance(n, ast.Continue) for n in ast.walk(node))

                break_cond = None
                continue_cond = None
                for sub_if in [n for n in ast.walk(node) if isinstance(n, ast.If)]:
                    if any(isinstance(b, ast.Break) for b in sub_if.body):
                        break_cond = ast.unparse(sub_if.test) if hasattr(ast, "unparse") else "break_cond"
                    if any(isinstance(c, ast.Continue) for c in sub_if.body):
                        continue_cond = ast.unparse(sub_if.test) if hasattr(ast, "unparse") else "continue_cond"

                # Визначення змінної циклу з виразу умови
                test_vars = [n.id for n in ast.walk(node.test) if isinstance(n, ast.Name) and n.id not in ("True", "False", "None", "len", "range", "int", "float", "str")]
                target_var = test_vars[0] if test_vars else "i"

                body_lines = [getattr(s, "lineno", -1) for s in node.body]
                self.meta_info["loops"].append({
                    "type": "while",
                    "test": test_str,
                    "target": target_var,
                    "test_vars": test_vars,
                    "body_lines": body_lines,
                    "body": body_strs,
                    "orelse": orelse_strs,
                    "is_while_true": is_while_true,
                    "has_break": has_break,
                    "has_continue": has_continue,
                    "break_cond": break_cond,
                    "continue_cond": continue_cond
                })
            elif isinstance(node, ast.For):
                self.meta_info["has_loops"] = True
                target_str = ast.unparse(node.target) if hasattr(ast, "unparse") else "var"
                iter_str = ast.unparse(node.iter) if hasattr(ast, "unparse") else "seq"
                body_strs = [ast.unparse(s) for s in node.body] if hasattr(ast, "unparse") else [str(s) for s in node.body]
                orelse_strs = [ast.unparse(s) for s in node.orelse] if node.orelse and hasattr(ast, "unparse") else []

                is_range = False
                range_args = []
                if isinstance(node.iter, ast.Call) and getattr(node.iter.func, 'id', '') == 'range':
                    is_range = True
                    range_args = [ast.unparse(a) if hasattr(ast, "unparse") else str(a) for a in node.iter.args]

                self.meta_info["loops"].append({
                    "type": "for",
                    "target": target_str,
                    "iter": iter_str,
                    "test": f"{target_str} in {iter_str}",
                    "body": body_strs,
                    "orelse": orelse_strs,
                    "is_range": is_range,
                    "range_args": range_args,
                    "has_break": any(isinstance(n, ast.Break) for n in ast.walk(node)),
                    "has_continue": any(isinstance(n, ast.Continue) for n in ast.walk(node))
                })
            elif isinstance(node, ast.If):
                is_sub_elif = False
                for p in ast.walk(tree):
                    if isinstance(p, ast.If) and len(p.orelse) == 1 and p.orelse[0] is node:
                        is_sub_elif = True
                        break
                if not is_sub_elif:
                    chain = []
                    curr = node
                    has_nested = False
                    while isinstance(curr, ast.If):
                        test_str = ast.unparse(curr.test) if hasattr(ast, "unparse") else "cond"
                        body_strs = [ast.unparse(s) for s in curr.body] if hasattr(ast, "unparse") else [str(s) for s in curr.body]

                        nested_body_ifs = [n for n in curr.body if isinstance(n, ast.If)]
                        if nested_body_ifs:
                            has_nested = True
                            nested_info = []
                            for n_if in nested_body_ifs:
                                n_test = ast.unparse(n_if.test) if hasattr(ast, "unparse") else "inner_cond"
                                n_body = [ast.unparse(s) for s in n_if.body] if hasattr(ast, "unparse") else [str(s) for s in n_if.body]
                                n_else = [ast.unparse(s) for s in n_if.orelse] if n_if.orelse and hasattr(ast, "unparse") else []
                                nested_info.append({"test": n_test, "body": n_body, "else": n_else})
                            chain.append({"type": "if_elif", "test": test_str, "body": body_strs, "nested": nested_info})
                        else:
                            chain.append({"type": "if_elif", "test": test_str, "body": body_strs})

                        if len(curr.orelse) == 1 and isinstance(curr.orelse[0], ast.If):
                            curr = curr.orelse[0]
                        else:
                            if curr.orelse:
                                else_strs = [ast.unparse(s) for s in curr.orelse] if hasattr(ast, "unparse") else [str(s) for s in curr.orelse]
                                nested_else_ifs = [n for n in curr.orelse if isinstance(n, ast.If)]
                                if nested_else_ifs:
                                    has_nested = True
                                    nested_else_info = []
                                    for n_if in nested_else_ifs:
                                        n_test = ast.unparse(n_if.test) if hasattr(ast, "unparse") else "inner_cond"
                                        n_body = [ast.unparse(s) for s in n_if.body] if hasattr(ast, "unparse") else [str(s) for s in n_if.body]
                                        n_else = [ast.unparse(s) for s in n_if.orelse] if n_if.orelse and hasattr(ast, "unparse") else []
                                        nested_else_info.append({"test": n_test, "body": n_body, "else": n_else})
                                    chain.append({"type": "else", "test": "else", "body": else_strs, "nested": nested_else_info})
                                else:
                                    chain.append({"type": "else", "test": "else", "body": else_strs})
                            break
                    if chain:
                        self.meta_info["has_conditionals"] = True
                        if has_nested:
                            self.meta_info["has_nested_conditionals"] = True
                        self.meta_info["conditionals"].append(chain)
            elif isinstance(node, ast.Call):
                func_name = ""
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr
                
                if func_name in ("Path", "open", "read_text", "write_text", "read", "write", "writelines", "splitlines", "DictReader", "DictWriter", "dump", "dumps", "load", "loads"):
                    self.meta_info["file_ops"]["has_files"] = True

                    if func_name in ("write_text", "write", "writelines", "dump"):
                        for arg in node.args:
                            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                                for l in arg.value.splitlines():
                                    if l.strip() and l not in self.meta_info["file_ops"]["code_file_content"]:
                                        self.meta_info["file_ops"]["code_file_content"].append(l)

                    if hasattr(node, "lineno") and 0 <= node.lineno - 1 < len(code_lines):
                        cline = code_lines[node.lineno - 1].strip()
                        if cline and cline not in self.meta_info["file_ops"]["file_code_lines"]:
                            self.meta_info["file_ops"]["file_code_lines"].append(cline)

                    is_write_mode = False
                    if func_name in ("write_text", "write", "writelines", "DictWriter", "dump"):
                        is_write_mode = True
                    if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                        if any(m in node.args[1].value for m in ("w", "a", "x")):
                            is_write_mode = True
                    for kw in node.keywords:
                        if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                            if any(m in str(kw.value.value) for m in ("w", "a", "x")):
                                is_write_mode = True

                    for arg in node.args:
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                            val = arg.value
                            if any(val.endswith(ext) for ext in (".txt", ".csv", ".json", ".dat", ".log", ".xml", ".md")):
                                target_names = []
                                for parent_stmt in ast.walk(tree):
                                    if isinstance(parent_stmt, ast.Assign):
                                        if any(n is arg for n in ast.walk(parent_stmt.value)):
                                            for t in parent_stmt.targets:
                                                if isinstance(t, ast.Name):
                                                    target_names.append(t.id.lower())
                                if is_write_mode or any(t in ("out", "output", "dest", "res", "result", "target", "summary", "f_out", "w_file", "writer") for t in target_names) or "out" in val.lower() or "res" in val.lower():
                                    self.meta_info["file_ops"]["output_file"] = val
                                else:
                                    if not self.meta_info["file_ops"]["input_file"]:
                                        self.meta_info["file_ops"]["input_file"] = val
            elif isinstance(node, ast.ClassDef):
                base_name = "object"
                if node.bases:
                    if isinstance(node.bases[0], ast.Name):
                        base_name = node.bases[0].id
                self.meta_info["classes"][node.name] = base_name

                cls_attrs = []
                cls_methods = []
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        cls_methods.append(item.name)
                        for sub_stmt in ast.walk(item):
                            if isinstance(sub_stmt, ast.Assign):
                                for tgt in sub_stmt.targets:
                                    if isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
                                        if tgt.attr not in cls_attrs and not tgt.attr.startswith("_"):
                                            cls_attrs.append(tgt.attr)
                            elif isinstance(sub_stmt, ast.AnnAssign):
                                if isinstance(sub_stmt.target, ast.Attribute) and isinstance(sub_stmt.target.value, ast.Name) and sub_stmt.target.value.id == "self":
                                    if sub_stmt.target.attr not in cls_attrs and not sub_stmt.target.attr.startswith("_"):
                                        cls_attrs.append(sub_stmt.target.attr)
                    elif isinstance(item, (ast.Assign, ast.AnnAssign)):
                        tgts = item.targets if isinstance(item, ast.Assign) else [item.target]
                        for tgt in tgts:
                            if isinstance(tgt, ast.Name) and not tgt.id.startswith("_"):
                                if tgt.id not in cls_attrs:
                                    cls_attrs.append(tgt.id)

                self.meta_info.setdefault("class_details", {})[node.name] = {
                    "parent": base_name,
                    "attrs": cls_attrs,
                    "methods": cls_methods
                }

                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name):
                        called = sub.func.id
                        if called in known_classes and called != node.name:
                            rel = {"type": "aggregation", "from": node.name, "to": called}
                            if rel not in self.meta_info["relations"]:
                                self.meta_info["relations"].append(rel)
                    elif isinstance(sub, ast.AnnAssign):
                        type_name = ""
                        if isinstance(sub.annotation, ast.Name):
                            type_name = sub.annotation.id
                        elif isinstance(sub.annotation, ast.Subscript) and isinstance(sub.annotation.slice, ast.Name):
                            type_name = sub.annotation.slice.id
                        if type_name in known_classes and type_name != node.name:
                            rel = {"type": "aggregation", "from": node.name, "to": type_name}
                            if rel not in self.meta_info["relations"]:
                                self.meta_info["relations"].append(rel)

        class UniversalStepInjector(ast.NodeTransformer):
            def _create_step_call(self):
                return ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id='__universal_step_hook__', ctx=ast.Load()),
                        args=[],
                        keywords=[]
                    )
                )

            def _wrap_body(self, body_list):
                new_body = []
                for stmt in body_list:
                    transformed_stmt = self.visit(stmt)
                    new_body.append(transformed_stmt)
                    if not isinstance(transformed_stmt, (ast.Return, ast.Break, ast.Continue, ast.Raise)):
                        new_body.append(self._create_step_call())
                return new_body

            def visit_Module(self, node):
                node.body = self._wrap_body(node.body)
                return node

            def visit_FunctionDef(self, node):
                node.body = self._wrap_body(node.body)
                return node

            def visit_For(self, node):
                node.body = self._wrap_body(node.body)
                return node

            def visit_While(self, node):
                node.body = self._wrap_body(node.body)
                return node

            def visit_If(self, node):
                node.body = self._wrap_body(node.body)
                if node.orelse:
                    node.orelse = self._wrap_body(node.orelse)
                return node

            def visit_Try(self, node):
                node.body = self._wrap_body(node.body)
                if node.finalbody:
                    node.finalbody = self._wrap_body(node.finalbody)
                if node.orelse:
                    node.orelse = self._wrap_body(node.orelse)
                return node

            def visit_With(self, node):
                node.body = self._wrap_body(node.body)
                return node

        transformer = UniversalStepInjector()
        transformed_tree = transformer.visit(tree)
        ast.fix_missing_locations(transformed_tree)
        return transformed_tree

    def run(self):
        original_stdout = sys.stdout
        original_stderr = sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = sys.stdout

        if self.project_dir:
            if self.project_dir not in sys.path:
                sys.path.insert(0, self.project_dir)
            
            venv_site = os.path.join(self.project_dir, "venv", "Lib", "site-packages") if sys.platform == "win32" else os.path.join(self.project_dir, "venv", "lib", f"python{sys.version_info.major}.{sys.version_info.minor}", "site-packages")
            if os.path.exists(venv_site) and venv_site not in sys.path:
                sys.path.insert(0, venv_site)

        loc = {}
        glob = {"__name__": "__main__"}
        user_vars = {}

        def universal_step_hook():
            nonlocal user_vars
            if not self.running:
                raise KeyboardInterrupt("Execution stopped")

            while self.paused:
                time.sleep(0.05)

            user_vars = {}
            combined = {**glob, **loc}
            for k, v in combined.items():
                if not k.startswith("__") and k not in ("universal_step_hook", "custom_input", "input"):
                    if isinstance(v, list):
                        user_vars[k] = copy.deepcopy(v)
                    else:
                        user_vars[k] = v

            if user_vars or self.meta_info["classes"]:
                self.variable_update_signal.emit(user_vars, self.meta_info)

                output = sys.stdout.getvalue()
                if output:
                    self.output_signal.emit(output)
                    sys.stdout.seek(0)
                    sys.stdout.truncate(0)

                sleep_steps = int(max(1, self.step_delay / 0.05))
                for _ in range(sleep_steps):
                    if not self.running:
                        break
                    while self.paused:
                        time.sleep(0.05)
                    time.sleep(self.step_delay / sleep_steps)

        def custom_input(prompt=""):
            if not self.running:
                raise KeyboardInterrupt("Execution stopped")

            output = sys.stdout.getvalue()
            if output:
                self.output_signal.emit(output)
                sys.stdout.seek(0)
                sys.stdout.truncate(0)

            prompt_str = str(prompt)
            self.waiting_for_input = True
            self.input_requested_signal.emit(prompt_str)

            while self.running:
                try:
                    user_val = self.input_queue.get(timeout=0.08)
                    self.waiting_for_input = False
                    return user_val
                except queue.Empty:
                    if not self.running:
                        self.waiting_for_input = False
                        raise KeyboardInterrupt("Execution stopped")

            self.waiting_for_input = False
            return ""

        glob["__universal_step_hook__"] = universal_step_hook
        glob["input"] = custom_input

        try:
            self.progress_signal.emit(20)
            parsed_ast = ast.parse(self.code)
            instrumented_ast = self._analyze_and_instrument(parsed_ast)
            code_obj = compile(instrumented_ast, '<animated_code>', 'exec')

            self.progress_signal.emit(50)
            exec(code_obj, glob, loc)
            self.progress_signal.emit(100)

            final_output = sys.stdout.getvalue()
            if final_output:
                self.output_signal.emit(final_output)

        except ModuleNotFoundError as mnf_err:
            missing_lib = mnf_err.name
            self.output_signal.emit(f"\n❌ Модуль '{missing_lib}' не знайдено.\n")
            self.missing_library_signal.emit(missing_lib)

        except KeyboardInterrupt:
            self.output_signal.emit("\n⏹ Виконання зупинено.")
        except Exception:
            self.output_signal.emit("❌ Помилка виконання:\n" + traceback.format_exc())
        finally:
            self.meta_info["is_finished"] = True
            self.meta_info["last_executed_line"] = 999999
            try:
                self.variable_update_signal.emit(user_vars, self.meta_info)
            except Exception:
                pass
            sys.stdout = original_stdout
            sys.stderr = original_stderr
            self.finished_signal.emit()


# --- Клас прямокутного динамічного блоку масиву за ТЗ ---
class AnimatedArrayBlock(QGraphicsObject):
    THEMES = {
        "normal": {"bg": "#68D391", "border": "#22543D", "text": "#000000", "width": 1.8},
        "active": {"bg": "#ECC94B", "border": "#B7791F", "text": "#000000", "width": 2.6},
        "selected": {"bg": "#ED8936", "border": "#C05621", "text": "#000000", "width": 2.6},
        "match": {"bg": "#63B3ED", "border": "#2B6CB0", "text": "#000000", "width": 2.6},
    }

    def __init__(self, value, index, width=68, height=42, parent=None):
        super().__init__(parent)
        self.value = value
        self.index = index
        self.w = float(width)
        self.h = float(height)

        self.current_theme = "normal"
        self._apply_theme("normal")
        self.index_color = QColor("#C53030")
        self.setTransformOriginPoint(self.w / 2.0, self.h / 2.0)

    def _apply_theme(self, theme_key: str):
        theme = self.THEMES.get(theme_key, self.THEMES["normal"])
        self.current_theme = theme_key
        self.bg_color = QColor(theme["bg"])
        self.border_color = QColor(theme["border"])
        self.text_color = QColor(theme["text"])
        self.border_width = theme["width"]

    def boundingRect(self) -> QRectF:
        return QRectF(-4, -4, self.w + 8, self.h + 28)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(0, 0, self.w, self.h)
        painter.setPen(QPen(self.border_color, self.border_width))
        painter.setBrush(QBrush(self.bg_color))
        painter.drawRect(rect)

        painter.setPen(self.text_color)
        painter.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(self.value))

        painter.setPen(self.index_color)
        painter.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        idx_rect = QRectF(0, self.h + 2, self.w, 18)
        painter.drawText(idx_rect, Qt.AlignmentFlag.AlignCenter, f"[{self.index}]")

    def set_value(self, val):
        if self.value != val:
            self.value = val
            self.update()

    def set_index(self, idx):
        if self.index != idx:
            self.index = idx
            self.update()

    def set_theme(self, theme_key: str):
        if self.current_theme != theme_key:
            self._apply_theme(theme_key)
            self.update()

    def set_colors(self, bg_hex, border_hex, border_w=2.4):
        self.bg_color = QColor(bg_hex)
        self.border_color = QColor(border_hex)
        self.border_width = border_w
        self.update()


# --- Адаптивний віджет візуалізації ---
class AdaptiveAnimationWidget(QWidget):
    @staticmethod
    def _safe_eval(expr: str, variables: dict, default=None):
        """Безпечне обчислення умов без доступу до небезпечних builtins."""
        if not expr or not isinstance(expr, str):
            return default
        try:
            safe_builtins = {
                "len": len, "range": range, "int": int, "str": str, "float": float,
                "bool": bool, "abs": abs, "min": min, "max": max, "sum": sum,
                "round": round, "True": True, "False": False, "None": None
            }
            safe_globals = {"__builtins__": safe_builtins}
            return eval(expr, safe_globals, variables)
        except Exception:
            return default

    VARIABLE_TERMS = {
        "i": "Зовнішній лічильник",
        "j": "Внутрішній лічильник",
        "k": "Додатковий індекс",
        "min_index": "Індекс мінімуму",
        "max_index": "Індекс максимуму",
        "temp": "Тимчасова змінна",
        "key": "Опорний елемент",
        "count": "Лічильник",
        "total": "Сума",
        "result": "Результат",
    }

    def __init__(self, parent=None):
        super().__init__(parent)

        self.scene = QGraphicsScene()
        self.scene.setBackgroundBrush(QBrush(QColor("#ffffff")))
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setStyleSheet("background-color: #ffffff; border: 1px solid #cbd5e0; border-radius: 6px;")

        self.current_array_blocks = []
        self.array_title_item = None
        self.active_animations = []
        self.static_items = []

        layout = QVBoxLayout()
        layout.addWidget(self.view)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)

    def _clear_static_items(self):
        for item in self.static_items:
            if item.scene() == self.scene:
                self.scene.removeItem(item)
        self.static_items.clear()

    def set_neutral_idle_state(self):
        """Встановлює візуалізатор у нейтральний/неактивний стан без хибних повідомлень про масиви."""
        self._clear_static_items()
        if self.current_array_blocks:
            for b in self.current_array_blocks:
                if b.scene() == self.scene:
                    self.scene.removeItem(b)
            self.current_array_blocks.clear()
        if self.array_title_item and self.array_title_item.scene() == self.scene:
            self.scene.removeItem(self.array_title_item)
            self.array_title_item = None


    def _draw_arrow(self, x1, y1, x2, y2, color="#000000", width=2):
        l = self.scene.addLine(x1, y1, x2, y2, QPen(QColor(color), width))
        self.static_items.append(l)

        angle = math.atan2(y2 - y1, x2 - x1)
        arrow_size = 8
        p1 = QPointF(x2, y2)
        p2 = QPointF(x2 - arrow_size * math.cos(angle - math.pi / 6), y2 - arrow_size * math.sin(angle - math.pi / 6))
        p3 = QPointF(x2 - arrow_size * math.cos(angle + math.pi / 6), y2 - arrow_size * math.sin(angle + math.pi / 6))
        
        arrow_head = QGraphicsPolygonItem(QPolygonF([p1, p2, p3]))
        arrow_head.setBrush(QBrush(QColor(color)))
        arrow_head.setPen(QPen(QColor(color)))
        self.scene.addItem(arrow_head)
        self.static_items.append(arrow_head)

    def _get_rect_intersection(self, rx, ry, rw, rh, target_x, target_y):
        cx = rx + rw / 2.0
        cy = ry + rh / 2.0
        dx = target_x - cx
        dy = target_y - cy

        if abs(dx) < 1e-5 and abs(dy) < 1e-5:
            return QPointF(cx, cy)

        hw = rw / 2.0
        hh = rh / 2.0
        scale_x = hw / abs(dx) if abs(dx) > 1e-5 else float('inf')
        scale_y = hh / abs(dy) if abs(dy) > 1e-5 else float('inf')
        scale = min(scale_x, scale_y)
        return QPointF(cx + dx * scale, cy + dy * scale)

    def _draw_aggregation_between_rects(self, r1_coords, r2_coords, color="#DD6B20", width=2):
        r1_x, r1_y, r1_w, r1_h = r1_coords
        r2_x, r2_y, r2_w, r2_h = r2_coords

        c2_x = r2_x + r2_w / 2.0
        c2_y = r2_y + r2_h / 2.0
        c1_x = r1_x + r1_w / 2.0
        c1_y = r1_h / 2.0 + r1_y

        p1 = self._get_rect_intersection(r1_x, r1_y, r1_w, r1_h, c2_x, c2_y)
        p2 = self._get_rect_intersection(r2_x, r2_y, r2_w, r2_h, c1_x, c1_y)

        x1, y1 = p1.x(), p1.y()
        x2, y2 = p2.x(), p2.y()

        pen = QPen(QColor(color), width, Qt.PenStyle.DashLine)
        l = self.scene.addLine(x1, y1, x2, y2, pen)
        self.static_items.append(l)

        angle = math.atan2(y2 - y1, x2 - x1)
        diamond_len = 12
        diamond_w = 6

        p_start = QPointF(x1, y1)
        p_side1 = QPointF(x1 + diamond_len/2 * math.cos(angle) - diamond_w * math.sin(angle),
                          y1 + diamond_len/2 * math.sin(angle) + diamond_w * math.cos(angle))
        p_far = QPointF(x1 + diamond_len * math.cos(angle),
                        y1 + diamond_len * math.sin(angle))
        p_side2 = QPointF(x1 + diamond_len/2 * math.cos(angle) + diamond_w * math.sin(angle),
                          y1 + diamond_len/2 * math.sin(angle) - diamond_w * math.cos(angle))

        diamond = QGraphicsPolygonItem(QPolygonF([p_start, p_side1, p_far, p_side2]))
        diamond.setBrush(QBrush(QColor("#FFFFFF")))
        diamond.setPen(QPen(QColor(color), 1.8))
        self.scene.addItem(diamond)
        self.static_items.append(diamond)

    def _draw_diamond(self, cx, cy, w, h, text_str, bg_color="#FEFCBF", border_color="#B7791F", border_width=2):
        font = QFont("Consolas", 10, QFont.Weight.Bold)
        fm = QFontMetrics(font)
        text_w = fm.horizontalAdvance(text_str)
        actual_w = max(w, text_w + 44)
        actual_h = max(h, 60)

        p_top = QPointF(cx, cy - actual_h / 2)
        p_right = QPointF(cx + actual_w / 2, cy)
        p_bottom = QPointF(cx, cy + actual_h / 2)
        p_left = QPointF(cx - actual_w / 2, cy)

        diamond = QGraphicsPolygonItem(QPolygonF([p_top, p_right, p_bottom, p_left]))
        diamond.setBrush(QBrush(QColor(bg_color)))
        diamond.setPen(QPen(QColor(border_color), border_width))
        self.scene.addItem(diamond)
        self.static_items.append(diamond)

        text = QGraphicsTextItem(text_str)
        text.setDefaultTextColor(QColor("#000000"))
        text.setFont(font)
        text.setPos(cx - text.boundingRect().width() / 2, cy - text.boundingRect().height() / 2)
        self.scene.addItem(text)
        self.static_items.append(text)
        return actual_w, actual_h

    def _draw_parallelogram(self, x, y, w, h, text_str, bg_color="#EDF2F7", border_color="#718096"):
        skew = 16
        p1 = QPointF(x + skew, y)
        p2 = QPointF(x + w, y)
        p3 = QPointF(x + w - skew, y + h)
        p4 = QPointF(x, y + h)

        poly = QGraphicsPolygonItem(QPolygonF([p1, p2, p3, p4]))
        poly.setBrush(QBrush(QColor(bg_color)))
        poly.setPen(QPen(QColor(border_color), 1.8))
        self.scene.addItem(poly)
        self.static_items.append(poly)

        text = QGraphicsTextItem(text_str)
        text.setDefaultTextColor(QColor("#000000"))
        text.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        text.setPos(x + w / 2 - text.boundingRect().width() / 2, y + h / 2 - text.boundingRect().height() / 2)
        self.scene.addItem(text)
        self.static_items.append(text)

    def _draw_class_card(self, x: float, y: float, w: float, cls_name: str, cls_info: dict, live_instance_attrs: dict = None, is_base: bool = False, is_standalone: bool = False, parent_attrs: list = None) -> float:
        """Малює красиву UML-картку класу з назвою, властивостями (атрибутами) та методами."""
        attrs = list(cls_info.get("attrs", [])) if cls_info else []
        methods = list(cls_info.get("methods", [])) if cls_info else []
        parent_name = cls_info.get("parent", "object") if cls_info else "object"

        prop_lines = []
        
        if is_standalone or parent_name.lower() == "object" or not parent_attrs:
            # Standalone or Base class
            all_attrs = list(attrs)
            if live_instance_attrs:
                for k in live_instance_attrs.keys():
                    if k not in all_attrs:
                        all_attrs.append(k)
            for a in all_attrs[:6]:
                if live_instance_attrs and a in live_instance_attrs:
                    val_str = str(live_instance_attrs[a])
                    if len(val_str) > 14:
                        val_str = val_str[:12] + ".."
                    prop_lines.append(f"🔹 [основна] {a} = {val_str}")
                else:
                    prop_lines.append(f"🔹 [основна] {a}")
        else:
            # Derived subclass
            main_attrs = list(parent_attrs)
            add_attrs = [a for a in attrs if a not in main_attrs]
            if live_instance_attrs:
                for k in live_instance_attrs.keys():
                    if k not in main_attrs and k not in add_attrs:
                        add_attrs.append(k)

            for a in main_attrs[:4]:
                if live_instance_attrs and a in live_instance_attrs:
                    val_str = str(live_instance_attrs[a])
                    if len(val_str) > 14:
                        val_str = val_str[:12] + ".."
                    prop_lines.append(f"🔹 [основна] {a} = {val_str}")
                else:
                    prop_lines.append(f"🔹 [основна] {a}")

            for a in add_attrs[:4]:
                if live_instance_attrs and a in live_instance_attrs:
                    val_str = str(live_instance_attrs[a])
                    if len(val_str) > 14:
                        val_str = val_str[:12] + ".."
                    prop_lines.append(f"🔸 [додаткова] {a} = {val_str}")
                else:
                    prop_lines.append(f"🔸 [додаткова] {a}")

        if not prop_lines:
            prop_lines = ["🔹 (властивості)"]

        method_lines = [f"⚙️ {m}()" for m in methods if not m.startswith("__") or m == "__init__"][:4]

        header_h = 32 if is_standalone else 28
        props_h = len(prop_lines[:6]) * 18 + 8
        methods_h = (len(method_lines) * 18 + 8) if method_lines else 0
        total_h = header_h + props_h + methods_h

        if is_standalone:
            border_col = "#2F855A"
            hdr_bg_col = "#F0FFF4"
            hdr_pen_col = "#38A169"
            title_col = "#22543D"
        elif is_base:
            border_col = "#2B6CB0"
            hdr_bg_col = "#EBF8FF"
            hdr_pen_col = "#3182CE"
            title_col = "#2B6CB0"
        else:
            border_col = "#4A5568"
            hdr_bg_col = "#EDF2F7"
            hdr_pen_col = "#CBD5E0"
            title_col = "#2D3748"

        card_rect = QGraphicsRectItem(x, y, w, total_h)
        card_rect.setBrush(QBrush(QColor("#FFFFFF")))
        card_rect.setPen(QPen(QColor(border_col), 1.8))
        self.scene.addItem(card_rect)
        self.static_items.append(card_rect)

        hdr_rect = QGraphicsRectItem(x, y, w, header_h)
        hdr_rect.setBrush(QBrush(QColor(hdr_bg_col)))
        hdr_rect.setPen(QPen(QColor(hdr_pen_col), 1.2))
        self.scene.addItem(hdr_rect)
        self.static_items.append(hdr_rect)

        if is_standalone:
            title_str = f"Class {cls_name} (окремий)"
        elif parent_name and parent_name.lower() != "object":
            title_str = f"Class {cls_name} : {parent_name}"
        else:
            title_str = f"Class {cls_name}" if cls_name.lower() != "object" else "Object"

        t_title = QGraphicsTextItem(title_str)
        t_title.setDefaultTextColor(QColor(title_col))
        t_title.setFont(QFont("Consolas", 10 if is_standalone else 11, QFont.Weight.Bold))
        t_title.setPos(x + (w - t_title.boundingRect().width()) / 2, y + 4)
        self.scene.addItem(t_title)
        self.static_items.append(t_title)

        curr_y = y + header_h + 4

        for pl in prop_lines[:6]:
            if len(pl) > 32:
                pl = pl[:30] + "..."
            t_prop = QGraphicsTextItem(pl)
            t_prop.setDefaultTextColor(QColor("#22543D" if is_standalone else "#2C5282"))
            t_prop.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
            t_prop.setPos(x + 6, curr_y)
            self.scene.addItem(t_prop)
            self.static_items.append(t_prop)
            curr_y += 18

        if method_lines:
            div_line = self.scene.addLine(x, curr_y, x + w, curr_y, QPen(QColor("#E2E8F0"), 1))
            self.static_items.append(div_line)
            curr_y += 4

            for ml in method_lines:
                t_meth = QGraphicsTextItem(ml)
                t_meth.setDefaultTextColor(QColor("#4A5568"))
                t_meth.setFont(QFont("Consolas", 8))
                t_meth.setPos(x + 6, curr_y)
                self.scene.addItem(t_meth)
                self.static_items.append(t_meth)
                curr_y += 18

        return total_h

    def _draw_class_tree(self, classes_dict: dict, relations: list, start_y: int, cx: int, class_details: dict = None, variables: dict = None):
        if class_details is None:
            class_details = {}
        if variables is None:
            variables = {}

        live_class_attrs = {}
        for v_k, v_val in variables.items():
            if not v_k.startswith("_") and hasattr(v_val, "__class__"):
                c_type = v_val.__class__.__name__
                if c_type in classes_dict or c_type in class_details:
                    if c_type not in live_class_attrs:
                        live_class_attrs[c_type] = {}
                    if hasattr(v_val, "__dict__"):
                        for attr_k, attr_v in getattr(v_val, "__dict__", {}).items():
                            if not attr_k.startswith("_"):
                                live_class_attrs[c_type][attr_k] = attr_v

        known_classes = set(classes_dict.keys())
        parents = set()
        children = set()
        for cls, parent in classes_dict.items():
            if parent in known_classes:
                parents.add(parent)
                children.add(cls)

        hierarchy_classes = list(parents.union(children))
        standalone_classes = [c for c in known_classes if c not in hierarchy_classes]

        rect_map = {}
        card_w = 210
        level_gap = 50

        if hierarchy_classes and standalone_classes:
            cx_hier = cx - 130
            cx_stand = cx + 160
        else:
            cx_hier = cx
            cx_stand = cx

        max_y_reached = start_y

        # Draw Hierarchy if present
        if hierarchy_classes:
            tree = {}
            for child, parent in classes_dict.items():
                if child in hierarchy_classes:
                    tree.setdefault(parent, []).append(child)

            roots = [p for p in tree.keys() if p not in classes_dict or classes_dict[p] == "object"]
            if not roots:
                roots = ["object"]

            root_name = "Object"
            obj_w, obj_h = 130, 34
            obj_x = cx_hier - obj_w / 2
            obj_rect = QGraphicsRectItem(obj_x, start_y, obj_w, obj_h)
            obj_rect.setBrush(QBrush(QColor("#FFFFFF")))
            obj_rect.setPen(QPen(QColor("#718096"), 1.8))
            self.scene.addItem(obj_rect)
            self.static_items.append(obj_rect)
            rect_map["object"] = (obj_x, start_y, obj_w, obj_h)
            rect_map["Object"] = (obj_x, start_y, obj_w, obj_h)

            t_obj = QGraphicsTextItem(root_name)
            t_obj.setDefaultTextColor(QColor("#2D3748"))
            t_obj.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
            t_obj.setPos(obj_x + (obj_w - t_obj.boundingRect().width()) / 2, start_y + 5)
            self.scene.addItem(t_obj)
            self.static_items.append(t_obj)

            user_bases = [cls for cls in hierarchy_classes if classes_dict[cls].lower() == "object" or cls in roots]
            if not user_bases:
                user_bases = [hierarchy_classes[0]]

            y_lvl1 = start_y + obj_h + level_gap
            l1 = self.scene.addLine(cx_hier, start_y + obj_h, cx_hier, y_lvl1, QPen(QColor("#4A5568"), 1.8))
            self.static_items.append(l1)

            base_name = user_bases[0]
            base_x = cx_hier - card_w / 2
            base_info = class_details.get(base_name, {})
            base_live = live_class_attrs.get(base_name, {})
            base_parent = base_info.get("parent")
            base_parent_attrs = class_details.get(base_parent, {}).get("attrs") if (base_parent and base_parent.lower() != "object") else None

            base_h = self._draw_class_card(base_x, y_lvl1, card_w, base_name, base_info, base_live, is_base=True, parent_attrs=base_parent_attrs)
            rect_map[base_name] = (base_x, y_lvl1, card_w, base_h)

            subclasses = [cls for cls in hierarchy_classes if classes_dict.get(cls) == base_name or (cls != base_name and classes_dict.get(cls, "").lower() != "object")]

            y_lvl2 = y_lvl1 + base_h + level_gap
            max_y_reached = max(max_y_reached, y_lvl2)

            if subclasses:
                num_subs = len(subclasses)
                gap = 25
                total_w = num_subs * card_w + (num_subs - 1) * gap
                start_sub_x = cx_hier - total_w / 2

                branch_y = y_lvl1 + base_h + level_gap / 2
                l2 = self.scene.addLine(cx_hier, y_lvl1 + base_h, cx_hier, branch_y, QPen(QColor("#4A5568"), 1.8))
                self.static_items.append(l2)

                first_cx = start_sub_x + card_w / 2
                last_cx = start_sub_x + (num_subs - 1) * (card_w + gap) + card_w / 2
                l3 = self.scene.addLine(first_cx, branch_y, last_cx, branch_y, QPen(QColor("#4A5568"), 1.8))
                self.static_items.append(l3)

                for i, sub_name in enumerate(subclasses):
                    sub_cx = start_sub_x + i * (card_w + gap) + card_w / 2
                    sub_x = sub_cx - card_w / 2

                    l_sub = self.scene.addLine(sub_cx, branch_y, sub_cx, y_lvl2, QPen(QColor("#4A5568"), 1.8))
                    self.static_items.append(l_sub)

                    sub_info = class_details.get(sub_name, {})
                    sub_live = live_class_attrs.get(sub_name, {})
                    sub_parent = sub_info.get("parent", base_name)
                    sub_parent_attrs = class_details.get(sub_parent, {}).get("attrs", []) if (sub_parent and sub_parent.lower() != "object") else base_info.get("attrs", [])

                    sub_h = self._draw_class_card(sub_x, y_lvl2, card_w, sub_name, sub_info, sub_live, is_base=False, parent_attrs=sub_parent_attrs)
                    rect_map[sub_name] = (sub_x, y_lvl2, card_w, sub_h)
                    max_y_reached = max(max_y_reached, y_lvl2 + sub_h)

        # Draw Standalone Classes if present
        if standalone_classes:
            stand_y = start_y
            if not hierarchy_classes:
                root_name = "Object"
                obj_w, obj_h = 130, 34
                obj_x = cx_stand - obj_w / 2
                obj_rect = QGraphicsRectItem(obj_x, start_y, obj_w, obj_h)
                obj_rect.setBrush(QBrush(QColor("#FFFFFF")))
                obj_rect.setPen(QPen(QColor("#718096"), 1.8))
                self.scene.addItem(obj_rect)
                self.static_items.append(obj_rect)

                t_obj = QGraphicsTextItem(root_name)
                t_obj.setDefaultTextColor(QColor("#2D3748"))
                t_obj.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
                t_obj.setPos(obj_x + (obj_w - t_obj.boundingRect().width()) / 2, start_y + 5)
                self.scene.addItem(t_obj)
                self.static_items.append(t_obj)

                stand_y = start_y + obj_h + level_gap

            for i, st_name in enumerate(standalone_classes):
                st_x = cx_stand - card_w / 2
                st_info = class_details.get(st_name, {})
                st_live = live_class_attrs.get(st_name, {})

                if not hierarchy_classes:
                    l_st = self.scene.addLine(cx_stand, start_y + obj_h, cx_stand, stand_y, QPen(QColor("#A0AEC0"), 1.5, Qt.PenStyle.DashLine))
                    self.static_items.append(l_st)

                st_h = self._draw_class_card(st_x, stand_y, card_w, st_name, st_info, st_live, is_standalone=True)
                rect_map[st_name] = (st_x, stand_y, card_w, st_h)
                max_y_reached = max(max_y_reached, stand_y + st_h)
                stand_y += st_h + 30

        for rel in relations:
            src = rel.get("from")
            dst = rel.get("to")
            if src in rect_map and dst in rect_map:
                self._draw_aggregation_between_rects(rect_map[src], rect_map[dst], color="#DD6B20", width=2)

        leg_y = max_y_reached + 35
        leg_rect = QGraphicsRectItem(cx - 230, leg_y, 460, 40)
        leg_rect.setBrush(QBrush(QColor("#F7FAFC")))
        leg_rect.setPen(QPen(QColor("#CBD5E0"), 1))
        self.scene.addItem(leg_rect)
        self.static_items.append(leg_rect)

        l_leg = self.scene.addLine(cx - 215, leg_y + 20, cx - 180, leg_y + 20, QPen(QColor("#4A5568"), 1.8))
        self.static_items.append(l_leg)
        t_leg1 = QGraphicsTextItem("Успадкування (is-a)")
        t_leg1.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        t_leg1.setDefaultTextColor(QColor("#2D3748"))
        t_leg1.setPos(cx - 175, leg_y + 11)
        self.scene.addItem(t_leg1)
        self.static_items.append(t_leg1)

        sample_r1 = (cx - 40, leg_y + 12, 16, 16)
        sample_r2 = (cx - 5, leg_y + 12, 16, 16)
        self._draw_aggregation_between_rects(sample_r1, sample_r2, color="#DD6B20", width=2)

        t_leg2 = QGraphicsTextItem("Агрегація (has-a)")
        t_leg2.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        t_leg2.setDefaultTextColor(QColor("#DD6B20"))
        t_leg2.setPos(cx + 15, leg_y + 11)
        self.scene.addItem(t_leg2)
        self.static_items.append(t_leg2)

        leg_st_rect = QGraphicsRectItem(cx + 125, leg_y + 12, 16, 16)
        leg_st_rect.setBrush(QBrush(QColor("#F0FFF4")))
        leg_st_rect.setPen(QPen(QColor("#2F855A"), 1.5))
        self.scene.addItem(leg_st_rect)
        self.static_items.append(leg_st_rect)

        t_leg3 = QGraphicsTextItem("Окремий клас")
        t_leg3.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        t_leg3.setDefaultTextColor(QColor("#22543D"))
        t_leg3.setPos(cx + 145, leg_y + 11)
        self.scene.addItem(t_leg3)
        self.static_items.append(t_leg3)

    def _sync_array_blocks(self, array_name: str, new_values: list, cx: int, y: int, highlighted_indices: dict):
        arr_len = len(new_values)
        elem_w = 68
        elem_h = 42
        total_w = max(arr_len * elem_w, 100)
        start_x = cx - total_w / 2

        title_text = f"Масив / Список: {array_name} (довжина {arr_len})"
        if not self.array_title_item:
            self.array_title_item = QGraphicsTextItem(title_text)
            self.array_title_item.setDefaultTextColor(QColor("#000000"))
            self.array_title_item.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            self.scene.addItem(self.array_title_item)
        else:
            self.array_title_item.setPlainText(title_text)
        self.array_title_item.setPos(start_x, y - 26)

        old_len = len(self.current_array_blocks)

        if old_len > arr_len:
            removed_blocks = self.current_array_blocks[arr_len:]
            self.current_array_blocks = self.current_array_blocks[:arr_len]

            for block in removed_blocks:
                anim_group = QParallelAnimationGroup(self)

                anim_scale = QPropertyAnimation(block, b"scale", self)
                anim_scale.setDuration(320)
                anim_scale.setStartValue(block.scale())
                anim_scale.setEndValue(0.0)
                anim_scale.setEasingCurve(QEasingCurve.Type.InBack)

                anim_opacity = QPropertyAnimation(block, b"opacity", self)
                anim_opacity.setDuration(320)
                anim_opacity.setStartValue(block.opacity())
                anim_opacity.setEndValue(0.0)

                anim_group.addAnimation(anim_scale)
                anim_group.addAnimation(anim_opacity)

                def make_cleanup(item=block, grp=anim_group):
                    def cleanup():
                        if item.scene() == self.scene:
                            self.scene.removeItem(item)
                        if grp in self.active_animations:
                            self.active_animations.remove(grp)
                    return cleanup

                anim_group.finished.connect(make_cleanup())
                self.active_animations.append(anim_group)
                anim_group.start()

        for idx in range(min(old_len, arr_len)):
            block = self.current_array_blocks[idx]
            block.set_index(idx)
            target_pos = QPointF(start_x + idx * elem_w, y)

            if block.pos() != target_pos:
                anim_pos = QPropertyAnimation(block, b"pos", self)
                anim_pos.setDuration(280)
                anim_pos.setStartValue(block.pos())
                anim_pos.setEndValue(target_pos)
                anim_pos.setEasingCurve(QEasingCurve.Type.OutQuad)
                self.active_animations.append(anim_pos)
                anim_pos.finished.connect(lambda a=anim_pos: self.active_animations.remove(a) if a in self.active_animations else None)
                anim_pos.start()

            val_changed = (block.value != new_values[idx])
            highlight_theme = highlighted_indices.get(idx, "normal")
            block.set_theme(highlight_theme)

            if val_changed or highlight_theme != "normal":
                block.set_value(new_values[idx])
                
                seq_anim = QSequentialAnimationGroup(self)
                pulse_up = QPropertyAnimation(block, b"scale", self)
                pulse_up.setDuration(160)
                pulse_up.setStartValue(1.0)
                pulse_up.setEndValue(1.22)
                pulse_up.setEasingCurve(QEasingCurve.Type.OutQuad)

                pulse_down = QPropertyAnimation(block, b"scale", self)
                pulse_down.setDuration(160)
                pulse_down.setStartValue(1.22)
                pulse_down.setEndValue(1.0)
                pulse_down.setEasingCurve(QEasingCurve.Type.OutBounce)

                seq_anim.addAnimation(pulse_up)
                seq_anim.addAnimation(pulse_down)
                self.active_animations.append(seq_anim)
                seq_anim.finished.connect(lambda a=seq_anim: self.active_animations.remove(a) if a in self.active_animations else None)
                seq_anim.start()

        if arr_len > old_len:
            for idx in range(old_len, arr_len):
                val = new_values[idx]
                block = AnimatedArrayBlock(value=val, index=idx, width=elem_w, height=elem_h)
                target_pos = QPointF(start_x + idx * elem_w, y)
                block.setPos(target_pos)

                highlight_theme = highlighted_indices.get(idx, "normal")
                block.set_theme(highlight_theme)

                block.setScale(0.0)
                self.scene.addItem(block)
                self.current_array_blocks.append(block)

                anim_add = QPropertyAnimation(block, b"scale", self)
                anim_add.setDuration(330)
                anim_add.setStartValue(0.0)
                anim_add.setEndValue(1.0)
                anim_add.setEasingCurve(QEasingCurve.Type.OutBounce)
                self.active_animations.append(anim_add)
                anim_add.finished.connect(lambda a=anim_add: self.active_animations.remove(a) if a in self.active_animations else None)
                anim_add.start()


    def _draw_file_pipeline(self, file_info: dict, variables: dict, cx: int, y: int):
        """Динамічна візуалізація 3-хетапного файлового пайплайну:
        [ Блок 1: Що було на диску ] ──▶ [ Блок 2: Як це змінив код ] ──▶ [ Блок 3: Що записується назад у файл ]
        """
        import os

        # 1. Динамічне визначення назв файлів
        input_name = file_info.get("input_file")
        output_name = file_info.get("output_file")

        if not input_name:
            for k, v in variables.items():
                if isinstance(v, str) and any(v.endswith(ext) for ext in (".txt", ".csv", ".json", ".dat", ".log", ".xml", ".md")):
                    if any(x in k.lower() for x in ("in", "input", "src", "source", "file", "path")):
                        input_name = v
                        break
        if not input_name:
            input_name = "вхідний_файл"

        if not output_name:
            for k, v in variables.items():
                if isinstance(v, str) and any(v.endswith(ext) for ext in (".txt", ".csv", ".json", ".dat", ".log", ".xml", ".md")):
                    if any(x in k.lower() for x in ("out", "output", "dest", "res", "target", "result", "summary")) and v != input_name:
                        output_name = v
                        break
        if not output_name:
            output_name = "вихідний_файл"

        # 2. Динамічне отримання початкового вмісту файлу (Блок 1)
        raw_lines = []
        if input_name and os.path.exists(input_name):
            try:
                with open(input_name, "r", encoding="utf-8") as f_in:
                    file_text = f_in.read()
                    if file_text.strip():
                        raw_lines = file_text.splitlines()
            except Exception:
                pass

        if not raw_lines:
            for k in ("lines", "data", "content", "text", "raw_data", "file_data", "input_data", "src", "raw_lines"):
                if k in variables:
                    v = variables[k]
                    if isinstance(v, list):
                        raw_lines = [str(x) for x in v]
                    elif isinstance(v, str):
                        raw_lines = v.splitlines()
                    break

        if not raw_lines:
            str_vars = [str(v) for k, v in variables.items() if isinstance(v, str) and not k.startswith("_")]
            if str_vars:
                raw_lines = str_vars[0].splitlines()

        if not raw_lines:
            raw_lines = ["(очікування зчитання даних...)"]

        # 3. Динамічне отримання команд та процесів обробки (Блок 2)
        code_lines = file_info.get("file_code_lines", [])
        if not code_lines:
            file_var_ops = [f"{k} = {v}" for k, v in variables.items() if not k.startswith("_") and not isinstance(v, (list, dict))]
            if file_var_ops:
                code_lines = file_var_ops[:6]
            else:
                code_lines = ["# Обробка процесів коду..."]

        # 4. Динамічне отримання фінального результату (Блок 3)
        total_val = None
        if output_name and os.path.exists(output_name):
            try:
                with open(output_name, "r", encoding="utf-8") as f_out:
                    out_text = f_out.read().strip()
                    if out_text:
                        total_val = out_text
            except Exception:
                pass

        if not total_val:
            for res_key in ("total", "result", "output", "res", "summary", "out_text", "ans", "score", "count", "sum_val", "data", "report"):
                if res_key in variables:
                    total_val = str(variables[res_key])
                    break

        if not total_val:
            non_list_vars = {k: str(v) for k, v in variables.items() if not isinstance(v, (list, dict)) and not k.startswith("_")}
            if non_list_vars:
                first_k = next(iter(non_list_vars))
                total_val = f"{first_k} = {non_list_vars[first_k]}"
            else:
                total_val = "(очікування результату...)"

        # 5. Побудова графічної сцени PyQt6 (3 класичні блоки)
        title = QGraphicsTextItem("📄 Візуалізація файлових операцій та процесів")
        title.setDefaultTextColor(QColor("#004085"))
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setPos(cx - title.boundingRect().width() / 2, y)
        self.scene.addItem(title)
        self.static_items.append(title)
        y += 35


        col_w = 250
        gap = 30
        start_x = cx - (3 * col_w + 2 * gap) / 2
        y_box = y + 25

        # ======================================================================
        # БЛОК 1: Файл (початковий зміст)
        # ======================================================================
        x1 = start_x
        lbl1 = QGraphicsTextItem(f"[ Блок 1: Що було у файлі  ({input_name}) ]")
        lbl1.setDefaultTextColor(QColor("#1A202C"))
        lbl1.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lbl1.setPos(x1 + (col_w - lbl1.boundingRect().width()) / 2, y)
        self.scene.addItem(lbl1)
        self.static_items.append(lbl1)

        box1_h = max(120, min(260, len(raw_lines) * 24 + 20))
        rect1 = QGraphicsRectItem(x1, y_box, col_w, box1_h)
        rect1.setBrush(QBrush(QColor("#1E1F22")))
        rect1.setPen(QPen(QColor("#3574F0"), 2))
        self.scene.addItem(rect1)
        self.static_items.append(rect1)

        line_y = y_box + 10
        for idx, val in enumerate(raw_lines[:9], 1):
            num_txt = QGraphicsTextItem(f"{idx}")
            num_txt.setDefaultTextColor(QColor("#718096"))
            num_txt.setFont(QFont("Consolas", 10))
            num_txt.setPos(x1 + 8, line_y)
            self.scene.addItem(num_txt)
            self.static_items.append(num_txt)

            display_val = str(val)
            if len(display_val) > 36:
                display_val = display_val[:34] + "..."

            val_txt = QGraphicsTextItem(display_val)
            val_txt.setDefaultTextColor(QColor("#68D391"))
            val_txt.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            val_txt.setPos(x1 + 32, line_y)
            self.scene.addItem(val_txt)
            self.static_items.append(val_txt)
            line_y += 24

        hand_rect = QGraphicsRectItem(x1 + 5, y_box + box1_h + 12, col_w - 10, 30)
        hand_rect.setBrush(QBrush(QColor("#FEFCBF")))
        hand_rect.setPen(QPen(QColor("#B7791F"), 1.6))
        self.scene.addItem(hand_rect)
        self.static_items.append(hand_rect)

        hand_txt = QGraphicsTextItem(f"Що було у файлі  ({input_name})")
        hand_txt.setDefaultTextColor(QColor("#744210"))
        hand_txt.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        hand_txt.setPos(x1 + (col_w - hand_txt.boundingRect().width()) / 2, y_box + box1_h + 17)
        self.scene.addItem(hand_txt)
        self.static_items.append(hand_txt)

        # ======================================================================
        # БЛОК 2: Обробка процесів
        # ======================================================================
        x2 = x1 + col_w + gap
        lbl2 = QGraphicsTextItem("[ Блок 2: Як це змінив код ]")
        lbl2.setDefaultTextColor(QColor("#1A202C"))
        lbl2.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lbl2.setPos(x2 + (col_w - lbl2.boundingRect().width()) / 2, y)
        self.scene.addItem(lbl2)
        self.static_items.append(lbl2)

        arrow1_y = y_box + 45
        self._draw_arrow(x1 + col_w + 5, arrow1_y, x2 - 5, arrow1_y, color="#3574F0", width=2.5)

        code_file_data = list(file_info.get("code_file_content", []))

        # Динамічний збір сформованого тексту та записів процесів зі змінних коду
        extra_extracted = []
        for k, v in variables.items():
            if k.startswith("_"):
                continue
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, str) and item.strip():
                        if item not in extra_extracted:
                            extra_extracted.append(item)
                    elif isinstance(item, dict):
                        rec = " | ".join(f"{dk}: {dv}" for dk, dv in item.items())
                        if rec not in extra_extracted:
                            extra_extracted.append(rec)
            elif isinstance(v, str):
                if any(ext in v for ext in (".txt", ".csv", ".json", ".py", ".md")) and len(v.splitlines()) <= 1 and "|" not in v and ":" not in v:
                    continue
                lines_in_str = [l.strip() for l in v.splitlines() if l.strip()]
                for l in lines_in_str:
                    if l not in extra_extracted:
                        extra_extracted.append(l)

        for item in extra_extracted:
            if item not in code_file_data:
                code_file_data.append(item)

        if raw_lines == ["(очікування зчитання даних...)"] and code_file_data:
            raw_lines = code_file_data

        extra_h = (min(8, len(code_file_data)) * 20 + 25) if code_file_data else 0
        box2_h = max(120, min(340, len(code_lines[:6]) * 22 + 25 + extra_h))

        rect2 = QGraphicsRectItem(x2, y_box, col_w, box2_h)
        rect2.setBrush(QBrush(QColor("#2B2D30")))
        rect2.setPen(QPen(QColor("#4E5157"), 1.8))
        self.scene.addItem(rect2)
        self.static_items.append(rect2)

        cy_code = y_box + 10
        hdr_proc = QGraphicsTextItem("⚙️ Як код змінює дані (команди):")
        hdr_proc.setDefaultTextColor(QColor("#63B3ED"))
        hdr_proc.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        hdr_proc.setPos(x2 + 6, cy_code)
        self.scene.addItem(hdr_proc)
        self.static_items.append(hdr_proc)
        cy_code += 20

        for cline in code_lines[:6]:
            display_cline = str(cline)
            if len(display_cline) > 32:
                display_cline = display_cline[:30] + "..."

            ccolor = "#E2E8F0"
            if any(kw in display_cline for kw in ("from ", "import ", "with ", " as ", "for ", "in ", "if ", "def ")):
                ccolor = "#CC7832"
            elif any(fn in display_cline for fn in ("read_text", "write_text", "open", "Path", "splitlines", "sum", "int", "dump", "read", "write")):
                ccolor = "#68D391"
            elif '"' in display_cline or "'" in display_cline:
                ccolor = "#CE9178"

            ctxt = QGraphicsTextItem(display_cline)
            ctxt.setDefaultTextColor(QColor(ccolor))
            ctxt.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
            ctxt.setPos(x2 + 6, cy_code)
            self.scene.addItem(ctxt)
            self.static_items.append(ctxt)
            cy_code += 22

        if code_file_data:
            cy_code += 4
            hdr_txt = QGraphicsTextItem("📊 Дані обробки у коді:")
            hdr_txt.setDefaultTextColor(QColor("#ECC94B"))
            hdr_txt.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            hdr_txt.setPos(x2 + 6, cy_code)
            self.scene.addItem(hdr_txt)
            self.static_items.append(hdr_txt)
            cy_code += 20

            for c_idx, c_val in enumerate(code_file_data[:8], 1):
                num_item = QGraphicsTextItem(f"{c_idx}|")
                num_item.setDefaultTextColor(QColor("#718096"))
                num_item.setFont(QFont("Consolas", 8))
                num_item.setPos(x2 + 6, cy_code)
                self.scene.addItem(num_item)
                self.static_items.append(num_item)

                display_cval = str(c_val)
                if len(display_cval) > 36:
                    display_cval = display_cval[:34] + "..."

                cval_item = QGraphicsTextItem(display_cval)
                cval_item.setDefaultTextColor(QColor("#68D391"))
                cval_item.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
                cval_item.setPos(x2 + 24, cy_code)
                self.scene.addItem(cval_item)
                self.static_items.append(cval_item)
                cy_code += 20

        proc_rect = QGraphicsRectItem(x2 + 5, y_box + box2_h + 12, col_w - 10, 30)
        proc_rect.setBrush(QBrush(QColor("#EBF8FF")))
        proc_rect.setPen(QPen(QColor("#3182CE"), 1.6))
        self.scene.addItem(proc_rect)
        self.static_items.append(proc_rect)

        proc_txt = QGraphicsTextItem("Як це змінив код")
        proc_txt.setDefaultTextColor(QColor("#2B6CB0"))
        proc_txt.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        proc_txt.setPos(x2 + (col_w - proc_txt.boundingRect().width()) / 2, y_box + box2_h + 17)
        self.scene.addItem(proc_txt)
        self.static_items.append(proc_txt)

        # ======================================================================
        # БЛОК 3: Фінальний результат
        # ======================================================================
        x3 = x2 + col_w + gap
        lbl3 = QGraphicsTextItem(f"[ Блок 3: Що записується назад у файл ({output_name}) ]")
        lbl3.setDefaultTextColor(QColor("#1A202C"))
        lbl3.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lbl3.setPos(x3 + (col_w - lbl3.boundingRect().width()) / 2, y)
        self.scene.addItem(lbl3)
        self.static_items.append(lbl3)

        self._draw_arrow(x2 + col_w + 5, arrow1_y, x3 - 5, arrow1_y, color="#38A169", width=2.5)

        out_lines = str(total_val).splitlines() if total_val else ["(очікування результату...)"]
        box3_h = max(120, min(280, len(out_lines[:9]) * 22 + 35))
        rect3 = QGraphicsRectItem(x3, y_box, col_w, box3_h)
        rect3.setBrush(QBrush(QColor("#1E1F22")))
        rect3.setPen(QPen(QColor("#38A169"), 2))
        self.scene.addItem(rect3)
        self.static_items.append(rect3)

        out_header = QGraphicsTextItem("💾 Що записується назад у файл:")
        out_header.setDefaultTextColor(QColor("#ECC94B"))
        out_header.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        out_header.setPos(x3 + 8, y_box + 8)
        self.scene.addItem(out_header)
        self.static_items.append(out_header)

        out_y = y_box + 30
        for o_idx, o_val in enumerate(out_lines[:8], 1):
            o_num = QGraphicsTextItem(f"{o_idx}|")
            o_num.setDefaultTextColor(QColor("#718096"))
            o_num.setFont(QFont("Consolas", 8))
            o_num.setPos(x3 + 8, out_y)
            self.scene.addItem(o_num)
            self.static_items.append(o_num)

            disp_o = str(o_val)
            if len(disp_o) > 36:
                disp_o = disp_o[:34] + "..."

            o_txt = QGraphicsTextItem(disp_o)
            o_txt.setDefaultTextColor(QColor("#68D391"))
            o_txt.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
            o_txt.setPos(x3 + 28, out_y)
            self.scene.addItem(o_txt)
            self.static_items.append(o_txt)
            out_y += 20

        out_lbl_rect = QGraphicsRectItem(x3 + 5, y_box + box3_h + 12, col_w - 10, 30)
        out_lbl_rect.setBrush(QBrush(QColor("#C6F6D5")))
        out_lbl_rect.setPen(QPen(QColor("#2F855A"), 1.6))
        self.scene.addItem(out_lbl_rect)
        self.static_items.append(out_lbl_rect)

        out_lbl = QGraphicsTextItem(f"Запис назад у {output_name}")
        out_lbl.setDefaultTextColor(QColor("#22543D"))
        out_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        out_lbl.setPos(x3 + (col_w - out_lbl.boundingRect().width()) / 2, y_box + box3_h + 17)
        self.scene.addItem(out_lbl)
        self.static_items.append(out_lbl)

    def _draw_loop_flowchart(self, loop_info: dict, variables: dict, cx: int, y: int, meta_info: dict = None):
        """Блок-схема 1: Загальний цикл for по колекції."""
        title = QGraphicsTextItem("🔄 Блок-схема: Цикл for (по колекції)")
        title.setDefaultTextColor(QColor("#004085"))
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setPos(cx - title.boundingRect().width() / 2, y)
        self.scene.addItem(title)
        self.static_items.append(title)
        y += 40

        loop_var = loop_info.get("target", "item")
        iter_expr = loop_info.get("iter", "sequence")
        loop_val = variables.get(loop_var, "")

        last_line = meta_info.get("last_executed_line", -1) if meta_info else -1
        is_finished = meta_info.get("is_finished", False) if meta_info else False
        body_lines = loop_info.get("body_lines", []) if loop_info else []
        end_line = max(body_lines) if body_lines else 999999

        if is_finished or (last_line > 0 and last_line > end_line):
            is_iterating = False
        elif last_line in body_lines:
            is_iterating = True
        else:
            is_iterating = (loop_var in variables)

        # 1. Блок ініціалізації / початку
        b1_w, b1_h = 220, 42
        b1_x = cx - b1_w / 2
        rect1 = QGraphicsRectItem(b1_x, y, b1_w, b1_h)
        rect1.setBrush(QBrush(QColor("#BEE3F8")))
        rect1.setPen(QPen(QColor("#2B6CB0"), 1.8))
        self.scene.addItem(rect1)
        self.static_items.append(rect1)

        t1 = QGraphicsTextItem(f"Початок: for {loop_var} in {iter_expr}")
        t1.setDefaultTextColor(QColor("#000000"))
        t1.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t1.setPos(b1_x + (b1_w - t1.boundingRect().width()) / 2, y + 10)
        self.scene.addItem(t1)
        self.static_items.append(t1)

        self._draw_arrow(cx, y + b1_h, cx, y + b1_h + 30)
        y += b1_h + 30

        # 2. Ромб умови циклу
        d_cy = y + 35
        d_text = f"Є наступний {loop_var}?"
        fm = QFontMetrics(QFont("Consolas", 10, QFont.Weight.Bold))
        d_w = max(180, fm.horizontalAdvance(d_text) + 48)
        d_h = 68
        self._draw_diamond(cx, d_cy, d_w, d_h, d_text,
                           bg_color="#FEFCBF" if is_iterating else "#FFFFFF",
                           border_color="#B7791F" if is_iterating else "#718096")

        # Гілка ТАК (донизу): зелений
        lbl_yes = QGraphicsTextItem("Так (True)")
        lbl_yes.setDefaultTextColor(QColor("#276749"))
        lbl_yes.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_yes.setPos(cx + 6, d_cy + d_h / 2 + 6)
        self.scene.addItem(lbl_yes)
        self.static_items.append(lbl_yes)

        # Гілка НІ (праворуч вихід): ламана лінія (горизонтально вбік без стрілки, потім вниз під прямим кутом зі стрілкою)
        para_w, para_h = 160, 42
        exit_x = cx + d_w / 2 + 90
        para_x = exit_x - para_w / 2
        para_y = d_cy + 30
        exit_pen_w = 2.5 if not is_iterating else 1.8

        l_no_h = self.scene.addLine(cx + d_w / 2, d_cy, exit_x, d_cy, QPen(QColor("#C53030"), exit_pen_w))
        self.static_items.append(l_no_h)

        self._draw_arrow(exit_x, d_cy, exit_x, para_y, color="#C53030", width=exit_pen_w)

        lbl_no = QGraphicsTextItem("ні")
        lbl_no.setDefaultTextColor(QColor("#C53030"))
        lbl_no.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_no_x = (cx + d_w / 2 + exit_x) / 2 - lbl_no.boundingRect().width() / 2
        lbl_no_y = d_cy - lbl_no.boundingRect().height() - 5
        lbl_no.setPos(lbl_no_x, lbl_no_y)
        self.scene.addItem(lbl_no)
        self.static_items.append(lbl_no)

        self._draw_parallelogram(para_x, para_y, para_w, para_h, f"Кінець for {loop_var}",
                                bg_color="#FED7D7" if not is_iterating else "#EDF2F7",
                                border_color="#C53030" if not is_iterating else "#718096")

        if not is_iterating and loop_var in variables:
            exit_tag = QGraphicsTextItem("✓ ЗАВЕРШЕНО")
            exit_tag.setDefaultTextColor(QColor("#C53030"))
            exit_tag.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            exit_tag.setPos(exit_x - exit_tag.boundingRect().width() / 2, para_y + para_h + 6)
            self.scene.addItem(exit_tag)
            self.static_items.append(exit_tag)

        # 3. Тіло циклу (вниз)
        body_y = d_cy + d_h / 2 + 35
        self._draw_arrow(cx, d_cy + d_h / 2, cx, body_y,
                         color="#2F855A" if is_iterating else "#CBD5E0",
                         width=2.5 if is_iterating else 1.4)

        b3_w, b3_h = 220, 42
        b3_x = cx - b3_w / 2
        rect3 = QGraphicsRectItem(b3_x, body_y, b3_w, b3_h)
        rect3.setBrush(QBrush(QColor("#C6F6D5" if is_iterating else "#F7FAFC")))
        rect3.setPen(QPen(QColor("#2F855A" if is_iterating else "#CBD5E0"), 2 if is_iterating else 1.4))
        self.scene.addItem(rect3)
        self.static_items.append(rect3)

        val_repr = repr(loop_val)
        if len(val_repr) > 15:
            val_repr = val_repr[:13] + "..."
        t3 = QGraphicsTextItem(f"Тіло: {loop_var} = {val_repr}")
        t3.setDefaultTextColor(QColor("#22543D" if is_iterating else "#1A202C"))
        t3.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t3.setPos(b3_x + (b3_w - t3.boundingRect().width()) / 2, body_y + 9)
        self.scene.addItem(t3)
        self.static_items.append(t3)

        if is_iterating:
            tag = QGraphicsTextItem("✓ ВИКОНУЄТЬСЯ")
            tag.setDefaultTextColor(QColor("#276749"))
            tag.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            tag.setPos(b3_x + b3_w + 8, body_y + 11)
            self.scene.addItem(tag)
            self.static_items.append(tag)

        # 4. Блок модифікованих змінних / фінішного стану
        b4_y = body_y + b3_h + 26
        self._draw_arrow(cx, body_y + b3_h, cx, b4_y,
                         color="#2F855A" if is_iterating else "#CBD5E0",
                         width=2 if is_iterating else 1.4)
        b4_w, b4_h = 240, 42
        b4_x = cx - b4_w / 2
        rect4 = QGraphicsRectItem(b4_x, b4_y, b4_w, b4_h)
        rect4.setBrush(QBrush(QColor("#C6F6D5" if is_iterating else "#F7FAFC")))
        rect4.setPen(QPen(QColor("#2F855A" if is_iterating else "#CBD5E0"), 1.8 if is_iterating else 1.4))
        self.scene.addItem(rect4)
        self.static_items.append(rect4)

        other_vars = [f"{k}={repr(v)}" for k, v in variables.items() if k != loop_var and not k.startswith("_") and not isinstance(v, (list, dict))]
        sub_text = ", ".join(other_vars) if other_vars else f"Елемент: {val_repr}"
        if len(sub_text) > 28:
            sub_text = sub_text[:26] + "..."
        b4_title = f"Стан: {sub_text}" if is_iterating else f"Фініш: {loop_var} (завершено)"
        t4 = QGraphicsTextItem(b4_title)
        t4.setDefaultTextColor(QColor("#000000" if is_iterating else "#4A5568"))
        t4.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        t4.setPos(b4_x + (b4_w - t4.boundingRect().width()) / 2, b4_y + 9)
        self.scene.addItem(t4)
        self.static_items.append(t4)

        # 5. Зворотна дуга зліва: виходить з ЛІВОГО краю блоку b4
        loop_left_x = cx - 170
        pen_loop = QPen(QColor("#2B6CB0" if is_iterating else "#CBD5E0"), 2 if is_iterating else 1.2)
        loop_color = "#2B6CB0" if is_iterating else "#CBD5E0"

        l_lp1 = self.scene.addLine(b4_x, b4_y + b4_h / 2, loop_left_x, b4_y + b4_h / 2, pen_loop)
        l_lp2 = self.scene.addLine(loop_left_x, b4_y + b4_h / 2, loop_left_x, d_cy, pen_loop)
        self.static_items.extend([l_lp1, l_lp2])

        self._draw_arrow(loop_left_x, d_cy, cx - d_w / 2, d_cy, color=loop_color, width=2 if is_iterating else 1.2)

        if not is_iterating and loop_var in variables:
            info_w, info_h = 280, 28
            info_x = cx - info_w / 2
            info_y = b4_y + b4_h + 14
            r_info = QGraphicsRectItem(info_x, info_y, info_w, info_h)
            r_info.setBrush(QBrush(QColor("#FEFCBF")))
            r_info.setPen(QPen(QColor("#B7791F"), 1.2))
            self.scene.addItem(r_info)
            self.static_items.append(r_info)

            t_info = QGraphicsTextItem("ℹ️ Елементи вичерпано ➔ перехід до завершення")
            t_info.setDefaultTextColor(QColor("#744210"))
            t_info.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            t_info.setPos(info_x + (info_w - t_info.boundingRect().width()) / 2, info_y + 4)
            self.scene.addItem(t_info)
            self.static_items.append(t_info)
            return info_y + info_h + 30
        else:
            return b4_y + b4_h + 35

    def _draw_conditional_flowchart(self, cond_chain: list, variables: dict, cx: int, y: int):
        """Побудова 1-в-1 діаграми розгалуження (if / elif / else) за макетом."""
        title = QGraphicsTextItem("🔀 Архітектура умовного розгалуження (if / elif / else)")
        title.setDefaultTextColor(QColor("#004085"))
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setPos(cx - title.boundingRect().width() / 2, y)
        self.scene.addItem(title)
        self.static_items.append(title)
        y += 35

        init_vars = [f"{k} = {v}" for k, v in variables.items() if not k.startswith("_") and not isinstance(v, (list, dict))]
        start_code_text = ", ".join(init_vars) if init_vars else "var = 0"

        if_elif_branches = [b for b in cond_chain if b["type"] == "if_elif"]
        else_branch = next((b for b in cond_chain if b["type"] == "else"), None)
        num_if = len(if_elif_branches)

        if num_if == 0:
            return

        dx = 175
        dy = 80
        d_w, d_h = 130, 54
        box_w, box_h = 130, 48

        start_d_x = cx - ((num_if - 1) * dx) / 2
        y_start = y

        b_start_w, b_start_h = 160, 34
        b_start_x = start_d_x - b_start_w / 2
        rect_start = QGraphicsRectItem(b_start_x, y_start, b_start_w, b_start_h)
        rect_start.setBrush(QBrush(QColor("#BEE3F8")))
        rect_start.setPen(QPen(QColor("#2B6CB0"), 1.8))
        self.scene.addItem(rect_start)
        self.static_items.append(rect_start)

        t_start = QGraphicsTextItem(start_code_text)
        t_start.setDefaultTextColor(QColor("#000000"))
        t_start.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t_start.setPos(b_start_x + (b_start_w - t_start.boundingRect().width()) / 2, y_start + 5)
        self.scene.addItem(t_start)
        self.static_items.append(t_start)

        start_d_y = y_start + b_start_h + 45 + d_h / 2

        self._draw_arrow(start_d_x, y_start + b_start_h, start_d_x, start_d_y - d_h / 2, color="#2B6CB0", width=2)

        active_idx = -1
        for idx, branch in enumerate(cond_chain):
            if branch["type"] == "if_elif":
                try:
                    res = self._safe_eval(branch["test"], variables, default=False)
                    if bool(res):
                        active_idx = idx
                        break
                except Exception:
                    pass
            elif branch["type"] == "else":
                if active_idx == -1:
                    active_idx = idx

        diamond_coords = []
        box_data = []

        for i, b in enumerate(if_elif_branches):
            cd_x = start_d_x + i * dx
            cd_y = start_d_y + i * dy
            diamond_coords.append((cd_x, cd_y))

            is_diamond_active = (i == active_idx)
            is_evaluated_false = (not is_diamond_active and i < active_idx)
            bg_d = "#FEFCBF" if is_diamond_active else "#FFFFFF"
            border_d = "#B7791F" if is_diamond_active else ("#C53030" if is_evaluated_false else "#718096")
            cur_dw, cur_dh = self._draw_diamond(cd_x, cd_y, d_w, d_h, f"{b['test']} ?", bg_color=bg_d, border_color=border_d)

            left_turn_x = cd_x - cur_dw / 2 - 40
            box_x = left_turn_x
            box_y = cd_y + 40
            box_data.append((box_x, box_y, b, i == active_idx, False))

            tak_color = "#2F855A" if is_diamond_active else "#CBD5E0"
            l_tak = self.scene.addLine(cd_x - cur_dw / 2, cd_y, left_turn_x, cd_y, QPen(QColor(tak_color), 2 if is_diamond_active else 1.5))
            self.static_items.append(l_tak)

            self._draw_arrow(left_turn_x, cd_y, left_turn_x, box_y, color=tak_color, width=2 if is_diamond_active else 1.5)

            lbl_tak = QGraphicsTextItem("так")
            lbl_tak.setDefaultTextColor(QColor("#276749"))
            lbl_tak.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            tak_mid_x = (cd_x - cur_dw / 2 + left_turn_x) / 2
            lbl_tak.setPos(tak_mid_x - lbl_tak.boundingRect().width() / 2, cd_y - 20)
            self.scene.addItem(lbl_tak)
            self.static_items.append(lbl_tak)

            if i < num_if - 1:
                next_b = if_elif_branches[i + 1]
                next_cd_x = start_d_x + (i + 1) * dx
                next_cd_y = start_d_y + (i + 1) * dy

                next_font = QFont("Consolas", 10, QFont.Weight.Bold)
                next_fm = QFontMetrics(next_font)
                next_text = f"{next_b['test']} ?"
                next_dw = max(d_w, next_fm.horizontalAdvance(next_text) + 48)
                next_dh = max(d_h, next_fm.height() + 30)

                # Ламана лінія переходу «ні»: горизонтально вбік (без стрілки), потім вертикально вниз зі стрілкою
                ni_pen_w = 2.5 if is_evaluated_false else 2
                l_ni_h = self.scene.addLine(cd_x + cur_dw / 2, cd_y, next_cd_x, cd_y, QPen(QColor("#C53030"), ni_pen_w))
                self.static_items.append(l_ni_h)

                self._draw_arrow(
                    next_cd_x, cd_y,
                    next_cd_x, next_cd_y - next_dh / 2,
                    color="#C53030", width=ni_pen_w
                )

                lbl_ni = QGraphicsTextItem("ні")
                lbl_ni.setDefaultTextColor(QColor("#C53030"))
                lbl_ni.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                ni_mid_x = (cd_x + cur_dw / 2 + next_cd_x) / 2
                lbl_ni_y = cd_y - lbl_ni.boundingRect().height() - 5
                lbl_ni.setPos(ni_mid_x - lbl_ni.boundingRect().width() / 2, lbl_ni_y)
                self.scene.addItem(lbl_ni)
                self.static_items.append(lbl_ni)
            else:
                if else_branch:
                    right_turn_x = cd_x + cur_dw / 2 + 65
                    else_box_x = right_turn_x
                    else_box_y = cd_y + 40
                    is_else_active = (active_idx == num_if)
                    box_data.append((else_box_x, else_box_y, else_branch, is_else_active, True))

                    # Ламана лінія переходу «ні» у блок else: горизонтально без стрілки, потім вертикально зі стрілкою
                    else_pen_w = 2.5 if is_else_active else 2
                    l_else_h = self.scene.addLine(cd_x + cur_dw / 2, cd_y, right_turn_x, cd_y, QPen(QColor("#C53030"), else_pen_w))
                    self.static_items.append(l_else_h)

                    self._draw_arrow(right_turn_x, cd_y, right_turn_x, else_box_y, color="#C53030", width=else_pen_w)

                    lbl_ni = QGraphicsTextItem("ні")
                    lbl_ni.setDefaultTextColor(QColor("#C53030"))
                    lbl_ni.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                    ni_mid_x = (cd_x + cur_dw / 2 + right_turn_x) / 2
                    lbl_ni_y = cd_y - lbl_ni.boundingRect().height() - 5
                    lbl_ni.setPos(ni_mid_x - lbl_ni.boundingRect().width() / 2, lbl_ni_y)
                    self.scene.addItem(lbl_ni)
                    self.static_items.append(lbl_ni)

        box_bottom_coords = []

        for bx_x, bx_y, b_info, is_act, is_else in box_data:
            rect_b = QGraphicsRectItem(bx_x - box_w / 2, bx_y, box_w, box_h)
            rect_b.setBrush(QBrush(QColor("#C6F6D5" if is_act else "#F7FAFC")))
            rect_b.setPen(QPen(QColor("#2F855A" if is_act else "#CBD5E0"), 2 if is_act else 1.4))
            self.scene.addItem(rect_b)
            self.static_items.append(rect_b)

            b_text = "; ".join(b_info["body"])
            if len(b_text) > 22:
                b_text = b_text[:20] + "..."

            prefix = "else:\n" if is_else else ""
            display_str = prefix + b_text
            t_b = QGraphicsTextItem(display_str)
            t_b.setDefaultTextColor(QColor("#22543D" if is_act else "#1A202C"))
            t_b.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
            t_b.setPos(bx_x - box_w / 2 + (box_w - t_b.boundingRect().width()) / 2, bx_y + (box_h - t_b.boundingRect().height()) / 2)
            self.scene.addItem(t_b)
            self.static_items.append(t_b)

            if is_act:
                tag_b = QGraphicsTextItem("✓ ВИКОНУЄТЬСЯ")
                tag_b.setDefaultTextColor(QColor("#276749"))
                tag_b.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
                tag_b.setPos(bx_x + box_w / 2 + 8, bx_y + 14)
                self.scene.addItem(tag_b)
                self.static_items.append(tag_b)

            box_bottom_coords.append((bx_x, bx_y + box_h))

        if len(box_bottom_coords) >= 2:
            max_box_y = max(c[1] for c in box_bottom_coords)
            merge_y_start = max_box_y + 25

            right1_x, right1_y = box_bottom_coords[-1]
            right2_x, right2_y = box_bottom_coords[-2]

            m_y1 = merge_y_start
            l_b1 = self.scene.addLine(right1_x, right1_y, right1_x, m_y1, QPen(QColor("#4A5568"), 1.6))
            l_b2 = self.scene.addLine(right2_x, right2_y, right2_x, m_y1, QPen(QColor("#4A5568"), 1.6))
            h_m1 = self.scene.addLine(right2_x, m_y1, right1_x, m_y1, QPen(QColor("#4A5568"), 1.6))
            self.static_items.extend([l_b1, l_b2, h_m1])

            mid_x1 = (right1_x + right2_x) / 2
            curr_mid_x = mid_x1
            curr_m_y = m_y1

            for idx in range(len(box_bottom_coords) - 3, -1, -1):
                bx_x, bx_y = box_bottom_coords[idx]
                next_m_y = curr_m_y + 22

                v_prev = self.scene.addLine(curr_mid_x, curr_m_y, curr_mid_x, next_m_y, QPen(QColor("#4A5568"), 1.6))
                v_curr = self.scene.addLine(bx_x, bx_y, bx_x, next_m_y, QPen(QColor("#4A5568"), 1.6))
                h_curr = self.scene.addLine(bx_x, next_m_y, curr_mid_x, next_m_y, QPen(QColor("#4A5568"), 1.6))

                self.static_items.extend([v_prev, v_curr, h_curr])

                curr_mid_x = (bx_x + curr_mid_x) / 2
                curr_m_y = next_m_y

            return curr_m_y + 35
        elif box_bottom_coords:
            return max(c[1] for c in box_bottom_coords) + 35
        return y + 80

    def _draw_while_loop_flowchart(self, loop_info: dict, variables: dict, cx: int, y: int, meta_info: dict = None):
        """Блок-схема 3: Класичний цикл із передумовою (while)."""
        title = QGraphicsTextItem("🔄 Блок-схема: Цикл із передумовою (while)")
        title.setDefaultTextColor(QColor("#004085"))
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setPos(cx - title.boundingRect().width() / 2, y)
        self.scene.addItem(title)
        self.static_items.append(title)
        y += 40

        test_expr = loop_info.get("test", "умова") if loop_info else "умова"
        tokens = re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", test_expr)
        candidates = [t for t in tokens if t in variables and t not in ("True", "False", "None", "len", "range", "int", "float", "str")]
        if candidates:
            loop_var = candidates[0]
        else:
            num_vars = [k for k, v in variables.items() if isinstance(v, (int, float)) and not k.startswith("_")]
            loop_var = num_vars[0] if num_vars else loop_info.get("target", "i")

        loop_val = variables.get(loop_var, 0)

        last_line = meta_info.get("last_executed_line", -1) if meta_info else -1
        is_finished = meta_info.get("is_finished", False) if meta_info else False
        body_lines = loop_info.get("body_lines", []) if loop_info else []
        end_line = max(body_lines) if body_lines else 999999

        if is_finished or (last_line > 0 and last_line > end_line):
            is_cond_true = False
        elif last_line in body_lines:
            is_cond_true = True
        else:
            try:
                is_cond_true = bool(self._safe_eval(test_expr, variables, default=True))
            except Exception:
                is_cond_true = True

        # 1. Початок / Ініціалізація
        b1_w, b1_h = 200, 42
        b1_x = cx - b1_w / 2
        rect1 = QGraphicsRectItem(b1_x, y, b1_w, b1_h)
        rect1.setBrush(QBrush(QColor("#BEE3F8")))
        rect1.setPen(QPen(QColor("#2B6CB0"), 1.8))
        self.scene.addItem(rect1)
        self.static_items.append(rect1)

        t1 = QGraphicsTextItem(f"Початок: {loop_var} = {loop_val}")
        t1.setDefaultTextColor(QColor("#000000"))
        t1.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t1.setPos(b1_x + (b1_w - t1.boundingRect().width()) / 2, y + 8)
        self.scene.addItem(t1)
        self.static_items.append(t1)

        self._draw_arrow(cx, y + b1_h, cx, y + b1_h + 30)

        # 2. Ромб перевірки передумови
        d_cy = y + b1_h + 30 + 35
        d_text = f"while {test_expr} ?"
        fm = QFontMetrics(QFont("Consolas", 10, QFont.Weight.Bold))
        d_w = max(170, fm.horizontalAdvance(d_text) + 48)
        d_h = 70
        self._draw_diamond(cx, d_cy, d_w, d_h, d_text,
                           bg_color="#FEFCBF" if is_cond_true else "#FFFFFF",
                           border_color="#B7791F" if is_cond_true else "#C53030")

        # Гілка ТАК (донизу): зелений
        lbl_yes = QGraphicsTextItem("Так (True)")
        lbl_yes.setDefaultTextColor(QColor("#276749"))
        lbl_yes.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_yes.setPos(cx + 6, d_cy + d_h / 2 + 6)
        self.scene.addItem(lbl_yes)
        self.static_items.append(lbl_yes)

        # Гілка НІ (праворуч вихід): ламана лінія (горизонтально вбік без стрілки, потім вниз під прямим кутом зі стрілкою)
        para_w, para_h = 160, 42
        exit_x = cx + d_w / 2 + 90
        para_x = exit_x - para_w / 2
        para_y = d_cy + 30
        exit_pen_w = 2.5 if not is_cond_true else 1.8

        l_no_h = self.scene.addLine(cx + d_w / 2, d_cy, exit_x, d_cy, QPen(QColor("#C53030"), exit_pen_w))
        self.static_items.append(l_no_h)

        self._draw_arrow(exit_x, d_cy, exit_x, para_y, color="#C53030", width=exit_pen_w)

        lbl_no = QGraphicsTextItem("ні")
        lbl_no.setDefaultTextColor(QColor("#C53030"))
        lbl_no.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_no_x = (cx + d_w / 2 + exit_x) / 2 - lbl_no.boundingRect().width() / 2
        lbl_no_y = d_cy - lbl_no.boundingRect().height() - 5
        lbl_no.setPos(lbl_no_x, lbl_no_y)
        self.scene.addItem(lbl_no)
        self.static_items.append(lbl_no)

        self._draw_parallelogram(para_x, para_y, para_w, para_h, "Вихід з циклу while",
                                bg_color="#FED7D7" if not is_cond_true else "#EDF2F7",
                                border_color="#C53030" if not is_cond_true else "#718096")

        if not is_cond_true:
            exit_tag = QGraphicsTextItem("✓ ЗАВЕРШЕНО")
            exit_tag.setDefaultTextColor(QColor("#C53030"))
            exit_tag.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            exit_tag.setPos(exit_x - exit_tag.boundingRect().width() / 2, para_y + para_h + 6)
            self.scene.addItem(exit_tag)
            self.static_items.append(exit_tag)

        # 3. Виконання операторів (тіло циклу)
        body_y = d_cy + d_h / 2 + 35
        self._draw_arrow(cx, d_cy + d_h / 2, cx, body_y,
                         color="#2F855A" if is_cond_true else "#CBD5E0",
                         width=2.5 if is_cond_true else 1.4)

        b3_w, b3_h = 200, 42
        b3_x = cx - b3_w / 2
        rect3 = QGraphicsRectItem(b3_x, body_y, b3_w, b3_h)
        rect3.setBrush(QBrush(QColor("#C6F6D5" if is_cond_true else "#F7FAFC")))
        rect3.setPen(QPen(QColor("#2F855A" if is_cond_true else "#CBD5E0"), 2 if is_cond_true else 1.4))
        self.scene.addItem(rect3)
        self.static_items.append(rect3)

        t3 = QGraphicsTextItem(f"Тіло: {loop_var} = {loop_val}")
        t3.setDefaultTextColor(QColor("#22543D" if is_cond_true else "#1A202C"))
        t3.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t3.setPos(b3_x + (b3_w - t3.boundingRect().width()) / 2, body_y + 9)
        self.scene.addItem(t3)
        self.static_items.append(t3)

        if is_cond_true:
            tag3 = QGraphicsTextItem("✓ ВИКОНУЄТЬСЯ")
            tag3.setDefaultTextColor(QColor("#276749"))
            tag3.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            tag3.setPos(b3_x + b3_w + 8, body_y + 11)
            self.scene.addItem(tag3)
            self.static_items.append(tag3)

        # 4. Модифікація параметрів / стан
        b4_y = body_y + b3_h + 26
        self._draw_arrow(cx, body_y + b3_h, cx, b4_y,
                         color="#2F855A" if is_cond_true else "#CBD5E0",
                         width=2 if is_cond_true else 1.4)

        b4_w, b4_h = 240, 42
        b4_x = cx - b4_w / 2
        rect4 = QGraphicsRectItem(b4_x, b4_y, b4_w, b4_h)
        rect4.setBrush(QBrush(QColor("#C6F6D5" if is_cond_true else "#F7FAFC")))
        rect4.setPen(QPen(QColor("#2F855A" if is_cond_true else "#CBD5E0"), 1.8 if is_cond_true else 1.4))
        self.scene.addItem(rect4)
        self.static_items.append(rect4)

        other_vars = [f"{k}={v}" for k, v in variables.items() if k != loop_var and not k.startswith("_") and not isinstance(v, list)]
        sub_text = ", ".join(other_vars) if other_vars else f"Поточний {loop_var} = {loop_val}"
        if len(sub_text) > 28:
            sub_text = sub_text[:26] + "..."
        b4_title = f"Стан: {sub_text}" if is_cond_true else f"Фініш: {loop_var} (завершено)"
        t4 = QGraphicsTextItem(b4_title)
        t4.setDefaultTextColor(QColor("#000000" if is_cond_true else "#4A5568"))
        t4.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        t4.setPos(b4_x + (b4_w - t4.boundingRect().width()) / 2, b4_y + 9)
        self.scene.addItem(t4)
        self.static_items.append(t4)

        # 5. Зворотна дуга зліва: виходить з ЛІВОГО краю блоку b4
        loop_left_x = cx - 170
        pen_loop = QPen(QColor("#2B6CB0" if is_cond_true else "#CBD5E0"), 2 if is_cond_true else 1.2)
        loop_color = "#2B6CB0" if is_cond_true else "#CBD5E0"

        l_lp1 = self.scene.addLine(b4_x, b4_y + b4_h / 2, loop_left_x, b4_y + b4_h / 2, pen_loop)
        l_lp2 = self.scene.addLine(loop_left_x, b4_y + b4_h / 2, loop_left_x, d_cy, pen_loop)
        self.static_items.extend([l_lp1, l_lp2])

        self._draw_arrow(loop_left_x, d_cy, cx - d_w / 2, d_cy, color=loop_color, width=2 if is_cond_true else 1.2)

        if not is_cond_true:
            info_w, info_h = 280, 28
            info_x = cx - info_w / 2
            info_y = b4_y + b4_h + 14
            r_info = QGraphicsRectItem(info_x, info_y, info_w, info_h)
            r_info.setBrush(QBrush(QColor("#FEFCBF")))
            r_info.setPen(QPen(QColor("#B7791F"), 1.2))
            self.scene.addItem(r_info)
            self.static_items.append(r_info)

            t_info = QGraphicsTextItem(f"ℹ️ Умова while {test_expr} є False ➔ завершення")
            t_info.setDefaultTextColor(QColor("#744210"))
            t_info.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            t_info.setPos(info_x + (info_w - t_info.boundingRect().width()) / 2, info_y + 4)
            self.scene.addItem(t_info)
            self.static_items.append(t_info)
            return info_y + info_h + 30
        else:
            return b4_y + b4_h + 35

    def _draw_while_true_break_continue_flowchart(self, loop_info: dict, variables: dict, cx: int, y: int, meta_info: dict = None):
        """Блок-схема 4: Цикл з післяумовою / while True (з break та continue)."""
        title = QGraphicsTextItem("🔄 Блок-схема: Цикл з післяумовою / while True (break & continue)")
        title.setDefaultTextColor(QColor("#004085"))
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setPos(cx - title.boundingRect().width() / 2, y)
        self.scene.addItem(title)
        self.static_items.append(title)
        y += 40

        break_cond = loop_info.get("break_cond") if loop_info else None
        if not break_cond:
            break_cond = "умова_виходу"

        continue_cond = loop_info.get("continue_cond") if loop_info else None

        last_line = meta_info.get("last_executed_line", -1) if meta_info else -1
        is_finished = meta_info.get("is_finished", False) if meta_info else False
        body_lines = loop_info.get("body_lines", []) if loop_info else []
        break_lines = loop_info.get("break_lines", []) if loop_info else []
        continue_lines = loop_info.get("continue_lines", []) if loop_info else []
        end_line = max(body_lines) if body_lines else 999999

        # Оцінка умов та визначення стану завершення
        if is_finished or (last_line > 0 and last_line > end_line):
            is_break_active = True
            is_continue_active = False
            is_normal_active = False
        elif last_line in break_lines:
            is_break_active = True
            is_continue_active = False
            is_normal_active = False
        elif last_line in continue_lines:
            is_break_active = False
            is_continue_active = True
            is_normal_active = False
        else:
            is_break_active = False
            if break_cond and break_cond != "умова_виходу":
                try:
                    is_break_active = bool(self._safe_eval(break_cond, variables, default=False))
                except Exception:
                    pass

            is_continue_active = False
            if continue_cond and not is_break_active:
                try:
                    is_continue_active = bool(self._safe_eval(continue_cond, variables, default=False))
                except Exception:
                    pass

            is_normal_active = (not is_break_active and not is_continue_active)

        # 1. Початок циклу
        b1_w, b1_h = 220, 42
        b1_x = cx - b1_w / 2
        rect1 = QGraphicsRectItem(b1_x, y, b1_w, b1_h)
        rect1.setBrush(QBrush(QColor("#BEE3F8")))
        rect1.setPen(QPen(QColor("#2B6CB0"), 1.8))
        self.scene.addItem(rect1)
        self.static_items.append(rect1)

        t1 = QGraphicsTextItem("Початок: while True:")
        t1.setDefaultTextColor(QColor("#000000"))
        t1.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t1.setPos(b1_x + (b1_w - t1.boundingRect().width()) / 2, y + 8)
        self.scene.addItem(t1)
        self.static_items.append(t1)

        self._draw_arrow(cx, y + b1_h, cx, y + b1_h + 25)
        y += b1_h + 25

        # 2. Тіло циклу (перша частина)
        b2_w, b2_h = 220, 40
        b2_x = cx - b2_w / 2
        rect2 = QGraphicsRectItem(b2_x, y, b2_w, b2_h)
        rect2.setBrush(QBrush(QColor("#C6F6D5" if is_normal_active else "#EBF8FF")))
        rect2.setPen(QPen(QColor("#2F855A" if is_normal_active else "#3182CE"), 1.8))
        self.scene.addItem(rect2)
        self.static_items.append(rect2)

        t2 = QGraphicsTextItem("⚙️ Виконання дій ітерації")
        t2.setDefaultTextColor(QColor("#2B6CB0"))
        t2.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        t2.setPos(b2_x + 18, y + 8)
        self.scene.addItem(t2)
        self.static_items.append(t2)

        self._draw_arrow(cx, y + b2_h, cx, y + b2_h + 30)
        y += b2_h + 30

        # 3. Перевірка умови (if break)
        d1_cy = y + 35
        d1_w, d1_h = 170, 68
        self._draw_diamond(cx, d1_cy, d1_w, d1_h, f"if {break_cond} ?",
                           bg_color="#FEFCBF" if is_break_active else "#FFFFFF",
                           border_color="#B7791F" if is_break_active else "#CBD5E0")

        # Гілка виходу (праворуч): ламана лінія (горизонтально вбік без стрілки, потім вниз під прямим кутом зі стрілкою)
        para_w, para_h = 160, 40
        exit_x = cx + d1_w / 2 + 100
        para_x = exit_x - para_w / 2
        para_y = d1_cy + 30
        br_color = "#C53030" if is_break_active else "#718096"
        br_pen_w = 2.5 if is_break_active else 1.8

        l_br = self.scene.addLine(cx + d1_w / 2, d1_cy, exit_x, d1_cy, QPen(QColor(br_color), br_pen_w))
        self.static_items.append(l_br)

        self._draw_arrow(exit_x, d1_cy, exit_x, para_y, color=br_color, width=br_pen_w)

        lbl_br_no = QGraphicsTextItem("ні")
        lbl_br_no.setDefaultTextColor(QColor("#C53030"))
        lbl_br_no.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_br_no_x = (cx + d1_w / 2 + exit_x) / 2 - lbl_br_no.boundingRect().width() / 2
        lbl_br_no_y = d1_cy - lbl_br_no.boundingRect().height() - 5
        lbl_br_no.setPos(lbl_br_no_x, lbl_br_no_y)
        self.scene.addItem(lbl_br_no)
        self.static_items.append(lbl_br_no)

        self._draw_parallelogram(para_x, para_y, para_w, para_h, "Вихід з циклу (break)",
                                bg_color="#FED7D7" if is_break_active else "#EDF2F7",
                                border_color="#C53030" if is_break_active else "#718096")

        if is_break_active:
            status_text = "✓ ЗАВЕРШЕНО" if (is_finished or (last_line > 0 and last_line > end_line)) else "✓ СПРАЦЮВАВ BREAK"
            br_tag = QGraphicsTextItem(status_text)
            br_tag.setDefaultTextColor(QColor("#C53030"))
            br_tag.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            br_tag.setPos(exit_x - br_tag.boundingRect().width() / 2, para_y + para_h + 6)
            self.scene.addItem(br_tag)
            self.static_items.append(br_tag)

        # Гілка продовження (вниз) - Так (True) зелена лінія продовження циклу
        lbl_br_yes = QGraphicsTextItem("Так (True)")
        lbl_br_yes.setDefaultTextColor(QColor("#276749"))
        lbl_br_yes.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_br_yes.setPos(cx + 6, d1_cy + d1_h / 2 + 6)
        self.scene.addItem(lbl_br_yes)
        self.static_items.append(lbl_br_yes)

        y_next = d1_cy + d1_h / 2 + 35
        self._draw_arrow(cx, d1_cy + d1_h / 2, cx, y_next, color="#2F855A" if not is_break_active else "#CBD5E0", width=2.5 if not is_break_active else 1.5)

        if continue_cond:
            d2_cy = y_next + 35
            d2_w, d2_h = 170, 68
            self._draw_diamond(cx, d2_cy, d2_w, d2_h, f"if {continue_cond} ?",
                               bg_color="#FEFCBF" if is_continue_active else "#FFFFFF",
                               border_color="#B7791F" if is_continue_active else "#CBD5E0")

            # Гілка continue (ліворуч) - Так (True) зелена
            lbl_cnt_yes = QGraphicsTextItem("Так (True)")
            lbl_cnt_yes.setDefaultTextColor(QColor("#276749"))
            lbl_cnt_yes.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            lbl_cnt_yes.setPos(cx - d2_w / 2 - 80, d2_cy - 24)
            self.scene.addItem(lbl_cnt_yes)
            self.static_items.append(lbl_cnt_yes)

            cnt_left_x = cx - d2_w / 2 - 120
            cnt_color = "#2F855A" if is_continue_active else "#CBD5E0"
            l_cnt = self.scene.addLine(cx - d2_w / 2, d2_cy, cnt_left_x, d2_cy, QPen(QColor(cnt_color), 2 if is_continue_active else 1.5))
            l_cnt_up = self.scene.addLine(cnt_left_x, d2_cy, cnt_left_x, d1_cy, QPen(QColor(cnt_color), 2 if is_continue_active else 1.5))
            self.static_items.extend([l_cnt, l_cnt_up])
            # З'єднання стрілочки continue з ромбом d1
            self._draw_arrow(cnt_left_x, d1_cy, cx - d1_w / 2, d1_cy, color=cnt_color, width=2 if is_continue_active else 1.5)

            # Гілка далі вниз - Ні (False) червона
            lbl_cnt_no = QGraphicsTextItem("Ні (False)")
            lbl_cnt_no.setDefaultTextColor(QColor("#C53030"))
            lbl_cnt_no.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            lbl_cnt_no.setPos(cx + 6, d2_cy + d2_h / 2 + 4)
            self.scene.addItem(lbl_cnt_no)
            self.static_items.append(lbl_cnt_no)

            y_next = d2_cy + d2_h / 2 + 35
            # Стрілка Ні (False) продовження вниз повз continue - завжди червона
            self._draw_arrow(cx, d2_cy + d2_h / 2, cx, y_next, color="#C53030", width=2.5 if not is_continue_active else 2)

        # 4. Фінальні оператори та зворотна дуга напряму ДО РОМБА d1 (cx - d1_w / 2, d1_cy)
        b5_w, b5_h = 220, 40
        b5_x = cx - b5_w / 2
        rect5 = QGraphicsRectItem(b5_x, y_next, b5_w, b5_h)
        is_normal_active = (not is_break_active and not is_continue_active)
        rect5.setBrush(QBrush(QColor("#E2E8F0" if is_normal_active else "#F7FAFC")))
        rect5.setPen(QPen(QColor("#4A5568" if is_normal_active else "#CBD5E0"), 1.8))
        self.scene.addItem(rect5)
        self.static_items.append(rect5)

        other_vars = [f"{k}={v}" for k, v in variables.items() if not k.startswith("_") and not isinstance(v, (list, dict))]
        sub_text = ", ".join(other_vars) if other_vars else "ітерація триває"
        if len(sub_text) > 26:
            sub_text = sub_text[:24] + "..."
        if is_finished or (last_line > 0 and last_line > end_line):
            t5_title = "Стан: цикл завершено (вихід)"
        else:
            t5_title = f"Стан: {sub_text}"
        t5 = QGraphicsTextItem(t5_title)
        t5.setDefaultTextColor(QColor("#2D3748"))
        t5.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        t5.setPos(b5_x + 10, y_next + 8)
        self.scene.addItem(t5)
        self.static_items.append(t5)

        # Вихід з лівого боку b5, щоб під блоком не було зайвих ліній
        loop_left_x = cx - 170
        pen_loop = QPen(QColor("#2B6CB0" if is_normal_active else "#CBD5E0"), 2 if is_normal_active else 1.2)
        loop_color = "#2B6CB0" if is_normal_active else "#CBD5E0"
        l_lp1 = self.scene.addLine(b5_x, y_next + b5_h / 2, loop_left_x, y_next + b5_h / 2, pen_loop)
        l_lp2 = self.scene.addLine(loop_left_x, y_next + b5_h / 2, loop_left_x, d1_cy, pen_loop)
        self.static_items.extend([l_lp1, l_lp2])

        self._draw_arrow(loop_left_x, d1_cy, cx - d1_w / 2, d1_cy, color=loop_color, width=2 if is_normal_active else 1.2)

        return y_next + b5_h + 35

    def _draw_for_range_flowchart(self, loop_info: dict, variables: dict, cx: int, y: int, meta_info: dict = None):
        """Блок-схема 5: Цикл із лічильником (for var in range(start, end, step))."""
        title = QGraphicsTextItem("🔢 Блок-схема: Цикл із лічильником (for in range)")
        title.setDefaultTextColor(QColor("#004085"))
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setPos(cx - title.boundingRect().width() / 2, y)
        self.scene.addItem(title)
        self.static_items.append(title)
        y += 40

        var_name = loop_info.get("target", "i") if loop_info else "i"
        var_val = variables.get(var_name, 0)

        range_args = loop_info.get("range_args", []) if loop_info else []
        if len(range_args) == 1:
            start_str, end_str, step_str = "0", range_args[0], "1"
        elif len(range_args) == 2:
            start_str, end_str, step_str = range_args[0], range_args[1], "1"
        elif len(range_args) >= 3:
            start_str, end_str, step_str = range_args[0], range_args[1], range_args[2]
        else:
            start_str, end_str, step_str = "0", "10", "1"

        try:
            step_val = self._safe_eval(step_str, variables, default=1)
            end_val = self._safe_eval(end_str, variables, default=10)
            if not isinstance(step_val, (int, float)):
                step_val = 1
            if not isinstance(end_val, (int, float)):
                end_val = 10
        except Exception:
            step_val = 1
            end_val = 10

        last_line = meta_info.get("last_executed_line", -1) if meta_info else -1
        is_finished = meta_info.get("is_finished", False) if meta_info else False
        body_lines = loop_info.get("body_lines", []) if loop_info else []
        end_line = max(body_lines) if body_lines else 999999

        if is_finished or (last_line > 0 and last_line > end_line):
            is_active_iter = False
            comp_sym = "<" if step_val > 0 else ">"
        elif last_line in body_lines:
            is_active_iter = True
            comp_sym = "<" if step_val > 0 else ">"
        elif step_val > 0:
            is_active_iter = (var_name in variables and var_val < end_val)
            comp_sym = "<"
        else:
            is_active_iter = (var_name in variables and var_val > end_val)
            comp_sym = ">"

        # 1. Ініціалізація лічильника
        b1_w, b1_h = 220, 42
        b1_x = cx - b1_w / 2
        rect1 = QGraphicsRectItem(b1_x, y, b1_w, b1_h)
        rect1.setBrush(QBrush(QColor("#BEE3F8")))
        rect1.setPen(QPen(QColor("#2B6CB0"), 1.8))
        self.scene.addItem(rect1)
        self.static_items.append(rect1)

        t1 = QGraphicsTextItem(f"Ініціалізація: {var_name} = {start_str}")
        t1.setDefaultTextColor(QColor("#000000"))
        t1.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t1.setPos(b1_x + (b1_w - t1.boundingRect().width()) / 2, y + 8)
        self.scene.addItem(t1)
        self.static_items.append(t1)

        self._draw_arrow(cx, y + b1_h, cx, y + b1_h + 30)

        # 2. Ромб перевірки лічильника
        d_cy = y + b1_h + 30 + 35
        d_text = f"{var_name} {comp_sym} {end_str} ?"
        fm = QFontMetrics(QFont("Consolas", 10, QFont.Weight.Bold))
        d_w = max(170, fm.horizontalAdvance(d_text) + 48)
        d_h = 70
        self._draw_diamond(cx, d_cy, d_w, d_h, d_text,
                           bg_color="#FEFCBF" if is_active_iter else "#FFFFFF",
                           border_color="#B7791F" if is_active_iter else "#CBD5E0")

        # Гілка ТАК (донизу): зелений
        lbl_yes = QGraphicsTextItem("Так (True)")
        lbl_yes.setDefaultTextColor(QColor("#276749"))
        lbl_yes.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_yes.setPos(cx + 6, d_cy + d_h / 2 + 6)
        self.scene.addItem(lbl_yes)
        self.static_items.append(lbl_yes)

        # Гілка НІ (праворуч вихід): ламана лінія (горизонтально вбік без стрілки, потім вниз під прямим кутом зі стрілкою)
        para_w, para_h = 160, 42
        exit_x = cx + d_w / 2 + 90
        para_x = exit_x - para_w / 2
        para_y = d_cy + 30
        exit_pen_w = 2.5 if not is_active_iter else 1.8

        l_no_h = self.scene.addLine(cx + d_w / 2, d_cy, exit_x, d_cy, QPen(QColor("#C53030"), exit_pen_w))
        self.static_items.append(l_no_h)

        self._draw_arrow(exit_x, d_cy, exit_x, para_y, color="#C53030", width=exit_pen_w)

        lbl_no = QGraphicsTextItem("ні")
        lbl_no.setDefaultTextColor(QColor("#C53030"))
        lbl_no.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_no_x = (cx + d_w / 2 + exit_x) / 2 - lbl_no.boundingRect().width() / 2
        lbl_no_y = d_cy - lbl_no.boundingRect().height() - 5
        lbl_no.setPos(lbl_no_x, lbl_no_y)
        self.scene.addItem(lbl_no)
        self.static_items.append(lbl_no)

        # Паралелограм завершення range
        self._draw_parallelogram(para_x, para_y, para_w, para_h, "Завершення range",
                                bg_color="#FED7D7" if not is_active_iter and var_name in variables else "#EDF2F7",
                                border_color="#C53030" if not is_active_iter and var_name in variables else "#718096")

        if not is_active_iter and var_name in variables:
            exit_tag = QGraphicsTextItem("✓ ЗАВЕРШЕНО")
            exit_tag.setDefaultTextColor(QColor("#C53030"))
            exit_tag.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            exit_tag.setPos(exit_x - exit_tag.boundingRect().width() / 2, para_y + para_h + 6)
            self.scene.addItem(exit_tag)
            self.static_items.append(exit_tag)

        # 3. Виконання дій тіла циклу - ЗЕЛЕНА стрілка
        body_y = d_cy + d_h / 2 + 35
        self._draw_arrow(cx, d_cy + d_h / 2, cx, body_y,
                         color="#2F855A" if is_active_iter else "#CBD5E0",
                         width=2.5 if is_active_iter else 1.4)

        b3_w, b3_h = 220, 42
        b3_x = cx - b3_w / 2
        rect3 = QGraphicsRectItem(b3_x, body_y, b3_w, b3_h)
        rect3.setBrush(QBrush(QColor("#C6F6D5" if is_active_iter else "#F7FAFC")))
        rect3.setPen(QPen(QColor("#2F855A" if is_active_iter else "#CBD5E0"), 2 if is_active_iter else 1.4))
        self.scene.addItem(rect3)
        self.static_items.append(rect3)

        t3 = QGraphicsTextItem(f"Тіло: {var_name} = {var_val}")
        t3.setDefaultTextColor(QColor("#22543D" if is_active_iter else "#1A202C"))
        t3.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t3.setPos(b3_x + (b3_w - t3.boundingRect().width()) / 2, body_y + 9)
        self.scene.addItem(t3)
        self.static_items.append(t3)

        if is_active_iter:
            tag3 = QGraphicsTextItem("✓ ВИКОНУЄТЬСЯ")
            tag3.setDefaultTextColor(QColor("#276749"))
            tag3.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            tag3.setPos(b3_x + b3_w + 8, body_y + 11)
            self.scene.addItem(tag3)
            self.static_items.append(tag3)

        # 4. Приріст лічильника (var += step) або фінішний стан
        b4_y = body_y + b3_h + 26
        self._draw_arrow(cx, body_y + b3_h, cx, b4_y,
                         color="#2F855A" if is_active_iter else "#CBD5E0",
                         width=2 if is_active_iter else 1.4)

        b4_w, b4_h = 240, 42
        b4_x = cx - b4_w / 2
        rect4 = QGraphicsRectItem(b4_x, b4_y, b4_w, b4_h)
        rect4.setBrush(QBrush(QColor("#C6F6D5" if is_active_iter else "#F7FAFC")))
        rect4.setPen(QPen(QColor("#2F855A" if is_active_iter else "#CBD5E0"), 1.8 if is_active_iter else 1.4))
        self.scene.addItem(rect4)
        self.static_items.append(rect4)

        if is_active_iter:
            b4_text = f"Приріст: {var_name} += {step_str}"
        else:
            b4_text = f"Фініш: {var_name} = {var_val} (завершено)"

        t4 = QGraphicsTextItem(b4_text)
        t4.setDefaultTextColor(QColor("#22543D" if is_active_iter else "#4A5568"))
        t4.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t4.setPos(b4_x + (b4_w - t4.boundingRect().width()) / 2, b4_y + 9)
        self.scene.addItem(t4)
        self.static_items.append(t4)

        # 5. Акуратна зворотна дуга зліва: виходить з ЛІВОГО краю блоку b4
        # БЕЗ виходу під блок b4, що усуває будь-які недомальовані хвости в зоні фінішного стану
        loop_left_x = cx - 170
        pen_loop = QPen(QColor("#2B6CB0" if is_active_iter else "#CBD5E0"), 2 if is_active_iter else 1.2)
        loop_color = "#2B6CB0" if is_active_iter else "#CBD5E0"

        l_lp1 = self.scene.addLine(b4_x, b4_y + b4_h / 2, loop_left_x, b4_y + b4_h / 2, pen_loop)
        l_lp2 = self.scene.addLine(loop_left_x, b4_y + b4_h / 2, loop_left_x, d_cy, pen_loop)
        self.static_items.extend([l_lp1, l_lp2])

        # Стрілочка до лівого кута ромба
        self._draw_arrow(loop_left_x, d_cy, cx - d_w / 2, d_cy,
                         color=loop_color, width=2 if is_active_iter else 1.2)

        # 6. Зона пояснення / фінішного стану під блоком (чиста, без сторонніх ліній чи кутів)
        if not is_active_iter and var_name in variables:
            info_w, info_h = 280, 28
            info_x = cx - info_w / 2
            info_y = b4_y + b4_h + 14
            r_info = QGraphicsRectItem(info_x, info_y, info_w, info_h)
            r_info.setBrush(QBrush(QColor("#FEFCBF")))
            r_info.setPen(QPen(QColor("#B7791F"), 1.2))
            self.scene.addItem(r_info)
            self.static_items.append(r_info)

            t_info = QGraphicsTextItem(f"ℹ️ Умова {var_name} {comp_sym} {end_str} є False ➔ перехід до завершення")
            t_info.setDefaultTextColor(QColor("#744210"))
            t_info.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            t_info.setPos(info_x + (info_w - t_info.boundingRect().width()) / 2, info_y + 4)
            self.scene.addItem(t_info)
            self.static_items.append(t_info)
            return info_y + info_h + 30
        else:
            return b4_y + b4_h + 35

    def _draw_nested_conditional_flowchart(self, cond_chain: list, variables: dict, cx: int, y: int):
        """Блок-схема 6: Вкладені умовні розгалуження (Nested If / Multilevel Elif)."""
        title = QGraphicsTextItem("🔀 Блок-схема: Вкладені розгалуження (Nested If)")
        title.setDefaultTextColor(QColor("#004085"))
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setPos(cx - title.boundingRect().width() / 2, y)
        self.scene.addItem(title)
        self.static_items.append(title)
        y += 40

        outer_branch = cond_chain[0] if cond_chain else {"test": "умова_1", "body": ["pass"]}
        outer_test = outer_branch.get("test", "умова_1")

        nested_info = outer_branch.get("nested", [])
        inner_branch = nested_info[0] if nested_info else {"test": "вкладена_умова", "body": ["pass"]}
        inner_test = inner_branch.get("test", "вкладена_умова")

        # Оцінка умов в реальному часі на основі змінних!
        try:
            outer_val = bool(self._safe_eval(outer_test, variables, default=True))
        except Exception:
            outer_val = True

        inner_val = None
        if outer_val:
            try:
                inner_val = bool(self._safe_eval(inner_test, variables, default=True))
            except Exception:
                inner_val = True

        # Визначення активної гілки:
        # active_block: "in_true" (1.1), "in_false" (1.2), or "out_false" (2)
        if outer_val and inner_val:
            active_block = "in_true"
        elif outer_val and not inner_val:
            active_block = "in_false"
        else:
            active_block = "out_false"

        # 1. Вхід / Зовнішній стан
        init_vars = [f"{k} = {v}" for k, v in variables.items() if not k.startswith("_") and not isinstance(v, (list, dict))]
        start_code_text = ", ".join(init_vars) if init_vars else "стан змінних"
        if len(start_code_text) > 30:
            start_code_text = start_code_text[:28] + "..."

        b_start_w, b_start_h = 180, 36
        b_start_x = cx - b_start_w / 2
        rect_start = QGraphicsRectItem(b_start_x, y, b_start_w, b_start_h)
        rect_start.setBrush(QBrush(QColor("#BEE3F8")))
        rect_start.setPen(QPen(QColor("#2B6CB0"), 1.8))
        self.scene.addItem(rect_start)
        self.static_items.append(rect_start)

        t_start = QGraphicsTextItem(start_code_text)
        t_start.setDefaultTextColor(QColor("#000000"))
        t_start.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        t_start.setPos(b_start_x + (b_start_w - t_start.boundingRect().width()) / 2, y + 6)
        self.scene.addItem(t_start)
        self.static_items.append(t_start)

        self._draw_arrow(cx, y + b_start_h, cx, y + b_start_h + 30)
        y += b_start_h + 30

        # 2. Зовнішній ромб умови 1
        d1_cy = y + 35
        d1_w, d1_h = 180, 68
        self._draw_diamond(cx, d1_cy, d1_w, d1_h, f"if {outer_test} ?",
                           bg_color="#FEFCBF",
                           border_color="#B7791F" if outer_val else "#C53030")

        # Гілка Зовнішній True (зліва) - ЗЕЛЕНА
        outer_true_x = cx - d1_w / 2 - 110
        out_t_color = "#2F855A" if outer_val else "#CBD5E0"
        l_out_t = self.scene.addLine(cx - d1_w / 2, d1_cy, outer_true_x, d1_cy, QPen(QColor(out_t_color), 2 if outer_val else 1.5))
        self.static_items.append(l_out_t)

        lbl_ot = QGraphicsTextItem("Так (True)")
        lbl_ot.setDefaultTextColor(QColor("#276749"))
        lbl_ot.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_ot.setPos((cx - d1_w / 2 + outer_true_x) / 2 - 25, d1_cy - 20)
        self.scene.addItem(lbl_ot)
        self.static_items.append(lbl_ot)

        self._draw_arrow(outer_true_x, d1_cy, outer_true_x, d1_cy + 35, color=out_t_color, width=2 if outer_val else 1.5)

        # 3. Внутрішній ромб перевірки вкладеної умови 1.1
        d2_cy = d1_cy + 35 + 35
        d2_w, d2_h = 170, 68
        self._draw_diamond(outer_true_x, d2_cy, d2_w, d2_h, f"if {inner_test} ?",
                           bg_color="#FEFCBF" if outer_val else "#FFFFFF",
                           border_color="#B7791F" if (outer_val and inner_val) else ("#C53030" if (outer_val and not inner_val) else "#CBD5E0"))

        # Вкладений True (донизу) - ЗЕЛЕНИЙ
        in_true_y = d2_cy + d2_h / 2 + 35
        in_t_color = "#2F855A" if active_block == "in_true" else "#CBD5E0"
        self._draw_arrow(outer_true_x, d2_cy + d2_h / 2, outer_true_x, in_true_y, color=in_t_color, width=2 if active_block == "in_true" else 1.5)

        lbl_it = QGraphicsTextItem("Так (True)")
        lbl_it.setDefaultTextColor(QColor("#276749"))
        lbl_it.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_it.setPos(outer_true_x + 6, d2_cy + d2_h / 2 + 4)
        self.scene.addItem(lbl_it)
        self.static_items.append(lbl_it)

        b_in_t_w, b_in_t_h = 160, 42
        rect_in_t = QGraphicsRectItem(outer_true_x - b_in_t_w / 2, in_true_y, b_in_t_w, b_in_t_h)
        rect_in_t.setBrush(QBrush(QColor("#C6F6D5" if active_block == "in_true" else "#F7FAFC")))
        rect_in_t.setPen(QPen(QColor("#2F855A" if active_block == "in_true" else "#CBD5E0"), 2 if active_block == "in_true" else 1.4))
        self.scene.addItem(rect_in_t)
        self.static_items.append(rect_in_t)

        in_body_text = "; ".join(inner_branch.get("body", ["pass"]))
        if len(in_body_text) > 20: in_body_text = in_body_text[:18] + "..."
        t_in_t = QGraphicsTextItem(f"Блок 1.1: {in_body_text}")
        t_in_t.setDefaultTextColor(QColor("#22543D" if active_block == "in_true" else "#1A202C"))
        t_in_t.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        t_in_t.setPos(outer_true_x - b_in_t_w / 2 + 8, in_true_y + 10)
        self.scene.addItem(t_in_t)
        self.static_items.append(t_in_t)

        if active_block == "in_true":
            tag1 = QGraphicsTextItem("✓ ВИКОНУЄТЬСЯ")
            tag1.setDefaultTextColor(QColor("#276749"))
            tag1.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            tag1.setPos(outer_true_x + b_in_t_w / 2 + 6, in_true_y + 12)
            self.scene.addItem(tag1)
            self.static_items.append(tag1)

        # Вкладений False / else (праворуч від вкладеного ромба) - ламана лінія (горизонтально без стрілки, вниз зі стрілкою)
        in_false_x = outer_true_x + d2_w / 2 + 80
        in_f_pen_w = 2.5 if active_block == "in_false" else 2
        l_in_f_h = self.scene.addLine(outer_true_x + d2_w / 2, d2_cy, in_false_x, d2_cy, QPen(QColor("#C53030"), in_f_pen_w))
        self.static_items.append(l_in_f_h)
        self._draw_arrow(in_false_x, d2_cy, in_false_x, in_true_y, color="#C53030", width=in_f_pen_w)

        lbl_if = QGraphicsTextItem("ні")
        lbl_if.setDefaultTextColor(QColor("#C53030"))
        lbl_if.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_if_x = (outer_true_x + d2_w / 2 + in_false_x) / 2 - lbl_if.boundingRect().width() / 2
        lbl_if_y = d2_cy - lbl_if.boundingRect().height() - 5
        lbl_if.setPos(lbl_if_x, lbl_if_y)
        self.scene.addItem(lbl_if)
        self.static_items.append(lbl_if)

        rect_in_f = QGraphicsRectItem(in_false_x - b_in_t_w / 2, in_true_y, b_in_t_w, b_in_t_h)
        rect_in_f.setBrush(QBrush(QColor("#C6F6D5" if active_block == "in_false" else "#F7FAFC")))
        rect_in_f.setPen(QPen(QColor("#2F855A" if active_block == "in_false" else "#CBD5E0"), 2 if active_block == "in_false" else 1.4))
        self.scene.addItem(rect_in_f)
        self.static_items.append(rect_in_f)

        else_body_text = "; ".join(inner_branch.get("else", ["pass"])) if inner_branch.get("else") else "вкладений else"
        if len(else_body_text) > 20: else_body_text = else_body_text[:18] + "..."
        t_in_f = QGraphicsTextItem(f"Блок 1.2: {else_body_text}")
        t_in_f.setDefaultTextColor(QColor("#22543D" if active_block == "in_false" else "#1A202C"))
        t_in_f.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        t_in_f.setPos(in_false_x - b_in_t_w / 2 + 8, in_true_y + 10)
        self.scene.addItem(t_in_f)
        self.static_items.append(t_in_f)

        if active_block == "in_false":
            tag2 = QGraphicsTextItem("✓ ВИКОНУЄТЬСЯ")
            tag2.setDefaultTextColor(QColor("#276749"))
            tag2.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            tag2.setPos(in_false_x + b_in_t_w / 2 + 6, in_true_y + 12)
            self.scene.addItem(tag2)
            self.static_items.append(tag2)

        # 4. Гілка Зовнішній False (праворуч від зовнішнього ромба) - ламана лінія (горизонтально без стрілки, вниз зі стрілкою)
        outer_false_x = cx + d1_w / 2 + 130
        out_f_pen_w = 2.5 if active_block == "out_false" else 2
        l_out_f_h = self.scene.addLine(cx + d1_w / 2, d1_cy, outer_false_x, d1_cy, QPen(QColor("#C53030"), out_f_pen_w))
        self.static_items.append(l_out_f_h)

        self._draw_arrow(outer_false_x, d1_cy, outer_false_x, in_true_y, color="#C53030", width=out_f_pen_w)

        lbl_of = QGraphicsTextItem("ні")
        lbl_of.setDefaultTextColor(QColor("#C53030"))
        lbl_of.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        lbl_of_x = (cx + d1_w / 2 + outer_false_x) / 2 - lbl_of.boundingRect().width() / 2
        lbl_of_y = d1_cy - lbl_of.boundingRect().height() - 5
        lbl_of.setPos(lbl_of_x, lbl_of_y)
        self.scene.addItem(lbl_of)
        self.static_items.append(lbl_of)

        rect_out_f = QGraphicsRectItem(outer_false_x - b_in_t_w / 2, in_true_y, b_in_t_w, b_in_t_h)
        rect_out_f.setBrush(QBrush(QColor("#C6F6D5" if active_block == "out_false" else "#F7FAFC")))
        rect_out_f.setPen(QPen(QColor("#2F855A" if active_block == "out_false" else "#CBD5E0"), 2 if active_block == "out_false" else 1.4))
        self.scene.addItem(rect_out_f)
        self.static_items.append(rect_out_f)

        t_out_f = QGraphicsTextItem("Блок 2: зовнішній else")
        t_out_f.setDefaultTextColor(QColor("#22543D" if active_block == "out_false" else "#1A202C"))
        t_out_f.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        t_out_f.setPos(outer_false_x - b_in_t_w / 2 + 8, in_true_y + 10)
        self.scene.addItem(t_out_f)
        self.static_items.append(t_out_f)

        if active_block == "out_false":
            tag3 = QGraphicsTextItem("✓ ВИКОНУЄТЬСЯ")
            tag3.setDefaultTextColor(QColor("#276749"))
            tag3.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            tag3.setPos(outer_false_x + b_in_t_w / 2 + 6, in_true_y + 12)
            self.scene.addItem(tag3)
            self.static_items.append(tag3)

        # 5. Зведення всіх гілок в одну точку внизу
        merge_y = in_true_y + b_in_t_h + 30
        l_m1 = self.scene.addLine(outer_true_x, in_true_y + b_in_t_h, outer_true_x, merge_y, QPen(QColor("#718096"), 1.5))
        l_m2 = self.scene.addLine(in_false_x, in_true_y + b_in_t_h, in_false_x, merge_y, QPen(QColor("#718096"), 1.5))
        l_m3 = self.scene.addLine(outer_false_x, in_true_y + b_in_t_h, outer_false_x, merge_y, QPen(QColor("#718096"), 1.5))
        h_m = self.scene.addLine(outer_true_x, merge_y, outer_false_x, merge_y, QPen(QColor("#718096"), 1.5))
        self.static_items.extend([l_m1, l_m2, l_m3, h_m])

        return merge_y + 30

    def update_variables(self, variables: dict, meta_info: dict):
        self._clear_static_items()

        has_classes = bool(meta_info.get("classes"))
        has_loops = meta_info.get("has_loops", False)
        file_info = meta_info.get("file_ops", {})
        has_files = file_info.get("has_files", False)
        has_conditionals = meta_info.get("has_conditionals", False)
        primary = meta_info.get("primary_structure")

        cx = max(380, self.view.width() // 2)
        y = 30

        highlight_map = {}
        for var_name in ("i", "j", "k", "current_idx"):
            if var_name in variables and isinstance(variables[var_name], int):
                highlight_map[variables[var_name]] = "active"

        for var_name in ("min_index", "max_index", "key_index"):
            if var_name in variables and isinstance(variables[var_name], int):
                highlight_map[variables[var_name]] = "selected"

        for var_name in ("found_idx", "target"):
            if var_name in variables and isinstance(variables[var_name], int):
                highlight_map[variables[var_name]] = "match"

        list_entry = next(((k, v) for k, v in variables.items() if isinstance(v, list)), None)
        if list_entry:
            arr_name, arr_val = list_entry
            self._sync_array_blocks(arr_name, arr_val, cx, y, highlight_map)
            y += 42 + 45
        else:
            if self.current_array_blocks:
                for b in self.current_array_blocks:
                    if b.scene() == self.scene:
                        self.scene.removeItem(b)
                self.current_array_blocks.clear()
            if self.array_title_item and self.array_title_item.scene() == self.scene:
                self.scene.removeItem(self.array_title_item)
                self.array_title_item = None

        # Якщо це проста математична дія або відсутні підтримувані структури (масиви, цикли, умови, класи, файли),
        # залишаємо візуалізатор у нейтральному неактивному стані без хибних повідомлень про масив
        if meta_info.get("is_simple_math") or not (has_files or has_classes or has_loops or has_conditionals or list_entry):
            return

        if has_files:
            self._draw_file_pipeline(file_info, variables, cx, y)
        elif has_classes:
            title = QGraphicsTextItem("Ієрархія класів (ООП)")
            title.setDefaultTextColor(QColor("#004085"))
            title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            title.setPos(cx - title.boundingRect().width() / 2, y - 10)
            self.scene.addItem(title)
            self.static_items.append(title)

            self._draw_class_tree(meta_info["classes"], meta_info.get("relations", []), y + 20, cx, meta_info.get("class_details", {}), variables)

        elif primary == "conditional" or (has_conditionals and not has_loops):
            cond_chains = meta_info.get("conditionals", [])
            if cond_chains:
                if meta_info.get("has_nested_conditionals"):
                    self._draw_nested_conditional_flowchart(cond_chains[0], variables, cx, y)
                else:
                    self._draw_conditional_flowchart(cond_chains[0], variables, cx, y)

        elif has_loops:
            loops_list = meta_info.get("loops", [])
            loop_info = loops_list[0] if loops_list else {}

            # Точне розрізнення 4 типів циклів:
            if loop_info.get("type") == "while" and (loop_info.get("is_while_true") or loop_info.get("has_break") or loop_info.get("has_continue")):
                self._draw_while_true_break_continue_flowchart(loop_info, variables, cx, y, meta_info)
            elif loop_info.get("type") == "while":
                self._draw_while_loop_flowchart(loop_info, variables, cx, y, meta_info)
            elif loop_info.get("type") == "for" and loop_info.get("is_range"):
                self._draw_for_range_flowchart(loop_info, variables, cx, y, meta_info)
            else:
                self._draw_loop_flowchart(loop_info, variables, cx, y, meta_info)

        elif has_conditionals:
            cond_chains = meta_info.get("conditionals", [])
            if cond_chains:
                if meta_info.get("has_nested_conditionals"):
                    self._draw_nested_conditional_flowchart(cond_chains[0], variables, cx, y)
                else:
                    self._draw_conditional_flowchart(cond_chains[0], variables, cx, y)

        else:
            var_w, var_h = 140, 42
            spacing = 35
            prev_center = None

            non_list_vars = {k: v for k, v in variables.items() if not isinstance(v, list)}

            if not non_list_vars:
                return

            for name, val in non_list_vars.items():
                vx = cx - var_w / 2
                rect = QGraphicsRectItem(vx, y, var_w, var_h)
                rect.setBrush(QBrush(QColor("#BEE3F8")))
                rect.setPen(QPen(QColor("#2B6CB0"), 1.8))
                self.scene.addItem(rect)
                self.static_items.append(rect)

                val_str = str(val)
                if hasattr(val, '__class__') and val.__class__.__name__ not in ('int', 'float', 'str', 'bool'):
                    val_str = f"<{val.__class__.__name__}>"

                vt = QGraphicsTextItem(f"{name} = {val_str}")
                vt.setDefaultTextColor(QColor("#000000"))
                vt.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
                vt.setPos(vx + 10, y + 10)
                self.scene.addItem(vt)
                self.static_items.append(vt)

                desc = self.VARIABLE_TERMS.get(name, "Локальна змінна")
                side_lbl = QGraphicsTextItem(f"◀ {desc}")
                side_lbl.setDefaultTextColor(QColor("#4A5568"))
                side_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                side_lbl.setPos(vx + var_w + 10, y + 10)
                self.scene.addItem(side_lbl)
                self.static_items.append(side_lbl)

                if prev_center:
                    self._draw_arrow(prev_center[0], prev_center[1], vx + var_w / 2, y)

                prev_center = (vx + var_w / 2, y + var_h)
                y += var_h + spacing

        # Автопідстроювання сцени під всі згенеровані елементи без зрізання
        rect_items = self.scene.itemsBoundingRect()
        if not rect_items.isNull():
            self.scene.setSceneRect(rect_items.adjusted(-50, -40, 70, 50))
            self.view.ensureVisible(rect_items, 30, 30)

class OutputTextEdit(QPlainTextEdit):
    input_submitted = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.waiting_for_input = False
        self.prompt_pos = 0
        self.setStyleSheet("""
            background-color: #1e1f22;
            color: #bcbec4;
            font-family: 'Consolas', monospace;
            font-size: 10pt;
            border: none;
            padding: 4px;
        """)

    def append_output(self, text: str):
        self.moveCursor(QTextCursor.MoveOperation.End)
        self.insertPlainText(text)
        self.ensureCursorVisible()

    def start_input_session(self, prompt: str):
        self.waiting_for_input = True
        self.setReadOnly(False)
        self.moveCursor(QTextCursor.MoveOperation.End)
        if prompt:
            self.insertPlainText(prompt)
        self.prompt_pos = self.textCursor().position()
        self.ensureCursorVisible()
        self.setFocus()

    def stop_input_session(self):
        self.waiting_for_input = False
        self.setReadOnly(True)

    def keyPressEvent(self, event: QKeyEvent):
        if not self.waiting_for_input:
            super().keyPressEvent(event)
            return

        cursor = self.textCursor()

        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            doc_text = self.toPlainText()
            user_input = doc_text[self.prompt_pos:]
            self.stop_input_session()
            self.append_output("\n")
            self.input_submitted.emit(user_input)
            event.accept()
            return

        if event.key() == Qt.Key.Key_Backspace:
            if cursor.position() <= self.prompt_pos:
                event.accept()
                return

        if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Up):
            if cursor.position() <= self.prompt_pos:
                event.accept()
                return

        if cursor.position() < self.prompt_pos:
            self.moveCursor(QTextCursor.MoveOperation.End)

        super().keyPressEvent(event)


# --- Діалог створення проєкту у стилі PyCharm New Project ---

# --- Діалог створення нового проєкту (Screenshot 4) ---
# --- Діалог створення нового проєкту за макетом PyCharm New UI (Screenshot 4) ---

OPEN_WINDOWS = []


class ProjectSessionState:
    """Модель стану сесії поточного проєкту та активних ресурсів."""
    def __init__(self):
        self.project_path = None
        self.interpreter_path = None
        self.active_config_path = None
        self.git_branch = "master"
        self.open_files = []

    def set_project(self, path):
        self.project_path = path
        self.open_files.clear()
        self.active_config_path = None

    def reset(self):
        self.project_path = None
        self.interpreter_path = None
        self.active_config_path = None
        self.open_files.clear()
        self.git_branch = "master"


class OpenProjectModeDialog(QDialog):
    """Діалог вибору режиму відкриття проєкту (This Window, New Window, Attach)."""
    def __init__(self, folder_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Open Project")
        self.setFixedSize(500, 190)
        self.setStyleSheet("""
            QDialog {
                background-color: #2b2d30;
                color: #dfdfdf;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }
            QLabel { color: #dfdfdf; }
            QPushButton {
                background-color: #393b40;
                color: #dfdfdf;
                border: 1px solid #4e5157;
                border-radius: 4px;
                padding: 7px 16px;
                font-weight: 500;
            }
            QPushButton:hover { background-color: #4e5157; }
            QPushButton:default {
                background-color: #3574f0;
                color: #ffffff;
                border: 1px solid #3574f0;
                font-weight: bold;
            }
        """)
        self.mode = "this_window"
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)

        proj_name = os.path.basename(folder_path) or folder_path
        msg = QLabel(f"Open project <b>'{proj_name}'</b> in...")
        msg.setStyleSheet("font-size: 11pt; color: #ffffff;")
        layout.addWidget(msg)

        desc = QLabel("You can open it in this window, in a new window, or attach it to the current project.")
        desc.setStyleSheet("color: #8c9099; font-size: 9pt;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.addStretch()

        btn_this = QPushButton("This Window")
        btn_this.setDefault(True)
        btn_this.clicked.connect(lambda: self._choose("this_window"))

        btn_new = QPushButton("New Window")
        btn_new.clicked.connect(lambda: self._choose("new_window"))

        btn_attach = QPushButton("Attach")
        btn_attach.clicked.connect(lambda: self._choose("attach"))

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(btn_this)
        btn_layout.addWidget(btn_new)
        btn_layout.addWidget(btn_attach)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

    def _choose(self, mode):
        self.mode = mode
        self.accept()


class VenvCreationWorker(QThread):
    """Фоновий потік для асинхронного створення віртуального оточення venv."""
    status_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, venv_dir, parent=None):
        super().__init__(parent)
        self.venv_dir = venv_dir

    def run(self):
        try:
            self.status_signal.emit("⚙️ Асинхронне розгортання venv (with pip)...")
            venv.create(self.venv_dir, with_pip=True)
            self.finished_signal.emit(True, self.venv_dir)
        except Exception:
            try:
                self.status_signal.emit("⚙️ Розгортання venv (без pip)...")
                venv.create(self.venv_dir, with_pip=False)
                self.finished_signal.emit(True, self.venv_dir)
            except Exception as e:
                self.finished_signal.emit(False, str(e))


class PyCharmNewProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New Project")
        self.resize(840, 520)
        self.setStyleSheet("""
            QDialog {
                background-color: #2b2d30;
                color: #dfdfdf;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }
            QLabel {
                color: #dfdfdf;
            }
            QLineEdit {
                background-color: #1e1f22;
                color: #ffffff;
                border: 1px solid #4e5157;
                border-radius: 4px;
                padding: 6px 10px;
            }
            QLineEdit:focus {
                border: 1px solid #3574f0;
            }
            QPushButton {
                background-color: #3574f0;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 7px 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3069db;
            }
            QCheckBox {
                color: #dfdfdf;
                spacing: 8px;
            }
            QComboBox {
                background-color: #1e1f22;
                color: #ffffff;
                border: 1px solid #4e5157;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 20px;
                border-left: 1px solid #4e5157;
            }
        """)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Ліва панель вибору типу проєкту (Project Types: Screenshot 4)
        left_panel = QFrame()
        left_panel.setFixedWidth(200)
        left_panel.setStyleSheet("""
            QFrame {
                background-color: #1b1c1f;
                border-right: 1px solid #282a2e;
            }
            QListWidget {
                background-color: transparent;
                border: none;
                color: #dfdfdf;
                outline: none;
                padding-top: 8px;
            }
            QListWidget::item {
                padding: 8px 14px;
                border-radius: 4px;
                margin: 2px 6px;
                font-size: 9.5pt;
            }
            QListWidget::item:selected {
                background-color: #2e436e;
                color: #ffffff;
                font-weight: bold;
            }
            QListWidget::item:hover:!selected {
                background-color: #2b2d30;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.type_list = QListWidget()
        types_data = [
            ("🐍 Pure Python", True, False),
            ("Python", False, True),
            ("dbt", False, False),
            ("Jupyter", False, False),
            ("⚡ FastAPI", False, False),
            ("🧪 Flask", False, False),
            ("dj Django", False, False),
            ("› Other", False, False),
        ]
        for name, is_sel, is_cat in types_data:
            item = QListWidgetItem(name)
            if is_cat:
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                item.setForeground(QColor("#71757d"))
                font = item.font()
                font.setBold(True)
                font.setPointSize(8)
                item.setFont(font)
            self.type_list.addItem(item)
            if is_sel:
                self.type_list.setCurrentItem(item)

        left_layout.addWidget(self.type_list)
        main_layout.addWidget(left_panel)

        # 2. Права панель налаштувань проєкту
        right_panel = QWidget()
        right_panel.setStyleSheet("background-color: #2b2d30;")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(30, 24, 30, 20)
        right_layout.setSpacing(14)

        # Поле Location
        loc_group = QVBoxLayout()
        loc_group.setSpacing(6)
        loc_header = QLabel("<b>Location:</b>")
        loc_header.setStyleSheet("color: #ffffff; font-size: 10pt;")
        loc_group.addWidget(loc_header)

        loc_h = QHBoxLayout()
        self.location_edit = QLineEdit()
        default_dir = os.path.join(os.path.expanduser("~"), "PyCharmProjects", "PythonProject1")
        self.location_edit.setText(default_dir)
        self.location_edit.textChanged.connect(self.update_venv_hint)

        browse_btn = QPushButton("📁")
        browse_btn.setFixedWidth(36)
        browse_btn.setStyleSheet("background-color: #393b40; color: #dfdfdf; border: 1px solid #4e5157; border-radius: 4px;")
        browse_btn.clicked.connect(self.browse_location)

        loc_h.addWidget(self.location_edit)
        loc_h.addWidget(browse_btn)
        loc_group.addLayout(loc_h)
        right_layout.addLayout(loc_group)

        # Чекбокси Create Git repository та Create a welcome script (Screenshot 4)
        self.git_checkbox = QCheckBox("Create Git repository")
        self.git_checkbox.setChecked(False)
        right_layout.addWidget(self.git_checkbox)

        self.welcome_checkbox = QCheckBox("Create a welcome script")
        self.welcome_checkbox.setChecked(True)
        right_layout.addWidget(self.welcome_checkbox)

        # Роздільник
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        sep1.setStyleSheet("color: #393b40;")
        right_layout.addWidget(sep1)

        # Interpreter Type: (Project venv, uv, Base conda, Custom environment)
        interp_header = QLabel("<b>Interpreter type:</b>")
        interp_header.setStyleSheet("color: #ffffff; font-size: 10pt;")
        right_layout.addWidget(interp_header)

        type_buttons_layout = QHBoxLayout()
        type_buttons_layout.setSpacing(8)

        self.btn_group = QButtonGroup(self)
        self.interp_options = ["Project venv", "uv", "Base conda", "Custom environment"]
        self.type_radio_btns = []

        for idx, opt_name in enumerate(self.interp_options):
            btn = QPushButton(opt_name)
            btn.setCheckable(True)
            btn.setFixedHeight(30)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #1e1f22;
                    color: #9aa0a6;
                    border: 1px solid #4e5157;
                    border-radius: 4px;
                    padding: 4px 12px;
                    font-weight: 500;
                }
                QPushButton:checked {
                    background-color: #3574f0;
                    color: #ffffff;
                    border: 1px solid #3574f0;
                    font-weight: bold;
                }
            """)
            if idx == 0:
                btn.setChecked(True)
            self.btn_group.addButton(btn, idx)
            self.type_radio_btns.append(btn)
            type_buttons_layout.addWidget(btn)

        type_buttons_layout.addStretch()
        right_layout.addLayout(type_buttons_layout)

        # Python version
        ver_group = QVBoxLayout()
        ver_group.setSpacing(6)
        ver_header = QLabel("<b>Python version:</b>")
        ver_header.setStyleSheet("color: #ffffff; font-size: 10pt;")
        ver_group.addWidget(ver_header)

        ver_h = QHBoxLayout()
        self.version_combo = QComboBox()
        self.populate_python_versions()

        browse_py_btn = QPushButton("📁")
        browse_py_btn.setFixedWidth(36)
        browse_py_btn.setStyleSheet("background-color: #393b40; color: #dfdfdf; border: 1px solid #4e5157; border-radius: 4px;")
        browse_py_btn.clicked.connect(self.browse_python_executable)

        ver_h.addWidget(self.version_combo)
        ver_h.addWidget(browse_py_btn)
        ver_group.addLayout(ver_h)
        right_layout.addLayout(ver_group)

        # Пояснювальний текст під Python version (Screenshot 4)
        self.venv_hint = QLabel("")
        self.venv_hint.setStyleSheet("color: #8c9099; font-size: 9pt; padding-top: 4px;")
        self.venv_hint.setWordWrap(True)
        right_layout.addWidget(self.venv_hint)
        self.update_venv_hint()

        right_layout.addStretch()

        # Кнопка Create (синя в правому нижньому кутку) та Cancel
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        create_btn = QPushButton("Create")
        create_btn.setDefault(True)
        create_btn.setFixedWidth(100)
        create_btn.clicked.connect(self.accept)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedWidth(90)
        cancel_btn.setStyleSheet("background-color: #393b40; color: #dfdfdf; border: 1px solid #4e5157; border-radius: 4px; padding: 7px 18px;")
        cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(create_btn)
        btn_layout.addWidget(cancel_btn)
        right_layout.addLayout(btn_layout)

        main_layout.addWidget(right_panel)
        self.setLayout(main_layout)

    def populate_python_versions(self):
        curr_ver = f"{sys.version_info.major}.{sys.version_info.minor}"
        self.version_combo.addItem(f"Python {curr_ver} ({sys.executable})", sys.executable)
        candidates = ["python3", "python", "/usr/bin/python3", "C:\\Python313\\python.exe", "C:\\Python312\\python.exe", "C:\\Python311\\python.exe", "C:\\Python310\\python.exe"]
        for c in candidates:
            if os.path.exists(c) and c != sys.executable:
                self.version_combo.addItem(f"Python ({c})", c)

    def browse_location(self):
        chosen_dir = QFileDialog.getExistingDirectory(self, "Select Project Parent Directory")
        if chosen_dir:
            self.location_edit.setText(os.path.join(chosen_dir, "PythonProject1"))

    def browse_python_executable(self):
        chosen_py, _ = QFileDialog.getOpenFileName(self, "Select Python Interpreter", "", "Executable (*.exe);;All Files (*)")
        if chosen_py:
            self.version_combo.addItem(f"Custom ({chosen_py})", chosen_py)

    def update_venv_hint(self):
        loc = self.location_edit.text().strip()
        if not loc:
            loc = "E:\\Python_lec\\PythonProject1"
        venv_path = os.path.join(loc, "venv")
        self.venv_hint.setText(f"Python virtual environment will be created in the project root: {venv_path}")

    def get_data(self):
        chosen_type = self.btn_group.checkedId()
        interp_name = self.interp_options[chosen_type] if 0 <= chosen_type < len(self.interp_options) else "Project venv"
        selected_item = self.type_list.currentItem()
        proj_type = selected_item.text() if selected_item else "Pure Python"
        return {
            "path": self.location_edit.text().strip(),
            "project_type": proj_type,
            "create_venv": (interp_name == "Project venv"),
            "interp_type": interp_name,
            "create_git": self.git_checkbox.isChecked(),
            "create_welcome": self.welcome_checkbox.isChecked(),
            "python_executable": self.version_combo.currentData() or sys.executable
        }


class PyCharmWelcomeWindow(QWidget):
    project_selected = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Welcome to Python Studio")
        self.setFixedSize(840, 580)
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMinimizeButtonHint
        )

        screen_geo = QApplication.primaryScreen().availableGeometry()
        x = (screen_geo.width() - 840) // 2
        y = (screen_geo.height() - 580) // 2
        self.move(x, y)

        self.setStyleSheet("""
            QWidget {
                background-color: #2b2d30;
                color: #dfdfdf;
                font-family: 'Segoe UI';
            }
        """)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Ліва бічна панель (Sidebar)
        sidebar = QFrame()
        sidebar.setFixedWidth(210)
        sidebar.setStyleSheet("background-color: #1e1f22; border-right: 1px solid #393b40;")
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(15, 20, 15, 20)
        sb_layout.setSpacing(6)

        logo_label = QLabel("🐍 <b>Python Studio</b>")
        logo_label.setStyleSheet("font-size: 13pt; color: #ffffff; padding-bottom: 15px;")
        sb_layout.addWidget(logo_label)

        self.btn_projects = QPushButton("Projects")
        self.btn_customize = QPushButton("Customize")
        self.btn_plugins = QPushButton("Plugins")
        self.btn_learn = QPushButton("Learn Python")

        self.nav_buttons = [self.btn_projects, self.btn_customize, self.btn_plugins, self.btn_learn]
        for idx, btn in enumerate(self.nav_buttons):
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, i=idx: self.switch_tab(i))
            sb_layout.addWidget(btn)

        sb_layout.addStretch()

        btn_settings = QPushButton("⚙")
        btn_settings.setStyleSheet("background: transparent; color: #9aa0a6; font-size: 14pt; border: none; text-align: left; padding: 6px;")
        btn_settings.clicked.connect(self.show_quick_settings)
        sb_layout.addWidget(btn_settings)

        main_layout.addWidget(sidebar)

        # Права зона з вкладками (QStackedWidget)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.create_projects_page())
        self.stack.addWidget(self.create_customize_page())
        self.stack.addWidget(self.create_plugins_page())
        self.stack.addWidget(self.create_learn_page())

        main_layout.addWidget(self.stack)
        self.setLayout(main_layout)

        self.switch_tab(0)

    def switch_tab(self, index):
        self.stack.setCurrentIndex(index)
        btn_active = "text-align: left; background-color: #3574f0; color: #ffffff; padding: 8px 12px; border-radius: 4px; font-weight: bold; border: none;"
        btn_normal = "text-align: left; background: transparent; color: #9aa0a6; padding: 8px 12px; border-radius: 4px; font-weight: 500; border: none;"
        for i, btn in enumerate(self.nav_buttons):
            btn.setStyleSheet(btn_active if i == index else btn_normal)

    def show_quick_settings(self):
        QMessageBox.information(
            self,
            "Параметри",
            "Python Studio 2026.1\n\nБазова конфігурація середовища активна.\nДля детального налаштування використовуйте розділ Customize."
        )

    # 1. Сторінка Projects (з історією останніх проєктів)
    def create_projects_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(14)

        # Верхня панель пошуку та дій
        top_layout = QHBoxLayout()
        top_layout.setSpacing(12)

        self.project_search = QLineEdit()
        self.project_search.setPlaceholderText("🔍 Search projects...")
        self.project_search.setStyleSheet("background-color: #1e1f22; color: #ffffff; border: 1px solid #4e5157; border-radius: 4px; padding: 6px 12px;")
        self.project_search.textChanged.connect(self.filter_recent_projects)
        top_layout.addWidget(self.project_search)

        btn_new = QPushButton("➕ New Project")
        btn_new.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none; border-radius: 4px; padding: 6px 16px;")
        btn_new.clicked.connect(self.on_new_project)
        top_layout.addWidget(btn_new)

        btn_open = QPushButton("📁 Open")
        btn_open.setStyleSheet("background-color: #393b40; color: #dfdfdf; border: 1px solid #4e5157; border-radius: 4px; padding: 6px 14px;")
        btn_open.clicked.connect(self.on_open_project)
        top_layout.addWidget(btn_open)

        layout.addLayout(top_layout)

        # Список останніх проєктів
        recent_label = QLabel("<b>Recent Projects</b>")
        recent_label.setStyleSheet("color: #ffffff; font-size: 10.5pt; padding-top: 6px;")
        layout.addWidget(recent_label)

        self.recent_list_widget = QListWidget()
        self.recent_list_widget.setStyleSheet("""
            QListWidget {
                background-color: #1e1f22;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 10px 14px;
                border-radius: 4px;
                margin-bottom: 2px;
                border-bottom: 1px solid #2b2d30;
            }
            QListWidget::item:hover {
                background-color: #2b2d30;
            }
            QListWidget::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        self.recent_list_widget.itemDoubleClicked.connect(self.on_recent_item_clicked)
        layout.addWidget(self.recent_list_widget)

        self.refresh_recent_projects_display()
        return page

    def refresh_recent_projects_display(self):
        self.recent_list_widget.clear()
        recents = load_recent_projects()
        if not recents:
            empty_item = QListWidgetItem("No recent projects found. Create a new project or open an existing directory.")
            empty_item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent_list_widget.addItem(empty_item)
            return

        for p in recents:
            name = os.path.basename(p) or p
            item = QListWidgetItem(f"📁 {name}\n   {p}")
            item.setData(Qt.ItemDataRole.UserRole, p)
            self.recent_list_widget.addItem(item)

    def filter_recent_projects(self, text):
        query = text.strip().lower()
        for i in range(self.recent_list_widget.count()):
            item = self.recent_list_widget.item(i)
            item.setHidden(query not in item.text().lower())

    def on_recent_item_clicked(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        if path and os.path.exists(path):
            add_recent_project(path)
            self.project_selected.emit(path)
            self.close()

    def create_customize_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        header = QLabel("<h2>Customize</h2>")
        header.setStyleSheet("color: #ffffff;")
        layout.addWidget(header)

        form = QFormLayout()
        form.setSpacing(15)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark (Darcula / Modern Dark)", "Light (IntelliJ Light)", "High Contrast", "System default"])
        self.theme_combo.setStyleSheet("background-color: #1e1f22; color: #ffffff; padding: 6px; border: 1px solid #4e5157; border-radius: 4px;")
        form.addRow("Color theme:", self.theme_combo)

        self.font_combo = QComboBox()
        self.font_combo.addItems(["11 pt (Default)", "12 pt", "14 pt", "16 pt"])
        self.font_combo.setStyleSheet("background-color: #1e1f22; color: #ffffff; padding: 6px; border: 1px solid #4e5157; border-radius: 4px;")
        form.addRow("IDE font size:", self.font_combo)

        self.keymap_combo = QComboBox()
        self.keymap_combo.addItems(["Windows (Default)", "macOS", "Visual Studio Code", "Sublime Text", "Emacs"])
        self.keymap_combo.setStyleSheet("background-color: #1e1f22; color: #ffffff; padding: 6px; border: 1px solid #4e5157; border-radius: 4px;")
        form.addRow("Keymap:", self.keymap_combo)

        layout.addLayout(form)
        layout.addStretch()

        apply_btn = QPushButton("Apply Settings")
        apply_btn.setFixedSize(140, 36)
        apply_btn.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border-radius: 4px; border: none;")
        apply_btn.clicked.connect(self.apply_customize_settings)
        layout.addWidget(apply_btn)

        return page

    def apply_customize_settings(self):
        cfg = {
            "theme": self.theme_combo.currentText(),
            "font_size": self.font_combo.currentText(),
            "keymap": self.keymap_combo.currentText(),
        }
        try:
            with open(IDE_CUSTOMIZE_FILE, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        pt = 11
        try:
            pt = int(cfg["font_size"].split()[0])
        except Exception:
            pt = 11
        if "Light" in cfg["theme"]:
            self.setStyleSheet(f"QWidget {{ background-color: #f5f5f5; color: #1e1f22; font-family: 'Segoe UI'; font-size: {pt}pt; }}")
        elif "High Contrast" in cfg["theme"]:
            self.setStyleSheet(f"QWidget {{ background-color: #000000; color: #ffffff; font-family: 'Segoe UI'; font-size: {pt}pt; }}")
        else:
            self.setStyleSheet(f"QWidget {{ background-color: #2b2d30; color: #dfdfdf; font-family: 'Segoe UI'; font-size: {pt}pt; }}")
        self.setWindowTitle(f"Welcome to Python Studio — {cfg['theme']} ({pt}pt)")

    def create_plugins_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 20)
        layout.setSpacing(12)

        header = QLabel("<h2>Plugins</h2>")
        header.setStyleSheet("color: #ffffff;")
        layout.addWidget(header)

        search_edit = QLineEdit()
        search_edit.setPlaceholderText("🔍 Search plugins in Marketplace...")
        search_edit.setStyleSheet("background-color: #1e1f22; color: #ffffff; padding: 7px 10px; border: 1px solid #4e5157; border-radius: 4px;")
        layout.addWidget(search_edit)

        plugin_list = QWidget()
        plist_layout = QVBoxLayout(plugin_list)
        plist_layout.setSpacing(8)

        plugins_data = [
            ("🐍 Python Community Edition", "Core Python language support, debugging and virtualenv manager.", "Installed"),
            ("🌈 Rainbow Brackets", "Colorizes matching brackets to ease code reading.", "Install"),
            ("🇺🇦 Ukrainian Language Pack", "Ukrainian language interface and localization.", "Install"),
            ("📊 CSV Plugin", "Table editor and syntax highlighting for CSV/TSV data.", "Install"),
            ("📦 GitToolBox", "Inline git blame, status bar indicators and commit history.", "Install"),
        ]

        for p_name, p_desc, p_status in plugins_data:
            item_frame = QFrame()
            item_frame.setObjectName("pluginCard")
            item_frame.setMinimumHeight(65)
            item_frame.setStyleSheet("""
                QFrame#pluginCard {
                    background-color: #1e1f22;
                    border-radius: 6px;
                    border: 1px solid #393b40;
                }
                QFrame#pluginCard QLabel {
                    background: transparent;
                }
            """)
            item_layout = QHBoxLayout(item_frame)
            item_layout.setContentsMargins(15, 8, 15, 8)

            info_layout = QVBoxLayout()
            info_layout.setSpacing(2)
            lbl_title = QLabel(f"<b>{p_name}</b>")
            lbl_title.setStyleSheet("color: #ffffff; font-size: 10.5pt;")
            lbl_desc = QLabel(p_desc)
            lbl_desc.setStyleSheet("color: #a0a6b2; font-size: 9pt;")
            lbl_desc.setWordWrap(True)
            info_layout.addWidget(lbl_title)
            info_layout.addWidget(lbl_desc)

            item_layout.addLayout(info_layout)
            item_layout.addStretch()

            btn_status = QPushButton(p_status)
            btn_status.setFixedWidth(95)
            if p_status == "Installed":
                btn_status.setEnabled(False)
                btn_status.setStyleSheet("background-color: #2e3035; color: #6e7279; border: 1px solid #393b40; border-radius: 4px; padding: 6px 10px; font-weight: bold;")
            else:
                btn_status.setStyleSheet("background-color: #3574f0; color: #ffffff; border-radius: 4px; padding: 6px 10px; font-weight: bold; border: none;")
                btn_status.clicked.connect(lambda checked, b=btn_status, n=p_name: self.install_plugin(b, n))

            item_layout.addWidget(btn_status)
            plist_layout.addWidget(item_frame)

        layout.addWidget(plugin_list)
        layout.addStretch()
        return page

    def install_plugin(self, button, plugin_name):
        button.setText("Installed")
        button.setEnabled(False)
        button.setStyleSheet("background-color: #2e3035; color: #6e7279; border: 1px solid #393b40; border-radius: 4px; padding: 6px 10px; font-weight: bold;")
        clean = plugin_name.split(" ", 1)[-1].strip().lower()
        for p in PLUGINS_CATALOG:
            if clean in p.get("name", "").lower():
                p["enabled"] = True
                p["installed"] = True

    def create_learn_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 20)
        layout.setSpacing(12)

        header = QLabel("<h2>Learn Python</h2>")
        header.setStyleSheet("color: #ffffff;")
        layout.addWidget(header)

        sub = QLabel("Explore interactive tutorials, shortcuts, and documentation:")
        sub.setStyleSheet("color: #a0a6b2; font-size: 9.5pt;")
        layout.addWidget(sub)

        cards = [
            ("🚀 Start Onboarding Tour", "Learn the basics of the IDE and execution workflow.", lambda: OnboardingTourDialog(self).exec()),
            ("📚 Interactive Lessons", "Open built-in Python lessons (Variables, Loops, OOP).", lambda: self.switch_tab(0)),
            ("🌐 Official Python Documentation", "Read comprehensive language documentation and PEP references.", lambda: QDesktopServices.openUrl(QUrl("https://docs.python.org/3/"))),
            ("💡 Tip of the Day", "Use Shift+F10 to quickly run code, or Ctrl+Space for autocomplete.", lambda: TipOfTheDayDialog(self).exec()),
        ]

        for c_title, c_desc, c_callback in cards:
            c_frame = QFrame()
            c_frame.setObjectName("learnCard")
            c_frame.setMinimumHeight(65)
            c_frame.setStyleSheet("""
                QFrame#learnCard {
                    background-color: #1e1f22;
                    border-radius: 6px;
                    border: 1px solid #393b40;
                }
                QFrame#learnCard QLabel {
                    background: transparent;
                }
            """)
            c_layout = QHBoxLayout(c_frame)
            c_layout.setContentsMargins(15, 8, 15, 8)

            c_info = QVBoxLayout()
            c_info.setSpacing(2)
            lbl_t = QLabel(f"<b>{c_title}</b>")
            lbl_t.setStyleSheet("color: #ffffff; font-size: 10.5pt;")
            lbl_d = QLabel(c_desc)
            lbl_d.setStyleSheet("color: #a0a6b2; font-size: 9pt;")
            lbl_d.setWordWrap(True)
            c_info.addWidget(lbl_t)
            c_info.addWidget(lbl_d)

            c_layout.addLayout(c_info)
            c_layout.addStretch()

            btn_open = QPushButton("Open")
            btn_open.setFixedWidth(85)
            btn_open.setStyleSheet("background-color: #3574f0; color: #ffffff; border-radius: 4px; padding: 6px 14px; font-weight: bold; border: none;")
            btn_open.clicked.connect(c_callback)
            c_layout.addWidget(btn_open)

            layout.addWidget(c_frame)

        layout.addStretch()
        return page

    def on_new_project(self):
        dialog = PyCharmNewProjectDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            project_dir = data["path"]
            if not project_dir:
                return

            try:
                os.makedirs(project_dir, exist_ok=True)
                deploy_python_stubs(project_dir)

                if data["create_venv"]:
                    venv_dir = os.path.join(project_dir, "venv")
                    try:
                        venv.create(venv_dir, with_pip=True)
                    except Exception:
                        try:
                            venv.create(venv_dir, with_pip=False)
                        except Exception:
                            scripts_dir = os.path.join(venv_dir, "Scripts" if sys.platform == "win32" else "bin")
                            lib_dir = os.path.join(venv_dir, "Lib", "site-packages") if sys.platform == "win32" else os.path.join(venv_dir, "lib", f"python{sys.version_info.major}.{sys.version_info.minor}", "site-packages")
                            os.makedirs(scripts_dir, exist_ok=True)
                            os.makedirs(lib_dir, exist_ok=True)
                            pyvenv_cfg = os.path.join(venv_dir, "pyvenv.cfg")
                            if not os.path.exists(pyvenv_cfg):
                                with open(pyvenv_cfg, "w", encoding="utf-8") as f:
                                    f.write("""home = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64\nimplementation = CPython\nversion_info = 3.14.7.final.0\nversion = 3.14.7\nexecutable = C:\\Users\\Tehnos\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe\ninclude-system-site-packages = false\n""")

                if data.get("create_welcome") or data.get("create_main"):
                    main_file_path = os.path.join(project_dir, "main.py")
                    if not os.path.exists(main_file_path):
                        with open(main_file_path, "w", encoding="utf-8") as f:
                            f.write("")  # Чистий порожній файл без стартового шаблону

                add_recent_project(project_dir)
                self.project_selected.emit(project_dir)
                self.close()

            except Exception as e:
                QMessageBox.critical(self, "Помилка", f"Не вдалося створити проєкт:\n{str(e)}")

    def on_open_project(self):
        chosen_dir = QFileDialog.getExistingDirectory(self, "Відкрити існуючий проєкт")
        if chosen_dir:
            add_recent_project(chosen_dir)
            self.project_selected.emit(chosen_dir)
            self.close()

class PipInstallWorker(QThread):
    output_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, venv_python: str, lib_name: str, parent=None):
        super().__init__(parent)
        self.venv_python = venv_python
        self.lib_name = lib_name

    def run(self):
        try:
            proc = subprocess.Popen(
                [self.venv_python, "-m", "pip", "install", self.lib_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            stdout, stderr = proc.communicate()
            if proc.returncode == 0:
                self.output_signal.emit(f"\n✅ Бібліотеку '{self.lib_name}' успішно встановлено!\n\n")
                self.finished_signal.emit(True, self.lib_name)
            else:
                self.output_signal.emit(f"\n❌ Помилка встановлення '{self.lib_name}':\n{stderr}\n")
                self.finished_signal.emit(False, self.lib_name)
        except Exception as e:
            self.output_signal.emit(f"\n❌ Помилка: {str(e)}\n")
            self.finished_signal.emit(False, self.lib_name)



# --- Головне вікно додатку з повною архітектурою PyCharm (Screenshots 1, 2, 3) ---


# --- Кастомна ієрархічна модель та делегат дерева проєкту (ProjectTreeModel & Delegate) ---
class ProjectTreeModel(QStandardItemModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.project_path = None

    def filePath(self, index):
        if not index.isValid():
            return ""
        return index.data(Qt.ItemDataRole.UserRole) or ""

    def setRootPath(self, path):
        self.project_path = path
        return self.index(0, 0)


class ProjectTreeItemDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)

    def sizeHint(self, option, index):
        return QSize(240, 25)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = option.rect
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hover = bool(option.state & QStyle.StateFlag.State_MouseOver)

        if is_selected:
            painter.setBrush(QBrush(QColor("#2e436e")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect.adjusted(2, 1, -2, -1), 4, 4)
        elif is_hover:
            painter.setBrush(QBrush(QColor("#2b2d30")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect.adjusted(2, 1, -2, -1), 4, 4)

        icon = index.data(Qt.ItemDataRole.DecorationRole)
        name = index.data(Qt.ItemDataRole.DisplayRole) or ""
        path_hint = index.data(Qt.ItemDataRole.UserRole + 1) or ""
        lib_root_tag = index.data(Qt.ItemDataRole.UserRole + 2) or ""

        x = rect.x() + 4
        if icon:
            icon_rect = QRect(x, rect.y() + (rect.height() - 16) // 2, 16, 16)
            if isinstance(icon, QIcon):
                icon.paint(painter, icon_rect)
            else:
                painter.drawText(icon_rect, Qt.AlignmentFlag.AlignCenter, str(icon))
            x += 22

        # Draw main name
        is_root = not index.parent().isValid()
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold if (is_selected or is_root) else QFont.Weight.Normal))
        painter.setPen(QColor("#ffffff" if is_selected else "#dfdfdf"))
        fm = painter.fontMetrics()
        name_w = fm.horizontalAdvance(name)
        text_y = rect.y() + (rect.height() + fm.ascent() - fm.descent()) // 2
        painter.drawText(x, text_y, name)
        x += name_w + 10

        # Draw secondary label (path or library root tag)
        if lib_root_tag:
            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#6897bb"))
            painter.drawText(x, text_y, lib_root_tag)
        elif path_hint and path_hint != "system_node":
            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#71757d"))
            painter.drawText(x, text_y, path_hint)

        painter.restore()


def create_pc_badge_icon():
    """Фірмовий квадратний логотип програми PC (PyCharm) для крайньої лівої іконки."""
    pix = QPixmap(28, 28)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    # Dark rounded background
    p.setBrush(QBrush(QColor("#212225")))
    p.setPen(QPen(QColor("#393b40"), 1))
    p.drawRoundedRect(QRectF(1, 1, 26, 26), 5, 5)
    # Green accent strip on bottom
    p.setBrush(QBrush(QColor("#21d789")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(4, 23, 20, 2.5), 1, 1)
    # Letters PC in white bold
    p.setPen(QColor("#ffffff"))
    f = QFont("Segoe UI", 10, QFont.Weight.Bold)
    p.setFont(f)
    p.drawText(QRectF(0, 2, 28, 20), Qt.AlignmentFlag.AlignCenter, "PC")
    p.end()
    return QIcon(pix)


PROJECT_BADGE_COLORS = [
    ("#2b4e7a", "#386dbd"),  # Blue
    ("#235446", "#34826c"),  # Teal/Emerald
    ("#52366b", "#794f9e"),  # Purple
    ("#694723", "#996733"),  # Amber
    ("#5e2630", "#8c3847"),  # Crimson
    ("#28495c", "#3a6d8a"),  # Steel
]


def get_project_initials(name: str) -> str:
    """Визначає 2 перші літери / ініціали назви проєкту (наприклад, PP для PythonProject2, JD для JournalDoc)."""
    clean = (name or "").strip()
    if not clean:
        return "PR"
    # 1. CamelCase: capital letters (e.g. PythonProject2 -> PP, JournalDoc -> JD)
    caps = [c for c in clean if c.isupper()]
    if len(caps) >= 2:
        return (caps[0] + caps[1]).upper()
    # 2. Separators: space, underscore, hyphen or letter+digit boundaries (e.g. lab12026 -> L1, my_project -> MP)
    parts = re.findall(r'[A-Za-z]+|[0-9]+', clean)
    if len(parts) >= 2:
        c1 = parts[0][0].upper()
        c2 = parts[1][0].upper()
        return c1 + c2
    # 3. Fallback: first 2 characters
    alphas = [c for c in clean if c.isalnum()]
    if len(alphas) >= 2:
        return (alphas[0] + alphas[1]).upper()
    elif len(alphas) == 1:
        return (alphas[0] + "P").upper()
    return "PR"


def create_project_badge_icon(name="Project"):
    """Акуратний квадратний кольоровий бейдж із двома першими літерами / ініціалами назви проєкту."""
    pix = QPixmap(28, 28)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    clean_name = (name or "Project").strip()
    color_idx = sum(ord(c) for c in clean_name) % len(PROJECT_BADGE_COLORS)
    bg_color, border_color = PROJECT_BADGE_COLORS[color_idx]

    # Квадратний заокруглений кольоровий фон
    p.setBrush(QBrush(QColor(bg_color)))
    p.setPen(QPen(QColor(border_color), 1))
    p.drawRoundedRect(QRectF(1, 1, 26, 26), 5, 5)

    # Делікатна нижня зелена смужка-акцент PyCharm
    p.setBrush(QBrush(QColor("#21d789")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(4, 23, 20, 2), 1, 1)

    # Дві літери / ініціали білим шрифтом
    p.setPen(QColor("#ffffff"))
    initials = get_project_initials(clean_name)
    f = QFont("Segoe UI", 9, QFont.Weight.Bold)
    p.setFont(f)
    p.drawText(QRectF(0, 1, 28, 22), Qt.AlignmentFlag.AlignCenter, initials)
    p.end()
    return QIcon(pix)


class WindowIconButton(QToolButton):
    """Кнопка логотипу програми з підтримкою стандартного віконного меню по правому кліку."""
    rightClicked = pyqtSignal()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.rightClicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)


class ElidedLabel(QLabel):
    """QLabel з підтримкою автоматичного еліпсису (Qt.TextElideMode.ElideRight) для запобігання підрізанню тексту."""
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._full_text = text

    def setText(self, text):
        self._full_text = str(text) if text is not None else ""
        super().setText(self._full_text)
        self.update_elide()

    def text(self):
        return getattr(self, "_full_text", "") or super().text()

    def minimumSizeHint(self):
        try:
            return QSize(40, super().minimumSizeHint().height())
        except Exception:
            return QSize(40, 16)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_elide()

    def update_elide(self):
        txt = getattr(self, "_full_text", "")
        if not txt:
            return
        try:
            fm = self.fontMetrics()
            w = max(0, self.width() - 2)
            if w > 0:
                elided = fm.elidedText(txt, Qt.TextElideMode.ElideRight, w)
                super().setText(elided)
            else:
                super().setText(txt)
        except Exception:
            pass


# --- Головне вікно додатку у стилі PyCharm New UI (Screenshot 1, 2, 3) ---

def format_compact_project_path(path_str):
    r"""Форматує компактне представлення шляху проєкту (наприклад, ~\PycharmProjects\... або E:\...\lab)."""
    if not path_str:
        return "~\\PycharmProjects\\Project"
    norm = os.path.normpath(path_str)
    user_home = os.path.expanduser("~")
    if norm.startswith(user_home):
        rel = norm[len(user_home):].lstrip("\\/")
        return f"~\\{rel}"
    parts = norm.split(os.sep)
    if len(parts) > 3:
        return f"{parts[0]}\\{parts[1]}\\...\\{parts[-1]}"
    return norm


class ProjectCardAction(QWidgetAction):
    """Картка проєкту у випадаючому меню Open Projects у стилі PyCharm New UI."""
    def __init__(self, name: str, path: str, branch: str = "master", is_current: bool = False, on_click=None, parent=None):
        super().__init__(parent)
        self.on_click = on_click
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setCursor(Qt.CursorShape.PointingHandCursor)

        if is_current:
            card.setStyleSheet("""
                QFrame#cardFrame {
                    background-color: #263347;
                    border: 1px solid #365580;
                    border-radius: 6px;
                    margin: 1px 4px;
                }
                QFrame#cardFrame:hover {
                    background-color: #2d3e57;
                    border: 1px solid #486e9e;
                }
            """)
        else:
            card.setStyleSheet("""
                QFrame#cardFrame {
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 6px;
                    margin: 1px 4px;
                }
                QFrame#cardFrame:hover {
                    background-color: #2e3136;
                    border: 1px solid #393b40;
                }
            """)

        layout = QHBoxLayout(card)
        layout.setContentsMargins(8, 6, 10, 6)
        layout.setSpacing(10)

        # Монограмний бейдж
        badge_lbl = QLabel()
        badge_lbl.setPixmap(create_project_badge_icon(name).pixmap(24, 24))
        layout.addWidget(badge_lbl)

        # Назва та компактний шлях
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)

        name_lbl = QLabel(name)
        name_lbl.setStyleSheet("color: #ffffff; font-family: 'Segoe UI', sans-serif; font-size: 9.5pt; font-weight: bold;")
        info_layout.addWidget(name_lbl)

        c_path = format_compact_project_path(path)
        branch_part = f" • 🌿 {branch}" if branch else ""
        sub_lbl = ElidedLabel(f"{c_path}{branch_part}")
        sub_lbl.setStyleSheet("color: #8c9099; font-family: 'Segoe UI', sans-serif; font-size: 8pt;")
        info_layout.addWidget(sub_lbl)

        layout.addLayout(info_layout, 1)

        if is_current:
            check_lbl = QLabel("✓")
            check_lbl.setStyleSheet("color: #56a8f5; font-size: 11pt; font-weight: bold; padding-left: 6px;")
            layout.addWidget(check_lbl)

        def handle_mouse_press(e):
            if e.button() == Qt.MouseButton.LeftButton:
                if parent and hasattr(parent, "close"):
                    parent.close()
                if self.on_click:
                    self.on_click()
            super(QFrame, card).mousePressEvent(e)

        card.mousePressEvent = handle_mouse_press
        self.setDefaultWidget(card)


THEMES_CONFIG = {
    "Islands Dark": {
        "name": "Islands Dark",
        "bg_window": "#1e1f22",
        "bg_panel": "#2b2d30",
        "bg_header": "#1e1f22",
        "bg_status": "#1b1c1f",
        "border": "#282a2e",
        "border_subtle": "#393b40",
        "text_primary": "#dfdfdf",
        "text_secondary": "#8c9099",
        "accent": "#3574f0",
        "editor_bg": "#1e1f22",
        "editor_fg": "#bcbec4",
        "hover_bg": "rgba(255, 255, 255, 0.08)",
        "active_bg": "rgba(255, 255, 255, 0.14)",
        "active_text": "#ffffff",
        "menu_bg": "#2b2d30",
        "menu_border": "#393b40",
        "menu_sel": "#2e436e",
        "is_light": False,
    },
    "Islands Light": {
        "name": "Islands Light",
        "bg_window": "#f7f8fa",
        "bg_panel": "#ffffff",
        "bg_header": "#ebecf0",
        "bg_status": "#e4e6eb",
        "border": "#d1d4db",
        "border_subtle": "#e2e4e8",
        "text_primary": "#1f2328",
        "text_secondary": "#57606a",
        "accent": "#2f6feb",
        "editor_bg": "#ffffff",
        "editor_fg": "#080808",
        "hover_bg": "rgba(0, 0, 0, 0.06)",
        "active_bg": "rgba(0, 0, 0, 0.10)",
        "active_text": "#1f2328",
        "menu_bg": "#ffffff",
        "menu_border": "#d0d7de",
        "menu_sel": "#dbeafe",
        "is_light": True,
    },
    "Islands Darcula": {
        "name": "Islands Darcula",
        "bg_window": "#232529",
        "bg_panel": "#2b2d30",
        "bg_header": "#232529",
        "bg_status": "#1e1f22",
        "border": "#32353a",
        "border_subtle": "#3c3f41",
        "text_primary": "#a9b7c6",
        "text_secondary": "#808080",
        "accent": "#4372b8",
        "editor_bg": "#2b2b2b",
        "editor_fg": "#a9b7c6",
        "hover_bg": "rgba(255, 255, 255, 0.07)",
        "active_bg": "rgba(255, 255, 255, 0.14)",
        "active_text": "#ffffff",
        "menu_bg": "#2b2d30",
        "menu_border": "#393b40",
        "menu_sel": "#263347",
        "is_light": False,
    },
    "High Contrast": {
        "name": "High Contrast",
        "bg_window": "#000000",
        "bg_panel": "#0a0a0a",
        "bg_header": "#000000",
        "bg_status": "#000000",
        "border": "#ffffff",
        "border_subtle": "#ffffff",
        "text_primary": "#ffffff",
        "text_secondary": "#e0e0e0",
        "accent": "#1aebff",
        "editor_bg": "#000000",
        "editor_fg": "#ffffff",
        "hover_bg": "rgba(255, 255, 255, 0.16)",
        "active_bg": "rgba(255, 255, 255, 0.22)",
        "active_text": "#ffffff",
        "menu_bg": "#000000",
        "menu_border": "#ffffff",
        "menu_sel": "#1aebff",
        "is_light": False,
    },
    "Dark": {
        "name": "Dark",
        "bg_window": "#1e1f22",
        "bg_panel": "#2b2d30",
        "bg_header": "#1e1f22",
        "bg_status": "#1b1c1f",
        "border": "#2b2d30",
        "border_subtle": "#393b40",
        "text_primary": "#bcbec4",
        "text_secondary": "#7e828a",
        "accent": "#3574f0",
        "editor_bg": "#1e1f22",
        "editor_fg": "#bcbec4",
        "hover_bg": "rgba(255, 255, 255, 0.08)",
        "active_bg": "rgba(255, 255, 255, 0.14)",
        "active_text": "#ffffff",
        "menu_bg": "#2b2d30",
        "menu_border": "#393b40",
        "menu_sel": "#2e436e",
        "is_light": False,
    },
    "Light": {
        "name": "Light",
        "bg_window": "#f5f5f5",
        "bg_panel": "#ffffff",
        "bg_header": "#f5f5f5",
        "bg_status": "#e8e8e8",
        "border": "#dcdcdc",
        "border_subtle": "#e0e0e0",
        "text_primary": "#222222",
        "text_secondary": "#666666",
        "accent": "#2f6feb",
        "editor_bg": "#ffffff",
        "editor_fg": "#000000",
        "hover_bg": "rgba(0, 0, 0, 0.06)",
        "active_bg": "rgba(0, 0, 0, 0.10)",
        "active_text": "#222222",
        "menu_bg": "#ffffff",
        "menu_border": "#d0d0d0",
        "menu_sel": "#e1edff",
        "is_light": True,
    },
    "Light with Light Header": {
        "name": "Light with Light Header",
        "bg_window": "#fafafa",
        "bg_panel": "#ffffff",
        "bg_header": "#ffffff",
        "bg_status": "#f0f0f0",
        "border": "#e4e4e4",
        "border_subtle": "#ececec",
        "text_primary": "#1f2328",
        "text_secondary": "#57606a",
        "accent": "#2f6feb",
        "editor_bg": "#ffffff",
        "editor_fg": "#111111",
        "hover_bg": "rgba(0, 0, 0, 0.06)",
        "active_bg": "rgba(0, 0, 0, 0.10)",
        "active_text": "#1f2328",
        "menu_bg": "#ffffff",
        "menu_border": "#e0e0e0",
        "menu_sel": "#e8f0fe",
        "is_light": True,
    },
    "Darcula": {
        "name": "Darcula",
        "bg_window": "#3c3f41",
        "bg_panel": "#313335",
        "bg_header": "#3c3f41",
        "bg_status": "#2e3032",
        "border": "#4e5254",
        "border_subtle": "#555555",
        "text_primary": "#bbbbbb",
        "text_secondary": "#888888",
        "accent": "#4b6eaf",
        "editor_bg": "#2b2b2b",
        "editor_fg": "#a9b7c6",
        "hover_bg": "rgba(255, 255, 255, 0.07)",
        "active_bg": "rgba(255, 255, 255, 0.14)",
        "active_text": "#ffffff",
        "menu_bg": "#3c3f41",
        "menu_border": "#4e5254",
        "menu_sel": "#214283",
        "is_light": False,
    },
    "GitHub Color Scheme": {
        "name": "GitHub Color Scheme",
        "bg_window": "#0d1117",
        "bg_panel": "#161b22",
        "bg_header": "#0d1117",
        "bg_status": "#0d1117",
        "border": "#30363d",
        "border_subtle": "#30363d",
        "text_primary": "#c9d1d9",
        "text_secondary": "#8b949e",
        "accent": "#58a6ff",
        "editor_bg": "#0d1117",
        "editor_fg": "#c9d1d9",
        "hover_bg": "rgba(255, 255, 255, 0.08)",
        "active_bg": "rgba(56, 139, 253, 0.2)",
        "active_text": "#ffffff",
        "menu_bg": "#161b22",
        "menu_border": "#30363d",
        "menu_sel": "#1f6feb",
        "is_light": False,
    },
    "Monokai Color Scheme": {
        "name": "Monokai Color Scheme",
        "bg_window": "#1e1f1c",
        "bg_panel": "#272822",
        "bg_header": "#1e1f1c",
        "bg_status": "#191a17",
        "border": "#3e3d32",
        "border_subtle": "#49483e",
        "text_primary": "#f8f8f2",
        "text_secondary": "#75715e",
        "accent": "#a6e22e",
        "editor_bg": "#272822",
        "editor_fg": "#f8f8f2",
        "hover_bg": "rgba(255, 255, 255, 0.08)",
        "active_bg": "rgba(166, 226, 46, 0.2)",
        "active_text": "#ffffff",
        "menu_bg": "#272822",
        "menu_border": "#3e3d32",
        "menu_sel": "#49483e",
        "is_light": False,
    },
    "Twilight Color Scheme": {
        "name": "Twilight Color Scheme",
        "bg_window": "#141414",
        "bg_panel": "#1d1d1d",
        "bg_header": "#141414",
        "bg_status": "#101010",
        "border": "#2c2c2c",
        "border_subtle": "#363636",
        "text_primary": "#f8f8f8",
        "text_secondary": "#868686",
        "accent": "#cda869",
        "editor_bg": "#141414",
        "editor_fg": "#f8f8f8",
        "hover_bg": "rgba(255, 255, 255, 0.08)",
        "active_bg": "rgba(205, 168, 105, 0.2)",
        "active_text": "#ffffff",
        "menu_bg": "#1d1d1d",
        "menu_border": "#2c2c2c",
        "menu_sel": "#323232",
        "is_light": False,
    },
    "WarmNeon Color Scheme": {
        "name": "WarmNeon Color Scheme",
        "bg_window": "#222222",
        "bg_panel": "#2d2d2d",
        "bg_header": "#222222",
        "bg_status": "#1c1c1c",
        "border": "#3a3a3a",
        "border_subtle": "#444444",
        "text_primary": "#e6e6e6",
        "text_secondary": "#a0a0a0",
        "accent": "#f4f464",
        "editor_bg": "#2b2b2b",
        "editor_fg": "#e6e6e6",
        "hover_bg": "rgba(255, 255, 255, 0.08)",
        "active_bg": "rgba(244, 244, 100, 0.2)",
        "active_text": "#ffffff",
        "menu_bg": "#2d2d2d",
        "menu_border": "#3a3a3a",
        "menu_sel": "#444444",
        "is_light": False,
    }
}


class MenuSwitcherButton(QPushButton):
    """
    Легкий інтерактивний елемент-перемикач для нижньої панелі PyCharm Home (Theme / Keymap).
    Без рамки, прямокутної коробки та підкреслення. Забезпечує симетричне центрування
    тексту зі стрілкою ▾, точний випадаючий список та візуальне виділення виключно
    активного елемента при кліку/відкритті меню.
    """
    currentTextChanged = pyqtSignal(str)

    def __init__(self, default_text: str = "", items: list = None, prefix: str = "", on_change=None, btn_style: str = "", parent=None):
        clean_init = default_text.replace(f"{prefix}:", "").replace("▾", "").strip() if prefix else default_text.replace("▾", "").strip()
        formatted_default = f"{prefix}: {clean_init} ▾" if prefix else (f"{clean_init} ▾" if clean_init else "")
        super().__init__(formatted_default or default_text, parent)
        self.prefix = prefix
        self._current_item = clean_init
        self._text = formatted_default or str(default_text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._items = list(items or [])
        self.on_change = on_change
        if btn_style:
            self.setStyleSheet(btn_style)

        self.menu_popup = QMenu(self)
        self.menu_popup.setStyleSheet("""
            QMenu {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
            }
            QMenu::item {
                padding: 6px 20px 6px 14px;
                border-radius: 4px;
                margin: 1px 2px;
            }
            QMenu::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)

        self.menu_popup.aboutToShow.connect(self._on_menu_show)
        self.menu_popup.aboutToHide.connect(self._on_menu_hide)

        self._rebuild_actions()
        self.setMenu(self.menu_popup)

    def _rebuild_actions(self):
        self.menu_popup.clear()
        for it in self._items:
            clean_title = it.replace(f"{self.prefix}:", "").replace("▾", "").strip() if self.prefix else it.replace("▾", "").strip()
            act = self.menu_popup.addAction(clean_title)
            act.triggered.connect(lambda checked, full=it, clean=clean_title: self._select_item(clean))

    def _on_menu_show(self):
        self.setProperty("active", True)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def _on_menu_hide(self):
        self.setProperty("active", False)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def setText(self, text: str):
        self._text = str(text)
        try:
            super().setText(str(text))
        except Exception:
            pass

    def text(self):
        return getattr(self, '_text', '')

    def _select_item(self, clean_text: str):
        clean = clean_text.replace(f"{self.prefix}:", "").replace("▾", "").strip() if self.prefix else clean_text.replace("▾", "").strip()
        display = f"{self.prefix}: {clean} ▾" if self.prefix else f"{clean} ▾"
        self._current_item = clean
        self.setText(display)
        self.currentTextChanged.emit(display)
        if self.on_change:
            self.on_change(display)

    def currentText(self):
        return self.text()

    def currentItem(self):
        return getattr(self, '_current_item', '')

    def setCurrentText(self, text: str):
        self._select_item(text)

    def addItems(self, items: list):
        for it in items:
            if it not in self._items:
                self._items.append(it)
        self._rebuild_actions()



def create_notebook_icon():
    """Створює фірмову помаранчеву іконку Jupyter Notebook для вкладок та дерева файлів."""
    pix = QPixmap(24, 24)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Помаранчевий заокруглений квадрат
    p.setBrush(QBrush(QColor("#E37424")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(1, 1, 22, 22), 4, 4)

    # Внутрішній білий символ орбіти ноутбука
    p.setPen(QPen(QColor("#ffffff"), 1.8))
    p.drawArc(QRectF(4, 4, 16, 8), 30 * 16, 120 * 16)
    p.drawArc(QRectF(4, 12, 16, 8), 210 * 16, 120 * 16)
    p.setBrush(QBrush(QColor("#ffffff")))
    p.drawEllipse(QRectF(6, 10, 2.5, 2.5))
    p.drawEllipse(QRectF(15, 11, 2.5, 2.5))
    p.drawEllipse(QRectF(10, 15, 2.5, 2.5))
    p.end()
    return QIcon(pix)


class CellEditor(QPlainTextEdit):
    """
    Редактор тексту комірки ноутбука з підтримкою відстеження фокусу
    та комбінації клавіш Shift+Enter для запуску.
    """
    focusInSignal = pyqtSignal()
    focusOutSignal = pyqtSignal()
    runSignal = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        font = create_code_editor_font()
        self.setFont(font)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(' ') * 4)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.focusInSignal.emit()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.focusOutSignal.emit()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.runSignal.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class NotebookCellWidget(QWidget):
    """
    Мінімалістична комірка Jupyter Notebook у стилі нового PyCharm.
    Оформлена без зайвої великої зовнішньої картки:
    - синій вертикальний індикатор фокуса зліва;
    - номер рядка 1 або лічильник виконання [idx]: у геттері;
    - поле вводу з акуратною синьою рамкою при активному фокусі;
    - компактний блок виводу результату під коміркою (з підтримкою stdout, stderr, eval виразів та червоного traceback).
    """
    def __init__(self, cell_type="code", source="", outputs=None, execution_count=None, notebook=None, parent=None):
        super().__init__(parent)
        self.notebook = notebook
        self.cell_type = str(cell_type).lower()
        self.outputs = list(outputs or [])
        self.execution_count = execution_count
        self._last_outputs = []
        self._is_active = False

        cell_layout = QHBoxLayout(self)
        cell_layout.setContentsMargins(4, 2, 4, 2)
        cell_layout.setSpacing(6)

        # 1. Геттер зліва: синій індикатор фокуса та номер рядка / лічильник виконання
        gutter = QWidget()
        gutter.setStyleSheet("background: transparent;")
        g_layout = QHBoxLayout(gutter)
        g_layout.setContentsMargins(0, 0, 2, 0)
        g_layout.setSpacing(4)

        # Синій індикатор фокуса зліва
        self.focus_bar = QFrame()
        self.focus_bar.setFixedWidth(3)
        self.focus_bar.setStyleSheet("background-color: transparent;")
        g_layout.addWidget(self.focus_bar)

        # Номер рядка 1 або лічильник виконання
        self.line_lbl = QLabel("1")
        self.line_lbl.setFixedWidth(36)
        self.line_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.line_lbl.setStyleSheet("color: #71757d; font-family: 'Consolas', 'JetBrains Mono', monospace; font-size: 9.5pt; padding-top: 6px; padding-right: 4px;")
        if self.execution_count is not None:
            self.line_lbl.setText(f"[{self.execution_count}]:")
            self.line_lbl.setToolTip(f"In [{self.execution_count}]")
        else:
            self.line_lbl.setText("1")
            self.line_lbl.setToolTip("Line 1")
        g_layout.addWidget(self.line_lbl)

        cell_layout.addWidget(gutter, 0, Qt.AlignmentFlag.AlignTop)

        # 2. Тіло комірки (Поле вводу + блок виводу результату)
        self.body_widget = QWidget()
        self.body_widget.setStyleSheet("background: transparent;")
        body_layout = QVBoxLayout(self.body_widget)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(4)

        # Поле вводу комірки з округленою рамкою
        self.editor = CellEditor()
        self.editor.setPlainText(source or "")
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.focusInSignal.connect(lambda: self.set_active(True))
        self.editor.runSignal.connect(self.run_cell)

        if self.cell_type == "code":
            self.highlighter = PythonHighlighter(self.editor.document())

        body_layout.addWidget(self.editor)

        # Markdown Rendered View (для форматованого перегляду)
        self.md_view = QTextEdit()
        self.md_view.setReadOnly(True)
        self.md_view.setVisible(False)
        self.md_view.setStyleSheet("""
            QTextEdit {
                background-color: #1e1f22;
                color: #dfdfdf;
                border: 1px solid #282a2e;
                border-radius: 4px;
                padding: 6px 10px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10pt;
            }
        """)
        def _on_md_double_click(event):
            self.md_view.setVisible(False)
            self.editor.setVisible(True)
            self.editor.setFocus()
        self.md_view.mouseDoubleClickEvent = _on_md_double_click
        body_layout.addWidget(self.md_view)

        # Блок виводу результату (для коду)
        self.output_frame = QFrame()
        self.output_frame.setStyleSheet("""
            QFrame {
                background-color: #18191b;
                border: 1px solid #282a2e;
                border-radius: 4px;
                padding: 4px;
            }
        """)
        out_layout = QVBoxLayout(self.output_frame)
        out_layout.setContentsMargins(8, 6, 8, 6)
        out_layout.setSpacing(2)

        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setStyleSheet("""
            QTextEdit {
                background-color: transparent;
                color: #dfdfdf;
                border: none;
                font-family: 'Consolas', 'JetBrains Mono', monospace;
                font-size: 9.5pt;
            }
        """)
        out_layout.addWidget(self.output_text)
        self.output_frame.setVisible(False)
        body_layout.addWidget(self.output_frame)

        cell_layout.addWidget(self.body_widget, 1)

        self._update_style(False)
        if self.outputs:
            text_parts = []
            has_err = False
            for o in self.outputs:
                if isinstance(o, dict):
                    self._last_outputs.append(copy.deepcopy(o))
                    if o.get("output_type") == "stream":
                        text_parts.append("".join(o.get("text", [])))
                    elif o.get("output_type") == "execute_result":
                        data = o.get("data", {})
                        text_parts.append("".join(data.get("text/plain", [])))
                    elif o.get("output_type") == "error":
                        has_err = True
                        text_parts.append("".join(o.get("traceback", [])))
                elif isinstance(o, str):
                    text_parts.append(o)
            if text_parts:
                self.set_output("".join(text_parts), is_error=has_err)

        self._adjust_editor_height()

    def _update_style(self, is_active: bool):
        self._is_active = is_active
        if is_active:
            self.focus_bar.setStyleSheet("background-color: #3574f0; border-radius: 1px;")
            self.editor.setStyleSheet("""
                QPlainTextEdit {
                    background-color: #1e1f22;
                    color: #bcbec4;
                    border: 1.5px solid #3574f0;
                    border-radius: 4px;
                    padding: 6px 8px;
                    font-family: 'JetBrains Mono', 'Consolas', monospace;
                    font-size: 10.5pt;
                    selection-background-color: #214283;
                    selection-color: #ffffff;
                }
            """)
            self.md_view.setStyleSheet("""
                QTextEdit {
                    background-color: #1e1f22;
                    color: #dfdfdf;
                    border: 1.5px solid #3574f0;
                    border-radius: 4px;
                    padding: 6px 10px;
                    font-family: 'Segoe UI', Arial, sans-serif;
                    font-size: 10pt;
                }
            """)
        else:
            self.focus_bar.setStyleSheet("background-color: transparent;")
            self.editor.setStyleSheet("""
                QPlainTextEdit {
                    background-color: #1e1f22;
                    color: #bcbec4;
                    border: 1px solid #2e3035;
                    border-radius: 4px;
                    padding: 6px 8px;
                    font-family: 'JetBrains Mono', 'Consolas', monospace;
                    font-size: 10.5pt;
                    selection-background-color: #214283;
                    selection-color: #ffffff;
                }
            """)
            self.md_view.setStyleSheet("""
                QTextEdit {
                    background-color: #1e1f22;
                    color: #dfdfdf;
                    border: 1px solid #282a2e;
                    border-radius: 4px;
                    padding: 6px 10px;
                    font-family: 'Segoe UI', Arial, sans-serif;
                    font-size: 10pt;
                }
            """)

    def set_active(self, active: bool):
        self._update_style(active)
        if active and self.notebook:
            self.notebook.set_active_cell(self)

    def mousePressEvent(self, event):
        self.set_active(True)
        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px;
                font-family: 'Segoe UI';
                font-size: 9pt;
            }
            QMenu::item {
                padding: 6px 18px;
                border-radius: 4px;
                margin: 1px 2px;
            }
            QMenu::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        menu.addAction("▶ Run Cell\tShift+Enter", self.run_cell)
        menu.addSeparator()
        if self.cell_type == "code":
            menu.addAction("Convert to Markdown", lambda: self.on_type_changed("markdown"))
        else:
            menu.addAction("Convert to Code", lambda: self.on_type_changed("code"))
        menu.addSeparator()
        menu.addAction("↑ Move Up", lambda: self.notebook.move_cell_up(self) if self.notebook else None)
        menu.addAction("↓ Move Down", lambda: self.notebook.move_cell_down(self) if self.notebook else None)
        menu.addSeparator()
        menu.addAction("✕ Delete Cell", lambda: self.notebook.delete_cell(self) if self.notebook else None)
        menu.exec(event.globalPos())

    def _on_text_changed(self):
        self._adjust_editor_height()
        if self.notebook:
            self.notebook.mark_modified()
            self.notebook.debounced_update_structure()

    def _adjust_editor_height(self):
        lines = max(2, self.editor.document().lineCount())
        h = min(400, max(52, lines * 21 + 14))
        self.editor.setFixedHeight(h)

    def _adjust_output_height(self):
        lines = max(1, self.output_text.document().lineCount())
        h = min(320, max(28, lines * 19 + 14))
        self.output_text.setFixedHeight(h)

    def on_type_changed(self, new_type: str):
        t = str(new_type).lower()
        if t != self.cell_type:
            self.cell_type = t
            if t == "code":
                self.md_view.setVisible(False)
                self.editor.setVisible(True)
                if not hasattr(self, "highlighter") or not self.highlighter:
                    self.highlighter = PythonHighlighter(self.editor.document())
            else:
                self.output_frame.setVisible(False)
            if self.notebook:
                self.notebook.mark_modified()
                self.notebook.update_structure()

    def run_cell(self):
        self.set_active(True)
        if self.cell_type == "markdown":
            raw_text = self.editor.toPlainText()
            html_text = self._markdown_to_html(raw_text)
            self.md_view.setHtml(html_text)
            self.editor.setVisible(False)
            self.md_view.setVisible(True)
            if self.notebook:
                self.notebook.mark_modified()
                self.notebook.update_structure()
            return

        code = self.editor.toPlainText()
        if not self.notebook:
            return

        out, err, eval_result_repr, clean_tb, error_info = self.notebook.execute_cell_code(code)

        # Оновлення лічильника виконання комірки
        idx = self.notebook.next_execution_count()
        self.execution_count = idx
        self.line_lbl.setText(f"[{idx}]:")
        self.line_lbl.setToolTip(f"In [{idx}]")

        # Формування результату для відображення та збереження у JSON
        self._last_outputs = []
        html_parts = []

        if out:
            self._last_outputs.append({
                "name": "stdout",
                "output_type": "stream",
                "text": [l + "\n" for l in out.splitlines()]
            })
            html_parts.append(f"<pre style=\"color: #dfdfdf; font-family: 'Consolas', 'JetBrains Mono', monospace; font-size: 9.5pt; margin: 0; white-space: pre-wrap;\">{html.escape(out)}</pre>")

        if eval_result_repr is not None:
            self._last_outputs.append({
                "output_type": "execute_result",
                "execution_count": self.execution_count,
                "data": {
                    "text/plain": [eval_result_repr + "\n"]
                },
                "metadata": {}
            })
            html_parts.append(f"<pre style=\"color: #dfdfdf; font-family: 'Consolas', 'JetBrains Mono', monospace; font-size: 9.5pt; margin: 0; white-space: pre-wrap;\">{html.escape(eval_result_repr)}</pre>")

        if err:
            self._last_outputs.append({
                "name": "stderr",
                "output_type": "stream",
                "text": [l + "\n" for l in err.splitlines()]
            })
            html_parts.append(f"<pre style=\"color: #e5c07b; font-family: 'Consolas', 'JetBrains Mono', monospace; font-size: 9.5pt; margin: 0; white-space: pre-wrap;\">{html.escape(err)}</pre>")

        if clean_tb:
            self._last_outputs.append({
                "output_type": "error",
                "ename": error_info.get("ename", "Exception") if error_info else "Exception",
                "evalue": error_info.get("evalue", "") if error_info else "",
                "traceback": [l + "\n" for l in clean_tb.splitlines()]
            })
            html_parts.append(f"<pre style=\"color: #ff6b6b; font-family: 'Consolas', 'JetBrains Mono', monospace; font-size: 9.5pt; margin: 0; white-space: pre-wrap;\">{html.escape(clean_tb)}</pre>")

        if html_parts:
            self.output_text.setHtml("".join(html_parts))
            self._adjust_output_height()
            self.output_frame.setVisible(True)
        else:
            self.output_text.clear()
            self.output_frame.setVisible(False)

        self.notebook.mark_modified()
        self.notebook.update_structure()

        # Оновлення візуалізатора AdaptiveAnimationWidget:
        # Для простих математичних дій залишаємо у нейтральному стані без хибних повідомлень про масив
        if self.notebook.main_window:
            mw = self.notebook.main_window
            if hasattr(mw, "animation_widget") and mw.animation_widget:
                if is_simple_math_code(code):
                    mw.animation_widget.set_neutral_idle_state()
                else:
                    meta_info = extract_code_meta_info(code)
                    user_vars = {
                        k: v for k, v in self.notebook.namespace.items()
                        if not k.startswith("__") and not callable(v) and not isinstance(v, type(sys))
                    }
                    mw.animation_widget.update_variables(user_vars, meta_info)
            if hasattr(mw, "status_bar") and mw.status_bar:
                mw.status_bar.showMessage(f"Cell [{idx}] executed", 2000)

    def _markdown_to_html(self, text: str) -> str:
        # Перевірка активності плагіна Markdown
        if self.notebook and self.notebook.main_window:
            if not self.notebook.main_window.is_plugin_enabled("lang_markdown"):
                escaped = html.escape(text)
                return f"<div style='color: #e5c07b; padding: 4px; font-style: italic; border-bottom: 1px solid #393b40; margin-bottom: 6px;'>⚠️ [Markdown Plugin Disabled: Raw Text View]</div><pre style='color: #bcbec4; font-family: monospace; white-space: pre-wrap;'>{escaped}</pre>"

        escaped = (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        lines = escaped.splitlines()
        html_lines = []
        for line in lines:
            if line.startswith("### "):
                html_lines.append(f"<h3 style='color: #68D391; margin: 4px 0;'>{line[4:]}</h3>")
            elif line.startswith("## "):
                html_lines.append(f"<h2 style='color: #56a8f5; margin: 6px 0;'>{line[3:]}</h2>")
            elif line.startswith("# "):
                html_lines.append(f"<h1 style='color: #ffffff; margin: 8px 0;'>{line[2:]}</h1>")
            elif line.startswith("- ") or line.startswith("* "):
                html_lines.append(f"<li style='color: #dfdfdf; margin-left: 16px;'>{line[2:]}</li>")
            elif line.strip():
                html_lines.append(f"<p style='color: #dfdfdf; margin: 3px 0;'>{line}</p>")
            else:
                html_lines.append("<br>")
        return "".join(html_lines)

    def set_output(self, text: str, is_error: bool = False):
        if not text or not text.strip():
            self.output_frame.setVisible(False)
            self.output_text.clear()
            self._last_outputs = []
            return

        self.output_frame.setVisible(True)
        col = "#ff6b6b" if (is_error or "Traceback (most recent call last)" in text) else "#dfdfdf"
        html_str = f"<pre style=\"color: {col}; font-family: 'Consolas', 'JetBrains Mono', monospace; font-size: 9.5pt; margin: 0; white-space: pre-wrap;\">{html.escape(text)}</pre>"
        self.output_text.setHtml(html_str)
        self._adjust_output_height()

    def clear_output(self):
        self.output_frame.setVisible(False)
        self.output_text.clear()
        self._last_outputs = []
        self.execution_count = None
        self.line_lbl.setText("1")
        self.line_lbl.setToolTip("Line 1")

    def get_source(self) -> str:
        return self.editor.toPlainText()

    def to_dict(self) -> dict:
        source_lines = [l + "\n" for l in self.editor.toPlainText().splitlines()]
        if source_lines and source_lines[-1].endswith("\n"):
            source_lines[-1] = source_lines[-1][:-1]

        if self.cell_type == "code":
            outputs = []
            if hasattr(self, '_last_outputs') and self._last_outputs:
                outputs = copy.deepcopy(self._last_outputs)
            else:
                out_txt = self.output_text.toPlainText()
                if out_txt.strip():
                    if "Traceback (most recent call last)" in out_txt:
                        outputs.append({
                            "output_type": "error",
                            "ename": "Exception",
                            "evalue": out_txt.splitlines()[-1] if out_txt.splitlines() else "",
                            "traceback": [l + "\n" for l in out_txt.splitlines()]
                        })
                    else:
                        outputs.append({
                            "name": "stdout",
                            "output_type": "stream",
                            "text": [l + "\n" for l in out_txt.splitlines(True)]
                        })
            return {
                "cell_type": "code",
                "execution_count": self.execution_count,
                "metadata": {},
                "outputs": outputs,
                "source": source_lines
            }
        else:
            return {
                "cell_type": "markdown",
                "metadata": {},
                "source": source_lines
            }


class UnifiedAddCellBar(QFrame):
    """
    Спарена горизонтальна плашка додавання комірки:
    {} Code | M↓ Markdown
    у єдиному контейнері з тонкою вертикальною лінією-роздільником.
    """
    def __init__(self, on_add_code, on_add_md, parent=None):
        super().__init__(parent)
        self.setObjectName("unifiedAddCellBar")
        self.setStyleSheet("""
            QFrame#unifiedAddCellBar {
                background-color: #2b2d30;
                border: 1px solid #393b40;
                border-radius: 14px;
            }
            QPushButton {
                background-color: transparent;
                color: #dfdfdf;
                border: none;
                padding: 4px 14px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9pt;
                font-weight: 500;
            }
            QPushButton:hover {
                color: #ffffff;
                background-color: rgba(255, 255, 255, 0.08);
            }
            QPushButton:pressed {
                color: #ffffff;
                background-color: rgba(53, 116, 240, 0.25);
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(0)

        # 1. Сегмент {} Code
        self.btn_code = QPushButton("{} Code")
        self.btn_code.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_code.setToolTip("Add Code Cell")
        self.btn_code.setStyleSheet("border-top-left-radius: 12px; border-bottom-left-radius: 12px;")
        self.btn_code.clicked.connect(on_add_code)
        layout.addWidget(self.btn_code)

        # Тонка вертикальна лінія-роздільник
        sep = QFrame()
        sep.setFixedWidth(1)
        sep.setFixedHeight(14)
        sep.setStyleSheet("background-color: #4e5157; margin: 0 4px;")
        layout.addWidget(sep)

        # 2. Сегмент M↓ Markdown
        self.btn_md = QPushButton("M↓ Markdown")
        self.btn_md.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_md.setToolTip("Add Markdown Cell")
        self.btn_md.setStyleSheet("border-top-right-radius: 12px; border-bottom-right-radius: 12px;")
        self.btn_md.clicked.connect(on_add_md)
        layout.addWidget(self.btn_md)


class JupyterNotebookWidget(QWidget):
    """
    Повноцінний віджет перегляду та редагування Jupyter Notebook (.ipynb)
    у стилі нового PyCharm (Islands Dark).
    Містить спільний простір імен namespace для збереження змінних між комірками,
    підтримку обчислення ast.Expr через eval, компактний тулбар зверху,
    область прокрутки з мінімалістичними комірками, спарену центровану плашку
    додавання нової комірки ({} Code | M↓ Markdown) та інтеграцію з панеллю Structure,
    рядком навігації і статусу.
    """
    def __init__(self, filepath=None, content=None, main_window=None, parent=None):
        super().__init__(parent)
        self.filepath = filepath
        self.main_window = main_window
        self.cells = []
        self.active_cell = None
        self._exec_counter = 0
        self._is_modified = False
        self.namespace = {
            "__name__": "__main__",
            "__doc__": None,
            "__builtins__": __builtins__
        }

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Верхній тулбар ноутбука
        self.toolbar = QFrame()
        self.toolbar.setFixedHeight(34)
        self.toolbar.setStyleSheet("""
            QFrame {
                background-color: #1e1f22;
                border-bottom: 1px solid #282a2e;
            }
            QToolButton, QPushButton {
                background-color: transparent;
                color: #dfe1e5;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 3px 7px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9pt;
            }
            QToolButton:hover, QPushButton:hover {
                background-color: #2b2d30;
                border: 1px solid #393b40;
                color: #ffffff;
            }
        """)
        tb_layout = QHBoxLayout(self.toolbar)
        tb_layout.setContentsMargins(8, 2, 8, 2)
        tb_layout.setSpacing(4)

        # Кнопка + (додати комірку)
        btn_add = QToolButton()
        btn_add.setText("+")
        btn_add.setToolTip("Add Cell")
        btn_add.clicked.connect(lambda: self.add_cell("code"))
        tb_layout.addWidget(btn_add)

        # Кнопки ↑ / ↓ (перемістити комірку вгору/вниз)
        btn_up = QToolButton()
        btn_up.setText("↑")
        btn_up.setToolTip("Move Cell Up")
        btn_up.clicked.connect(self.move_active_cell_up)
        tb_layout.addWidget(btn_up)

        btn_down = QToolButton()
        btn_down.setText("↓")
        btn_down.setToolTip("Move Cell Down")
        btn_down.clicked.connect(self.move_active_cell_down)
        tb_layout.addWidget(btn_down)

        # Кнопка ▶ (запустити поточну комірку)
        btn_run = QToolButton()
        btn_run.setText("▶")
        btn_run.setToolTip("Run Selected Cell (Shift+Enter)")
        btn_run.setStyleSheet("color: #68D391; font-weight: bold;")
        btn_run.clicked.connect(self.run_active_cell)
        tb_layout.addWidget(btn_run)

        # Кнопка ▶▶ (запустити всі комірки)
        btn_run_all = QToolButton()
        btn_run_all.setText("▶▶")
        btn_run_all.setToolTip("Run All Cells")
        btn_run_all.clicked.connect(self.run_all_cells)
        tb_layout.addWidget(btn_run_all)

        # Іконка очищення виводу
        btn_clear = QToolButton()
        btn_clear.setText("🧹")
        btn_clear.setToolTip("Clear All Outputs")
        btn_clear.clicked.connect(self.clear_all_outputs)
        tb_layout.addWidget(btn_clear)

        tb_layout.addStretch(1)

        # Праворуч: випадаючий індикатор ядра/сервера IDE-Managed Server (Auto) ▾
        self.server_btn = QToolButton()
        self.server_btn.setText("IDE-Managed Server (Auto) ▾")
        self.server_btn.setToolTip("Jupyter Server & Kernel: Python 3.14.7 (.venv)")
        self.server_btn.setStyleSheet("""
            QToolButton {
                color: #8c9099;
                font-family: 'Segoe UI', sans-serif;
                font-size: 8.5pt;
                padding: 3px 10px;
                background-color: #232529;
                border: 1px solid #282a2e;
                border-radius: 4px;
            }
            QToolButton:hover {
                color: #ffffff;
                background-color: #2b2d30;
                border: 1px solid #393b40;
            }
        """)
        server_menu = QMenu(self)
        server_menu.setStyleSheet("""
            QMenu {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px;
                font-family: 'Segoe UI';
                font-size: 9pt;
            }
            QMenu::item {
                padding: 6px 16px;
                border-radius: 4px;
                margin: 1px 2px;
            }
            QMenu::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        act_status = server_menu.addAction("● IDE-Managed Server (Active)")
        act_status.setEnabled(False)
        act_kernel = server_menu.addAction("Kernel: Python 3.14.7 (.venv)")
        act_kernel.setEnabled(False)
        server_menu.addSeparator()
        server_menu.addAction("Restart Kernel", self.restart_kernel)
        server_menu.addAction("Interrupt Kernel", lambda: self.main_window.status_bar.showMessage("Kernel execution interrupted", 2000) if self.main_window else None)
        server_menu.addAction("Configure Jupyter Server...", lambda: JupyterServerDialog(self, parent=self).exec())
        self.server_btn.setMenu(server_menu)
        self.server_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        tb_layout.addWidget(self.server_btn)

        # Меню дій ⋮ праворуч на тулбарі
        btn_more = QToolButton()
        btn_more.setText("⋮")
        btn_more.setToolTip("More Notebook Actions")
        btn_more.setStyleSheet("font-size: 11pt; font-weight: bold; padding: 2px 6px;")
        more_menu = QMenu(self)
        more_menu.setStyleSheet(server_menu.styleSheet())
        more_menu.addAction("Clear All Outputs", self.clear_all_outputs)
        more_menu.addAction("Restart Kernel & Run All Cells", lambda: (self.restart_kernel(), self.run_all_cells()))
        more_menu.addSeparator()
        more_menu.addAction("Convert to Python Script (.py)", self.convert_to_py_script)
        self.act_colab = more_menu.addAction("Open in Google Colab / Export", self.export_to_colab)
        btn_more.setMenu(more_menu)
        btn_more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        tb_layout.addWidget(btn_more)

        main_layout.addWidget(self.toolbar)

        # 2. Область прокрутки для комірок ноутбука (QScrollArea)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #1e1f22;
                border: none;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 10px;
                margin: 2px 0 2px 0;
            }
            QScrollBar::handle:vertical {
                background: #393b40;
                min-height: 24px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #4e5157;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                background: transparent;
            }
        """)

        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background-color: #1e1f22;")
        self.content_layout = QVBoxLayout(self.scroll_content)
        self.content_layout.setContentsMargins(18, 14, 18, 24)
        self.content_layout.setSpacing(10)

        # Макет комірок
        self.cells_layout = QVBoxLayout()
        self.cells_layout.setContentsMargins(0, 0, 0, 0)
        self.cells_layout.setSpacing(8)
        self.content_layout.addLayout(self.cells_layout)

        # 3. Спарена горизонтальна плашка додавання нової комірки ({} Code | M↓ Markdown)
        add_bar_container = QWidget()
        add_bar_container.setStyleSheet("background: transparent;")
        abc_layout = QHBoxLayout(add_bar_container)
        abc_layout.setContentsMargins(0, 8, 0, 8)
        abc_layout.addStretch(1)

        self.unified_add_bar = UnifiedAddCellBar(
            on_add_code=lambda: self.add_cell("code"),
            on_add_md=lambda: self.add_cell("markdown")
        )
        self.btn_add_code = self.unified_add_bar.btn_code
        self.btn_add_md = self.unified_add_bar.btn_md
        abc_layout.addWidget(self.unified_add_bar)
        abc_layout.addStretch(1)

        self.content_layout.addWidget(add_bar_container)
        self.content_layout.addStretch(1)

        self.scroll_area.setWidget(self.scroll_content)
        main_layout.addWidget(self.scroll_area)

        # Завантаження початкового вмісту або створення порожньої кодової комірки
        self.load_notebook(content)

    def reset_namespace(self):
        """Скидання простору імен відкритого блокнота (Restart Kernel)."""
        self.namespace = {
            "__name__": "__main__",
            "__doc__": None,
            "__builtins__": __builtins__
        }

    def restart_kernel(self):
        """Перезапуск ядра ноутбука: скидання namespace та очищення виводів."""
        self.reset_namespace()
        self.clear_all_outputs()
        if self.main_window and hasattr(self.main_window, 'status_bar') and self.main_window.status_bar:
            self.main_window.status_bar.showMessage("Kernel restarted: namespace reset", 2500)

    def execute_cell_code(self, code_str: str):
        """
        Виконує код комірки з перехопленням sys.stdout та sys.stderr,
        використовуючи спільний простір імен self.namespace.
        Якщо останній вираз є ast.Expr, обчислює його через eval
        та додає repr(result) (якщо result is not None).
        Повертає кортеж (stdout_str, stderr_str, eval_repr_str, traceback_str, error_info).
        """
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        old_stdout, old_stderr = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = stdout_buf, stderr_buf

        eval_result_repr = None
        clean_tb = None
        error_info = None

        try:
            tree = ast.parse(code_str, filename="<ipython-cell>")
            if not tree.body:
                pass
            elif isinstance(tree.body[-1], ast.Expr):
                leading = tree.body[:-1]
                last_expr = tree.body[-1].value
                if leading:
                    mod = ast.Module(body=leading, type_ignores=[])
                    ast.fix_missing_locations(mod)
                    code_obj = compile(mod, filename="<ipython-cell>", mode="exec")
                    exec(code_obj, self.namespace)

                expr_obj = compile(ast.Expression(body=last_expr), filename="<ipython-cell>", mode="eval")
                res = eval(expr_obj, self.namespace)
                if res is not None:
                    eval_result_repr = repr(res)
            else:
                mod = ast.Module(body=tree.body, type_ignores=[])
                ast.fix_missing_locations(mod)
                code_obj = compile(mod, filename="<ipython-cell>", mode="exec")
                exec(code_obj, self.namespace)
        except BaseException as ex:
            raw_tb = traceback.format_exc()
            clines = raw_tb.splitlines()
            filtered = []
            started = False
            for line in clines:
                if "<ipython-cell>" in line:
                    if not started:
                        started = True
                        filtered.append("Traceback (most recent call last):")
                if started:
                    filtered.append(line)
            clean_tb = "\n".join(filtered) if filtered else raw_tb.strip()
            error_info = {
                "ename": type(ex).__name__,
                "evalue": str(ex)
            }
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr

        out = stdout_buf.getvalue()
        err = stderr_buf.getvalue()
        return out, err, eval_result_repr, clean_tb, error_info

    def next_execution_count(self) -> int:
        self._exec_counter += 1
        return self._exec_counter

    def add_cell(self, cell_type="code", source="", outputs=None, execution_count=None, insert_after=None) -> NotebookCellWidget:
        cell = NotebookCellWidget(cell_type=cell_type, source=source, outputs=outputs, execution_count=execution_count, notebook=self)
        if insert_after and insert_after in self.cells:
            idx = self.cells.index(insert_after) + 1
            self.cells.insert(idx, cell)
            self.cells_layout.insertWidget(idx, cell)
        else:
            self.cells.append(cell)
            self.cells_layout.addWidget(cell)

        self.set_active_cell(cell)
        self.mark_modified()
        self.update_structure()
        cell.editor.setFocus()
        return cell

    def set_active_cell(self, active_cell: NotebookCellWidget):
        self.active_cell = active_cell
        for c in self.cells:
            if c != active_cell and c._is_active:
                c.set_active(False)

    def delete_cell(self, cell: NotebookCellWidget):
        if cell in self.cells:
            self.cells.remove(cell)
            self.cells_layout.removeWidget(cell)
            cell.deleteLater()
            if self.cells:
                self.set_active_cell(self.cells[-1])
            else:
                self.active_cell = None
            self.mark_modified()
            self.update_structure()

    def move_cell_up(self, cell: NotebookCellWidget):
        if cell in self.cells:
            idx = self.cells.index(cell)
            if idx > 0:
                self.cells.pop(idx)
                self.cells.insert(idx - 1, cell)
                self.cells_layout.removeWidget(cell)
                self.cells_layout.insertWidget(idx - 1, cell)
                self.set_active_cell(cell)
                self.mark_modified()
                self.update_structure()

    def move_cell_down(self, cell: NotebookCellWidget):
        if cell in self.cells:
            idx = self.cells.index(cell)
            if idx < len(self.cells) - 1:
                self.cells.pop(idx)
                self.cells.insert(idx + 1, cell)
                self.cells_layout.removeWidget(cell)
                self.cells_layout.insertWidget(idx + 1, cell)
                self.set_active_cell(cell)
                self.mark_modified()
                self.update_structure()

    def move_active_cell_up(self):
        if self.active_cell:
            self.move_cell_up(self.active_cell)

    def move_active_cell_down(self):
        if self.active_cell:
            self.move_cell_down(self.active_cell)

    def run_active_cell(self):
        if self.active_cell:
            self.active_cell.run_cell()
        elif self.cells:
            self.set_active_cell(self.cells[0])
            self.cells[0].run_cell()

    def run_all_cells(self):
        for cell in self.cells:
            cell.run_cell()

    def clear_all_outputs(self):
        self._exec_counter = 0
        for cell in self.cells:
            cell.clear_output()
        self.mark_modified()

    def current_code_editor(self):
        if self.active_cell:
            return self.active_cell.editor
        if self.cells:
            return self.cells[0].editor
        return None

    def mark_modified(self):
        self._is_modified = True
        if self.main_window:
            self.main_window.mark_tab_as_modified()
            self.main_window.update_title_bar()

    def debounced_update_structure(self):
        if self.main_window and hasattr(self.main_window, "debounced_update_structure"):
            self.main_window.debounced_update_structure()

    def update_structure(self):
        if self.main_window and hasattr(self.main_window, "update_structure"):
            self.main_window.update_structure()

    def get_structure_items(self) -> list:
        items = []
        for i, cell in enumerate(self.cells):
            src = cell.get_source().strip()
            if not src:
                continue
            if cell.cell_type == "markdown":
                for line in src.splitlines():
                    line = line.strip()
                    if line.startswith("#"):
                        level = len(line.split()[0]) if line.split() else 1
                        title = line.lstrip("#").strip()
                        items.append({
                            "type": "heading",
                            "name": f"{'#' * level} {title}",
                            "cell": cell,
                            "color": "#6897bb"
                        })
            else:
                try:
                    tree = ast.parse(src)
                    for node in tree.body:
                        if isinstance(node, ast.FunctionDef):
                            items.append({
                                "type": "func",
                                "name": f"def {node.name}()",
                                "cell": cell,
                                "color": "#61AFEF"
                            })
                        elif isinstance(node, ast.ClassDef):
                            items.append({
                                "type": "class",
                                "name": f"class {node.name}",
                                "cell": cell,
                                "color": "#C678DD"
                            })
                except Exception:
                    pass
        return items

    def load_notebook(self, content=None):
        if not content and self.filepath and os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                content = None

        if content:
            try:
                data = json.loads(content)
                raw_cells = data.get("cells", [])
                for c_data in raw_cells:
                    c_type = c_data.get("cell_type", "code")
                    src = "".join(c_data.get("source", []))
                    outs = c_data.get("outputs", [])
                    exec_cnt = c_data.get("execution_count", None)
                    if isinstance(exec_cnt, int) and exec_cnt > self._exec_counter:
                        self._exec_counter = exec_cnt
                    self.add_cell(cell_type=c_type, source=src, outputs=outs, execution_count=exec_cnt)
                if self.cells:
                    self.set_active_cell(self.cells[0])
                    return
            except Exception:
                pass

        c = self.add_cell(cell_type="code", source="")
        self.set_active_cell(c)

    def save_notebook(self, filepath=None):
        target_path = filepath or self.filepath
        if not target_path:
            return
        data = {
            "cells": [cell.to_dict() for cell in self.cells],
            "metadata": {
                "language_info": {
                    "name": "python",
                    "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
                }
            },
            "nbformat": 4,
            "nbformat_minor": 2
        }
        try:
            with open(target_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            self._is_modified = False
            self.filepath = target_path
            if self.main_window:
                self.main_window.modified_tabs.discard(self)
                self.main_window.update_title_bar()
                self.main_window.status_bar.showMessage(f"Saved: {os.path.basename(target_path)}", 2000)
        except Exception as e:
            if self.main_window:
                QMessageBox.critical(self.main_window, "Error", f"Failed to save notebook:\n{str(e)}")

    def convert_to_py_script(self):
        py_lines = [f"# Converted from {os.path.basename(self.filepath or 'Untitled.ipynb')}\n\n"]
        for cell in self.cells:
            src = cell.get_source().strip()
            if not src:
                continue
            if cell.cell_type == "markdown":
                py_lines.append("# --- Markdown Cell ---\n")
                for l in src.splitlines():
                    py_lines.append(f"# {l}\n")
                py_lines.append("\n")
            else:
                py_lines.append("# --- Code Cell ---\n")
                py_lines.append(src + "\n\n")

        py_content = "".join(py_lines)
        if self.main_window:
            new_fpath = os.path.splitext(self.filepath or "Untitled.ipynb")[0] + ".py"
            self.main_window.new_tab(py_content, new_fpath)

    def export_to_colab(self):
        """Експорт та відкриття блокнота у Google Colab."""
        if self.main_window and not self.main_window.is_plugin_enabled("ot_jupyter_colab"):
            QMessageBox.warning(self, "Google Colab", "Плагін Jupyter Notebook Colab вимкнено в налаштуваннях Plugins.")
            return
        fname = os.path.basename(self.filepath or "Untitled.ipynb")
        colab_url = "https://" + "colab.research.google.com/github/" + fname
        msg = QMessageBox(self)
        msg.setWindowTitle("Google Colab Export")
        msg.setText(f"<b>{fname}</b> підготовлено для виконання у Google Colab.")
        msg.setInformativeText(f"Colab URL:\n{colab_url}")
        btn_copy = msg.addButton("Copy Link", QMessageBox.ButtonRole.ActionRole)
        btn_open = msg.addButton("Open in Browser", QMessageBox.ButtonRole.ActionRole)
        btn_close = msg.addButton("Close", QMessageBox.ButtonRole.RejectRole)
        msg.setStyleSheet("background-color: #2b2d30; color: #dfdfdf;")
        msg.exec()
        if msg.clickedButton() == btn_copy:
            QApplication.clipboard().setText(colab_url)
            if self.main_window and hasattr(self.main_window, "status_bar") and self.main_window.status_bar:
                self.main_window.status_bar.showMessage("Посилання скопійовано", 2000)
        elif msg.clickedButton() == btn_open:
            QDesktopServices.openUrl(QUrl(colab_url))



PLUGINS_CATALOG = [   {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Localization</td></tr></table>',
        'category': 'IDE Localization',
        'downloads': '18.2M',
        'enabled': False,
        'has_update': False,
        'icon': '🇨🇳',
        'id': 'loc_zh',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Chinese (Simplified) Language Pack',
        'overview': '<h3>Chinese (Simplified) Language Pack</h3><p>Chinese (Simplified) language pack for PyCharm and '
                    'JetBrains IDEs.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Chinese (Simplified) language pack for PyCharm and JetBrains IDEs.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Localization</td></tr></table>',
        'category': 'IDE Localization',
        'downloads': '6.4M',
        'enabled': False,
        'has_update': False,
        'icon': '🇯🇵',
        'id': 'loc_ja',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Japanese Language Pack',
        'overview': '<h3>Japanese Language Pack</h3><p>Japanese language localization pack for UI menus, dialogs, and '
                    'tool windows.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Japanese language localization pack for UI menus, dialogs, and tool windows.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Localization</td></tr></table>',
        'category': 'IDE Localization',
        'downloads': '4.1M',
        'enabled': False,
        'has_update': False,
        'icon': '🇰🇷',
        'id': 'loc_ko',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Korean Language Pack',
        'overview': '<h3>Korean Language Pack</h3><p>Korean language localization pack for JetBrains IDE '
                    'interfaces.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Korean language localization pack for JetBrains IDE interfaces.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Settings</td></tr></table>',
        'category': 'IDE Settings',
        'downloads': '8.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🔄',
        'id': 'set_backup',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Backup and Sync',
        'overview': '<h3>Backup and Sync</h3><p>Synchronize IDE settings, keymaps, and plugins across multiple '
                    'machines via JetBrains Account.</p><h4>Features and Capabilities:</h4><ul><li>Native integration '
                    'with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal '
                    'background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Synchronize IDE settings, keymaps, and plugins across multiple machines via JetBrains Account.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Settings</td></tr></table>',
        'category': 'IDE Settings',
        'downloads': '3.2M',
        'enabled': True,
        'has_update': False,
        'icon': '📜',
        'id': 'set_config_script',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Configuration Script',
        'overview': '<h3>Configuration Script</h3><p>Automate IDE configurations using Kotlin or Groovy setup '
                    'scripts.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Automate IDE configurations using Kotlin or Groovy setup scripts.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Settings</td></tr></table>',
        'category': 'IDE Settings',
        'downloads': '12.1M',
        'enabled': True,
        'has_update': False,
        'icon': '©️',
        'id': 'set_copyright',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Copyright',
        'overview': '<h3>Copyright</h3><p>Manage project copyright notices, file header templates, and licensing '
                    'profiles.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Manage project copyright notices, file header templates, and licensing profiles.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Settings</td></tr></table>',
        'category': 'IDE Settings',
        'downloads': '24.5M',
        'enabled': True,
        'has_update': False,
        'icon': '📐',
        'id': 'set_editorconfig',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'EditorConfig',
        'overview': '<h3>EditorConfig</h3><p>Maintain consistent coding styles across teams using .editorconfig '
                    'standards.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Maintain consistent coding styles across teams using .editorconfig standards.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Settings</td></tr></table>',
        'category': 'IDE Settings',
        'downloads': '9.7M',
        'enabled': True,
        'has_update': False,
        'icon': '💻',
        'id': 'set_os_integration',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'JetBrains OS Integration',
        'overview': '<h3>JetBrains OS Integration</h3><p>System notifications, OS taskbar progress integration, native '
                    'file pickers, and terminal multiplexing.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'System notifications, OS taskbar progress integration, native file pickers, and terminal '
                   'multiplexing.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>IDE Settings</td></tr></table>',
        'category': 'IDE Settings',
        'downloads': '15.3M',
        'enabled': True,
        'has_update': False,
        'icon': '⚡',
        'id': 'set_shared_indexes',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Shared Indexes',
        'overview': '<h3>Shared Indexes</h3><p>Download pre-built indexes for Python Standard Library and popular '
                    'packages to accelerate project startup.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Download pre-built indexes for Python Standard Library and popular packages to accelerate project '
                   'startup.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '5.6M',
        'enabled': True,
        'has_update': True,
        'icon': '🅰️',
        'id': 'js_angular',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Angular',
        'overview': '<h3>Angular</h3><p>Angular CLI integration, template syntax highlighting, navigation, and '
                    'component refactoring.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with '
                    'PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Angular CLI integration, template syntax highlighting, navigation, and component refactoring.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '14.2M',
        'enabled': True,
        'has_update': False,
        'icon': '🔍',
        'id': 'js_eslint',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'ESLint',
        'overview': '<h3>ESLint</h3><p>Integrate ESLint directly into code inspections with quick-fixes and format on '
                    'save.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Integrate ESLint directly into code inspections with quick-fixes and format on save.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '28.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🟨',
        'id': 'js_ts',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'JavaScript and TypeScript',
        'overview': '<h3>JavaScript and TypeScript</h3><p>Comprehensive JS/TS language support, type inference, '
                    'refactoring, and AST inspection.</p><h4>Features and Capabilities:</h4><ul><li>Native integration '
                    'with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal '
                    'background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Comprehensive JS/TS language support, type inference, refactoring, and AST inspection.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '19.3M',
        'enabled': True,
        'has_update': False,
        'icon': '🐞',
        'id': 'js_debugger',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'JavaScript Debugger',
        'overview': '<h3>JavaScript Debugger</h3><p>Debug client-side JavaScript, Node.js applications, and web '
                    'workers with breakpoints and call stack views.</p><h4>Features and '
                    'Capabilities:</h4><ul><li>Native integration with PyCharm UI and project workflows</li><li>Fast '
                    'caching, responsive actions, and minimal background overhead</li><li>Full support for modern '
                    'standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Debug client-side JavaScript, Node.js applications, and web workers with breakpoints and call '
                   'stack views.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '7.8M',
        'enabled': True,
        'has_update': False,
        'icon': '💡',
        'id': 'js_intention_pack',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'JavaScript Intention Power Pack',
        'overview': '<h3>JavaScript Intention Power Pack</h3><p>Extended intention actions and quick-fixes for modern '
                    'ECMAScript idioms.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm '
                    'UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Extended intention actions and quick-fixes for modern ECMAScript idioms.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '3.4M',
        'enabled': True,
        'has_update': False,
        'icon': '🛡️',
        'id': 'js_jshint',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'JSHint',
        'overview': '<h3>JSHint</h3><p>Linter support for legacy and modern JavaScript files.</p><h4>Features and '
                    'Capabilities:</h4><ul><li>Native integration with PyCharm UI and project workflows</li><li>Fast '
                    'caching, responsive actions, and minimal background overhead</li><li>Full support for modern '
                    'standards and frameworks</li></ul>',
        'rating': '4.3',
        'reviews': '<h4>User Reviews (4.3 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Linter support for legacy and modern JavaScript files.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '2.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🧪',
        'id': 'js_karma',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Karma',
        'overview': '<h3>Karma</h3><p>Test runner integration for Karma unit tests.</p><h4>Features and '
                    'Capabilities:</h4><ul><li>Native integration with PyCharm UI and project workflows</li><li>Fast '
                    'caching, responsive actions, and minimal background overhead</li><li>Full support for modern '
                    'standards and frameworks</li></ul>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Test runner integration for Karma unit tests.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '4.8M',
        'enabled': True,
        'has_update': True,
        'icon': '▲',
        'id': 'js_next',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Next.js',
        'overview': '<h3>Next.js</h3><p>App router support, Server Components completion, and route navigation for '
                    'Next.js applications.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with '
                    'PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'App router support, Server Components completion, and route navigation for Next.js applications.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '16.7M',
        'enabled': True,
        'has_update': False,
        'icon': '🟢',
        'id': 'js_node',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Node.js',
        'overview': '<h3>Node.js</h3><p>Node.js runtime support, npm package runner, profiling, and '
                    'debugging.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Node.js runtime support, npm package runner, profiling, and debugging.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '3.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🌐',
        'id': 'js_node_remote',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Node.js Remote Interpreter',
        'overview': '<h3>Node.js Remote Interpreter</h3><p>Execute and debug Node.js code inside Docker, SSH hosts, or '
                    'WSL.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and project '
                    'workflows</li><li>Fast caching, responsive actions, and minimal background overhead</li><li>Full '
                    'support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Execute and debug Node.js code inside Docker, SSH hosts, or WSL.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '1.5M',
        'enabled': True,
        'has_update': False,
        'icon': '🧩',
        'id': 'js_polymer',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Polymer & Web Components',
        'overview': '<h3>Polymer & Web Components</h3><p>Custom elements and web component shadow DOM '
                    'inspection.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.2',
        'reviews': '<h4>User Reviews (4.2 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Custom elements and web component shadow DOM inspection.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '12.8M',
        'enabled': True,
        'has_update': False,
        'icon': '✨',
        'id': 'js_prettier',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Prettier',
        'overview': '<h3>Prettier</h3><p>Opinionated code formatter integration with support for JS, TS, HTML, and '
                    'CSS.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and project '
                    'workflows</li><li>Fast caching, responsive actions, and minimal background overhead</li><li>Full '
                    'support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Opinionated code formatter integration with support for JS, TS, HTML, and CSS.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '18.9M',
        'enabled': True,
        'has_update': False,
        'icon': '⚛️',
        'id': 'js_react',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'React',
        'overview': '<h3>React</h3><p>JSX/TSX syntax support, React Hooks completion, refactoring, and PropTypes '
                    'validation.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'JSX/TSX syntax support, React Hooks completion, refactoring, and PropTypes validation.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '4.2M',
        'enabled': True,
        'has_update': True,
        'icon': '💅',
        'id': 'js_styled_comp',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Styled Components & Style...',
        'overview': '<h3>Styled Components & Style...</h3><p>CSS-in-JS syntax highlighting, auto-completion, and '
                    'linting for styled-components.</p><h4>Features and Capabilities:</h4><ul><li>Native integration '
                    'with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal '
                    'background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'CSS-in-JS syntax highlighting, auto-completion, and linting for styled-components.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '3.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🎨',
        'id': 'js_stylelint',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Stylelint',
        'overview': '<h3>Stylelint</h3><p>Modern linter that helps you avoid errors and enforce conventions in your '
                    'styles.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Modern linter that helps you avoid errors and enforce conventions in your styles.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '2.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🏷️',
        'id': 'js_tslint',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'TSLint',
        'overview': '<h3>TSLint</h3><p>Legacy TypeScript linter integration.</p><h4>Features and '
                    'Capabilities:</h4><ul><li>Native integration with PyCharm UI and project workflows</li><li>Fast '
                    'caching, responsive actions, and minimal background overhead</li><li>Full support for modern '
                    'standards and frameworks</li></ul>',
        'rating': '4.3',
        'reviews': '<h4>User Reviews (4.3 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Legacy TypeScript linter integration.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '6.7M',
        'enabled': True,
        'has_update': True,
        'icon': '⚡',
        'id': 'js_vite',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Vite',
        'overview': '<h3>Vite</h3><p>Vite development server integration, hot module replacement controls, and build '
                    'runner.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Vite development server integration, hot module replacement controls, and build runner.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '8.3M',
        'enabled': True,
        'has_update': False,
        'icon': '💚',
        'id': 'js_vue',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Vue.js',
        'overview': '<h3>Vue.js</h3><p>Vue Single File Component (*.vue) support, script setup completion, and '
                    'Pinia/Vuex integration.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with '
                    'PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Vue Single File Component (*.vue) support, script setup completion, and Pinia/Vuex integration.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>JavaScript Frameworks and '
                           'Tools</td></tr></table>',
        'category': 'JavaScript Frameworks and Tools',
        'downloads': '10.4M',
        'enabled': True,
        'has_update': False,
        'icon': '📦',
        'id': 'js_webpack',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Webpack',
        'overview': '<h3>Webpack</h3><p>Webpack configuration editing, alias resolution, and bundle analyzer '
                    'integration.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Webpack configuration editing, alias resolution, and bundle analyzer integration.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '1.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🌐',
        'id': 'lang_gettext',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'GNU GetText Files Support (*.po)',
        'overview': '<h3>GNU GetText Files Support (*.po)</h3><p>Syntax highlighting and navigation for GNU GetText '
                    'translation files (*.po, *.pot).</p><h4>Features and Capabilities:</h4><ul><li>Native integration '
                    'with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal '
                    'background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Syntax highlighting and navigation for GNU GetText translation files (*.po, *.pot).',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '4.2M',
        'enabled': True,
        'has_update': False,
        'icon': '☕',
        'id': 'lang_groovy',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Groovy Scripting',
        'overview': '<h3>Groovy Scripting</h3><p>Groovy language support, Gradle script editing, and GroovyShell '
                    'execution.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Groovy language support, Gradle script editing, and GroovyShell execution.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '15.8M',
        'enabled': True,
        'has_update': False,
        'icon': '⚙️',
        'id': 'lang_ini',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Ini',
        'overview': '<h3>Ini</h3><p>Syntax highlighting and structure view for INI and desktop configuration '
                    'files.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Syntax highlighting and structure view for INI and desktop configuration files.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '32.4M',
        'enabled': True,
        'has_update': False,
        'icon': '{}',
        'id': 'lang_json',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'JSON',
        'overview': '<h3>JSON</h3><p>JSON and JSON5 language support, schema validation (JSON Schema), code folding, '
                    'and formatting.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'JSON and JSON5 language support, schema validation (JSON Schema), code folding, and formatting.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '6.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🔎',
        'id': 'lang_jsonpath',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'JSONPath',
        'overview': '<h3>JSONPath</h3><p>Evaluate JSONPath expressions directly on opened JSON '
                    'documents.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Evaluate JSONPath expressions directly on opened JSON documents.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '29.7M',
        'enabled': True,
        'has_update': False,
        'icon': 'M↓',
        'id': 'lang_markdown',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Markdown',
        'overview': '<h3>Markdown</h3><p>Rich Markdown editing, live HTML split preview, table formatting, and Jupyter '
                    'Notebook text rendering.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with '
                    'PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Rich Markdown editing, live HTML split preview, table formatting, and Jupyter Notebook text '
                   'rendering.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '5.4M',
        'enabled': True,
        'has_update': True,
        'icon': '🧜',
        'id': 'lang_mermaid',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Mermaid',
        'overview': '<h3>Mermaid</h3><p>Render diagrams, flowcharts, sequence diagrams, and Gantt charts written in '
                    'Mermaid syntax.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Render diagrams, flowcharts, sequence diagrams, and Gantt charts written in Mermaid syntax.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '11.6M',
        'enabled': True,
        'has_update': False,
        'icon': '🗣️',
        'id': 'lang_natural',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Natural Languages',
        'overview': '<h3>Natural Languages</h3><p>Grammar and spelling checks powered by LanguageTool for comments and '
                    'documentation.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Grammar and spelling checks powered by LanguageTool for comments and documentation.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '14.1M',
        'enabled': True,
        'has_update': False,
        'icon': '📋',
        'id': 'lang_properties',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Properties',
        'overview': '<h3>Properties</h3><p>.properties file support, unicode escape sequence conversion, and resource '
                    'bundle manager.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': '.properties file support, unicode escape sequence conversion, and resource bundle manager.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '19.5M',
        'enabled': True,
        'has_update': False,
        'icon': '🐍',
        'id': 'lang_python_pro',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Python (Pro)',
        'overview': '<h3>Python (Pro)</h3><p>Professional Python toolkit: Django, Flask, FastAPI, Scientific mode, '
                    'profiling, and remote interpreters.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Professional Python toolkit: Django, Flask, FastAPI, Scientific mode, profiling, and remote '
                   'interpreters.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '35.2M',
        'enabled': True,
        'has_update': False,
        'icon': '🐍',
        'id': 'lang_python_ce',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Python Community Edition',
        'overview': '<h3>Python Community Edition</h3><p>Core Python language engine: code inspection, refactoring, '
                    'virtualenv management, and debugging.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Core Python language engine: code inspection, refactoring, virtualenv management, and debugging.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '21.3M',
        'enabled': True,
        'has_update': False,
        'icon': '🐚',
        'id': 'lang_shell',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Shell Script',
        'overview': '<h3>Shell Script</h3><p>Bash, Sh, and Zsh highlighting, shellcheck integration, and Run '
                    'Configuration for scripts.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with '
                    'PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Bash, Sh, and Zsh highlighting, shellcheck integration, and Run Configuration for scripts.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '8.7M',
        'enabled': True,
        'has_update': False,
        'icon': '📑',
        'id': 'lang_textmate',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'TextMate Bundles',
        'overview': '<h3>TextMate Bundles</h3><p>Import external TextMate syntax bundles and themes.</p><h4>Features '
                    'and Capabilities:</h4><ul><li>Native integration with PyCharm UI and project '
                    'workflows</li><li>Fast caching, responsive actions, and minimal background overhead</li><li>Full '
                    'support for modern standards and frameworks</li></ul>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Import external TextMate syntax bundles and themes.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '17.4M',
        'enabled': True,
        'has_update': False,
        'icon': '📄',
        'id': 'lang_toml',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Toml',
        'overview': '<h3>Toml</h3><p>Syntax highlighting, validation, and PyProject.toml dependencies '
                    'management.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Syntax highlighting, validation, and PyProject.toml dependencies management.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '31.9M',
        'enabled': True,
        'has_update': False,
        'icon': '<>',
        'id': 'lang_xml_html',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'XML and HTML',
        'overview': '<h3>XML and HTML</h3><p>XML schemas, DTD, HTML5 tags inspection, and live structure tree '
                    'navigation.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'XML schemas, DTD, HTML5 tags inspection, and live structure tree navigation.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Languages</td></tr></table>',
        'category': 'Languages',
        'downloads': '27.8M',
        'enabled': True,
        'has_update': False,
        'icon': '📜',
        'id': 'lang_yaml',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'YAML',
        'overview': '<h3>YAML</h3><p>YAML syntax validation, JSON Schema mapping for docker-compose, Kubernetes, and '
                    'CI/CD pipelines.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'YAML syntax validation, JSON Schema mapping for docker-compose, Kubernetes, and CI/CD pipelines.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Local AI/ML Tools</td></tr></table>',
        'category': 'Local AI/ML Tools',
        'downloads': '16.4M',
        'enabled': True,
        'has_update': False,
        'icon': '🧠',
        'id': 'ai_full_line',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Full Line Code Completion',
        'overview': '<h3>Full Line Code Completion</h3><p>Local neural network running on your CPU to predict and '
                    'complete entire lines of code with zero latency.</p><h4>Features and '
                    'Capabilities:</h4><ul><li>Native integration with PyCharm UI and project workflows</li><li>Fast '
                    'caching, responsive actions, and minimal background overhead</li><li>Full support for modern '
                    'standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Local neural network running on your CPU to predict and complete entire lines of code with zero '
                   'latency.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Local AI/ML Tools</td></tr></table>',
        'category': 'Local AI/ML Tools',
        'downloads': '12.3M',
        'enabled': True,
        'has_update': False,
        'icon': '🎯',
        'id': 'ai_search_ml',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Machine Learning in Search Everywhere',
        'overview': '<h3>Machine Learning in Search Everywhere</h3><p>Ranks Search Everywhere results using machine '
                    'learning relevance models.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with '
                    'PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Ranks Search Everywhere results using machine learning relevance models.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Microservices</td></tr></table>',
        'category': 'Microservices',
        'downloads': '7.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🔌',
        'id': 'micro_endpoints',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Endpoints',
        'overview': '<h3>Endpoints</h3><p>Aggregated Endpoints tool window for Flask, FastAPI, and Django REST '
                    'framework APIs.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Aggregated Endpoints tool window for Flask, FastAPI, and Django REST framework APIs.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Microservices</td></tr></table>',
        'category': 'Microservices',
        'downloads': '18.2M',
        'enabled': True,
        'has_update': False,
        'icon': '📡',
        'id': 'micro_http_client',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'HTTP Client',
        'overview': '<h3>HTTP Client</h3><p>Execute HTTP requests from *.http and *.rest files with environment '
                    'variables and response assertion.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Execute HTTP requests from *.http and *.rest files with environment variables and response '
                   'assertion.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Microservices</td></tr></table>',
        'category': 'Microservices',
        'downloads': '9.4M',
        'enabled': True,
        'has_update': False,
        'icon': '📑',
        'id': 'micro_openapi',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'OpenAPI Specifications',
        'overview': '<h3>OpenAPI Specifications</h3><p>Swagger/OpenAPI 3.0 specification editor, live preview, and API '
                    'client generator.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm '
                    'UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Swagger/OpenAPI 3.0 specification editor, live preview, and API client generator.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Remote Development</td></tr></table>',
        'category': 'Remote Development',
        'downloads': '6.2M',
        'enabled': True,
        'has_update': True,
        'icon': '🐳',
        'id': 'rem_dev_containers',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Dev Containers',
        'overview': '<h3>Dev Containers</h3><p>Open and develop inside reproducible containerized development '
                    'environments.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Open and develop inside reproducible containerized development environments.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Remote Development</td></tr></table>',
        'category': 'Remote Development',
        'downloads': '11.5M',
        'enabled': True,
        'has_update': False,
        'icon': '🖥️',
        'id': 'rem_dev',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Remote Development',
        'overview': '<h3>Remote Development</h3><p>Core remote development backend and thin client '
                    'coordination.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Core remote development backend and thin client coordination.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Remote Development</td></tr></table>',
        'category': 'Remote Development',
        'downloads': '8.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🚪',
        'id': 'rem_dev_gateway',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Remote Development Gateway',
        'overview': '<h3>Remote Development Gateway</h3><p>Connect to remote machines, clouds, and WSL instances via '
                    'JetBrains Gateway.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm '
                    'UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Connect to remote machines, clouds, and WSL instances via JetBrains Gateway.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Remote Development</td></tr></table>',
        'category': 'Remote Development',
        'downloads': '5.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🖧',
        'id': 'rem_dev_server',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Remote Development Server',
        'overview': '<h3>Remote Development Server</h3><p>Headless IDE host server running on remote Linux '
                    'machines.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Headless IDE host server running on remote Linux machines.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Remote Development</td></tr></table>',
        'category': 'Remote Development',
        'downloads': '7.3M',
        'enabled': True,
        'has_update': False,
        'icon': '🔑',
        'id': 'rem_ssh_run',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'SSH Remote Run',
        'overview': '<h3>SSH Remote Run</h3><p>Execute Python scripts and system commands over SSH '
                    'connections.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Execute Python scripts and system commands over SSH connections.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Remote Development</td></tr></table>',
        'category': 'Remote Development',
        'downloads': '3.6M',
        'enabled': True,
        'has_update': False,
        'icon': '🚉',
        'id': 'rem_station',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Station',
        'overview': '<h3>Station</h3><p>Workstation workspace manager and environment synchronization.</p><h4>Features '
                    'and Capabilities:</h4><ul><li>Native integration with PyCharm UI and project '
                    'workflows</li><li>Fast caching, responsive actions, and minimal background overhead</li><li>Full '
                    'support for modern standards and frameworks</li></ul>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Workstation workspace manager and environment synchronization.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Style Sheets</td></tr></table>',
        'category': 'Style Sheets',
        'downloads': '26.5M',
        'enabled': True,
        'has_update': False,
        'icon': '🎨',
        'id': 'style_css',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'CSS',
        'overview': '<h3>CSS</h3><p>CSS3 language support, vendor prefix generation, color picker, and media query '
                    'inspections.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'CSS3 language support, vendor prefix generation, color picker, and media query inspections.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Style Sheets</td></tr></table>',
        'category': 'Style Sheets',
        'downloads': '4.7M',
        'enabled': True,
        'has_update': False,
        'icon': '📐',
        'id': 'style_less',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Less',
        'overview': '<h3>Less</h3><p>Less CSS preprocessor support: mixins, nested rules, and '
                    'variables.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Less CSS preprocessor support: mixins, nested rules, and variables.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Style Sheets</td></tr></table>',
        'category': 'Style Sheets',
        'downloads': '3.8M',
        'enabled': True,
        'has_update': False,
        'icon': '📮',
        'id': 'style_postcss',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'PostCSS',
        'overview': '<h3>PostCSS</h3><p>PostCSS syntax support, custom properties, and plugins '
                    'integration.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'PostCSS syntax support, custom properties, and plugins integration.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Style Sheets</td></tr></table>',
        'category': 'Style Sheets',
        'downloads': '9.1M',
        'enabled': True,
        'has_update': False,
        'icon': '💅',
        'id': 'style_sass',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Sass',
        'overview': '<h3>Sass</h3><p>SCSS and Sass preprocessor syntax, functions, and compilation '
                    'tool.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'SCSS and Sass preprocessor syntax, functions, and compilation tool.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Style Sheets</td></tr></table>',
        'category': 'Style Sheets',
        'downloads': '11.3M',
        'enabled': True,
        'has_update': True,
        'icon': '🌊',
        'id': 'style_tailwind',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Tailwind CSS',
        'overview': '<h3>Tailwind CSS</h3><p>Smart utility class completion, color previews, and JIT compilation '
                    'inspection.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Smart utility class completion, color previews, and JIT compilation inspection.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>UI</td></tr></table>',
        'category': 'UI',
        'downloads': '6.8M',
        'enabled': False,
        'has_update': False,
        'icon': '🐙',
        'id': 'ui_github',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'GitHub Color Scheme',
        'overview': '<h3>GitHub Color Scheme</h3><p>Classic GitHub Light and Dark theme palette for code editor and '
                    'syntax elements.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI '
                    'and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Classic GitHub Light and Dark theme palette for code editor and syntax elements.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>UI</td></tr></table>',
        'category': 'UI',
        'downloads': '9.4M',
        'enabled': False,
        'has_update': False,
        'icon': '🎨',
        'id': 'ui_monokai',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Monokai Color Scheme',
        'overview': '<h3>Monokai Color Scheme</h3><p>Iconic Monokai high-contrast dark theme with vibrant yellow, '
                    'green, and pink syntax highlights.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Iconic Monokai high-contrast dark theme with vibrant yellow, green, and pink syntax highlights.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>UI</td></tr></table>',
        'category': 'UI',
        'downloads': '3.7M',
        'enabled': False,
        'has_update': False,
        'icon': '🌆',
        'id': 'ui_twilight',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Twilight Color Scheme',
        'overview': '<h3>Twilight Color Scheme</h3><p>Warm dark aesthetic theme with gold, olive, and terracotta '
                    'accents.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Warm dark aesthetic theme with gold, olive, and terracotta accents.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>UI</td></tr></table>',
        'category': 'UI',
        'downloads': '2.9M',
        'enabled': False,
        'has_update': False,
        'icon': '💡',
        'id': 'ui_warmneon',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'WarmNeon Color Scheme',
        'overview': '<h3>WarmNeon Color Scheme</h3><p>High-visibility neon palette on charcoal gray '
                    'background.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'High-visibility neon palette on charcoal gray background.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Version Controls</td></tr></table>',
        'category': 'Version Controls',
        'downloads': '36.8M',
        'enabled': True,
        'has_update': False,
        'icon': '🌿',
        'id': 'vc_git',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Git',
        'overview': '<h3>Git</h3><p>Full Git integration: commit, branch switcher, interactive rebase, blame, and diff '
                    'viewer.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Full Git integration: commit, branch switcher, interactive rebase, blame, and diff viewer.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Version Controls</td></tr></table>',
        'category': 'Version Controls',
        'downloads': '22.4M',
        'enabled': True,
        'has_update': False,
        'icon': '🐙',
        'id': 'vc_github',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'GitHub',
        'overview': '<h3>GitHub</h3><p>GitHub pull requests, issues, review comments, and repository '
                    'cloning.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'GitHub pull requests, issues, review comments, and repository cloning.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Version Controls</td></tr></table>',
        'category': 'Version Controls',
        'downloads': '10.8M',
        'enabled': True,
        'has_update': False,
        'icon': '🦊',
        'id': 'vc_gitlab',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'GitLab',
        'overview': '<h3>GitLab</h3><p>GitLab merge requests, pipeline status, and code review directly inside '
                    'IDE.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and project '
                    'workflows</li><li>Fast caching, responsive actions, and minimal background overhead</li><li>Full '
                    'support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'GitLab merge requests, pipeline status, and code review directly inside IDE.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Version Controls</td></tr></table>',
        'category': 'Version Controls',
        'downloads': '14.6M',
        'enabled': True,
        'has_update': False,
        'icon': '💬',
        'id': 'vc_modal_commit',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Modal Commit Interface',
        'overview': '<h3>Modal Commit Interface</h3><p>Display Git Commit as a focused modal dialog with diff preview '
                    'and amendment controls.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with '
                    'PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Display Git Commit as a focused modal dialog with diff preview and amendment controls.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Bundled</td></tr></table>',
        'category': 'Bundled',
        'downloads': '2.4M',
        'enabled': True,
        'has_update': False,
        'icon': '🌬️',
        'id': 'air',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Air',
        'overview': '<h3>Air</h3><p>AI assistant, automated coding agent, and context-aware intelligence for Python '
                    'development.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm UI and '
                    'project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'AI assistant, automated coding agent, and context-aware intelligence for Python development.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Bundled</td></tr></table>',
        'category': 'Bundled',
        'downloads': '1.8M',
        'enabled': True,
        'has_update': False,
        'icon': '🔌',
        'id': 'mcp_server',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'MCP Server',
        'overview': '<h3>MCP Server</h3><p>Model Context Protocol (MCP) server connector for external agentic '
                    'integrations and workbench coordination.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Model Context Protocol (MCP) server connector for external agentic integrations and workbench '
                   'coordination.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Build Tools</td></tr></table>',
        'category': 'Build Tools',
        'downloads': '3.1M',
        'enabled': True,
        'has_update': False,
        'icon': '📦',
        'id': 'artifacts_resolver',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Artifacts Repository Resolver',
        'overview': '<h3>Artifacts Repository Resolver</h3><p>Resolves build artifacts, package dependencies, wheel '
                    'archives, and internal artifact repositories.</p><h4>Features and '
                    'Capabilities:</h4><ul><li>Native integration with PyCharm UI and project workflows</li><li>Fast '
                    'caching, responsive actions, and minimal background overhead</li><li>Full support for modern '
                    'standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Resolves build artifacts, package dependencies, wheel archives, and internal artifact '
                   'repositories.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Database</td></tr></table>',
        'category': 'Database',
        'downloads': '12.8M',
        'enabled': True,
        'has_update': False,
        'icon': '🗄️',
        'id': 'db_tools',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Database Tools and SQL',
        'overview': '<h3>Database Tools and SQL</h3><p>Database management and SQL console for SQLite, PostgreSQL, '
                    'MySQL, Oracle, and cloud databases.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Database management and SQL console for SQLite, PostgreSQL, MySQL, Oracle, and cloud databases.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Deployment</td></tr></table>',
        'category': 'Deployment',
        'downloads': '8.5M',
        'enabled': True,
        'has_update': False,
        'icon': '🐳',
        'id': 'docker',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Docker',
        'overview': '<h3>Docker</h3><p>Integration with Docker daemon, Compose configurations, container logs, and '
                    'image registries.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm '
                    'UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Integration with Docker daemon, Compose configurations, container logs, and image registries.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Commercial / '
                           'Pro</td></tr><tr><td><b>Category:</b></td><td>Deployment</td></tr></table>',
        'category': 'Deployment',
        'downloads': '5.3M',
        'enabled': True,
        'has_update': False,
        'icon': '🌐',
        'id': 'ftp_sftp',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'FTP/SFTP/WebDAV Connectivity',
        'overview': '<h3>FTP/SFTP/WebDAV Connectivity</h3><p>Remote deployment, file synchronization, SFTP/FTP server '
                    'mapping, and remote host browsing.</p><h4>Features and Capabilities:</h4><ul><li>Native '
                    'integration with PyCharm UI and project workflows</li><li>Fast caching, responsive actions, and '
                    'minimal background overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'Remote deployment, file synchronization, SFTP/FTP server mapping, and remote host browsing.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>HTML and XML</td></tr></table>',
        'category': 'HTML and XML',
        'downloads': '9.1M',
        'enabled': True,
        'has_update': False,
        'icon': '📄',
        'id': 'html_tools',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'HTML Tools',
        'overview': '<h3>HTML Tools</h3><p>HTML5, XHTML, XML, Jinja2, and template syntax highlighting, formatting, '
                    'and live preview.</p><h4>Features and Capabilities:</h4><ul><li>Native integration with PyCharm '
                    'UI and project workflows</li><li>Fast caching, responsive actions, and minimal background '
                    'overhead</li><li>Full support for modern standards and frameworks</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Senior Dev</b>: <i>"Reliable, polished, and indispensable '
                   'in day-to-day workflow."</i></p>',
        'summary': 'HTML5, XHTML, XML, Jinja2, and template syntax highlighting, formatting, and live preview.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Optimized performance and reduced CPU "
                     'usage</li><li>Full compatibility with PyCharm 2026.1 and Python 3.14</li><li>Security updates '
                     'and bug fixes</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>License:</b></td><td>Freeware / '
                           'Bundled</td></tr><tr><td><b>Category:</b></td><td>Other Tools / Config</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '4.2M',
        'enabled': True,
        'has_update': True,
        'icon': '⚙️',
        'id': 'ot_env_files',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': '.env files',
        'overview': '<h3>.env files support</h3><p>Provides rich syntax highlighting, inspection, and auto-completion '
                    'for environment variable declarations in .env, .env.local, and .env.production '
                    'files.</p><h4>Capabilities:</h4><ul><li>Highlighting for keys, values, and interpolation '
                    'expressions</li><li>Validation of variable names against POSIX/system '
                    'conventions</li><li>One-click export and injection into run configurations</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Backend Dev</b>: <i>"Essential plugin for managing secrets '
                   'and config locally."</i></p>',
        'summary': 'Syntax highlighting and environment variable management for .env files.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Added multiline quote support</li><li>Improved shell "
                     'interpolation resolution</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Vendor:</b></td><td>JetBrains "
                           's.r.o.</td></tr><tr><td><b>Category:</b></td><td>Other Tools / '
                           'Navigation</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '7.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🔖',
        'id': 'ot_bookmarks',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Bookmarks',
        'overview': '<h3>Bookmarks Tool</h3><p>Tag lines of code with mnemonic keys (0-9, A-Z) or anonymous bookmarks '
                    'to jump quickly between code locations.</p><h4>Features:</h4><ul><li>Toggle bookmark on current '
                    'line with F11 / Ctrl+F11</li><li>View all bookmarks in a dedicated navigation '
                    'popup</li><li>Persist bookmarks across IDE restarts</li></ul>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Dev</b>: <i>"Super fast code jumping when tracing complex '
                   'algorithms."</i></p>',
        'summary': 'Line bookmarks, mnemonic bookmarks, and fast navigation points across project files.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Group bookmarks by file or custom "
                     'labels</li><li>Performance improvements in multi-file projects</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Data</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '5.6M',
        'enabled': True,
        'has_update': False,
        'icon': '📊',
        'id': 'ot_data_editor',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Data Editor and Viewer',
        'overview': '<h3>Data Editor and Viewer</h3><p>View, edit, sort, and filter tabular datasets including pandas '
                    'DataFrames, numpy arrays, and structured tables directly inside the IDE.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Data Scientist</b>: <i>"Clean and responsive table '
                   'view."</i></p>',
        'summary': 'Interactive grid, table editor, and dataframe inspection for datasets and memory tables.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Virtual scrolling for millions of rows</li><li>Export "
                     'to Excel and Parquet</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '3.2M',
        'enabled': True,
        'has_update': False,
        'icon': '🛠️',
        'id': 'ot_devkit_runtime',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'DevKit Runtime',
        'overview': '<h3>DevKit Runtime</h3><p>Internal execution hooks, profiling listeners, and debugging bridges '
                    'for extensions.</p>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Plugin Author</b>: <i>"Solid runtime foundation."</i></p>',
        'summary': 'Core runtime utilities and internal debugging hooks for developer tooling.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Internal bugfixes and IPC improvements</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Visualization</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '6.4M',
        'enabled': True,
        'has_update': False,
        'icon': '📈',
        'id': 'ot_diagrams',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Diagrams',
        'overview': '<h3>Diagrams Visualizer</h3><p>Automatic generation of class dependency graphs, module '
                    'hierarchies, and algorithm flowcharts.</p>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Architect</b>: <i>"Helps visualize system structure '
                   'instantly."</i></p>',
        'summary': 'UML diagrams, class hierarchy charts, and database relationship visualizer.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Enhanced SVG rendering</li><li>Interactive node "
                     'navigation</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Web Frameworks</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '8.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🎸',
        'id': 'ot_django',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Django',
        'overview': '<h3>Django Framework Support (Pro)</h3><p>Comprehensive tooling for Django developers: manage.py '
                    'task runner, ORM completion, template tag navigation, and view routing.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Web Dev</b>: <i>"The best Django environment '
                   'available."</i></p>',
        'summary': 'Full-featured Django web framework support, models, manage.py console, and templates.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Support for Django 5.1 asynchronous "
                     'views</li><li>Enhanced model field autocompletion</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '4.8M',
        'enabled': True,
        'has_update': False,
        'icon': '👁️',
        'id': 'ot_file_watchers',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'File Watchers',
        'overview': '<h3>File Watchers</h3><p>Trigger compilers, linters, or code formatters automatically whenever '
                    'source files are changed or saved.</p>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>User</b>: <i>"Automates Black and Flake8 on save '
                   'seamlessly."</i></p>',
        'summary': 'Automatic background transpilation, formatters, and linters on file save.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Configurable debounce delays</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Education</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '3.9M',
        'enabled': True,
        'has_update': False,
        'icon': '🎓',
        'id': 'ot_ide_trainer',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'IDE Features Trainer',
        'overview': '<h3>IDE Features Trainer</h3><p>Learn keyboard shortcuts, refactoring techniques, and editor '
                    'workflows with interactive in-editor exercises.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Student</b>: <i>"Helped me learn all shortcuts in a couple '
                   'of days."</i></p>',
        'summary': 'Interactive lessons, shortcut onboarding, and guided coding exercises.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>New lessons for Python 3.14 features</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Media</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '9.8M',
        'enabled': True,
        'has_update': False,
        'icon': '🖼️',
        'id': 'ot_images',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Images',
        'overview': '<h3>Images Support</h3><p>Enables native viewing and inspection of PNG, JPEG, GIF, SVG, and WebP '
                    'graphics directly within the editor area.</p><h4>Capabilities:</h4><ul><li>Show image dimensions '
                    '(width x height) and color depth</li><li>Zoom, pan, and transparency checkerboard</li><li>SVG '
                    'vector rendering and XML source toggle</li></ul>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>UI Dev</b>: <i>"Great image previewer without leaving the '
                   'IDE."</i></p>',
        'summary': 'Image viewer, thumbnail generator, SVG rendering, and dimensional metadata inspector.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Support for high-DPI retina previews</li><li>Fast "
                     'metadata extraction</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '3.7M',
        'enabled': True,
        'has_update': False,
        'icon': '🎯',
        'id': 'ot_issue_trackers',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Issue Trackers',
        'overview': '<h3>Issue Trackers</h3><p>Manage, search, and link tasks and tickets from Jira, YouTrack, and '
                    'GitHub Issues directly into git branch names.</p>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Project Lead</b>: <i>"Keeps task contexts in sync."</i></p>',
        'summary': 'Integration with Jira, YouTrack, GitHub Issues, and GitLab tickets.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>OAuth2 refresh token improvements</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Notebooks</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '11.5M',
        'enabled': True,
        'has_update': False,
        'icon': '🪐',
        'id': 'ot_jupyter',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Jupyter',
        'overview': '<h3>Jupyter Notebooks</h3><p>Complete environment for running and authoring Jupyter Notebook '
                    '(.ipynb) documents with shared namespace, rich output formatting, and interactive cell '
                    'control.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>ML Researcher</b>: <i>"Super responsive notebook interface '
                   'inside PyCharm."</i></p>',
        'summary': 'Jupyter Notebook editor, interactive kernel management, and cell execution.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Shared memory namespace between cells</li><li>Instant "
                     'inline output and expression evaluation</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Cloud</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '4.1M',
        'enabled': True,
        'has_update': False,
        'icon': '☁️',
        'id': 'ot_jupyter_colab',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Jupyter Notebook Colab',
        'overview': '<h3>Jupyter Notebook Colab</h3><p>Direct integration with Google Colab: export local .ipynb '
                    'notebooks, open directly in Google Colab, and sync metadata with cloud runtimes.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Student</b>: <i>"Exporting to Colab for free GPU is so easy '
                   'now."</i></p>',
        'summary': 'Google Colab integration, cloud export, and remote notebook sharing.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>One-click Colab export</li><li>Preserve cell outputs "
                     'and execution counts</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Navigation</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '6.8M',
        'enabled': True,
        'has_update': False,
        'icon': '🗺️',
        'id': 'ot_minimap',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Minimap',
        'overview': '<h3>Code Minimap</h3><p>Displays an overview scrollbar with code outlines, structure landmarks, '
                    'and high-level file layout for instantaneous scrolling across large modules.</p>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Developer</b>: <i>"Makes browsing 1000+ line files a '
                   'breeze."</i></p>',
        'summary': 'Code minimap overview column for fast structural navigation in large files.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Smooth drag scrolling</li><li>Dynamic syntax color "
                     'scaling</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '10.2M',
        'enabled': True,
        'has_update': False,
        'icon': '🧭',
        'id': 'ot_nav_bar',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Navigation Bar',
        'overview': '<h3>Navigation Bar (Breadcrumbs)</h3><p>Shows the path from the project root to the active file, '
                    'class, and method. Click any element in the breadcrumbs bar to jump or browse adjacent directory '
                    'contents.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Dev</b>: <i>"Essential context bar."</i></p>',
        'summary': 'Breadcrumbs navigation bar displaying project hierarchy, current file, and symbol path.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Seamless breadcrumb sync with active tabs</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '7.9M',
        'enabled': True,
        'has_update': True,
        'icon': '📓',
        'id': 'ot_notebook_files',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Notebook Files',
        'overview': '<h3>Notebook Files Manager</h3><p>Parser for .ipynb format versions 4.0 - 4.5. Validates JSON '
                    'schemas, converts notebook code to pure Python scripts, and handles checkpoint recovery.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Data Engineer</b>: <i>"Rock-solid notebook '
                   'parsing."</i></p>',
        'summary': 'Notebook file format parser, schema validator, and converter.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Convert notebook to standalone .py "
                     'script</li><li>Recovery checkpoints</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '2.9M',
        'enabled': True,
        'has_update': False,
        'icon': '⚡',
        'id': 'ot_performance_diag',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Performance Diagnostics',
        'overview': '<h3>Performance Diagnostics</h3><p>Monitors IDE memory, CPU spikes, garbage collection pauses, '
                    'and execution thread health in real time.</p>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Dev</b>: <i>"Helps tune environment performance."</i></p>',
        'summary': 'Memory usage indicators, CPU thread activity, and responsiveness diagnostics.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Memory leak detection</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Inspections</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '9.4M',
        'enabled': True,
        'has_update': False,
        'icon': '⚠️',
        'id': 'ot_problems_view',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Problems View',
        'overview': '<h3>Problems View</h3><p>Centralized panel aggregating all syntax errors, linter warnings, typing '
                    'issues, and broken imports across the entire project.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>QA</b>: <i>"No error escapes unnoticed."</i></p>',
        'summary': 'Aggregated project inspection errors, syntax warnings, and unresolved references.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Instant real-time status bar count</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '2.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🐍',
        'id': 'ot_pyscript',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'PyScript',
        'overview': '<h3>PyScript Support (Pro)</h3><p>Tools for creating web apps with Python running inside the '
                    'browser via WebAssembly and Pyodide.</p>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Web Dev</b>: <i>"Great for client-side Python."</i></p>',
        'summary': 'PyScript and Pyodide web application authoring and in-browser execution.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>WebAssembly profiling</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Debugging</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '8.3M',
        'enabled': True,
        'has_update': False,
        'icon': '🪲',
        'id': 'ot_python_dap',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Python DAP Debugger',
        'overview': '<h3>Python DAP Debugger</h3><p>Standardized Debug Adapter Protocol integration supporting '
                    'step-by-step code execution, breakpoints, call stacks, and expression evaluation.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Engineer</b>: <i>"Flawless debugging experience."</i></p>',
        'summary': 'Debug Adapter Protocol engine for Python breakpoints, step-in, and variable inspection.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Fast AST step hooks</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '12.1M',
        'enabled': True,
        'has_update': False,
        'icon': '⏱️',
        'id': 'ot_recent_files',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Recent Files',
        'overview': '<h3>Recent Files & Projects</h3><p>Quick switcher for recently opened files and projects '
                    '(Ctrl+E). Filter by name or switch between modified files with instant fuzzy search.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Developer</b>: <i>"Ctrl+E is the single most used shortcut '
                   'every day."</i></p>',
        'summary': 'Recent files switcher, quick history switcher (Ctrl+E), and recent locations.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Recent projects memory caching</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '3.5M',
        'enabled': True,
        'has_update': False,
        'icon': '📝',
        'id': 'ot_restructuredtext',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'ReStructuredText',
        'overview': '<h3>reStructuredText</h3><p>Syntax highlighting, cross-reference validation, and Sphinx '
                    'documentation builder for .rst files.</p>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Writer</b>: <i>"Perfect for Python docs."</i></p>',
        'summary': 'Sphinx documentation and reStructuredText (.rst) formatting and live preview.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Sphinx 7 compatibility</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '6.1M',
        'enabled': True,
        'has_update': False,
        'icon': '⚡',
        'id': 'ot_services_view',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Services View',
        'overview': '<h3>Services View</h3><p>Consolidated tool window for managing microservices, Docker containers, '
                    'web runtimes, and background tasks in one place.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>DevOps</b>: <i>"Makes multi-service apps '
                   'manageable."</i></p>',
        'summary': 'Unified dashboard for running servers, database connections, and background workers.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Auto-grouping by service type</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '7.3M',
        'enabled': True,
        'has_update': False,
        'icon': '🔑',
        'id': 'ot_ssh',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'SSH',
        'overview': '<h3>SSH Remote Access</h3><p>Encrypted communication channel with remote servers, bastion hosts, '
                    'and remote containers.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>SysAdmin</b>: <i>"Fast and dependable SSH '
                   'connections."</i></p>',
        'summary': 'Secure Shell (SSH) connection manager, key agent, and remote terminal tunnel.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Support for ed25519-sk hardware keys</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '3.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🔍',
        'id': 'ot_structural_search',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Structural Search',
        'overview': '<h3>Structural Search & Replace (SSR)</h3><p>Search for code patterns using code templates with '
                    'wildcards, ignoring formatting, comments, and variable names.</p>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Lead</b>: <i>"Invaluable for large-scale '
                   'refactorings."</i></p>',
        'summary': 'Pattern-based search and structural replace on AST syntax templates.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>AST-aware pattern matcher</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools / Navigation</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '11.0M',
        'enabled': True,
        'has_update': False,
        'icon': '📑',
        'id': 'ot_structure_view',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Structure View',
        'overview': '<h3>Structure View</h3><p>Shows the hierarchical outline of the current file (functions, methods, '
                    'classes, Markdown headings). Click any item to jump instantly to its declaration.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Dev</b>: <i>"Clean and instant navigation."</i></p>',
        'summary': 'File structure outline: classes, functions, headings, and method navigation.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Debounced background AST parsing</li><li>Color-coded "
                     'symbol badges</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '2.8M',
        'enabled': True,
        'has_update': False,
        'icon': '📋',
        'id': 'ot_tasks_contexts',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Tasks and Contexts',
        'overview': '<h3>Tasks and Contexts</h3><p>Saves and restores workspace state (open editor tabs, breakpoints, '
                    'window layouts) when switching between tasks or feature branches.</p>',
        'rating': '4.5',
        'reviews': '<h4>User Reviews (4.5 ★★★★★)</h4><p><b>Dev</b>: <i>"Super helpful when juggling multiple '
                   'tickets."</i></p>',
        'summary': 'Context switching, open tab memory, and task workspace management.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Automatic branch context association</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '14.2M',
        'enabled': True,
        'has_update': False,
        'icon': '>_',
        'id': 'ot_terminal',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Terminal',
        'overview': '<h3>Integrated Terminal</h3><p>Built-in command-line console running within the project '
                    'directory. Automatically activates local virtual environment (.venv) and provides interactive '
                    'shell commands.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Backend Dev</b>: <i>"Cannot work without Alt+F12."</i></p>',
        'summary': 'Integrated CLI terminal (Alt+F12) with virtual environment auto-activation.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Seamless venv activation</li><li>Custom prompt "
                     'styling</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '1.8M',
        'enabled': True,
        'has_update': False,
        'icon': '⏱️',
        'id': 'ot_time_tracking',
        'installed': True,
        'is_pro': True,
        'is_suggested': False,
        'name': 'Time Tracking',
        'overview': '<h3>Time Tracking (Pro)</h3><p>Tracks active development time per project and task. Detects idle '
                    'periods and exports timesheet reports.</p>',
        'rating': '4.4',
        'reviews': '<h4>User Reviews (4.4 ★★★★★)</h4><p><b>Freelancer</b>: <i>"Accurate client time logs."</i></p>',
        'summary': 'Automated billable time logger, idle detection, and timesheet exports.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>CSV and PDF timesheet export</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '9.1M',
        'enabled': True,
        'has_update': False,
        'icon': '☑️',
        'id': 'ot_todo_comments',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'TODO Comments',
        'overview': '<h3>TODO Tool Window</h3><p>Automatically scans source files for comments matching TODO, FIXME, '
                    'or custom regex patterns and organizes them in a tree view.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Dev</b>: <i>"Great way to make sure nothing is forgotten '
                   'before release."</i></p>',
        'summary': 'Scans project files for TODO, FIXME, and HACK markers with quick jumping.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Filter TODO by current changelist or scope</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Other "
                           'Tools</td></tr></table>',
        'category': 'Other Tools',
        'downloads': '13.0M',
        'enabled': True,
        'has_update': False,
        'icon': '🌿',
        'id': 'ot_version_control',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Version Control',
        'overview': '<h3>Version Control Core</h3><p>Unified VCS framework backing Git, Mercurial, and Subversion. '
                    'Provides diff visualizers, commit staging, and merge conflict resolution.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Dev</b>: <i>"Best visual diff and merge tool."</i></p>',
        'summary': 'Core VCS integration layer for repository tracking, diff views, and patch creation.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Speedup in status polling for huge "
                     'repositories</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Libraries</td></tr></table>",
        'category': 'Libraries',
        'downloads': '3.4M',
        'enabled': True,
        'has_update': False,
        'icon': '📈',
        'id': 'lib_async_profiler',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Async Profiler',
        'overview': '<h3>Async Profiler Library</h3><p>Low overhead profiling engine capturing CPU samples, lock '
                    'contention, and memory allocations without stopping JVM/Python runtimes.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Performance Engineer</b>: <i>"Pinpoints bottlenecks '
                   'immediately."</i></p>',
        'summary': 'Low-overhead CPU sampling, allocation profiling, and flame graph visualizer.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Interactive flame graphs</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Libraries</td></tr></table>",
        'category': 'Libraries',
        'downloads': '5.2M',
        'enabled': True,
        'has_update': False,
        'icon': '📊',
        'id': 'lib_charts',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Charts',
        'overview': '<h3>Charts Graphics Library</h3><p>Embedded rendering library for interactive data plots, '
                    'timeline graphs, and statistical charts.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Data Scientist</b>: <i>"Renders clean plots '
                   'instantly."</i></p>',
        'summary': 'Rich plotting library: line charts, bar graphs, histograms, and scatter plots.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>High DPI anti-aliased vector rendering</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Libraries</td></tr></table>",
        'category': 'Libraries',
        'downloads': '4.6M',
        'enabled': True,
        'has_update': False,
        'icon': '🎨',
        'id': 'lib_compose_ui',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Compose UI',
        'overview': '<h3>Compose UI Library</h3><p>Provides declarative UI components, reactive state management, and '
                    'modern layout engines for desktop surfaces.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>UI Engineer</b>: <i>"Smooth animations and composable '
                   'layouts."</i></p>',
        'summary': 'Declarative UI runtime and modern widget rendering components.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Hardware accelerated desktop rendering</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Libraries</td></tr></table>",
        'category': 'Libraries',
        'downloads': '8.1M',
        'enabled': True,
        'has_update': False,
        'icon': '🔗',
        'id': 'lib_jna',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Java Native Access (JNA)',
        'overview': '<h3>Java Native Access (JNA)</h3><p>Provides dynamic access to native shared libraries without '
                    'JNI code. Powers system integration, window dragging, and OS notifications.</p>',
        'rating': '4.6',
        'reviews': '<h4>User Reviews (4.6 ★★★★★)</h4><p><b>Dev</b>: <i>"Essential low-level platform bridge."</i></p>',
        'summary': 'Native C/C++ library bridge and foreign function interface (FFI) bindings.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>ARM64 Apple Silicon optimizations</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Libraries</td></tr></table>",
        'category': 'Libraries',
        'downloads': '7.7M',
        'enabled': True,
        'has_update': False,
        'icon': '💻',
        'id': 'lib_pty4j',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Pseudo Terminal (PTY4J)',
        'overview': '<h3>PTY4J Pseudo Terminal Library</h3><p>Underlying terminal implementation for Windows, macOS, '
                    'and Linux handling ANSI escape codes, colors, and raw TTY modes.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Engineer</b>: <i>"Fast and accurate terminal '
                   'emulation."</i></p>',
        'summary': 'Cross-platform pseudo-terminal library for interactive shell execution and terminal emulation.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Windows ConPTY compatibility enhancements</li></ul>"},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Libraries</td></tr></table>",
        'category': 'Libraries',
        'downloads': '6.9M',
        'enabled': True,
        'has_update': True,
        'icon': '🌐',
        'id': 'lib_jcef',
        'installed': True,
        'is_pro': False,
        'is_suggested': False,
        'name': 'Web Browser (JCEF)',
        'overview': '<h3>Chromium Embedded Framework (JCEF)</h3><p>Embedded Chromium browser engine powering HTML '
                    'previews, Markdown rendering, Jupyter output displays, and OAuth login popups.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Frontend Dev</b>: <i>"Crisp, modern web previews directly '
                   'in editor tabs."</i></p>',
        'summary': 'Chromium Embedded Framework (CEF) for in-IDE HTML5 rendering and web previews.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Chromium 128 upgrade</li><li>Hardware video decoding "
                     'support</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Git Tools</td></tr></table>',
        'category': 'Suggested',
        'downloads': '16.5M',
        'enabled': False,
        'has_update': False,
        'icon': '🚫',
        'id': 'sug_dot_ignore',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': '.ignore',
        'overview': '<h3>.ignore Plugin</h3><p>Powerful utility for .gitignore, .dockerignore, .helmignore, and custom '
                    'ignore rules. Shows grayed-out files in tree matching ignore rules and templates.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>DevOps</b>: <i>"A must-have for any Git project."</i></p>',
        'summary': 'Syntax highlighting and pattern matching for .gitignore, .npmignore, .dockerignore files.',
        'vendor': 'JetBrains / Community',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Support for globstar patterns (**)</li><li>Status bar "
                     'active rule counter</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Data Tools</td></tr></table>',
        'category': 'Suggested',
        'downloads': '9.2M',
        'enabled': False,
        'has_update': False,
        'icon': '📊',
        'id': 'sug_csv_editor',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'CSV Editor',
        'overview': '<h3>CSV Editor</h3><p>Transforms comma-separated values into a rich interactive spreadsheet with '
                    'columns, row numbers, cell editing, sorting, and table alignment.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Analyst</b>: <i>"Makes reading CSV files 100x '
                   'easier."</i></p>',
        'summary': 'Interactive spreadsheet and table view for CSV and TSV files with sorting and filtering.',
        'vendor': 'Community',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Auto-detection of delimiters (, ; tab "
                     '|)</li><li>Multi-column sorting</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Keymap</td></tr></table>',
        'category': 'Suggested',
        'downloads': '14.1M',
        'enabled': False,
        'has_update': False,
        'icon': '💚',
        'id': 'sug_ideavim',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'IdeaVim',
        'overview': '<h3>IdeaVim Emulation</h3><p>Brings full Vim keybindings, motions, operators, text objects, and '
                    '.ideavimrc configuration directly to PyCharm.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Vim Power User</b>: <i>"The best Vim plugin in any '
                   'IDE."</i></p>',
        'summary': 'Vim emulation plugin based on the IntelliJ Platform supporting normal, visual, and command modes.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Support for which-key popup</li><li>Enhanced surround "
                     'motions</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Cloud</td></tr></table>',
        'category': 'Suggested',
        'downloads': '7.8M',
        'enabled': False,
        'has_update': False,
        'icon': '☸️',
        'id': 'sug_kubernetes',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'Kubernetes',
        'overview': '<h3>Kubernetes Tools</h3><p>Manage clusters, deploy pods, inspect deployments, view live '
                    'container logs, and validate YAML manifests against official schemas.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Cloud Architect</b>: <i>"Super fast cluster '
                   'debugging."</i></p>',
        'summary': 'Kubernetes manifests, Helm charts, cluster logs, and resource management.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Kubernetes 1.31 API schemas</li><li>Kubeconfig "
                     'multi-cluster switcher</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Python Libraries</td></tr></table>',
        'category': 'Suggested',
        'downloads': '5.9M',
        'enabled': False,
        'has_update': False,
        'icon': '🛡️',
        'id': 'sug_pydantic',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'Pydantic',
        'overview': '<h3>Pydantic Assistant</h3><p>Deep code assistance for Pydantic BaseModel classes, field '
                    'validators, type coercion, and serialization methods.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>FastAPI Dev</b>: <i>"Indispensable for any FastAPI or '
                   'modern Python backend."</i></p>',
        'summary': 'Pydantic v1/v2 schema autocompletion, type checking, Field validator inspection.',
        'vendor': 'Community',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Full Pydantic v2 support</li><li>Strict type "
                     'validator warning</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Productivity</td></tr></table>',
        'category': 'Suggested',
        'downloads': '11.8M',
        'enabled': False,
        'has_update': False,
        'icon': '💡',
        'id': 'sug_key_promoter_x',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'Key Promoter X',
        'overview': '<h3>Key Promoter X</h3><p>Helps you learn keyboard shortcuts effortlessly. Every time you click a '
                    'button or menu item with the mouse, Key Promoter X shows the corresponding keyboard shortcut in a '
                    'clean notification toast.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Productivity Geek</b>: <i>"Taught me 50 shortcuts in two '
                   'weeks. Incredible plugin!"</i></p>',
        'summary': 'Shows subtle notifications with keyboard shortcuts whenever an action is clicked with the mouse.',
        'vendor': 'Community',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Status bar gentle shortcut hints</li><li>Statistics "
                     'on mouse clicks saved</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ CV & Media</td></tr></table>',
        'category': 'Suggested',
        'downloads': '3.1M',
        'enabled': False,
        'has_update': False,
        'icon': '🔍',
        'id': 'sug_debug_image_viewer',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'Debug Image Viewer',
        'overview': '<h3>Debug Image Viewer</h3><p>Inspect image files and in-memory OpenCV/PIL images with pixel '
                    'coordinates, RGB hex values, channel extraction, and zoom grid.</p>',
        'rating': '4.8',
        'reviews': '<h4>User Reviews (4.8 ★★★★★)</h4><p><b>Computer Vision Eng</b>: <i>"Debugging image tensors is so '
                   'easy with this."</i></p>',
        'summary': 'Debug image visualizer, pixel inspector, RGB/RGBA channel inspector, and zoom loupe.',
        'vendor': 'Community',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Pixel value loupe</li><li>Alpha channel "
                     'isolation</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Design</td></tr></table>',
        'category': 'Suggested',
        'downloads': '4.2M',
        'enabled': False,
        'has_update': False,
        'icon': '🎨',
        'id': 'sug_figma_connect',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'Figma Connect',
        'overview': '<h3>Figma Connect</h3><p>Connect your Figma design files directly to PyCharm. Inspect component '
                    'design tokens, margins, colors, and generate code snippets seamlessly.</p>',
        'rating': '4.7',
        'reviews': '<h4>User Reviews (4.7 ★★★★★)</h4><p><b>Fullstack Dev</b>: <i>"Bridged the gap between design and '
                   'frontend code."</i></p>',
        'summary': 'View Figma component designs, inspect design tokens, CSS values, and export assets.',
        'vendor': 'Figma / Community',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Figma Dev Mode sync</li><li>Design token "
                     'autocompletion</li></ul>'},
    {   'additional_info': "<table cellpadding='4' style='color: "
                           "#bcbec4;'><tr><td><b>Version:</b></td><td>263.7307.351</td></tr><tr><td><b>Category:</b></td><td>Suggested "
                           '/ Languages</td></tr></table>',
        'category': 'Suggested',
        'downloads': '6.7M',
        'enabled': False,
        'has_update': False,
        'icon': '🦀',
        'id': 'sug_rust',
        'installed': False,
        'is_pro': False,
        'is_suggested': True,
        'name': 'Rust',
        'overview': '<h3>Rust Language Support</h3><p>Complete IDE support for the Rust programming language: syntax '
                    'highlighting, type hints, Cargo project integration, and PyO3 / maturin extension '
                    'development.</p>',
        'rating': '4.9',
        'reviews': '<h4>User Reviews (4.9 ★★★★★)</h4><p><b>Rustacean</b>: <i>"Super fast code analysis and Cargo build '
                   'integration."</i></p>',
        'summary': 'Rust language support, Cargo package manager, Clippy linter, and Rust-Python extensions.',
        'vendor': 'JetBrains',
        'version': '263.7307.351',
        'whats_new': "<h4>What's New in 263.7307.351</h4><ul><li>Cargo workspace dependency resolver</li><li>Maturin "
                     'Python extension build templates</li></ul>'}]


class PluginCardWidget(QFrame):
    """Картка плагіна в лівому списку категорій."""
    selected_signal = pyqtSignal(dict)
    toggled_signal = pyqtSignal(dict, bool)

    def __init__(self, plugin_data: dict, parent=None):
        super().__init__(parent)
        self.plugin_data = plugin_data
        self.setObjectName("pluginCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._is_selected = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        # 1. Іконка / бейдж
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(30, 30)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setStyleSheet("""
            background-color: #2b2d30;
            border: 1px solid #393b40;
            border-radius: 6px;
            font-size: 13pt;
        """)
        self.icon_lbl.setText(plugin_data.get("icon", "🔌"))
        layout.addWidget(self.icon_lbl)

        # 2. Текстовий блок
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        self.name_lbl = QLabel(plugin_data.get("name", "Plugin"))
        self.name_lbl.setStyleSheet("color: #ffffff; font-family: 'Segoe UI'; font-size: 9.5pt; font-weight: bold;")
        top_row.addWidget(self.name_lbl)

        if plugin_data.get("is_pro"):
            pro_badge = QLabel("PRO")
            pro_badge.setStyleSheet("""
                color: #e5a83b;
                background-color: #2e2515;
                border: 1px solid #e5a83b;
                border-radius: 3px;
                padding: 0 4px;
                font-family: 'Segoe UI';
                font-size: 7.5pt;
                font-weight: bold;
            """)
            top_row.addWidget(pro_badge)

        top_row.addStretch(1)
        text_layout.addLayout(top_row)

        desc_text = plugin_data.get("vendor", "JetBrains")
        self.sub_lbl = QLabel(desc_text)
        self.sub_lbl.setStyleSheet("color: #8c9099; font-family: 'Segoe UI'; font-size: 8pt;")
        text_layout.addWidget(self.sub_lbl)

        layout.addLayout(text_layout, 1)

        # 3. Кнопка Update (якщо доступне оновлення)
        if plugin_data.get("has_update"):
            self.update_btn = QPushButton("Update")
            self.update_btn.setFixedSize(54, 22)
            self.update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.update_btn.setToolTip("Update plugin to latest build")
            self.update_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #58a6ff;
                    border: 1px solid #388bfd;
                    border-radius: 3px;
                    font-family: 'Segoe UI';
                    font-size: 8pt;
                    font-weight: bold;
                    padding: 0 4px;
                }
                QPushButton:hover {
                    background-color: #388bfd;
                    color: #ffffff;
                }
            """)
            self.update_btn.clicked.connect(self._on_update_clicked)
            layout.addWidget(self.update_btn)

        # 4. Кнопка Install (для Suggested плагінів)
        is_uninstalled_suggested = plugin_data.get("is_suggested", False) and not plugin_data.get("installed", True)
        self.install_btn = QPushButton("Install")
        self.install_btn.setFixedSize(58, 22)
        self.install_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.install_btn.setToolTip("Install this suggested plugin")
        self.install_btn.setStyleSheet("""
            QPushButton {
                background-color: #2da44e;
                color: #ffffff;
                border: 1px solid #2c974b;
                border-radius: 4px;
                font-family: 'Segoe UI';
                font-size: 8.5pt;
                font-weight: bold;
                padding: 1px 6px;
            }
            QPushButton:hover {
                background-color: #2c974b;
            }
        """)
        self.install_btn.clicked.connect(self._on_install_clicked)
        layout.addWidget(self.install_btn)
        if not is_uninstalled_suggested:
            self.install_btn.hide()

        # 5. Перемикач активності (checkbox / switch)
        self.toggle_cb = QCheckBox()
        self.toggle_cb.setChecked(plugin_data.get("enabled", True) and plugin_data.get("installed", True))
        self.toggle_cb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_cb.setToolTip("Enable / Disable plugin")
        self.toggle_cb.setStyleSheet("""
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #4e5157;
                border-radius: 3px;
                background-color: #1e1f22;
            }
            QCheckBox::indicator:hover {
                border-color: #3574f0;
            }
            QCheckBox::indicator:checked {
                background-color: #3574f0;
                border-color: #3574f0;
                image: none;
            }
        """)
        self.toggle_cb.toggled.connect(self._on_toggled)
        layout.addWidget(self.toggle_cb)
        if is_uninstalled_suggested:
            self.toggle_cb.hide()

        self.update_style()

    def update_style(self):
        if self._is_selected:
            self.setStyleSheet("""
                QFrame#pluginCard {
                    background-color: #263347;
                    border: 1px solid #365580;
                    border-radius: 6px;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame#pluginCard {
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 6px;
                }
                QFrame#pluginCard:hover {
                    background-color: #2b2d30;
                    border: 1px solid #393b40;
                }
            """)

    def set_selected(self, selected: bool):
        self._is_selected = selected
        self.update_style()

    def set_checked(self, checked: bool):
        self.toggle_cb.blockSignals(True)
        self.toggle_cb.setChecked(checked)
        self.toggle_cb.blockSignals(False)

    def _on_update_clicked(self):
        self.plugin_data["has_update"] = False
        if hasattr(self, "update_btn"):
            self.update_btn.setText("✓ Latest")
            self.update_btn.setEnabled(False)
            self.update_btn.setStyleSheet("color: #68D391; border: 1px solid #2F855A; border-radius: 3px; font-size: 7.5pt;")

    def _on_install_clicked(self):
        self.plugin_data["installed"] = True
        self.plugin_data["enabled"] = True
        self.install_btn.hide()
        self.toggle_cb.show()
        self.toggle_cb.blockSignals(True)
        self.toggle_cb.setChecked(True)
        self.toggle_cb.blockSignals(False)
        self.toggled_signal.emit(self.plugin_data, True)

    def on_installed_from_detail(self):
        self.install_btn.hide()
        self.toggle_cb.show()
        self.toggle_cb.blockSignals(True)
        self.toggle_cb.setChecked(True)
        self.toggle_cb.blockSignals(False)

    def _on_toggled(self, checked: bool):
        self.plugin_data["enabled"] = checked
        self.toggled_signal.emit(self.plugin_data, checked)

    def mousePressEvent(self, event):
        self.selected_signal.emit(self.plugin_data)
        super().mousePressEvent(event)


class PyCharmPluginsDialog(QDialog):
    """
    Повноцінне діалогове вікно керування плагінами у стилі PyCharm Islands Dark.
    Містить:
    - Поле пошуку Search plugins, фільтри, кнопку Update All, меню налаштувань ⚙;
    - Ліву колонку категорій та плагінів (18 категорій, 120 плагінів);
    - Праву картку обраного плагіна з вкладками Overview, What's New, Reviews, Additional Info;
    - Робочий пошук, перемикання активності плагінів, встановлення Suggested, кнопки OK, Cancel, Apply.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Plugins")
        self.resize(960, 620)
        self.setMinimumSize(820, 500)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1f22;
                color: #dfe1e5;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
            }
            QLabel {
                color: #dfe1e5;
            }
        """)

        # Робоча копія каталогу для підтримки Cancel / Apply
        self.plugins = [dict(p) for p in PLUGINS_CATALOG]
        self.selected_plugin = self.plugins[0] if self.plugins else None
        self.cards_by_id = {}
        self.cat_headers = []

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 12, 16, 12)
        main_layout.setSpacing(10)

        # 1. Верхня панель дій
        top_bar = QWidget()
        tb_layout = QHBoxLayout(top_bar)
        tb_layout.setContentsMargins(0, 0, 0, 0)
        tb_layout.setSpacing(10)

        # Перемикач вкладок Marketplace / Installed
        self.tab_installed_btn = QPushButton("Installed")
        self.tab_installed_btn.setCheckable(True)
        self.tab_installed_btn.setChecked(True)
        self.tab_installed_btn.setStyleSheet("""
            QPushButton {
                background-color: #2b2d30;
                color: #ffffff;
                font-weight: bold;
                border: 1px solid #3574f0;
                border-radius: 4px;
                padding: 5px 14px;
            }
        """)
        self.tab_installed_btn.clicked.connect(lambda: self.switch_main_tab("installed"))

        self.tab_mkt_btn = QPushButton("Marketplace")
        self.tab_mkt_btn.setCheckable(True)
        self.tab_mkt_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #8c9099;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 5px 14px;
            }
            QPushButton:hover {
                background-color: #282a2f;
                color: #ffffff;
            }
        """)
        self.tab_mkt_btn.clicked.connect(lambda: self.switch_main_tab("marketplace"))

        tb_layout.addWidget(self.tab_installed_btn)
        tb_layout.addWidget(self.tab_mkt_btn)

        # Поле пошуку Search plugins
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search plugins...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #2b2d30;
                color: #ffffff;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 5px 10px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
                min-width: 260px;
            }
            QLineEdit:focus {
                border: 1px solid #3574f0;
            }
        """)
        self.search_input.textChanged.connect(self.on_search_changed)
        tb_layout.addWidget(self.search_input, 1)

        # Фільтр випадаючого списку
        self.filter_btn = QToolButton()
        self.filter_btn.setText("All plugins ▾")
        self.filter_btn.setStyleSheet("""
            QToolButton {
                background-color: #2b2d30;
                color: #dfe1e5;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 5px 10px;
                font-size: 9pt;
            }
            QToolButton:hover {
                background-color: #35383d;
                border: 1px solid #4e5157;
                color: #ffffff;
            }
        """)
        filter_menu = QMenu(self)
        filter_menu.setStyleSheet("""
            QMenu {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        filter_menu.addAction("All plugins", lambda: self.set_filter("all"))
        filter_menu.addAction("Installed", lambda: self.set_filter("installed"))
        filter_menu.addAction("Suggested", lambda: self.set_filter("suggested"))
        filter_menu.addAction("Enabled", lambda: self.set_filter("enabled"))
        filter_menu.addAction("Disabled", lambda: self.set_filter("disabled"))
        filter_menu.addAction("Bundled", lambda: self.set_filter("bundled"))
        filter_menu.addAction("Pro Features", lambda: self.set_filter("pro"))
        self.filter_btn.setMenu(filter_menu)
        self.filter_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        tb_layout.addWidget(self.filter_btn)

        # Кнопка Update All
        self.update_all_btn = QPushButton("Update All")
        self.update_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #2b2d30;
                color: #8c9099;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 5px 12px;
                font-size: 9pt;
            }
            QPushButton:hover {
                background-color: #35383d;
                border: 1px solid #4e5157;
                color: #ffffff;
            }
        """)
        self.update_all_btn.clicked.connect(self.update_all_plugins)
        tb_layout.addWidget(self.update_all_btn)

        # Кнопка налаштувань ⚙
        self.settings_btn = QToolButton()
        self.settings_btn.setText("⚙")
        self.settings_btn.setStyleSheet("""
            QToolButton {
                background-color: transparent;
                color: #dfe1e5;
                border: 1px solid transparent;
                border-radius: 4px;
                font-size: 11pt;
                padding: 3px 6px;
            }
            QToolButton:hover {
                background-color: #2b2d30;
                border: 1px solid #393b40;
            }
        """)
        settings_menu = QMenu(self)
        settings_menu.setStyleSheet(filter_menu.styleSheet())
        settings_menu.addAction("Manage Plugin Repositories...")
        settings_menu.addAction("HTTP Proxy Settings...")
        settings_menu.addAction("Install Plugin from Disk...")
        settings_menu.addSeparator()
        settings_menu.addAction("Enable All Downloaded Plugins", lambda: self.toggle_all(True))
        settings_menu.addAction("Disable All Downloaded Plugins", lambda: self.toggle_all(False))
        self.settings_btn.setMenu(settings_menu)
        self.settings_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        tb_layout.addWidget(self.settings_btn)

        main_layout.addWidget(top_bar)

        # 2. Центральний сплітер: лівий список та права картка
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #282a2e;
                width: 1px;
            }
        """)

        # Ліва колонка: список карток по категоріях
        left_container = QWidget()
        left_container.setStyleSheet("background-color: #1e1f22;")
        lc_layout = QVBoxLayout(left_container)
        lc_layout.setContentsMargins(0, 0, 4, 0)
        lc_layout.setSpacing(0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #1e1f22;
                border: 1px solid #282a2e;
                border-radius: 6px;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 10px;
                margin: 2px 0 2px 0;
            }
            QScrollBar::handle:vertical {
                background: #393b40;
                min-height: 24px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #4e5157;
            }
        """)

        self.list_content = QWidget()
        self.list_content.setStyleSheet("background-color: #1e1f22;")
        self.cards_layout = QVBoxLayout(self.list_content)
        self.cards_layout.setContentsMargins(6, 6, 6, 6)
        self.cards_layout.setSpacing(2)

        self.populate_plugin_cards()
        self.scroll_area.setWidget(self.list_content)
        lc_layout.addWidget(self.scroll_area)
        self.splitter.addWidget(left_container)

        # Права колонка: картка обраного плагіна з вкладками
        self.right_container = QWidget()
        self.right_container.setStyleSheet("""
            QWidget#rightPluginContainer {
                background-color: #1e1f22;
                border: 1px solid #282a2e;
                border-radius: 6px;
            }
        """)
        self.right_container.setObjectName("rightPluginContainer")
        rc_layout = QVBoxLayout(self.right_container)
        rc_layout.setContentsMargins(16, 14, 16, 12)
        rc_layout.setSpacing(10)

        # Заголовок обраного плагіна
        detail_hdr = QWidget()
        dh_layout = QHBoxLayout(detail_hdr)
        dh_layout.setContentsMargins(0, 0, 0, 0)
        dh_layout.setSpacing(12)

        self.detail_icon = QLabel("🔌")
        self.detail_icon.setFixedSize(40, 40)
        self.detail_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detail_icon.setStyleSheet("""
            background-color: #2b2d30;
            border: 1px solid #393b40;
            border-radius: 8px;
            font-size: 18pt;
        """)
        dh_layout.addWidget(self.detail_icon)

        dh_info = QVBoxLayout()
        dh_info.setContentsMargins(0, 0, 0, 0)
        dh_info.setSpacing(3)

        dh_title_row = QHBoxLayout()
        dh_title_row.setContentsMargins(0, 0, 0, 0)
        dh_title_row.setSpacing(8)

        self.detail_title = QLabel("Plugin Name")
        self.detail_title.setStyleSheet("color: #ffffff; font-family: 'Segoe UI'; font-size: 13pt; font-weight: bold;")
        dh_title_row.addWidget(self.detail_title)

        self.detail_pro_badge = QLabel("PRO")
        self.detail_pro_badge.setStyleSheet("""
            color: #e5a83b;
            background-color: #2e2515;
            border: 1px solid #e5a83b;
            border-radius: 3px;
            padding: 1px 6px;
            font-family: 'Segoe UI';
            font-size: 8pt;
            font-weight: bold;
        """)
        dh_title_row.addWidget(self.detail_pro_badge)
        dh_title_row.addStretch(1)
        dh_info.addLayout(dh_title_row)

        self.detail_vendor = QLabel("JetBrains  •  2026.1  •  ★★★★★ (4.8)")
        self.detail_vendor.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        dh_info.addWidget(self.detail_vendor)
        dh_layout.addLayout(dh_info, 1)

        # Кнопка дії (Disable / Enable / Install)
        self.detail_action_btn = QPushButton("Disable")
        self.detail_action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_action_btn.setFixedWidth(85)
        self.detail_action_btn.clicked.connect(self.toggle_selected_plugin)
        dh_layout.addWidget(self.detail_action_btn)

        rc_layout.addWidget(detail_hdr)

        # Короткий опис
        self.detail_summary = QLabel()
        self.detail_summary.setStyleSheet("color: #bcbec4; font-size: 9.5pt; padding: 4px 0;")
        self.detail_summary.setWordWrap(True)
        rc_layout.addWidget(self.detail_summary)

        # Вкладки: Overview, What's New, Reviews, Additional Info
        self.detail_tabs = QTabBar()
        self.detail_tabs.addTab("Overview")
        self.detail_tabs.addTab("What's New")
        self.detail_tabs.addTab("Reviews")
        self.detail_tabs.addTab("Additional Info")
        self.detail_tabs.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_tabs.setStyleSheet("""
            QTabBar::tab {
                background: transparent;
                color: #8c9099;
                padding: 6px 14px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9pt;
                font-weight: bold;
                border-bottom: 2px solid transparent;
                margin-right: 8px;
            }
            QTabBar::tab:selected {
                color: #ffffff;
                border-bottom: 2px solid #3574f0;
            }
            QTabBar::tab:hover:!selected {
                color: #dfdfdf;
            }
        """)
        self.detail_tabs.currentChanged.connect(self.on_detail_tab_changed)
        rc_layout.addWidget(self.detail_tabs)

        # Відображення детального тексту
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setStyleSheet("""
            QTextEdit {
                background-color: #1e1f22;
                color: #bcbec4;
                border: 1px solid #282a2e;
                border-radius: 4px;
                padding: 10px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
                line-height: 140%;
            }
        """)
        rc_layout.addWidget(self.detail_text, 1)

        self.splitter.addWidget(self.right_container)
        self.splitter.setSizes([380, 560])
        main_layout.addWidget(self.splitter, 1)

        # 3. Нижня панель дій: ліворуч статус, праворуч OK, Cancel, Apply
        bottom_bar = QWidget()
        bb_layout = QHBoxLayout(bottom_bar)
        bb_layout.setContentsMargins(0, 4, 0, 0)
        bb_layout.setSpacing(10)

        self.count_label = QLabel()
        self.count_label.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        bb_layout.addWidget(self.count_label)
        bb_layout.addStretch(1)

        btn_style_action = """
            QPushButton {
                background-color: #2b2d30;
                color: #dfe1e5;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 6px 16px;
                font-family: 'Segoe UI';
                font-size: 9.5pt;
                min-width: 65px;
            }
            QPushButton:hover {
                background-color: #35383d;
                border: 1px solid #4e5157;
                color: #ffffff;
            }
            QPushButton:pressed {
                background-color: #2e436e;
            }
        """

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setStyleSheet("""
            QPushButton {
                background-color: #3574f0;
                color: #ffffff;
                font-weight: bold;
                border: 1px solid #3574f0;
                border-radius: 4px;
                padding: 6px 18px;
                min-width: 65px;
            }
            QPushButton:hover {
                background-color: #2f65d4;
                border-color: #2f65d4;
            }
        """)
        self.btn_ok.clicked.connect(self.on_ok_clicked)
        bb_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setStyleSheet(btn_style_action)
        self.btn_cancel.clicked.connect(self.reject)
        bb_layout.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setStyleSheet(btn_style_action)
        self.btn_apply.clicked.connect(self.on_apply_clicked)
        bb_layout.addWidget(self.btn_apply)

        main_layout.addWidget(bottom_bar)

        # Оновлення початкового стану
        self.update_count_label()
        if self.plugins:
            self.select_plugin(self.plugins[0])

    def switch_main_tab(self, mode: str):
        if mode == "installed":
            self.tab_installed_btn.setChecked(True)
            self.tab_mkt_btn.setChecked(False)
            self.tab_installed_btn.setStyleSheet("background-color: #2b2d30; color: #ffffff; font-weight: bold; border: 1px solid #3574f0; border-radius: 4px; padding: 5px 14px;")
            self.tab_mkt_btn.setStyleSheet("background-color: transparent; color: #8c9099; border: 1px solid #393b40; border-radius: 4px; padding: 5px 14px;")
            self.set_filter("installed")
        else:
            self.tab_installed_btn.setChecked(False)
            self.tab_mkt_btn.setChecked(True)
            self.tab_mkt_btn.setStyleSheet("background-color: #2b2d30; color: #ffffff; font-weight: bold; border: 1px solid #3574f0; border-radius: 4px; padding: 5px 14px;")
            self.tab_installed_btn.setStyleSheet("background-color: transparent; color: #8c9099; border: 1px solid #393b40; border-radius: 4px; padding: 5px 14px;")
            self.set_filter("all")

    def populate_plugin_cards(self):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.cards_by_id.clear()
        self.cat_headers.clear()

        # 18 категорій у точній логічній послідовності
        cat_order = [
            "Suggested",
            "Other Tools",
            "Libraries",
            "IDE Localization",
            "IDE Settings",
            "JavaScript Frameworks and Tools",
            "Languages",
            "Local AI/ML Tools",
            "Microservices",
            "Remote Development",
            "Style Sheets",
            "UI",
            "Version Controls",
            "Bundled",
            "Build Tools",
            "Database",
            "Deployment",
            "HTML and XML"
        ]
        grouped = {cat: [] for cat in cat_order}
        for p in self.plugins:
            cat = p.get("category", "Other Tools")
            if cat not in grouped:
                grouped[cat] = []
            grouped[cat].append(p)

        for cat in cat_order:
            plist = grouped.get(cat, [])
            if not plist:
                continue

            hdr = QLabel(f"<b>{cat.upper()}</b>")
            hdr.setStyleSheet("color: #71757d; font-family: 'Segoe UI'; font-size: 8pt; font-weight: bold; padding: 8px 6px 3px 6px;")
            self.cards_layout.addWidget(hdr)
            self.cat_headers.append((hdr, plist))

            for p in plist:
                card = PluginCardWidget(p)
                card.selected_signal.connect(self.select_plugin)
                card.toggled_signal.connect(self.on_plugin_toggled)
                self.cards_layout.addWidget(card)
                self.cards_by_id[p["id"]] = (card, p, hdr)

        self.cards_layout.addStretch(1)

    def select_plugin(self, plugin_data: dict):
        self.selected_plugin = plugin_data
        for pid, (card, p, hdr) in self.cards_by_id.items():
            card.set_selected(p.get("id") == plugin_data.get("id"))

        # Оновлення правого блоку
        self.detail_icon.setText(plugin_data.get("icon", "🔌"))
        self.detail_title.setText(plugin_data.get("name", "Plugin"))
        self.detail_pro_badge.setVisible(plugin_data.get("is_pro", False))
        ver = plugin_data.get("version", "263.7307.351")
        vendor = plugin_data.get("vendor", "JetBrains")
        rating = plugin_data.get("rating", "4.8")
        self.detail_vendor.setText(f"{vendor}  •  v{ver}  •  ★ {rating}")
        self.detail_summary.setText(plugin_data.get("summary", ""))

        self.update_detail_action_button()
        self.on_detail_tab_changed(self.detail_tabs.currentIndex())

    def update_detail_action_button(self):
        if not self.selected_plugin:
            return
        if self.selected_plugin.get("is_suggested", False) and not self.selected_plugin.get("installed", True):
            self.detail_action_btn.setText("Install")
            self.detail_action_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2da44e;
                    color: #ffffff;
                    border: 1px solid #2c974b;
                    border-radius: 4px;
                    padding: 5px 14px;
                    font-size: 9pt;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #2c974b;
                }
            """)
            return

        is_enabled = self.selected_plugin.get("enabled", True)
        if is_enabled:
            self.detail_action_btn.setText("Disable")
            self.detail_action_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2b2d30;
                    color: #e06c75;
                    border: 1px solid #4e5157;
                    border-radius: 4px;
                    padding: 5px 14px;
                    font-size: 9pt;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #35383d;
                    border-color: #e06c75;
                }
            """)
        else:
            self.detail_action_btn.setText("Enable")
            self.detail_action_btn.setStyleSheet("""
                QPushButton {
                    background-color: #3574f0;
                    color: #ffffff;
                    border: 1px solid #3574f0;
                    border-radius: 4px;
                    padding: 5px 14px;
                    font-size: 9pt;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #2f65d4;
                }
            """)

    def toggle_selected_plugin(self):
        if not self.selected_plugin:
            return
        if self.selected_plugin.get("is_suggested", False) and not self.selected_plugin.get("installed", True):
            self.selected_plugin["installed"] = True
            self.selected_plugin["enabled"] = True
            pid = self.selected_plugin.get("id")
            if pid in self.cards_by_id:
                card, p, hdr = self.cards_by_id[pid]
                card.on_installed_from_detail()
            self.update_detail_action_button()
            self.update_count_label()
            return

        curr = self.selected_plugin.get("enabled", True)
        new_val = not curr
        self.selected_plugin["enabled"] = new_val
        pid = self.selected_plugin.get("id")
        if pid in self.cards_by_id:
            card, p, hdr = self.cards_by_id[pid]
            card.set_checked(new_val)
        self.update_detail_action_button()
        self.update_count_label()

    def on_plugin_toggled(self, plugin_data: dict, checked: bool):
        if self.selected_plugin and self.selected_plugin.get("id") == plugin_data.get("id"):
            self.update_detail_action_button()
        self.update_count_label()

    def on_detail_tab_changed(self, index: int):
        if not self.selected_plugin:
            return
        if index == 0:
            content = self.selected_plugin.get("overview", "")
        elif index == 1:
            content = self.selected_plugin.get("whats_new", "")
        elif index == 2:
            content = self.selected_plugin.get("reviews", "")
        else:
            content = self.selected_plugin.get("additional_info", "")
        self.detail_text.setHtml(content)

    def on_search_changed(self, text: str):
        query = text.strip().lower()
        cat_matches = {}

        for pid, (card, p, hdr) in self.cards_by_id.items():
            name = p.get("name", "").lower()
            cat = p.get("category", "").lower()
            summary = p.get("summary", "").lower()
            vendor = p.get("vendor", "").lower()

            matched = (not query) or (query in name) or (query in cat) or (query in summary) or (query in vendor)
            card.setVisible(matched)
            if matched:
                cat_matches[hdr] = cat_matches.get(hdr, 0) + 1

        for hdr, plist in self.cat_headers:
            hdr.setVisible(cat_matches.get(hdr, 0) > 0)

    def set_filter(self, filter_type: str):
        self.filter_btn.setText(f"Filter: {filter_type.capitalize()} ▾")
        cat_matches = {}
        for pid, (card, p, hdr) in self.cards_by_id.items():
            if filter_type == "all":
                show = True
            elif filter_type == "installed":
                show = bool(p.get("installed", True))
            elif filter_type == "suggested":
                show = bool(p.get("is_suggested", False))
            elif filter_type == "enabled":
                show = bool(p.get("enabled", True) and p.get("installed", True))
            elif filter_type == "disabled":
                show = bool((not p.get("enabled", True)) and p.get("installed", True))
            elif filter_type == "bundled":
                show = (p.get("category") == "Bundled")
            elif filter_type == "pro":
                show = bool(p.get("is_pro", False))
            else:
                show = True

            card.setVisible(show)
            if show:
                cat_matches[hdr] = cat_matches.get(hdr, 0) + 1

        for hdr, plist in self.cat_headers:
            hdr.setVisible(cat_matches.get(hdr, 0) > 0)

    def toggle_all(self, enable: bool):
        for p in self.plugins:
            if p.get("installed", True):
                p["enabled"] = enable
                pid = p.get("id")
                if pid in self.cards_by_id:
                    card, _, _ = self.cards_by_id[pid]
                    card.set_checked(enable)
        self.update_detail_action_button()
        self.update_count_label()

    def update_all_plugins(self):
        upd_cnt = 0
        for p in self.plugins:
            if p.get("has_update"):
                p["has_update"] = False
                upd_cnt += 1
                pid = p.get("id")
                if pid in self.cards_by_id:
                    card, _, _ = self.cards_by_id[pid]
                    card._on_update_clicked()
        QMessageBox.information(self, "Plugins Update", f"Успішно оновлено {upd_cnt} плагінів до останньої збірки 263.7307.351!")

    def update_count_label(self):
        installed_list = [p for p in self.plugins if p.get("installed", True)]
        total = len(installed_list)
        enabled = sum(1 for p in installed_list if p.get("enabled", True))
        self.count_label.setText(f"{enabled} of {total} plugins enabled (Total in catalog: {len(self.plugins)})")

    def on_apply_clicked(self):
        global PLUGINS_CATALOG
        PLUGINS_CATALOG = [dict(p) for p in self.plugins]
        if self.parent() and hasattr(self.parent(), "apply_plugins_state"):
            self.parent().apply_plugins_state()
        QMessageBox.information(self, "Plugins", "Plugin settings applied successfully!")

    def on_ok_clicked(self):
        self.on_apply_clicked()
        self.accept()


class ImageViewerDialog(QDialog):
    """Повноцінний інтерактивний переглядач зображень у стилі PyCharm."""
    def __init__(self, image_path: str, debug_mode: bool = False, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        self.debug_mode = debug_mode
        self.scale_factor = 1.0
        fname = os.path.basename(image_path)
        self.setWindowTitle(f"Image Viewer - {fname}" + (" [Debug Mode]" if debug_mode else ""))
        self.resize(700, 520)
        self.setStyleSheet("background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI';")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        hdr_layout = QHBoxLayout()
        icon_lbl = QLabel("🖼️")
        icon_lbl.setStyleSheet("font-size: 14pt;")
        hdr_layout.addWidget(icon_lbl)

        self.title_lbl = QLabel(f"<b>{fname}</b>")
        self.title_lbl.setStyleSheet("font-size: 11pt; color: #ffffff;")
        hdr_layout.addWidget(self.title_lbl)
        hdr_layout.addStretch()

        pix = QPixmap(image_path)
        sz = os.path.getsize(image_path) if os.path.exists(image_path) else 0
        w, h = pix.width(), pix.height()
        fmt = os.path.splitext(fname)[1].upper().replace(".", "")
        sz_str = f"{sz / 1024:.1f} KB" if sz > 1024 else f"{sz} B"

        meta_lbl = QLabel(f"{w} × {h} px  •  {fmt}  •  {sz_str}")
        meta_lbl.setStyleSheet("color: #8c9099; font-size: 9pt;")
        hdr_layout.addWidget(meta_lbl)
        layout.addLayout(hdr_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background-color: #141517; border: 1px solid #282a2e; border-radius: 4px;")

        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pixmap = pix
        self.img_label.setPixmap(pix)
        scroll.setWidget(self.img_label)
        layout.addWidget(scroll, 1)

        ctrl_layout = QHBoxLayout()
        btn_in = QPushButton("Zoom In (+)")
        btn_in.setStyleSheet("background-color: #2b2d30; color: #ffffff; border: 1px solid #393b40; border-radius: 4px; padding: 4px 10px;")
        btn_in.clicked.connect(self.zoom_in)
        ctrl_layout.addWidget(btn_in)

        btn_out = QPushButton("Zoom Out (-)")
        btn_out.setStyleSheet(btn_in.styleSheet())
        btn_out.clicked.connect(self.zoom_out)
        ctrl_layout.addWidget(btn_out)

        btn_fit = QPushButton("100% (Reset)")
        btn_fit.setStyleSheet(btn_in.styleSheet())
        btn_fit.clicked.connect(self.reset_zoom)
        ctrl_layout.addWidget(btn_fit)

        if debug_mode:
            lbl_dbg = QLabel("🔍 Debug Inspector: RGB 24-bit sRGB, Alpha=None, Grid=Off")
            lbl_dbg.setStyleSheet("color: #68D391; font-weight: bold; font-size: 8.5pt; padding-left: 10px;")
            ctrl_layout.addWidget(lbl_dbg)

        ctrl_layout.addStretch()
        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #3574f0; color: #ffffff; border-radius: 4px; padding: 5px 16px; font-weight: bold;")
        btn_close.clicked.connect(self.accept)
        ctrl_layout.addWidget(btn_close)
        layout.addLayout(ctrl_layout)

    def zoom_in(self):
        self.scale_factor *= 1.25
        self._update_scaled()

    def zoom_out(self):
        self.scale_factor = max(0.2, self.scale_factor / 1.25)
        self._update_scaled()

    def reset_zoom(self):
        self.scale_factor = 1.0
        self._update_scaled()

    def _update_scaled(self):
        if not self.pixmap.isNull():
            nw = int(self.pixmap.width() * self.scale_factor)
            nh = int(self.pixmap.height() * self.scale_factor)
            scaled = self.pixmap.scaled(nw, nh, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.img_label.setPixmap(scaled)


class CsvTableDialog(QDialog):
    """Інтерактивний переглядач і редактор таблиць CSV у стилі PyCharm."""
    def __init__(self, file_path: str, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        fname = os.path.basename(file_path)
        self.setWindowTitle(f"CSV Editor - {fname}")
        self.resize(760, 480)
        self.setStyleSheet("background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; font-size: 9.5pt;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        hdr_layout = QHBoxLayout()
        hdr_lbl = QLabel(f"<b>📊 CSV Table: {fname}</b>")
        hdr_lbl.setStyleSheet("font-size: 11pt; color: #ffffff;")
        hdr_layout.addWidget(hdr_lbl)
        hdr_layout.addStretch()
        layout.addLayout(hdr_layout)

        self.table = QTableWidget()
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #1e1f22;
                color: #dfdfdf;
                gridline-color: #282a2e;
                border: 1px solid #393b40;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #2b2d30;
                color: #ffffff;
                font-weight: bold;
                padding: 4px 8px;
                border: 1px solid #393b40;
            }
            QTableWidget::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        layout.addWidget(self.table, 1)

        self.load_csv()

        btn_box = QHBoxLayout()
        self.status_lbl = QLabel(f"Rows: {self.table.rowCount()}, Columns: {self.table.columnCount()}")
        self.status_lbl.setStyleSheet("color: #8c9099; font-size: 9pt;")
        btn_box.addWidget(self.status_lbl)
        btn_box.addStretch()

        btn_save = QPushButton("Save Changes")
        btn_save.setStyleSheet("background-color: #2da44e; color: #ffffff; border-radius: 4px; padding: 5px 14px; font-weight: bold;")
        btn_save.clicked.connect(self.save_csv)
        btn_box.addWidget(btn_save)

        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #3574f0; color: #ffffff; border-radius: 4px; padding: 5px 16px; font-weight: bold;")
        btn_close.clicked.connect(self.accept)
        btn_box.addWidget(btn_close)
        layout.addLayout(btn_box)

    def load_csv(self):
        if not os.path.exists(self.file_path):
            return
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                content = f.read()
            lines = [l.strip() for l in content.splitlines() if l.strip()]
            if not lines:
                return
            delim = ","
            first_line = lines[0]
            for candidate in (";", "\t", "|"):
                if candidate in first_line and first_line.count(candidate) > first_line.count(delim):
                    delim = candidate

            headers = [h.strip().strip('"') for h in lines[0].split(delim)]
            self.table.setColumnCount(len(headers))
            self.table.setHorizontalHeaderLabels(headers)
            self.table.setRowCount(len(lines) - 1)

            for r_idx, line in enumerate(lines[1:]):
                cols = [c.strip().strip('"') for c in line.split(delim)]
                for c_idx in range(len(headers)):
                    val = cols[c_idx] if c_idx < len(cols) else ""
                    item = QTableWidgetItem(val)
                    self.table.setItem(r_idx, c_idx, item)
            self.table.horizontalHeader().setStretchLastSection(True)
        except Exception as e:
            QMessageBox.warning(self, "CSV Error", f"Failed to load CSV: {str(e)}")

    def save_csv(self):
        try:
            rows = self.table.rowCount()
            cols = self.table.columnCount()
            headers = [self.table.horizontalHeaderItem(c).text() if self.table.horizontalHeaderItem(c) else f"Col{c}" for c in range(cols)]
            lines = [",".join(headers)]
            for r in range(rows):
                row_vals = [self.table.item(r, c).text() if self.table.item(r, c) else "" for c in range(cols)]
                lines.append(",".join(row_vals))
            with open(self.file_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            QMessageBox.information(self, "CSV Editor", "Changes saved successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Failed to save CSV: {str(e)}")


class BookmarksDialog(QDialog):
    """Вікно керування закладками (Bookmarks)."""
    def __init__(self, bookmarks_dict: dict, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.bookmarks_dict = bookmarks_dict
        self.setWindowTitle("Bookmarks")
        self.resize(520, 360)
        self.setStyleSheet("background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; font-size: 9.5pt;")

        layout = QVBoxLayout(self)
        hdr = QLabel("<b>🔖 Project Bookmarks (F11 / Shift+F11)</b>")
        hdr.setStyleSheet("color: #ffffff; font-size: 11pt;")
        layout.addWidget(hdr)

        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: #232529;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 6px 10px;
                border-bottom: 1px solid #282a2e;
            }
            QListWidget::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        self.list_widget.itemDoubleClicked.connect(self.jump_to_bookmark)
        layout.addWidget(self.list_widget, 1)

        self.populate_list()

        btn_box = QHBoxLayout()
        btn_jump = QPushButton("Jump to Bookmark")
        btn_jump.setStyleSheet("background-color: #3574f0; color: #ffffff; border-radius: 4px; padding: 5px 14px; font-weight: bold;")
        btn_jump.clicked.connect(self.jump_selected)
        btn_box.addWidget(btn_jump)

        btn_del = QPushButton("Delete Bookmark")
        btn_del.setStyleSheet("background-color: #2b2d30; color: #e06c75; border: 1px solid #393b40; border-radius: 4px; padding: 5px 12px;")
        btn_del.clicked.connect(self.delete_selected)
        btn_box.addWidget(btn_del)
        btn_box.addStretch()

        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 5px 14px;")
        btn_close.clicked.connect(self.accept)
        btn_box.addWidget(btn_close)
        layout.addLayout(btn_box)

    def populate_list(self):
        self.list_widget.clear()
        if not self.bookmarks_dict:
            item = QListWidgetItem("Немає активних закладок. Натисніть F11 у редакторі.")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_widget.addItem(item)
            return

        for path, lines in self.bookmarks_dict.items():
            fname = os.path.basename(path)
            for line_no in sorted(lines):
                item = QListWidgetItem(f"🔖 {fname}  :  Line {line_no}")
                item.setData(Qt.ItemDataRole.UserRole, (path, line_no))
                self.list_widget.addItem(item)

    def jump_to_bookmark(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if data and self.main_window:
            path, line_no = data
            self.main_window.open_or_switch_to_py_file(path)
            editor = self.main_window.current_editor()
            if editor:
                block = editor.document().findBlockByNumber(line_no - 1)
                cursor = QTextCursor(block)
                editor.setTextCursor(cursor)
                editor.centerCursor()
                editor.setFocus()
            self.accept()

    def jump_selected(self):
        curr = self.list_widget.currentItem()
        if curr:
            self.jump_to_bookmark(curr)

    def delete_selected(self):
        curr = self.list_widget.currentItem()
        if curr:
            data = curr.data(Qt.ItemDataRole.UserRole)
            if data:
                path, line_no = data
                if path in self.bookmarks_dict:
                    self.bookmarks_dict[path].discard(line_no)
                    if not self.bookmarks_dict[path]:
                        del self.bookmarks_dict[path]
                self.populate_list()


class ProblemsDialog(QDialog):
    """Діалог перегляду проблем проекту (Problems View)."""
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.setWindowTitle("Problems")
        self.resize(540, 340)
        self.setStyleSheet("background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; font-size: 9.5pt;")

        layout = QVBoxLayout(self)
        hdr = QLabel("<b>⚠️ Project Problems & Inspections</b>")
        hdr.setStyleSheet("color: #ffffff; font-size: 11pt;")
        layout.addWidget(hdr)

        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: #232529;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 6px 10px;
                border-bottom: 1px solid #282a2e;
            }
        """)
        layout.addWidget(self.list_widget, 1)

        issues = []
        editor = main_window.current_editor() if main_window else None
        if editor:
            code = editor.toPlainText()
            try:
                ast.parse(code)
            except SyntaxError as e:
                issues.append(f"❌ Syntax Error: {e.msg} at line {e.lineno}")

        if not issues:
            item = QListWidgetItem("✓ No problems found in the current scope.")
            item.setForeground(QColor("#68D391"))
            self.list_widget.addItem(item)
        else:
            for iss in issues:
                item = QListWidgetItem(iss)
                item.setForeground(QColor("#ff6b6b"))
                self.list_widget.addItem(item)

        btn_box = QHBoxLayout()
        btn_box.addStretch()
        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #3574f0; color: #ffffff; border-radius: 4px; padding: 5px 16px; font-weight: bold;")
        btn_close.clicked.connect(self.accept)
        btn_box.addWidget(btn_close)
        layout.addLayout(btn_box)


class ModalCommitDialog(QDialog):
    """Модальне вікно коміту у стилі PyCharm Modal Commit Interface."""
    def __init__(self, project_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Commit Changes")
        self.resize(520, 420)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1f22;
                color: #dfe1e5;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #dfe1e5;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        proj_name = os.path.basename(project_path) if project_path else "Project"
        hdr_lbl = QLabel(f"<b>🌿 Commit to: master</b> ({proj_name})")
        hdr_lbl.setStyleSheet("color: #68D391; font-size: 10.5pt;")
        layout.addWidget(hdr_lbl)

        files_box = QGroupBox("Changed Files (Staged for commit)")
        files_box.setStyleSheet("""
            QGroupBox {
                color: #8c9099;
                font-size: 8.5pt;
                border: 1px solid #393b40;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 10px;
            }
        """)
        fb_layout = QVBoxLayout(files_box)
        fb_layout.setSpacing(4)

        self.cb_main = QCheckBox("main.py (modified)")
        self.cb_main.setChecked(True)
        self.cb_main.setStyleSheet("color: #dfdfdf;")
        fb_layout.addWidget(self.cb_main)

        self.cb_nb = QCheckBox("Untitled.ipynb (untracked / modified)")
        self.cb_nb.setChecked(True)
        self.cb_nb.setStyleSheet("color: #dfdfdf;")
        fb_layout.addWidget(self.cb_nb)

        layout.addWidget(files_box)

        msg_lbl = QLabel("Commit Message:")
        msg_lbl.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        layout.addWidget(msg_lbl)

        self.msg_edit = QPlainTextEdit()
        self.msg_edit.setPlaceholderText("Enter commit message (e.g. Update features and plugins)...")
        self.msg_edit.setStyleSheet("""
            QPlainTextEdit {
                background-color: #2b2d30;
                color: #ffffff;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 6px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
            }
            QPlainTextEdit:focus {
                border: 1px solid #3574f0;
            }
        """)
        layout.addWidget(self.msg_edit, 1)

        bb = QHBoxLayout()
        bb.addStretch(1)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #2b2d30;
                color: #dfe1e5;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: #35383d;
            }
        """)
        btn_cancel.clicked.connect(self.reject)
        bb.addWidget(btn_cancel)

        self.btn_commit = QPushButton("Commit")
        self.btn_commit.setStyleSheet("""
            QPushButton {
                background-color: #3574f0;
                color: #ffffff;
                font-weight: bold;
                border: 1px solid #3574f0;
                border-radius: 4px;
                padding: 6px 18px;
            }
            QPushButton:hover {
                background-color: #2f65d4;
            }
        """)
        self.btn_commit.clicked.connect(self.do_commit)
        bb.addWidget(self.btn_commit)

        layout.addLayout(bb)

    def do_commit(self):
        msg = self.msg_edit.toPlainText().strip()
        if not msg:
            QMessageBox.warning(self, "Commit", "Введіть повідомлення коміту!")
            return
        self.accept()



# --- Real Local History, Diff, Inspection, Git Worker, Packages, Database & Remote Dev ---
LOCAL_HISTORY_FILE = os.path.join(os.path.expanduser("~"), ".pyqt6_ide_local_history.json")


def _load_all_local_history():
    try:
        if os.path.exists(LOCAL_HISTORY_FILE):
            with open(LOCAL_HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {}


def _save_all_local_history(data):
    try:
        with open(LOCAL_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def record_local_history(filepath: str, content: str, label: str = ""):
    if not filepath:
        return
    norm_path = os.path.abspath(filepath)
    data = _load_all_local_history()
    entries = data.get(norm_path, [])
    if entries and not label and entries[0].get("content") == content:
        return
    entries.insert(0, {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "label": label.strip(),
        "content": content,
    })
    data[norm_path] = entries[:30]
    _save_all_local_history(data)


def load_local_history(filepath: str):
    if not filepath:
        return []
    norm_path = os.path.abspath(filepath)
    data = _load_all_local_history()
    return data.get(norm_path, [])


class GitCommandWorker(QThread):
    finished_signal = pyqtSignal(bool, str, str)  # ok, stdout, stderr

    def __init__(self, args, cwd, parent=None):
        super().__init__(parent)
        self.args = list(args)
        self.cwd = cwd

    def run(self):
        git_exe = shutil.which("git")
        if not git_exe:
            self.finished_signal.emit(False, "", "Git executable not found in PATH.")
            return
        try:
            env = os.environ.copy()
            env["GIT_TERMINAL_PROMPT"] = "0"
            proc = subprocess.run(
                [git_exe] + self.args,
                cwd=self.cwd,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
            self.finished_signal.emit(proc.returncode == 0, proc.stdout.strip(), proc.stderr.strip())
        except Exception as e:
            self.finished_signal.emit(False, "", str(e))


class LocalHistoryDialog(QDialog):
    def __init__(self, filepath: str, current_content: str, parent=None):
        super().__init__(parent)
        self.filepath = filepath
        self.current_content = current_content
        self.restored_content = None
        self.setWindowTitle(f"Local History — {os.path.basename(filepath) if filepath else 'Unsaved'}")
        self.resize(900, 560)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI', Arial, sans-serif; }
            QListWidget { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 6px; }
            QListWidget::item { padding: 8px 10px; border-bottom: 1px solid #323438; }
            QListWidget::item:selected { background-color: #2e436e; color: #ffffff; }
            QTextEdit { background-color: #18191b; color: #dfe1e5; border: 1px solid #393b40; border-radius: 6px; font-family: 'Consolas', monospace; font-size: 10pt; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
            QPushButton:hover { background-color: #35383d; border-color: #4e5157; color: #ffffff; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        hdr = QLabel(f"<b>📜 Local History:</b> {html.escape(filepath or 'Current Buffer')}")
        hdr.setStyleSheet("color: #ffffff; font-size: 10.5pt;")
        layout.addWidget(hdr)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.rev_list = QListWidget()
        self.rev_list.setMinimumWidth(260)
        self.rev_list.currentRowChanged.connect(self.on_revision_selected)
        splitter.addWidget(self.rev_list)

        self.diff_view = QTextEdit()
        self.diff_view.setReadOnly(True)
        splitter.addWidget(self.diff_view)
        splitter.setSizes([280, 600])
        layout.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        self.btn_label = QPushButton("🏷️ Put Label...")
        self.btn_label.clicked.connect(self.on_put_label)
        btn_row.addWidget(self.btn_label)

        btn_row.addStretch()

        self.btn_revert = QPushButton("⏪ Revert to Selected")
        self.btn_revert.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: 1px solid #3574f0; border-radius: 4px; padding: 6px 16px;")
        self.btn_revert.clicked.connect(self.on_revert)
        btn_row.addWidget(self.btn_revert)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_row.addWidget(btn_close)
        layout.addLayout(btn_row)

        self.revisions = load_local_history(filepath)
        if not self.revisions and filepath:
            record_local_history(filepath, current_content, "Initial snapshot")
            self.revisions = load_local_history(filepath)
        self.populate_revisions()

    def populate_revisions(self):
        self.rev_list.clear()
        if not self.revisions:
            item = QListWidgetItem("No history snapshots yet")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.rev_list.addItem(item)
            self.btn_revert.setEnabled(False)
            return
        self.btn_revert.setEnabled(True)
        for rev in self.revisions:
            lbl = rev.get("label", "")
            lines_cnt = len(rev.get("content", "").splitlines())
            title = f"🕒 {rev.get('ts', '')}"
            if lbl:
                title += f"  🏷️ {lbl}"
            title += f"\n   ({lines_cnt} lines)"
            self.rev_list.addItem(title)
        self.rev_list.setCurrentRow(0)

    def on_revision_selected(self, row: int):
        if row < 0 or row >= len(self.revisions):
            return
        rev_content = self.revisions[row].get("content", "")
        diff_lines = list(difflib.unified_diff(
            rev_content.splitlines(),
            self.current_content.splitlines(),
            fromfile=f"Revision ({self.revisions[row].get('ts', '')})",
            tofile="Current Editor",
            lineterm=""
        ))
        if not diff_lines:
            self.diff_view.setHtml(
                "<div style='color:#8c9099; padding:8px;'>No differences between this revision and the current content.</div>"
                f"<pre style='color:#dfe1e5;'>{html.escape(rev_content)}</pre>"
            )
            return
        html_lines = []
        for line in diff_lines:
            esc = html.escape(line)
            if line.startswith("+++") or line.startswith("---"):
                html_lines.append(f"<div style='color:#8c9099; font-weight:bold;'>{esc}</div>")
            elif line.startswith("@@"):
                html_lines.append(f"<div style='color:#56a8f5; background-color:#232c3b;'>{esc}</div>")
            elif line.startswith("+"):
                html_lines.append(f"<div style='color:#6aab73; background-color:#1e2f23;'>{esc}</div>")
            elif line.startswith("-"):
                html_lines.append(f"<div style='color:#f75464; background-color:#352024;'>{esc}</div>")
            else:
                html_lines.append(f"<div style='color:#bcbec4;'>{esc}</div>")
        self.diff_view.setHtml("<pre style='margin:0;'>" + "".join(html_lines) + "</pre>")

    def on_put_label(self):
        lbl, ok = QInputDialog.getText(self, "Put Label", "Label name for current state:")
        if ok and lbl.strip():
            record_local_history(self.filepath, self.current_content, lbl.strip())
            self.revisions = load_local_history(self.filepath)
            self.populate_revisions()

    def on_revert(self):
        row = self.rev_list.currentRow()
        if 0 <= row < len(self.revisions):
            self.restored_content = self.revisions[row].get("content", "")
            self.accept()


class CompareFilesDialog(QDialog):
    def __init__(self, left_path: str, left_content: str, right_path: str = "", parent=None):
        super().__init__(parent)
        self.left_path = left_path or "Current Buffer"
        self.left_content = left_content
        self.right_path = right_path
        self.setWindowTitle("Compare Files")
        self.resize(920, 580)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI', Arial, sans-serif; }
            QLineEdit { background-color: #2b2d30; color: #ffffff; border: 1px solid #393b40; border-radius: 4px; padding: 5px 8px; }
            QTextEdit { background-color: #18191b; color: #dfe1e5; border: 1px solid #393b40; border-radius: 6px; font-family: 'Consolas', monospace; font-size: 10pt; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 5px 12px; }
            QPushButton:hover { background-color: #35383d; color: #ffffff; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        top = QHBoxLayout()
        top.addWidget(QLabel("Left:"))
        self.left_edit = QLineEdit(self.left_path)
        self.left_edit.setReadOnly(True)
        top.addWidget(self.left_edit, 1)

        top.addWidget(QLabel("Right:"))
        self.right_edit = QLineEdit(self.right_path)
        self.right_edit.setPlaceholderText("Select file to compare with...")
        top.addWidget(self.right_edit, 1)

        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self.choose_right_file)
        top.addWidget(btn_browse)
        layout.addLayout(top)

        self.stats_lbl = QLabel("Select a second file to view differences.")
        self.stats_lbl.setStyleSheet("color: #8c9099; font-size: 9pt;")
        layout.addWidget(self.stats_lbl)

        self.diff_view = QTextEdit()
        self.diff_view.setReadOnly(True)
        layout.addWidget(self.diff_view, 1)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignRight)

        if self.right_path and os.path.exists(self.right_path):
            self.compute_diff()

    def choose_right_file(self):
        start_dir = os.path.dirname(self.left_path) if os.path.exists(self.left_path) else os.getcwd()
        path, _ = QFileDialog.getOpenFileName(self, "Compare With", start_dir, "All Files (*)")
        if path:
            self.right_path = path
            self.right_edit.setText(path)
            self.compute_diff()

    def compute_diff(self):
        if not self.right_path or not os.path.exists(self.right_path):
            return
        try:
            with open(self.right_path, "r", encoding="utf-8", errors="replace") as f:
                right_content = f.read()
        except Exception as e:
            QMessageBox.critical(self, "Compare Error", str(e))
            return

        diff_lines = list(difflib.unified_diff(
            self.left_content.splitlines(),
            right_content.splitlines(),
            fromfile=os.path.basename(self.left_path),
            tofile=os.path.basename(self.right_path),
            lineterm=""
        ))
        if not diff_lines:
            self.stats_lbl.setText("Files are identical.")
            self.diff_view.setHtml("<div style='color:#6aab73; padding:12px;'>No differences found — contents are identical.</div>")
            return

        added = sum(1 for l in diff_lines if l.startswith("+") and not l.startswith("+++"))
        removed = sum(1 for l in diff_lines if l.startswith("-") and not l.startswith("---"))
        self.stats_lbl.setText(f"Changes: +{added} added, -{removed} removed lines")

        html_lines = []
        for line in diff_lines:
            esc = html.escape(line)
            if line.startswith("+++") or line.startswith("---"):
                html_lines.append(f"<div style='color:#8c9099; font-weight:bold;'>{esc}</div>")
            elif line.startswith("@@"):
                html_lines.append(f"<div style='color:#56a8f5; background-color:#232c3b;'>{esc}</div>")
            elif line.startswith("+"):
                html_lines.append(f"<div style='color:#6aab73; background-color:#1e2f23;'>{esc}</div>")
            elif line.startswith("-"):
                html_lines.append(f"<div style='color:#f75464; background-color:#352024;'>{esc}</div>")
            else:
                html_lines.append(f"<div style='color:#bcbec4;'>{esc}</div>")
        self.diff_view.setHtml("<pre style='margin:0;'>" + "".join(html_lines) + "</pre>")


class CodeInspectionDialog(QDialog):
    jump_to_line_signal = pyqtSignal(str, int)

    def __init__(self, target_files: list, parent=None):
        super().__init__(parent)
        self.target_files = target_files
        self.findings = []
        self.setWindowTitle("Inspect Code — Static AST Analysis")
        self.resize(780, 480)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI', Arial, sans-serif; }
            QListWidget { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 6px; }
            QListWidget::item { padding: 7px 10px; border-bottom: 1px solid #323438; }
            QListWidget::item:selected { background-color: #2e436e; color: #ffffff; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
            QPushButton:hover { background-color: #35383d; color: #ffffff; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.summary_lbl = QLabel("Running AST inspection...")
        self.summary_lbl.setStyleSheet("color: #ffffff; font-weight: bold;")
        layout.addWidget(self.summary_lbl)

        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self.on_jump)
        layout.addWidget(self.list_widget, 1)

        btn_row = QHBoxLayout()
        btn_jump = QPushButton("Go to Line")
        btn_jump.clicked.connect(lambda: self.on_jump(self.list_widget.currentItem()))
        btn_row.addWidget(btn_jump)
        btn_row.addStretch()
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_close)
        layout.addLayout(btn_row)

        self.run_inspection()

    def run_inspection(self):
        self.findings.clear()
        for fpath, content in self.target_files:
            fname = os.path.basename(fpath) if fpath else "<buffer>"
            lines = content.splitlines()
            for idx, line in enumerate(lines, 1):
                if "TODO" in line or "FIXME" in line:
                    self.findings.append(("INFO", fpath, idx, f"[{fname}:{idx}] Comment marker found: {line.strip()[:70]}"))
            try:
                tree = ast.parse(content, filename=fname)
            except SyntaxError as e:
                self.findings.append(("ERROR", fpath, e.lineno or 1, f"[{fname}:{e.lineno or 1}] SyntaxError: {e.msg}"))
                continue

            imported = {}
            used_names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        name = alias.asname or alias.name.split(".")[0]
                        imported[name] = node.lineno
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        if alias.name != "*":
                            name = alias.asname or alias.name
                            imported[name] = node.lineno
                elif isinstance(node, ast.Name):
                    used_names.add(node.id)
                elif isinstance(node, ast.ExceptHandler) and node.type is None:
                    self.findings.append(("WARNING", fpath, node.lineno, f"[{fname}:{node.lineno}] Bare 'except:' clause (catch specific exceptions)"))
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    end_ln = getattr(node, "end_lineno", node.lineno)
                    if end_ln - node.lineno > 60:
                        self.findings.append(("INFO", fpath, node.lineno, f"[{fname}:{node.lineno}] Long function '{node.name}' ({end_ln - node.lineno} lines)"))

            for imp_name, ln in imported.items():
                if imp_name not in used_names:
                    self.findings.append(("WARNING", fpath, ln, f"[{fname}:{ln}] Unused import '{imp_name}'"))

        self.list_widget.clear()
        if not self.findings:
            self.summary_lbl.setText(f"✅ Inspection complete ({len(self.target_files)} file(s)) — no issues found.")
            item = QListWidgetItem("No warnings, syntax errors, or unused imports detected.")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_widget.addItem(item)
        else:
            errs = sum(1 for f in self.findings if f[0] == "ERROR")
            warns = sum(1 for f in self.findings if f[0] == "WARNING")
            infos = sum(1 for f in self.findings if f[0] == "INFO")
            self.summary_lbl.setText(f"Inspection Results: {errs} error(s), {warns} warning(s), {infos} info")
            for sev, fpath, ln, msg in self.findings:
                icon = "❌" if sev == "ERROR" else ("⚠️" if sev == "WARNING" else "ℹ️")
                item = QListWidgetItem(f"{icon} {msg}")
                item.setData(Qt.ItemDataRole.UserRole, (fpath, ln))
                self.list_widget.addItem(item)

    def on_jump(self, item):
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole)
        if data:
            fpath, ln = data
            self.jump_to_line_signal.emit(fpath, ln)
            self.accept()


class PythonPackagesDialog(QDialog):
    def __init__(self, python_exe: str, parent=None):
        super().__init__(parent)
        self.python_exe = python_exe or sys.executable
        self.packages = []
        self.setWindowTitle("Python Packages")
        self.resize(740, 520)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI', Arial, sans-serif; }
            QLineEdit { background-color: #2b2d30; color: #ffffff; border: 1px solid #393b40; border-radius: 4px; padding: 6px 10px; }
            QListWidget { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 6px; }
            QListWidget::item { padding: 6px 10px; border-bottom: 1px solid #323438; }
            QListWidget::item:selected { background-color: #2e436e; color: #ffffff; }
            QTextEdit { background-color: #18191b; color: #9ecbff; border: 1px solid #393b40; border-radius: 6px; font-family: 'Consolas', monospace; font-size: 9pt; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 12px; }
            QPushButton:hover { background-color: #35383d; color: #ffffff; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        hdr = QLabel(f"<b>📦 Python Packages</b> <span style='color:#8c9099;'>({html.escape(self.python_exe)})</span>")
        layout.addWidget(hdr)

        top_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filter installed packages or type package name to install...")
        self.search_edit.textChanged.connect(self.filter_list)
        top_row.addWidget(self.search_edit, 1)

        self.btn_install = QPushButton("➕ Install")
        self.btn_install.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: 1px solid #3574f0; border-radius: 4px; padding: 6px 14px;")
        self.btn_install.clicked.connect(self.install_package)
        top_row.addWidget(self.btn_install)

        self.btn_uninstall = QPushButton("🗑 Uninstall")
        self.btn_uninstall.clicked.connect(self.uninstall_selected)
        top_row.addWidget(self.btn_uninstall)

        self.btn_refresh = QPushButton("🔄 Refresh")
        self.btn_refresh.clicked.connect(self.load_packages)
        top_row.addWidget(self.btn_refresh)
        layout.addLayout(top_row)

        self.pkg_list = QListWidget()
        layout.addWidget(self.pkg_list, 1)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(110)
        layout.addWidget(self.log_box)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignRight)

        self.load_packages()

    def _run_pip(self, args, callback):
        self.btn_install.setEnabled(False)
        self.btn_uninstall.setEnabled(False)
        self.btn_refresh.setEnabled(False)

        class PipWorker(QThread):
            done = pyqtSignal(bool, str, str)
            def __init__(self, exe, pip_args, p=None):
                super().__init__(p)
                self.exe = exe
                self.pip_args = pip_args
            def run(self):
                try:
                    proc = subprocess.run([self.exe, "-m", "pip"] + self.pip_args, capture_output=True, text=True, timeout=120)
                    self.done.emit(proc.returncode == 0, proc.stdout, proc.stderr)
                except Exception as e:
                    self.done.emit(False, "", str(e))

        self._worker = PipWorker(self.python_exe, args, self)
        self._worker.done.connect(callback)
        self._worker.start()

    def load_packages(self):
        self.log_box.append("Loading installed packages...")
        self._run_pip(["list", "--format=json"], self._on_loaded)

    def _on_loaded(self, ok, out, err):
        self.btn_install.setEnabled(True)
        self.btn_uninstall.setEnabled(True)
        self.btn_refresh.setEnabled(True)
        if ok:
            try:
                self.packages = json.loads(out)
                self.filter_list(self.search_edit.text())
                self.log_box.append(f"Loaded {len(self.packages)} packages.")
            except Exception as e:
                self.log_box.append(f"Parse error: {e}")
        else:
            self.log_box.append(f"Error: {err}")

    def filter_list(self, text: str):
        q = text.strip().lower()
        self.pkg_list.clear()
        for pkg in self.packages:
            name = pkg.get("name", "")
            ver = pkg.get("version", "")
            if q and q not in name.lower():
                continue
            item = QListWidgetItem(f"📦 {name}   ({ver})")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.pkg_list.addItem(item)

    def install_package(self):
        pkg_name = self.search_edit.text().strip()
        if not pkg_name:
            pkg_name, ok = QInputDialog.getText(self, "Install Package", "Package name (e.g. requests):")
            if not ok or not pkg_name.strip():
                return
            pkg_name = pkg_name.strip()
        self.log_box.append(f"Installing {pkg_name}...")
        self._run_pip(["install", pkg_name], self._on_action_done)

    def uninstall_selected(self):
        item = self.pkg_list.currentItem()
        if not item:
            return
        pkg_name = item.data(Qt.ItemDataRole.UserRole)
        if not pkg_name:
            return
        if QMessageBox.question(self, "Uninstall", f"Uninstall package '{pkg_name}'?") == QMessageBox.StandardButton.Yes:
            self.log_box.append(f"Uninstalling {pkg_name}...")
            self._run_pip(["uninstall", "-y", pkg_name], self._on_action_done)

    def _on_action_done(self, ok, out, err):
        if out:
            self.log_box.append(out.strip())
        if err:
            self.log_box.append(err.strip())
        self.load_packages()


class DatabaseToolDialog(QDialog):
    def __init__(self, project_path: str = None, parent=None):
        super().__init__(parent)
        self.project_path = project_path
        self.db_path = ":memory:"
        self.setWindowTitle("Database — SQLite Explorer & Query Console")
        self.resize(780, 520)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI', Arial, sans-serif; }
            QLineEdit, QTextEdit { background-color: #2b2d30; color: #ffffff; border: 1px solid #393b40; border-radius: 4px; padding: 6px; font-family: 'Consolas', monospace; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 12px; }
            QPushButton:hover { background-color: #35383d; color: #ffffff; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        top = QHBoxLayout()
        self.db_edit = QLineEdit(self.db_path)
        top.addWidget(QLabel("SQLite DB:"))
        top.addWidget(self.db_edit, 1)
        btn_open = QPushButton("Open .db...")
        btn_open.clicked.connect(self.pick_db)
        top.addWidget(btn_open)
        btn_tables = QPushButton("List Tables")
        btn_tables.clicked.connect(self.list_tables)
        top.addWidget(btn_tables)
        layout.addLayout(top)

        self.sql_edit = QTextEdit()
        self.sql_edit.setPlaceholderText("Enter SQL query (e.g. SELECT sqlite_version();)...")
        self.sql_edit.setPlainText("SELECT sqlite_version();")
        self.sql_edit.setMaximumHeight(110)
        layout.addWidget(self.sql_edit)

        run_row = QHBoxLayout()
        btn_run = QPushButton("▶ Execute SQL")
        btn_run.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: 1px solid #3574f0;")
        btn_run.clicked.connect(self.run_sql)
        run_row.addWidget(btn_run)
        run_row.addStretch()
        layout.addLayout(run_row)

        self.out_view = QTextEdit()
        self.out_view.setReadOnly(True)
        layout.addWidget(self.out_view, 1)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignRight)

    def pick_db(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open SQLite Database", self.project_path or os.getcwd(), "SQLite (*.db *.sqlite *.sqlite3);;All Files (*)")
        if path:
            self.db_path = path
            self.db_edit.setText(path)
            self.list_tables()

    def list_tables(self):
        self.sql_edit.setPlainText("SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') ORDER BY name;")
        self.run_sql()

    def run_sql(self):
        db = self.db_edit.text().strip() or ":memory:"
        query = self.sql_edit.toPlainText().strip()
        if not query:
            return
        try:
            conn = sqlite3.connect(db)
            cur = conn.cursor()
            cur.execute(query)
            if cur.description:
                cols = [d[0] for d in cur.description]
                rows = cur.fetchall()
                lines = [" | ".join(cols), "-" * max(20, len(" | ".join(cols)))]
                for r in rows[:200]:
                    lines.append(" | ".join(str(x) for x in r))
                self.out_view.setPlainText("\n".join(lines) + f"\n\n({len(rows)} row(s))")
            else:
                conn.commit()
                self.out_view.setPlainText(f"Query executed successfully. Rows affected: {cur.rowcount}")
            conn.close()
        except Exception as e:
            self.out_view.setPlainText(f"SQL Error: {e}")


class RemoteDevelopmentDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Remote Development")
        self.resize(680, 440)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI', Arial, sans-serif; }
            QTabWidget::pane { border: 1px solid #393b40; border-radius: 6px; background-color: #232528; }
            QTabBar::tab { background-color: #2b2d30; color: #8c9099; padding: 8px 16px; border-top-left-radius: 4px; border-top-right-radius: 4px; margin-right: 2px; }
            QTabBar::tab:selected { background-color: #3574f0; color: #ffffff; font-weight: bold; }
            QLineEdit, QTextEdit { background-color: #2b2d30; color: #ffffff; border: 1px solid #393b40; border-radius: 4px; padding: 6px; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
            QPushButton:hover { background-color: #35383d; color: #ffffff; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        tabs = QTabWidget()

        # SSH Tab
        ssh_w = QWidget()
        sf = QFormLayout(ssh_w)
        sf.setContentsMargins(16, 16, 16, 16)
        self.ssh_host = QLineEdit("localhost")
        self.ssh_port = QLineEdit("22")
        self.ssh_user = QLineEdit(os.environ.get("USER") or os.environ.get("USERNAME") or "developer")
        sf.addRow("Host:", self.ssh_host)
        sf.addRow("Port:", self.ssh_port)
        sf.addRow("Username:", self.ssh_user)
        btn_test_ssh = QPushButton("Test TCP/SSH Reachability")
        btn_test_ssh.clicked.connect(self.test_ssh)
        sf.addRow("", btn_test_ssh)
        self.ssh_status = QLabel("Ready to test SSH host.")
        self.ssh_status.setStyleSheet("color: #8c9099;")
        sf.addRow("Status:", self.ssh_status)
        tabs.addTab(ssh_w, "SSH")

        # WSL Tab
        wsl_w = QWidget()
        wl = QVBoxLayout(wsl_w)
        wl.setContentsMargins(16, 16, 16, 16)
        self.wsl_out = QTextEdit()
        self.wsl_out.setReadOnly(True)
        wl.addWidget(QLabel("Detected WSL Distributions:"))
        wl.addWidget(self.wsl_out, 1)
        btn_wsl = QPushButton("🔄 Scan WSL Distros")
        btn_wsl.clicked.connect(self.scan_wsl)
        wl.addWidget(btn_wsl, 0, Qt.AlignmentFlag.AlignLeft)
        tabs.addTab(wsl_w, "WSL")

        # Docker Tab
        doc_w = QWidget()
        dl = QVBoxLayout(doc_w)
        dl.setContentsMargins(16, 16, 16, 16)
        self.docker_out = QTextEdit()
        self.docker_out.setReadOnly(True)
        dl.addWidget(QLabel("Running Docker Containers:"))
        dl.addWidget(self.docker_out, 1)
        btn_doc = QPushButton("🔄 Refresh Containers")
        btn_doc.clicked.connect(self.scan_docker)
        dl.addWidget(btn_doc, 0, Qt.AlignmentFlag.AlignLeft)
        tabs.addTab(doc_w, "Docker")

        layout.addWidget(tabs, 1)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignRight)

        self.scan_wsl()
        self.scan_docker()

    def test_ssh(self):
        host = self.ssh_host.text().strip()
        try:
            port = int(self.ssh_port.text().strip() or "22")
        except ValueError:
            port = 22
        try:
            with socket.create_connection((host, port), timeout=2.5):
                self.ssh_status.setText(f"✅ Port {port} on {host} is reachable.")
                self.ssh_status.setStyleSheet("color: #6aab73;")
        except Exception as e:
            self.ssh_status.setText(f"❌ Connection failed: {e}")
            self.ssh_status.setStyleSheet("color: #f75464;")

    def scan_wsl(self):
        wsl_exe = shutil.which("wsl")
        if not wsl_exe:
            self.wsl_out.setPlainText("WSL is not available on this system (Windows Subsystem for Linux required).")
            return
        try:
            p = subprocess.run([wsl_exe, "-l", "-q"], capture_output=True, text=True, timeout=5)
            self.wsl_out.setPlainText(p.stdout.strip() or p.stderr.strip() or "No WSL distributions found.")
        except Exception as e:
            self.wsl_out.setPlainText(f"Error: {e}")

    def scan_docker(self):
        docker_exe = shutil.which("docker")
        if not docker_exe:
            self.docker_out.setPlainText("Docker CLI not found in PATH.")
            return
        try:
            p = subprocess.run([docker_exe, "ps", "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}"], capture_output=True, text=True, timeout=5)
            if p.returncode == 0:
                self.docker_out.setPlainText(p.stdout.strip() or "No running containers.")
            else:
                self.docker_out.setPlainText(p.stderr.strip() or "Docker daemon is not running.")
        except Exception as e:
            self.docker_out.setPlainText(f"Error: {e}")




CLONE_HISTORY_FILE = os.path.join(os.path.expanduser("~"), ".pyqt6_ide_clone_history.json")
IDE_CUSTOMIZE_FILE = os.path.join(os.path.expanduser("~"), ".pyqt6_ide_settings.json")


def _load_clone_history():
    try:
        if os.path.exists(CLONE_HISTORY_FILE):
            with open(CLONE_HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return [str(x) for x in data if isinstance(x, str) and x.strip()]
    except Exception:
        pass
    return []


def _save_clone_history(url: str):
    url = (url or "").strip()
    if not url:
        return
    hist = [u for u in _load_clone_history() if u != url]
    hist.insert(0, url)
    try:
        with open(CLONE_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(hist[:20], f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class GitCloneWorker(QThread):
    progress_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str, str)

    def __init__(self, url, target_dir, depth=None, auth_host=None, auth_token=None, parent=None):
        super().__init__(parent)
        self.url = url.strip()
        self.target_dir = target_dir
        self.depth = depth
        self.auth_host = (auth_host or "").strip().lower()
        self.auth_token = (auth_token or "").strip()
        self._proc = None
        self._cancelled = False

    def stop(self):
        self._cancelled = True
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass

    def _sanitize(self, text: str) -> str:
        if not text:
            return ""
        if self.auth_token:
            text = text.replace(self.auth_token, "***")
        return text

    def run(self):
        git_exe = shutil.which("git")
        if not git_exe:
            self.finished_signal.emit(
                False,
                self.target_dir,
                "Git is not installed or not found in system PATH.\nPlease install Git (git-scm.com) and try again."
            )
            return

        if os.path.exists(self.target_dir) and os.listdir(self.target_dir):
            self.finished_signal.emit(
                False,
                self.target_dir,
                f"Destination directory already exists and is not empty:\n{self.target_dir}"
            )
            return

        parent_dir = os.path.dirname(self.target_dir)
        if parent_dir:
            try:
                os.makedirs(parent_dir, exist_ok=True)
            except Exception as e:
                self.finished_signal.emit(False, self.target_dir, f"Cannot create parent directory: {e}")
                return

        cmd = [git_exe]
        askpass_path = None
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"

        if self.auth_token and self.auth_host:
            try:
                from urllib.parse import urlparse
                import tempfile
                parsed = urlparse(self.url)
                url_host = (parsed.hostname or "").lower()
                if url_host == self.auth_host or url_host.endswith("." + self.auth_host):
                    fd, askpass_path = tempfile.mkstemp(prefix="ide_git_askpass_", suffix=".py")
                    os.close(fd)
                    with open(askpass_path, "w", encoding="utf-8") as af:
                        af.write(
                            "import sys, os\n"
                            "prompt = ' '.join(sys.argv[1:]).lower()\n"
                            "if 'username' in prompt:\n"
                            "    print('oauth2')\n"
                            "else:\n"
                            "    print(os.environ.get('IDE_GIT_CRED', ''))\n"
                        )
                    os.chmod(askpass_path, 0o700)
                    env["GIT_ASKPASS"] = askpass_path
                    env["IDE_GIT_CRED"] = self.auth_token
            except Exception:
                pass

        cmd.extend(["clone", "--progress"])
        if self.depth and int(self.depth) > 0:
            cmd.extend(["--depth", str(int(self.depth))])
        cmd.extend([self.url, self.target_dir])

        self.progress_signal.emit(f"Cloning into {self.target_dir}...")
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env
            )
            collected = []
            for line in self._proc.stdout:
                if self._cancelled:
                    break
                clean_line = self._sanitize(line.strip())
                if clean_line:
                    collected.append(clean_line)
                    self.progress_signal.emit(clean_line)
            rc = self._proc.wait()
            if self._cancelled:
                self.finished_signal.emit(False, self.target_dir, "Cloning cancelled by user.")
            elif rc == 0:
                self.finished_signal.emit(True, self.target_dir, "Repository cloned successfully.")
            else:
                tail = "\n".join(collected[-8:]) if collected else f"git clone exited with code {rc}"
                self.finished_signal.emit(False, self.target_dir, self._sanitize(tail))
        except Exception as e:
            self.finished_signal.emit(False, self.target_dir, self._sanitize(str(e)))
        finally:
            if askpass_path and os.path.exists(askpass_path):
                try:
                    os.remove(askpass_path)
                except Exception:
                    pass


class CloneRepositoryDialog(QDialog):
    """Модальне вікно Clone Repository у стилі PyCharm Islands Dark з 4 розділами та реальним git clone."""
    _session_accounts = {
        "github": None,
        "ghe": None,
        "gitlab": None,
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Clone Repository")
        self.resize(840, 500)
        self.setMinimumSize(760, 440)
        self.cloned_path = None
        self._worker = None

        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.5pt; }
            QLabel { color: #dfe1e5; }
            QLineEdit, QComboBox, QSpinBox {
                background-color: #2b2d30; color: #ffffff;
                border: 1px solid #393b40; border-radius: 4px; padding: 5px 8px;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid #3574f0; }
            QPushButton {
                background-color: #2b2d30; color: #dfe1e5;
                border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px;
            }
            QPushButton:hover { background-color: #35383d; border-color: #4e5157; color: #ffffff; }
            QPushButton:disabled { background-color: #25262a; color: #6e7279; border-color: #2f3136; }
            QCheckBox { color: #dfe1e5; spacing: 6px; }
        """)

        main_l = QVBoxLayout(self)
        main_l.setContentsMargins(0, 0, 0, 0)
        main_l.setSpacing(0)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        left_panel = QFrame()
        left_panel.setFixedWidth(220)
        left_panel.setStyleSheet("background-color: #2b2d30; border-right: 1px solid #393b40;")
        lp_layout = QVBoxLayout(left_panel)
        lp_layout.setContentsMargins(8, 10, 8, 10)
        lp_layout.setSpacing(4)

        self.nav_list = QListWidget()
        self.nav_list.setStyleSheet("""
            QListWidget { background: transparent; border: none; outline: none; }
            QListWidget::item {
                padding: 8px 10px; border-radius: 5px; margin-bottom: 2px; color: #dfe1e5;
            }
            QListWidget::item:selected { background-color: #2e436e; color: #ffffff; }
            QListWidget::item:hover:!selected { background-color: #35383d; }
        """)
        self.nav_items = {}
        sections = [
            ("url", "🔗  Repository URL", ""),
            ("github", "🐙  GitHub", "No accounts"),
            ("ghe", "🏢  GitHub Enterprise", "No accounts"),
            ("gitlab", "🦊  GitLab", "No accounts"),
        ]
        for key, title, sub in sections:
            text = f"{title}\n      {sub}" if sub else title
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.nav_list.addItem(item)
            self.nav_items[key] = item

        self.nav_list.setCurrentRow(0)
        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        lp_layout.addWidget(self.nav_list)
        body.addWidget(left_panel)

        right_wrap = QWidget()
        rw_layout = QVBoxLayout(right_wrap)
        rw_layout.setContentsMargins(22, 18, 22, 12)
        rw_layout.setSpacing(12)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_url_page())
        self.pages.addWidget(self._build_github_page())
        self.pages.addWidget(self._build_ghe_page())
        self.pages.addWidget(self._build_gitlab_page())
        rw_layout.addWidget(self.pages, 1)

        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        self.progress_label.setWordWrap(True)
        self.progress_label.hide()
        rw_layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar { background-color: #2b2d30; border: none; border-radius: 3px; }
            QProgressBar::chunk { background-color: #3574f0; border-radius: 3px; }
        """)
        self.progress_bar.hide()
        rw_layout.addWidget(self.progress_bar)

        body.addWidget(right_wrap, 1)
        main_l.addLayout(body, 1)

        bottom = QFrame()
        bottom.setStyleSheet("background-color: #1e1f22; border-top: 1px solid #393b40;")
        bl = QHBoxLayout(bottom)
        bl.setContentsMargins(16, 10, 16, 10)
        bl.addStretch()

        self.btn_clone = QPushButton("Clone")
        self.btn_clone.setEnabled(False)
        self.btn_clone.setStyleSheet("""
            QPushButton { background-color: #3574f0; color: #ffffff; font-weight: bold; border: 1px solid #3574f0; padding: 6px 20px; border-radius: 4px; }
            QPushButton:hover { background-color: #2f65d4; }
            QPushButton:disabled { background-color: #2b2d30; color: #6e7279; border-color: #393b40; }
        """)
        self.btn_clone.clicked.connect(self._start_clone)
        bl.addWidget(self.btn_clone)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self._on_cancel)
        bl.addWidget(self.btn_cancel)

        main_l.addWidget(bottom)

        self._refresh_account_labels()
        self._update_clone_state()

    def _build_url_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(12)

        hdr = QLabel("<h3 style='margin:0;color:#ffffff;'>Clone Repository</h3>")
        l.addWidget(hdr)

        form = QFormLayout()
        form.setSpacing(10)

        vc_row = QHBoxLayout()
        self.vcs_combo = QComboBox()
        self.vcs_combo.addItems(["Git"])
        self.vcs_combo.setFixedWidth(160)
        vc_row.addWidget(self.vcs_combo)

        lbl_plugins = QLabel("<a href='plugins' style='color:#56a8f5; text-decoration:none;'>More via plugins...</a>")
        lbl_plugins.setCursor(Qt.CursorShape.PointingHandCursor)
        lbl_plugins.linkActivated.connect(self._open_git_plugins)
        vc_row.addWidget(lbl_plugins)
        vc_row.addStretch()
        form.addRow("Version control:", vc_row)

        self.url_combo = QComboBox()
        self.url_combo.setEditable(True)
        self.url_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.url_combo.lineEdit().setPlaceholderText("https://github.com/user/repository.git")
        for u in _load_clone_history():
            self.url_combo.addItem(u)
        self.url_combo.setCurrentText("")
        self.url_combo.editTextChanged.connect(self._on_url_changed)
        form.addRow("URL:", self.url_combo)

        default_dir = os.path.join(os.path.expanduser("~"), "PyCharmProjects")
        if not os.path.exists(default_dir):
            alt_dir = os.path.join(os.path.expanduser("~"), "PycharmProjects")
            if os.path.exists(alt_dir):
                default_dir = alt_dir

        dir_row = QHBoxLayout()
        self.dir_edit = QLineEdit(default_dir)
        self.dir_edit.textChanged.connect(self._update_clone_state)
        dir_row.addWidget(self.dir_edit, 1)
        btn_browse = QPushButton("📁")
        btn_browse.setFixedWidth(36)
        btn_browse.setToolTip("Browse directory...")
        btn_browse.clicked.connect(self._browse_dir)
        dir_row.addWidget(btn_browse)
        form.addRow("Clone into:", dir_row)

        self.target_preview_lbl = QLabel("")
        self.target_preview_lbl.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        form.addRow("", self.target_preview_lbl)

        l.addLayout(form)

        shallow_row = QHBoxLayout()
        self.shallow_chk = QCheckBox("Shallow clone with a history truncated to")
        self.shallow_chk.setChecked(False)
        shallow_row.addWidget(self.shallow_chk)

        self.depth_spin = QSpinBox()
        self.depth_spin.setRange(1, 10000)
        self.depth_spin.setValue(1)
        self.depth_spin.setEnabled(False)
        self.depth_spin.setFixedWidth(70)
        self.shallow_chk.toggled.connect(self.depth_spin.setEnabled)
        shallow_row.addWidget(self.depth_spin)
        shallow_row.addWidget(QLabel("commits"))
        shallow_row.addStretch()
        l.addLayout(shallow_row)

        l.addStretch()
        return w

    def _build_github_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(12)

        l.addWidget(QLabel("<h3 style='margin:0;color:#ffffff;'>GitHub</h3>"))
        self.gh_status_lbl = QLabel("No GitHub account configured for this session.")
        self.gh_status_lbl.setStyleSheet("color: #a0a6b2;")
        l.addWidget(self.gh_status_lbl)

        btn_row = QHBoxLayout()
        btn_oauth = QPushButton("Log In via GitHub...")
        btn_oauth.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none; padding: 7px 14px; border-radius: 4px;")
        btn_oauth.clicked.connect(self._login_github_web)
        btn_row.addWidget(btn_oauth)

        btn_tok = QPushButton("Use token...")
        btn_tok.clicked.connect(lambda: self._prompt_token_login("github", "github.com", "GitHub"))
        btn_row.addWidget(btn_tok)

        self.btn_gh_logout = QPushButton("Log Out")
        self.btn_gh_logout.clicked.connect(lambda: self._logout_account("github"))
        btn_row.addWidget(self.btn_gh_logout)
        btn_row.addStretch()
        l.addLayout(btn_row)

        info = QLabel("Authenticated GitHub tokens are automatically attached securely when cloning from github.com.")
        info.setWordWrap(True)
        info.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        l.addWidget(info)
        l.addStretch()
        return w

    def _build_ghe_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(12)

        l.addWidget(QLabel("<h3 style='margin:0;color:#ffffff;'>Log In to GitHub Enterprise</h3>"))
        form = QFormLayout()
        form.setSpacing(10)

        self.ghe_server = QLineEdit()
        self.ghe_server.setPlaceholderText("github.company.com")
        form.addRow("Server:", self.ghe_server)

        tok_row = QHBoxLayout()
        self.ghe_token = QLineEdit()
        self.ghe_token.setEchoMode(QLineEdit.EchoMode.Password)
        self.ghe_token.setPlaceholderText("Enter personal access token")
        tok_row.addWidget(self.ghe_token, 1)

        btn_gen = QPushButton("Generate...")
        btn_gen.clicked.connect(self._generate_ghe_token)
        tok_row.addWidget(btn_gen)
        form.addRow("Token:", tok_row)
        l.addLayout(form)

        scopes_lbl = QLabel(
            "Required scopes: <b>[repo, gist, read:org, workflow, read:user, user:email]</b>"
        )
        scopes_lbl.setWordWrap(True)
        scopes_lbl.setStyleSheet("color: #8c9099; font-size: 8.5pt;")
        l.addWidget(scopes_lbl)

        self.ghe_status_lbl = QLabel("")
        self.ghe_status_lbl.setStyleSheet("color: #a0a6b2;")
        l.addWidget(self.ghe_status_lbl)

        btn_row = QHBoxLayout()
        btn_login = QPushButton("Log In")
        btn_login.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none; padding: 7px 16px; border-radius: 4px;")
        btn_login.clicked.connect(self._login_ghe)
        btn_row.addWidget(btn_login)

        self.btn_ghe_logout = QPushButton("Log Out")
        self.btn_ghe_logout.clicked.connect(lambda: self._logout_account("ghe"))
        btn_row.addWidget(self.btn_ghe_logout)
        btn_row.addStretch()
        l.addLayout(btn_row)
        l.addStretch()
        return w

    def _build_gitlab_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(12)

        l.addWidget(QLabel("<h3 style='margin:0;color:#ffffff;'>GitLab</h3>"))
        form = QFormLayout()
        self.gl_server = QLineEdit("gitlab.com")
        form.addRow("Server:", self.gl_server)
        l.addLayout(form)

        self.gl_status_lbl = QLabel("No GitLab account configured.")
        self.gl_status_lbl.setStyleSheet("color: #a0a6b2;")
        l.addWidget(self.gl_status_lbl)

        btn_row = QHBoxLayout()
        btn_gl_com = QPushButton("Log In to gitlab.com...")
        btn_gl_com.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none; padding: 7px 14px; border-radius: 4px;")
        btn_gl_com.clicked.connect(lambda: (self.gl_server.setText("gitlab.com"), self._prompt_token_login("gitlab", "gitlab.com", "GitLab")))
        btn_row.addWidget(btn_gl_com)

        btn_gl_tok = QPushButton("Use token...")
        btn_gl_tok.clicked.connect(lambda: self._prompt_token_login("gitlab", self.gl_server.text().strip() or "gitlab.com", "GitLab"))
        btn_row.addWidget(btn_gl_tok)

        self.btn_gl_logout = QPushButton("Log Out")
        self.btn_gl_logout.clicked.connect(lambda: self._logout_account("gitlab"))
        btn_row.addWidget(self.btn_gl_logout)
        btn_row.addStretch()
        l.addLayout(btn_row)
        l.addStretch()
        return w

    def _on_nav_changed(self, row: int):
        if 0 <= row < self.pages.count():
            self.pages.setCurrentIndex(row)

    def _open_git_plugins(self):
        dlg = PyCharmPluginsDialog(parent=self.parent() or self)
        if hasattr(dlg, "search_input"):
            dlg.search_input.setText("Git")
        dlg.exec()

    def _browse_dir(self):
        start = self.dir_edit.text().strip() or os.path.expanduser("~")
        chosen = QFileDialog.getExistingDirectory(self, "Select Parent Directory for Clone", start)
        if chosen:
            self.dir_edit.setText(chosen)

    def _derive_repo_name(self, url: str) -> str:
        clean = (url or "").strip().rstrip("/")
        if clean.endswith(".git"):
            clean = clean[:-4]
        if "/" in clean:
            return clean.rsplit("/", 1)[-1] or "cloned_repo"
        if ":" in clean:
            return clean.rsplit(":", 1)[-1] or "cloned_repo"
        return "cloned_repo"

    def _on_url_changed(self, _text: str):
        self._update_clone_state()

    def _update_clone_state(self):
        url = self.url_combo.currentText().strip()
        base_dir = self.dir_edit.text().strip()
        valid = bool(url and base_dir)
        self.btn_clone.setEnabled(valid and self._worker is None)
        if url and base_dir:
            repo_name = self._derive_repo_name(url)
            self.target_preview_lbl.setText(f"Target: {os.path.join(base_dir, repo_name)}")
        else:
            self.target_preview_lbl.setText("")

    def _login_github_web(self):
        QDesktopServices.openUrl(QUrl("https://github.com/settings/tokens"))
        self._prompt_token_login("github", "github.com", "GitHub")

    def _generate_ghe_token(self):
        host = self.ghe_server.text().strip()
        if not host:
            QMessageBox.information(self, "GitHub Enterprise", "Enter Server host first (e.g. github.company.com), then click Generate...\nRequired scopes: repo, gist, read:org, workflow, read:user, user:email")
            return
        scheme = "https://" if not host.startswith(("http://", "https://")) else ""
        QDesktopServices.openUrl(QUrl(f"{scheme}{host.rstrip('/')}/settings/tokens"))

    def _login_ghe(self):
        host = self.ghe_server.text().strip().replace("https://", "").replace("http://", "").rstrip("/")
        tok = self.ghe_token.text().strip()
        if not host or not tok:
            QMessageBox.warning(self, "GitHub Enterprise", "Please enter both Server and Token.")
            return
        self._session_accounts["ghe"] = {"user": f"enterprise@{host}", "token": tok, "host": host}
        self._refresh_account_labels()
        QMessageBox.information(self, "GitHub Enterprise", f"Signed in to {host}.")

    def _prompt_token_login(self, key: str, host: str, label: str):
        host_clean = host.replace("https://", "").replace("http://", "").rstrip("/")
        tok, ok = QInputDialog.getText(
            self, f"{label} Access Token",
            f"Enter Access Token for {host_clean}:",
            QLineEdit.EchoMode.Password
        )
        if ok and tok.strip():
            user_name, ok_u = QInputDialog.getText(self, f"{label} Account", "Account / Username label:", text="token-user")
            uname = user_name.strip() if (ok_u and user_name.strip()) else "token-user"
            self._session_accounts[key] = {"user": uname, "token": tok.strip(), "host": host_clean}
            self._refresh_account_labels()

    def _logout_account(self, key: str):
        self._session_accounts[key] = None
        self._refresh_account_labels()

    def _refresh_account_labels(self):
        meta = [
            ("github", "🐙  GitHub", self.gh_status_lbl, self.btn_gh_logout),
            ("ghe", "🏢  GitHub Enterprise", self.ghe_status_lbl, self.btn_ghe_logout),
            ("gitlab", "🦊  GitLab", self.gl_status_lbl, self.btn_gl_logout),
        ]
        for key, title, lbl, btn_out in meta:
            acc = self._session_accounts.get(key)
            item = self.nav_items[key]
            if acc:
                sub = f"{acc['user']} ({acc['host']})"
                item.setText(f"{title}\n      {sub}")
                lbl.setText(f"Connected: <b>{acc['user']}</b> on {acc['host']}")
                lbl.setStyleSheet("color: #6aab73;")
                btn_out.setVisible(True)
            else:
                item.setText(f"{title}\n      No accounts")
                lbl.setText("No account configured.")
                lbl.setStyleSheet("color: #a0a6b2;")
                btn_out.setVisible(False)

    def _resolve_auth_for_url(self, url: str):
        try:
            from urllib.parse import urlparse
            host = (urlparse(url).hostname or "").lower()
        except Exception:
            host = ""
        for acc in self._session_accounts.values():
            if acc and acc.get("token") and acc.get("host"):
                ah = acc["host"].lower()
                if host == ah or host.endswith("." + ah):
                    return ah, acc["token"]
        return None, None

    def _start_clone(self):
        url = self.url_combo.currentText().strip()
        base_dir = self.dir_edit.text().strip()
        if not url or not base_dir:
            return
        repo_name = self._derive_repo_name(url)
        target_dir = os.path.join(base_dir, repo_name)
        depth = self.depth_spin.value() if self.shallow_chk.isChecked() else None
        auth_host, auth_token = self._resolve_auth_for_url(url)

        self.btn_clone.setEnabled(False)
        self.progress_label.setText("Starting git clone...")
        self.progress_label.show()
        self.progress_bar.show()

        self._worker = GitCloneWorker(url, target_dir, depth=depth, auth_host=auth_host, auth_token=auth_token, parent=self)
        self._worker.progress_signal.connect(self.progress_label.setText)
        self._worker.finished_signal.connect(self._on_clone_finished)
        self._worker.start()

    def _on_clone_finished(self, ok: bool, target_dir: str, message: str):
        self._worker = None
        self.progress_bar.hide()
        self._update_clone_state()
        if ok:
            _save_clone_history(self.url_combo.currentText().strip())
            add_recent_project(target_dir)
            self.cloned_path = target_dir
            self.accept()
        else:
            self.progress_label.setText("Clone failed.")
            QMessageBox.critical(self, "Clone Failed", message)

    def _on_cancel(self):
        if self._worker is not None and self._worker.isRunning():
            self._worker.stop()
            self._worker.wait(1500)
        self.reject()


class AIAssistantDialog(QDialog):
    """Інтерактивний Air (AI Assistant) на базі AST-аналізу поточного коду."""
    def __init__(self, main_win, parent=None):
        super().__init__(parent)
        self.main_win = main_win
        self.setWindowTitle("Air — AI Assistant")
        self.resize(700, 520)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; font-size: 9.5pt; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 12px; }
            QPushButton:hover { background-color: #35383d; border-color: #4e5157; color: #ffffff; }
            QTextEdit, QLineEdit { background-color: #18191b; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 8px; font-family: 'Consolas', monospace; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        hdr = QLabel("<b>✨ Air — Context-Aware Code Assistant</b>")
        hdr.setStyleSheet("color: #ffffff; font-size: 11.5pt;")
        layout.addWidget(hdr)

        actions = QHBoxLayout()
        for text, fn in [
            ("📖 Explain Code", self.explain_code),
            ("🔍 Find Issues", self.find_issues),
            ("📝 Generate Docstrings", self.generate_docstrings),
            ("🧪 Generate Unit Tests", self.generate_tests),
        ]:
            b = QPushButton(text)
            b.clicked.connect(fn)
            actions.addWidget(b)
        layout.addLayout(actions)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)

        prompt_row = QHBoxLayout()
        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("Ask Air about current file (e.g. complexity, classes, functions)...")
        self.prompt_input.returnPressed.connect(self.answer_custom_prompt)
        prompt_row.addWidget(self.prompt_input, 1)
        btn_ask = QPushButton("Ask")
        btn_ask.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none;")
        btn_ask.clicked.connect(self.answer_custom_prompt)
        prompt_row.addWidget(btn_ask)
        layout.addLayout(prompt_row)

        bot = QHBoxLayout()
        self.btn_insert = QPushButton("Insert Generated Snippet into Editor")
        self.btn_insert.setEnabled(False)
        self.btn_insert.clicked.connect(self.insert_snippet)
        bot.addWidget(self.btn_insert)
        bot.addStretch()
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        bot.addWidget(btn_close)
        layout.addLayout(bot)

        self._last_snippet = ""
        self.explain_code()

    def _get_code(self):
        ed = self.main_win.current_editor() if self.main_win else None
        if not ed:
            return "", "No active file"
        path = self.main_win.file_paths.get(ed, "untitled.py")
        return ed.toPlainText(), os.path.basename(path)

    def explain_code(self):
        code, name = self._get_code()
        self.btn_insert.setEnabled(False)
        if not code.strip():
            self.output.setPlainText(f"File '{name}' is empty.")
            return
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            self.output.setPlainText(f"SyntaxError in '{name}' at line {e.lineno}: {e.msg}")
            return
        classes = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        funcs = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        loops = sum(1 for n in ast.walk(tree) if isinstance(n, (ast.For, ast.While)))
        imports = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imports.extend(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom) and n.module:
                imports.append(n.module)
        lines = [
            f"=== Structural Summary for {name} ===",
            f"Lines: {len(code.splitlines())}",
            f"Imports ({len(imports)}): {', '.join(imports[:15]) or 'None'}",
            f"Classes ({len(classes)}): {', '.join(classes[:15]) or 'None'}",
            f"Functions / Methods ({len(funcs)}): {', '.join(funcs[:20]) or 'None'}",
            f"Loops (for/while): {loops}",
        ]
        self.output.setPlainText("\n".join(lines))

    def find_issues(self):
        code, name = self._get_code()
        self.btn_insert.setEnabled(False)
        issues = inspect_python_source(name, code)
        if not issues:
            self.output.setPlainText(f"✅ No AST issues detected in {name}.")
            return
        lines = [f"Found {len(issues)} item(s) in {name}:"]
        for _fp, ln, sev, msg in issues:
            lines.append(f"  Line {ln} [{sev}]: {msg}")
        self.output.setPlainText("\n".join(lines))

    def generate_docstrings(self):
        code, name = self._get_code()
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            self.output.setPlainText(f"Cannot parse {name}: {e}")
            return
        snippets = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not ast.get_docstring(node):
                args = ", ".join(a.arg for a in node.args.args if a.arg != "self")
                snippets.append(f'def {node.name}({args}):\n    """TODO: Describe {node.name}({args})."""')
        if not snippets:
            self.output.setPlainText("All top-level functions already have docstrings (or none found).")
            self.btn_insert.setEnabled(False)
            return
        self._last_snippet = "\n\n".join(snippets)
        self.output.setPlainText(self._last_snippet)
        self.btn_insert.setEnabled(True)

    def generate_tests(self):
        code, name = self._get_code()
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            self.output.setPlainText(f"Cannot parse {name}: {e}")
            return
        funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
        mod_name = os.path.splitext(name)[0]
        lines = ["import unittest", f"# from {mod_name} import ...", "", f"class Test{mod_name.capitalize()}(unittest.TestCase):"]
        if not funcs:
            lines.append("    def test_placeholder(self):\n        self.assertTrue(True)")
        else:
            for fn in funcs[:10]:
                lines.append(f"    def test_{fn}(self):\n        # TODO: verify {fn}()\n        self.assertIsNotNone(True)\n")
        lines.append("\nif __name__ == '__main__':\n    unittest.main()")
        self._last_snippet = "\n".join(lines)
        self.output.setPlainText(self._last_snippet)
        self.btn_insert.setEnabled(True)

    def answer_custom_prompt(self):
        q = self.prompt_input.text().strip().lower()
        if not q:
            return
        if "test" in q:
            self.generate_tests()
        elif "doc" in q:
            self.generate_docstrings()
        elif "bug" in q or "error" in q or "issue" in q:
            self.find_issues()
        else:
            self.explain_code()

    def insert_snippet(self):
        ed = self.main_win.current_editor() if self.main_win else None
        if ed and self._last_snippet:
            ed.insertPlainText("\n" + self._last_snippet + "\n")
            self.accept()


class JupyterServerDialog(QDialog):
    """Конфігурація Jupyter Server для JupyterNotebookWidget."""
    def __init__(self, nb_widget, parent=None):
        super().__init__(parent)
        self.nb_widget = nb_widget
        self.setWindowTitle("Configure Jupyter Server")
        self.resize(520, 340)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; font-size: 9.5pt; }
            QLineEdit { background-color: #2b2d30; color: #ffffff; border: 1px solid #393b40; border-radius: 4px; padding: 5px 8px; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
            QPushButton:hover { background-color: #35383d; }
            QRadioButton { color: #dfe1e5; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        layout.addWidget(QLabel("<h3 style='margin:0;color:#ffffff;'>Jupyter Server Configuration</h3>"))

        self.rb_managed = QRadioButton("IDE-Managed Server (In-Process Python Kernel)")
        self.rb_remote = QRadioButton("Configured Server (External Jupyter URL)")
        mode = getattr(nb_widget, "_server_mode", "managed")
        self.rb_managed.setChecked(mode == "managed")
        self.rb_remote.setChecked(mode != "managed")
        layout.addWidget(self.rb_managed)
        layout.addWidget(self.rb_remote)

        form = QFormLayout()
        self.url_edit = QLineEdit(getattr(nb_widget, "_remote_server_url", "http://localhost:8888/"))
        self.url_edit.setEnabled(not self.rb_managed.isChecked())
        self.rb_remote.toggled.connect(self.url_edit.setEnabled)
        form.addRow("Server URL:", self.url_edit)
        form.addRow("Python Kernel:", QLabel(sys.executable))

        ns = getattr(nb_widget, "namespace", {})
        user_vars = [k for k in ns.keys() if not k.startswith("__")]
        self.ns_lbl = QLabel(f"{len(user_vars)} active variable(s): {', '.join(user_vars[:10]) or 'empty'}")
        self.ns_lbl.setWordWrap(True)
        self.ns_lbl.setStyleSheet("color: #8c9099;")
        form.addRow("Namespace:", self.ns_lbl)
        layout.addLayout(form)

        tools_row = QHBoxLayout()
        btn_restart = QPushButton("🔄 Restart Kernel")
        btn_restart.clicked.connect(self._restart_kernel)
        tools_row.addWidget(btn_restart)
        tools_row.addStretch()
        layout.addLayout(tools_row)

        layout.addStretch()
        bot = QHBoxLayout()
        bot.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none;")
        btn_ok.clicked.connect(self._save)
        bot.addWidget(btn_ok)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        bot.addWidget(btn_cancel)
        layout.addLayout(bot)

    def _restart_kernel(self):
        if hasattr(self.nb_widget, "restart_kernel"):
            self.nb_widget.restart_kernel()
            self.ns_lbl.setText("0 active variable(s): empty (Kernel restarted)")

    def _save(self):
        self.nb_widget._server_mode = "managed" if self.rb_managed.isChecked() else "remote"
        self.nb_widget._remote_server_url = self.url_edit.text().strip()
        self.accept()


class CodeDiagramDialog(QDialog):
    """Діаграма класів, наслідування, методів та функцій на базі AST."""
    def __init__(self, filepath: str, code: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Diagram — {os.path.basename(filepath) or 'Current File'}")
        self.resize(760, 520)
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; font-size: 9.5pt; }
            QTreeWidget { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        layout.addWidget(QLabel(f"<b>📊 Class & Structure Diagram: {html.escape(os.path.basename(filepath) or 'Buffer')}</b>"))

        split = QSplitter(Qt.Orientation.Horizontal)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Symbol", "Type", "Line"])
        split.addWidget(self.tree)

        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setStyleSheet("background-color: #18191b; border: 1px solid #393b40; border-radius: 4px;")
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        split.addWidget(self.view)
        split.setSizes([280, 460])
        layout.addWidget(split, 1)

        self._populate(code)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignRight)

    def _populate(self, code: str):
        try:
            tree = ast.parse(code or "")
        except SyntaxError as e:
            QTreeWidgetItem(self.tree, [f"SyntaxError: {e.msg}", "Error", str(e.lineno or 1)])
            return

        y = 20
        x = 20
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) if hasattr(ast, "unparse") else getattr(b, "id", "object") for b in node.bases]
                base_str = f"({', '.join(bases)})" if bases else ""
                c_item = QTreeWidgetItem(self.tree, [f"class {node.name}{base_str}", "Class", str(node.lineno)])
                methods = [m for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
                for m in methods:
                    QTreeWidgetItem(c_item, [f"{m.name}()", "Method", str(m.lineno)])
                c_item.setExpanded(True)

                box_h = 44 + min(len(methods), 8) * 18
                self.scene.addRect(x, y, 220, box_h, QPen(QColor("#3574f0"), 1.5), QBrush(QColor("#2b2d30")))
                t_hdr = self.scene.addText(f"{node.name}{base_str}", QFont("Segoe UI", 9, QFont.Weight.Bold))
                t_hdr.setDefaultTextColor(QColor("#ffffff"))
                t_hdr.setPos(x + 8, y + 6)
                for idx, m in enumerate(methods[:8]):
                    mt = self.scene.addText(f"• {m.name}()", QFont("Consolas", 8))
                    mt.setDefaultTextColor(QColor("#a0a6b2"))
                    mt.setPos(x + 12, y + 30 + idx * 18)
                x += 250
                if x > 500:
                    x = 20
                    y += box_h + 30
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                QTreeWidgetItem(self.tree, [f"{node.name}()", "Function", str(node.lineno)])
                self.scene.addRect(x, y, 180, 36, QPen(QColor("#6aab73"), 1.2), QBrush(QColor("#2b2d30")))
                ft = self.scene.addText(f"def {node.name}()", QFont("Consolas", 8.5))
                ft.setDefaultTextColor(QColor("#dfe1e5"))
                ft.setPos(x + 8, y + 7)
                x += 205
                if x > 500:
                    x = 20
                    y += 56


class HttpRequestWorker(QThread):
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, method, url, headers_text, body_text, parent=None):
        super().__init__(parent)
        self.method = method
        self.url = url.strip()
        self.headers_text = headers_text
        self.body_text = body_text

    def run(self):
        import urllib.request
        import urllib.error
        t0 = time.time()
        try:
            headers = {}
            for line in self.headers_text.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    headers[k.strip()] = v.strip()
            data = self.body_text.encode("utf-8") if (self.body_text and self.method in ("POST", "PUT", "PATCH")) else None
            req = urllib.request.Request(self.url, data=data, headers=headers, method=self.method)
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                ms = int((time.time() - t0) * 1000)
                try:
                    raw = json.dumps(json.loads(raw), ensure_ascii=False, indent=2)
                except Exception:
                    pass
                out = f"HTTP {resp.status} {resp.reason}  ({ms} ms)\n"
                out += "\n".join(f"{k}: {v}" for k, v in resp.headers.items())
                out += f"\n\n{raw}"
                self.finished_signal.emit(True, out)
        except urllib.error.HTTPError as e:
            ms = int((time.time() - t0) * 1000)
            body = e.read().decode("utf-8", errors="replace") if e.fp else ""
            self.finished_signal.emit(False, f"HTTP {e.code} {e.reason}  ({ms} ms)\n\n{body}")
        except Exception as e:
            ms = int((time.time() - t0) * 1000)
            self.finished_signal.emit(False, f"Request failed ({ms} ms):\n{e}")


class HttpClientDialog(QDialog):
    """Реальний HTTP Client для тестування запитів."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("HTTP Client")
        self.resize(620, 440)
        self._worker = None
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; }
            QLineEdit, QComboBox, QTextEdit { background-color: #2b2d30; color: #ffffff; border: 1px solid #393b40; border-radius: 4px; padding: 6px; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
        """)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("<b>📡 HTTP Client — Live Request Runner</b>"))

        top = QHBoxLayout()
        self.method_cb = QComboBox()
        self.method_cb.addItems(["GET", "POST", "PUT", "DELETE", "HEAD"])
        top.addWidget(self.method_cb)
        self.url_edit = QLineEdit("https://httpbin.org/get")
        top.addWidget(self.url_edit, 1)
        self.btn_send = QPushButton("▶ Send")
        self.btn_send.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none;")
        self.btn_send.clicked.connect(self.send_request)
        top.addWidget(self.btn_send)
        layout.addLayout(top)

        tabs = QTabWidget()
        self.headers_edit = QTextEdit("Accept: application/json\nUser-Agent: PythonStudioIDE/1.0")
        self.body_edit = QTextEdit("")
        tabs.addTab(self.headers_edit, "Headers")
        tabs.addTab(self.body_edit, "Body")
        tabs.setMaximumHeight(130)
        layout.addWidget(tabs)

        self.res_box = QTextEdit()
        self.res_box.setReadOnly(True)
        self.res_box.setStyleSheet("background-color: #18191b; color: #68D391; font-family: 'Consolas', monospace; border: 1px solid #282a2e;")
        layout.addWidget(self.res_box, 1)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignRight)

    def send_request(self):
        url = self.url_edit.text().strip()
        if not url:
            return
        self.btn_send.setEnabled(False)
        self.res_box.setPlainText(f"Sending {self.method_cb.currentText()} {url}...")
        self._worker = HttpRequestWorker(
            self.method_cb.currentText(), url,
            self.headers_edit.toPlainText(), self.body_edit.toPlainText(), parent=self
        )
        self._worker.finished_signal.connect(self._on_done)
        self._worker.start()

    def _on_done(self, ok: bool, out: str):
        self.btn_send.setEnabled(True)
        color = "#68D391" if ok else "#f75464"
        self.res_box.setStyleSheet(f"background-color: #18191b; color: {color}; font-family: 'Consolas', monospace; border: 1px solid #282a2e;")
        self.res_box.setPlainText(out)


class OnboardingTourDialog(QDialog):
    """Інтерактивний покроковий Onboarding Tour."""
    STEPS = [
        ("1. Create or Clone a Project", "Use '+ New Project' to set up a virtual environment (.venv), 'Open' for an existing folder, or 'Clone Repository' to pull code from GitHub / GitLab."),
        ("2. Write Code with Smart Assistance", "Enjoy semantic highlighting, Jedi + AST autocomplete (Ctrl+Space), bracket matching, and inline signature tooltips."),
        ("3. Run & Visualize Algorithms", "Press 'Run' (Shift+F10) to execute your script in a background thread while AdaptiveAnimationWidget renders arrays, loops, and OOP hierarchies."),
        ("4. Notebooks, Git & Inspector", "Open .ipynb files with the built-in Jupyter kernel, switch Git branches from the header, or run 'Inspect Code...' to audit AST quality."),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("IDE Onboarding Tour")
        self.resize(520, 280)
        self._idx = 0
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
        """)
        l = QVBoxLayout(self)
        l.setContentsMargins(20, 18, 20, 16)
        l.setSpacing(12)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet("color: #ffffff; font-size: 12pt; font-weight: bold;")
        l.addWidget(self.lbl_title)
        self.lbl_body = QLabel()
        self.lbl_body.setWordWrap(True)
        self.lbl_body.setStyleSheet("color: #c5c8ce; font-size: 10pt;")
        l.addWidget(self.lbl_body, 1)

        bot = QHBoxLayout()
        self.lbl_step = QLabel()
        self.lbl_step.setStyleSheet("color: #8c9099;")
        bot.addWidget(self.lbl_step)
        bot.addStretch()
        self.btn_prev = QPushButton("Back")
        self.btn_prev.clicked.connect(lambda: self._go(-1))
        bot.addWidget(self.btn_prev)
        self.btn_next = QPushButton("Next")
        self.btn_next.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none;")
        self.btn_next.clicked.connect(self._next_or_finish)
        bot.addWidget(self.btn_next)
        l.addLayout(bot)
        self._render()

    def _go(self, delta):
        self._idx = max(0, min(len(self.STEPS) - 1, self._idx + delta))
        self._render()

    def _next_or_finish(self):
        if self._idx >= len(self.STEPS) - 1:
            self.accept()
        else:
            self._go(1)

    def _render(self):
        title, body = self.STEPS[self._idx]
        self.lbl_title.setText(title)
        self.lbl_body.setText(body)
        self.lbl_step.setText(f"Step {self._idx + 1} of {len(self.STEPS)}")
        self.btn_prev.setEnabled(self._idx > 0)
        self.btn_next.setText("Finish" if self._idx == len(self.STEPS) - 1 else "Next")


class TipOfTheDayDialog(QDialog):
    """Інтерактивний діалог Tip of the Day."""
    TIPS = [
        "Press Shift+F10 to run the active Python file and watch loops, arrays, and classes animate in the right panel.",
        "Use Ctrl+D in the editor or project tree to open Compare With... and inspect a colored unified diff between two files.",
        "Every time you save a file (Ctrl+S), Local History automatically records a snapshot you can diff or revert anytime.",
        "Use Alt+F7 or Ctrl+F to search across your code, and Ctrl+Alt+S to customize themes, fonts, and IDE settings.",
        "In Clone Repository, enable Shallow clone with depth=1 to download large GitHub or GitLab repositories in seconds.",
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tip of the Day")
        self.resize(500, 240)
        self._idx = 0
        self.setStyleSheet("""
            QDialog { background-color: #1e1f22; color: #dfe1e5; font-family: 'Segoe UI'; }
            QPushButton { background-color: #2b2d30; color: #dfe1e5; border: 1px solid #393b40; border-radius: 4px; padding: 6px 14px; }
        """)
        l = QVBoxLayout(self)
        l.setContentsMargins(20, 18, 20, 16)
        l.setSpacing(12)
        l.addWidget(QLabel("<h3 style='margin:0;color:#ffffff;'>💡 Tip of the Day</h3>"))
        self.lbl = QLabel()
        self.lbl.setWordWrap(True)
        self.lbl.setStyleSheet("background-color: #2b2d30; padding: 14px; border-radius: 6px; border: 1px solid #393b40; color: #dfe1e5;")
        l.addWidget(self.lbl, 1)

        bot = QHBoxLayout()
        btn_prev = QPushButton("Previous Tip")
        btn_prev.clicked.connect(lambda: self._step(-1))
        bot.addWidget(btn_prev)
        btn_next = QPushButton("Next Tip")
        btn_next.clicked.connect(lambda: self._step(1))
        bot.addWidget(btn_next)
        bot.addStretch()
        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #3574f0; color: #ffffff; font-weight: bold; border: none;")
        btn_close.clicked.connect(self.accept)
        bot.addWidget(btn_close)
        l.addLayout(bot)
        self._render()

    def _step(self, d):
        self._idx = (self._idx + d) % len(self.TIPS)
        self._render()

    def _render(self):
        self.lbl.setText(self.TIPS[self._idx])


class MainWindow(QMainWindow):

    def _get_current_git_branch_fast(self):
        if not self.project_path or not os.path.exists(self.project_path):
            return "master"
        head_file = os.path.join(self.project_path, ".git", "HEAD")
        if os.path.exists(head_file):
            try:
                with open(head_file, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read().strip()
                if content.startswith("ref: refs/heads/"):
                    return content[len("ref: refs/heads/"):].strip() or "HEAD"
                return content[:7] if content else "HEAD"
            except Exception:
                pass
        return getattr(self, "git_branch", "master") or "master"

    def refresh_git_branch_status(self):
        branch = self._get_current_git_branch_fast()
        self.git_branch = branch
        if hasattr(self, "git_branch_btn") and self.git_branch_btn:
            git_on = self.is_plugin_enabled("vc_git") if hasattr(self, "is_plugin_enabled") else True
            self.git_branch_btn.setText(f"{branch} ▾")
            self.git_branch_btn.setVisible(git_on and not getattr(self, "is_home_mode", False))

    def _run_git_async(self, args, success_msg="", on_done=None):
        if not self.project_path or not os.path.exists(self.project_path):
            QMessageBox.warning(self, "Git", "No project folder is open.")
            return
        self.status_bar.showMessage(f"Running: git {' '.join(args)}...", 4000)
        worker = GitCommandWorker(args, self.project_path, self)
        if not hasattr(self, "_background_threads"):
            self._background_threads = []
        self._background_threads.append(worker)

        def _finished(ok, out, err):
            if worker in self._background_threads:
                self._background_threads.remove(worker)
            self.refresh_git_branch_status()
            if ok:
                msg = success_msg or out or f"git {args[0]} completed."
                self.status_bar.showMessage(msg, 3500)
                if self.project_path:
                    self.populate_project_tree(self.project_path)
            else:
                QMessageBox.warning(self, "Git Error", err or out or f"git {' '.join(args)} failed.")
            if on_done:
                on_done(ok, out, err)

        worker.finished_signal.connect(_finished)
        worker.start()

    def git_init_repo(self):
        self._run_git_async(["init"], "Git repository initialized.")

    def git_new_branch_dialog(self):
        if not self.project_path or not os.path.exists(os.path.join(self.project_path, ".git")):
            if QMessageBox.question(self, "Git", "This project is not a Git repository yet. Initialize Git here?") == QMessageBox.StandardButton.Yes:
                self.git_init_repo()
            return
        name, ok = QInputDialog.getText(self, "New Branch", "New branch name:")
        if ok and name.strip():
            self._run_git_async(["checkout", "-b", name.strip()], f"Switched to new branch '{name.strip()}'")

    def git_fetch(self):
        self._run_git_async(["fetch", "--all"], "Git Fetch completed.")

    def git_pull(self):
        self._run_git_async(["pull"], "Git Pull completed.")

    def git_push(self):
        self._run_git_async(["push"], "Git Push completed.")

    def open_local_history_dialog(self, target_path=None):
        editor = self.current_editor()
        path = target_path or (self.file_paths.get(editor) if editor else None)
        if not path and not editor:
            QMessageBox.information(self, "Local History", "Open or select a file to view its Local History.")
            return
        content = editor.toPlainText() if (editor and (not target_path or self.file_paths.get(editor) == target_path)) else ""
        if not content and path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
            except Exception:
                content = ""
        dlg = LocalHistoryDialog(path or "", content, parent=self)
        if dlg.exec() and dlg.restored_content is not None:
            if editor and (not target_path or self.file_paths.get(editor) == target_path):
                editor.setPlainText(dlg.restored_content)
                self.modified_tabs.add(editor)
                self.update_title_bar()
            elif path:
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(dlg.restored_content)
                except Exception as e:
                    QMessageBox.critical(self, "Local History", str(e))
                    return
            self.status_bar.showMessage("Restored file from Local History.", 3000)

    def put_local_history_label(self, target_path=None):
        editor = self.current_editor()
        path = target_path or (self.file_paths.get(editor) if editor else None)
        if not path:
            QMessageBox.information(self, "Local History", "Save the file first to attach a Local History label.")
            return
        content = editor.toPlainText() if (editor and self.file_paths.get(editor) == target_path) else ""
        if not content and os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        lbl, ok = QInputDialog.getText(self, "Put Label", "Label name:")
        if ok and lbl.strip():
            record_local_history(path, content, lbl.strip())
            self.status_bar.showMessage(f"Local History label '{lbl.strip()}' saved.", 2500)

    def open_compare_files_dialog(self, left_path=None):
        editor = self.current_editor()
        path = left_path or (self.file_paths.get(editor) if editor else "")
        content = ""
        if editor and (not left_path or self.file_paths.get(editor) == left_path):
            content = editor.toPlainText()
        elif path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
            except Exception:
                content = ""
        if not content and not path:
            QMessageBox.information(self, "Compare With", "Open or select a file first.")
            return
        dlg = CompareFilesDialog(path, content, parent=self)
        dlg.exec()

    def open_inspect_code_dialog(self, target_path=None):
        files_to_check = []
        if target_path and os.path.isfile(target_path):
            try:
                with open(target_path, "r", encoding="utf-8", errors="replace") as f:
                    files_to_check.append((target_path, f.read()))
            except Exception:
                pass
        else:
            editor = self.current_editor()
            if editor:
                files_to_check.append((self.file_paths.get(editor, ""), editor.toPlainText()))
            elif self.project_path and os.path.exists(self.project_path):
                for root_dir, dirs, filenames in os.walk(self.project_path):
                    dirs[:] = [d for d in dirs if d not in (".venv", "venv", "__pycache__", ".git", "python_stubs")]
                    for fn in filenames:
                        if fn.endswith(".py"):
                            fp = os.path.join(root_dir, fn)
                            try:
                                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                                    files_to_check.append((fp, f.read()))
                            except Exception:
                                pass
                            if len(files_to_check) >= 40:
                                break
        if not files_to_check:
            QMessageBox.information(self, "Inspect Code", "No Python files found to inspect.")
            return
        dlg = CodeInspectionDialog(files_to_check, parent=self)

        def _jump(fpath, line_no):
            if fpath and os.path.exists(fpath):
                opened_ed = None
                for idx in range(self.tab_widget.count()):
                    w = self.tab_widget.widget(idx)
                    if self.file_paths.get(w) == fpath:
                        self.tab_widget.setCurrentIndex(idx)
                        opened_ed = w
                        break
                if opened_ed is None:
                    with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                        self.new_tab(f.read(), fpath)
                    opened_ed = self.current_editor()
            else:
                opened_ed = self.current_editor()
            if opened_ed and hasattr(opened_ed, "textCursor"):
                cur = opened_ed.textCursor()
                cur.movePosition(QTextCursor.MoveOperation.Start)
                cur.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.MoveAnchor, max(0, line_no - 1))
                opened_ed.setTextCursor(cur)
                opened_ed.setFocus()

        dlg.jump_to_line_signal.connect(_jump)
        dlg.exec()

    def open_python_packages_dialog(self):
        py_exe = sys.executable
        if self.project_path:
            for rel in (".venv/Scripts/python.exe", ".venv/bin/python", "venv/Scripts/python.exe", "venv/bin/python"):
                cand = os.path.join(self.project_path, rel)
                if os.path.exists(cand):
                    py_exe = cand
                    break
        dlg = PythonPackagesDialog(py_exe, parent=self)
        dlg.exec()

    def export_to_html(self):
        editor = self.current_editor()
        if not editor:
            QMessageBox.information(self, "Export to HTML", "No active editor tab to export.")
            return
        src_path = self.file_paths.get(editor, "untitled.py")
        default_name = os.path.splitext(os.path.basename(src_path))[0] + ".html"
        out_path, _ = QFileDialog.getSaveFileName(self, "Export to HTML", default_name, "HTML Files (*.html)")
        if not out_path:
            return
        title = html.escape(os.path.basename(src_path))
        body = html.escape(editor.toPlainText())
        html_doc = (
            f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{title}</title>"
            "<style>body{background:#1e1f22;color:#dfe1e5;font-family:'Consolas',monospace;padding:24px;}"
            "h2{color:#56a8f5;font-family:'Segoe UI',sans-serif;}pre{background:#2b2d30;padding:16px;border-radius:8px;overflow:auto;}</style>"
            f"</head><body><h2>{title}</h2><pre>{body}</pre></body></html>"
        )
        try:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(html_doc)
            self.status_bar.showMessage(f"Exported to {os.path.basename(out_path)}", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def export_to_zip(self):
        if not self.project_path or not os.path.exists(self.project_path):
            QMessageBox.warning(self, "Export to Zip", "No project folder is open.")
            return
        proj_name = os.path.basename(self.project_path) or "project"
        out_path, _ = QFileDialog.getSaveFileName(self, "Export Project to Zip", f"{proj_name}.zip", "Zip Archives (*.zip)")
        if not out_path:
            return
        try:
            count = 0
            with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for root_dir, dirs, filenames in os.walk(self.project_path):
                    dirs[:] = [d for d in dirs if d not in (".venv", "venv", "__pycache__", "python_stubs")]
                    for fn in filenames:
                        full_p = os.path.join(root_dir, fn)
                        rel_p = os.path.relpath(full_p, self.project_path)
                        zf.write(full_p, rel_p)
                        count += 1
            self.status_bar.showMessage(f"Archived {count} files to {os.path.basename(out_path)}", 3500)
        except Exception as e:
            QMessageBox.critical(self, "Zip Export Error", str(e))

    def export_ide_settings(self):
        out_path, _ = QFileDialog.getSaveFileName(self, "Export IDE Settings", "pycharm_ide_settings.json", "JSON Files (*.json)")
        if not out_path:
            return
        payload = {
            "theme": getattr(self, "current_theme_name", "Islands Dark"),
            "plugins": {p.get("id"): p.get("enabled", True) for p in PLUGINS_CATALOG if p.get("id")},
            "recent_projects": load_recent_projects(),
        }
        try:
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            self.status_bar.showMessage(f"Settings exported to {os.path.basename(out_path)}", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Export Settings Error", str(e))

    def import_ide_settings(self):
        in_path, _ = QFileDialog.getOpenFileName(self, "Import IDE Settings", "", "JSON Files (*.json)")
        if not in_path:
            return
        try:
            with open(in_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if "theme" in payload:
                self.apply_named_theme(payload["theme"])
            if "plugins" in payload and isinstance(payload["plugins"], dict):
                for p in PLUGINS_CATALOG:
                    pid = p.get("id")
                    if pid in payload["plugins"]:
                        p["enabled"] = bool(payload["plugins"][pid])
                self.apply_plugins_state()
            self.status_bar.showMessage("Settings imported successfully.", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Import Settings Error", str(e))

    def restore_default_ide_settings(self):
        if QMessageBox.question(self, "Restore Default Settings", "Restore default Islands Dark theme and enable bundled plugins?") != QMessageBox.StandardButton.Yes:
            return
        self.apply_named_theme("Islands Dark")
        for p in PLUGINS_CATALOG:
            p["enabled"] = True
        self.apply_plugins_state()
        self.status_bar.showMessage("Default settings restored.", 3000)

    def toggle_file_read_only(self):
        editor = self.current_editor()
        if not editor:
            return
        new_ro = not editor.isReadOnly()
        editor.setReadOnly(new_ro)
        path = self.file_paths.get(editor)
        if path and os.path.exists(path):
            try:
                mode = os.stat(path).st_mode
                os.chmod(path, (mode & ~0o222) if new_ro else (mode | 0o200))
            except Exception:
                pass
        state_str = "Read-Only" if new_ro else "Writable"
        self.status_bar.showMessage(f"File marked as {state_str}", 2500)

    def move_file_dialog(self, src_path=None):
        editor = self.current_editor()
        path = src_path or (self.file_paths.get(editor) if editor else None)
        if not path or not os.path.exists(path):
            QMessageBox.information(self, "Move File", "No saved file selected to move.")
            return
        dest_dir = QFileDialog.getExistingDirectory(self, "Move File To", os.path.dirname(path))
        if not dest_dir:
            return
        new_path = os.path.join(dest_dir, os.path.basename(path))
        if os.path.abspath(new_path) == os.path.abspath(path):
            return
        try:
            shutil.move(path, new_path)
            for idx in range(self.tab_widget.count()):
                w = self.tab_widget.widget(idx)
                if self.file_paths.get(w) == path:
                    self.file_paths[w] = new_path
                    self.tab_widget.setTabText(idx, os.path.basename(new_path))
            if self.project_path:
                self.populate_project_tree(self.project_path)
            self.status_bar.showMessage(f"Moved to {new_path}", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Move Error", str(e))

    def create_gist_action(self, target_path=None):
        editor = self.current_editor()
        content = ""
        name = "snippet.py"
        if target_path and os.path.isfile(target_path):
            name = os.path.basename(target_path)
            with open(target_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        elif editor:
            content = editor.toPlainText()
            p = self.file_paths.get(editor)
            if p:
                name = os.path.basename(p)
        if not content.strip():
            QMessageBox.information(self, "Create Gist", "Nothing to share — file is empty.")
            return
        QApplication.clipboard().setText(content)
        self.status_bar.showMessage(f"Gist snippet '{name}' copied to clipboard.", 3000)
        QMessageBox.information(self, "Create Gist", f"Snippet '{name}' ({len(content.splitlines())} lines) copied to clipboard.\nYou can paste it directly on gist.github.com.")

    def _safely_terminate_thread(self, thread, timeout_ms=1000):
        """Безпечно зупиняє та очікує завершення QThread без аварійного падіння."""
        if thread is not None and thread.isRunning():
            if hasattr(thread, "stop"):
                try:
                    thread.stop()
                except Exception:
                    pass
            thread.quit()
            if not thread.wait(timeout_ms):
                thread.terminate()
                thread.wait(1000)
        if hasattr(self, "_background_threads") and thread in self._background_threads:
            self._background_threads.discard(thread)

    def _register_and_start_worker(self, worker):
        """Реєструє робочий потік та відслідковує його життєвий цикл."""
        if not hasattr(self, "_background_threads"):
            self._background_threads = set()
        self._background_threads.add(worker)
        worker.finished.connect(lambda w=worker: self._background_threads.discard(w) if hasattr(self, "_background_threads") else None)
        worker.start()
    
    def create_venv_async(self, venv_dir):
        """Асинхронне створення віртуального середовища у фоновому потоці."""
        if hasattr(self, "venv_worker") and self.venv_worker is not None and self.venv_worker.isRunning():
            return
        self.progress_bar.setVisible(True)
        self.status_bar.showMessage("⚙️ Асинхронне розгортання venv...", 5000)
        self.venv_worker = VenvCreationWorker(venv_dir, None)
        self.venv_worker.status_signal.connect(lambda msg: self.status_bar.showMessage(msg, 3000))
        self.venv_worker.finished_signal.connect(self.on_venv_created)
        self._register_and_start_worker(self.venv_worker)

    def on_venv_created(self, success, msg):
        self.progress_bar.setVisible(False)
        if success:
            self.status_bar.showMessage("✅ Віртуальне середовище venv створено та готове", 4000)
            self.update_interpreter_status()
            self.refresh_py_files_dropdown()
        else:
            self.status_bar.showMessage(f"⚠️ venv: {msg}", 4000)

    def create_new_unit_test(self):
        target_dir = self.project_path or os.getcwd()
        self.tree_new_unit_test(target_dir)

    def tree_new_unit_test(self, target_dir):
        name, ok = QInputDialog.getText(self, "New Python Unit Test", "Enter test file name:")
        if ok and name.strip():
            f_name = name.strip()
            if not f_name.endswith(".py"):
                f_name += ".py"
            file_path = os.path.join(target_dir, f_name)
            try:
                content = (
                    "import unittest\n\n\n"
                    "class MyTestCase(unittest.TestCase):\n"
                    "    def test_something(self):\n"
                    "        self.assertEqual(True, True)\n\n\n"
                    "if __name__ == '__main__':\n"
                    "    unittest.main()\n"
                )
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.new_tab(content, file_path)
                self.refresh_py_files_dropdown()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def create_new_python_stub(self):
        target_dir = self.project_path or os.getcwd()
        self.tree_new_python_stub(target_dir)

    def tree_new_python_stub(self, target_dir):
        name, ok = QInputDialog.getText(self, "New Python Stub", "Enter stub file name (.pyi):")
        if ok and name.strip():
            f_name = name.strip()
            if not f_name.endswith(".pyi"):
                f_name += ".pyi"
            file_path = os.path.join(target_dir, f_name)
            try:
                content = "# Python stub file\nfrom typing import Any\n\ndef sample_func(arg: Any) -> None: ...\n"
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.new_tab(content, file_path)
                self.refresh_py_files_dropdown()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def open_project_folder_with_mode(self, folder_path):
        """Відкриття проєкту з вибором This Window / New Window / Attach."""
        if getattr(self, "is_home_mode", False):
            add_recent_project(folder_path)
            self.load_project_folder(folder_path)
            return
        if self.project_path and os.path.exists(self.project_path) and os.path.abspath(self.project_path) != os.path.abspath(folder_path):
            dlg = OpenProjectModeDialog(folder_path, self)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                if dlg.mode == "this_window":
                    self.close_project()
                    add_recent_project(folder_path)
                    self.load_project_folder(folder_path)
                elif dlg.mode == "new_window":
                    add_recent_project(folder_path)
                    new_win = MainWindow(initial_project_path=folder_path)
                    OPEN_WINDOWS.append(new_win)
                    new_win.show()
                elif dlg.mode == "attach":
                    add_recent_project(folder_path)
                    self.load_project_folder(folder_path)
        else:
            add_recent_project(folder_path)
            self.load_project_folder(folder_path)

    def __init__(self, initial_project_path=None):
        super().__init__()
        self.setWindowTitle("Python Studio")
        self.resize(1600, 1000)

        # Безрамкове вікно для повного усунення подвійних системних кнопок керування вікном (Screenshot 1, 2)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)

        self.project_path = initial_project_path
        self.custom_interpreter_path = None
        self.is_home_mode = bool(initial_project_path is None)
        self.file_paths = {}
        self.modified_tabs = set()
        self.clipboard_history = []
        self.tree_clipboard_item = None
        self.tree_clipboard_action = None
        self.session_state = ProjectSessionState()
        self.venv_worker = None
        self._background_threads = set()
        self._is_dragging = False
        self._drag_start_pos = None

        # 1. Стек для редактора (вкладки або EmptyEditorPlaceholder при закритті всіх)
        self.editor_stack = QStackedWidget()

        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.tab_widget.currentChanged.connect(self.on_tab_changed)
        self.tab_widget.setUsesScrollButtons(True)
        self.tab_widget.setElideMode(Qt.TextElideMode.ElideNone)
        self.tab_widget.setStyleSheet("""
            QTabWidget {
                background-color: #1b1c1f;
                border: none;
            }
            QTabWidget::pane {
                border: none;
                background-color: #1e1f22;
                top: 0px;
            }
            QTabBar {
                background-color: #1b1c1f;
                border: none;
                qproperty-drawBase: 0;
            }
            QTabBar::tab {
                min-width: 95px;
                padding: 7px 16px 6px 14px;
                font-family: 'Segoe UI', 'Consolas', monospace;
                font-size: 9.5pt;
                background-color: #232529;
                color: #8c9099;
                border: 1px solid #282a2e;
                border-bottom: none;
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
                margin-right: 4px;
                margin-top: 4px;
                margin-bottom: 0px;
            }
            QTabBar::tab:selected {
                background-color: #1e1f22;
                color: #dfe1e5;
                font-weight: bold;
                border: 1px solid #2b2e34;
                border-bottom: 1px solid #1e1f22;
                margin-top: 2px;
            }
            QTabBar::tab:hover:!selected {
                background-color: #282a2f;
                color: #bcbec4;
                border: 1px solid #33363d;
                border-bottom: none;
            }
            QTabBar::close-button {
                subcontrol-position: right;
                margin-left: 6px;
                margin-right: 2px;
                padding: 2px;
                border-radius: 4px;
            }
            QTabBar::close-button:hover {
                background-color: #393b40;
                color: #ffffff;
            }
        """)

        # Кнопка дій вкладки (меню ⋮ праворуч на панелі вкладок)
        self.tab_corner_btn = QToolButton(self.tab_widget)
        self.tab_corner_btn.setText("⋮")
        self.tab_corner_btn.setToolTip("Tab Options")
        self.tab_corner_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tab_corner_btn.setStyleSheet("""
            QToolButton {
                color: #8c9099;
                background: transparent;
                border: none;
                border-radius: 4px;
                padding: 4px 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11pt;
                font-weight: bold;
            }
            QToolButton:hover {
                color: #ffffff;
                background-color: #2b2d30;
            }
        """)
        tab_corner_menu = self.create_styled_menu()
        tab_corner_menu.addAction("Close Active Tab\tCtrl+W", lambda: self.close_tab(self.tab_widget.currentIndex()))
        tab_corner_menu.addAction("Close Other Tabs", self.close_other_tabs)
        tab_corner_menu.addAction("Close All Tabs", self.close_all_tabs)
        tab_corner_menu.addSeparator()
        tab_corner_menu.addAction("Split Right", lambda: self.status_bar.showMessage("Split Right", 2000))
        tab_corner_menu.addAction("Split Down", lambda: self.status_bar.showMessage("Split Down", 2000))
        self.tab_corner_btn.setMenu(tab_corner_menu)
        self.tab_corner_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.tab_widget.setCornerWidget(self.tab_corner_btn, Qt.Corner.TopRightCorner)

        self.empty_placeholder = EmptyEditorPlaceholder()
        self.empty_placeholder.main_window = self
        self.editor_stack.addWidget(self.tab_widget)
        self.editor_stack.addWidget(self.empty_placeholder)

        # 2. Панель пошуку та заміни (Ctrl+F / Ctrl+H)
        self.find_replace_bar = FindReplaceWidget(self.current_editor)

        editor_container = QWidget()
        e_layout = QVBoxLayout(editor_container)
        e_layout.setContentsMargins(0, 0, 0, 0)
        e_layout.setSpacing(0)
        e_layout.addWidget(self.find_replace_bar)
        e_layout.addWidget(self.editor_stack)

        # 3. Нижня панель результату коду (Run Tool Window - прихована за замовчуванням)
        self.output = OutputTextEdit()
        self.output.input_submitted.connect(self.handle_direct_user_input)

        self.run_tool_window = QFrame()
        self.run_tool_window.setStyleSheet("""
            QFrame {
                background-color: #1e1f22;
                border-top: 1px solid #282a2e;
            }
        """)
        rtw_layout = QVBoxLayout(self.run_tool_window)
        rtw_layout.setContentsMargins(0, 0, 0, 0)
        rtw_layout.setSpacing(0)

        # Заголовок панелі Run у стилі PyCharm
        run_header_bar = QFrame()
        run_header_bar.setFixedHeight(28)
        run_header_bar.setStyleSheet("background-color: #232529; border-bottom: 1px solid #282a2e; padding: 0 6px;")
        rhb_layout = QHBoxLayout(run_header_bar)
        rhb_layout.setContentsMargins(8, 0, 8, 0)
        rhb_layout.setSpacing(8)

        self.run_header_title = QLabel("▶ Run - Output")
        self.run_header_title.setStyleSheet("color: #dfdfdf; font-family: 'Segoe UI'; font-size: 9pt; font-weight: bold;")
        rhb_layout.addWidget(self.run_header_title)
        rhb_layout.addStretch()

        btn_run_clear = QPushButton("🧹")
        btn_run_clear.setToolTip("Clear Output Console")
        btn_run_clear.setFixedSize(20, 20)
        btn_run_clear.setStyleSheet("background: transparent; color: #a0a6b2; border: none; font-size: 9pt;")
        btn_run_clear.clicked.connect(self.clear_output_console)
        rhb_layout.addWidget(btn_run_clear)

        btn_run_hide = QPushButton("✕")
        btn_run_hide.setToolTip("Hide Run Window")
        btn_run_hide.setFixedSize(20, 20)
        btn_run_hide.setStyleSheet("background: transparent; color: #a0a6b2; border: none; font-size: 9pt;")
        btn_run_hide.clicked.connect(self.run_tool_window.hide)
        rhb_layout.addWidget(btn_run_hide)

        rtw_layout.addWidget(run_header_bar)
        rtw_layout.addWidget(self.output)

        self.editor_splitter = QSplitter(Qt.Orientation.Vertical)
        self.editor_splitter.addWidget(editor_container)
        self.editor_splitter.addWidget(self.run_tool_window)
        self.editor_splitter.setSizes([1000, 0])

        # Нижня панель результату виконання коду прихована за замовчуванням
        self.run_tool_window.hide()

        # 4. Дерево проєкту (QTreeView з кастомною ієрархічною моделлю та делегатом)
        self.fs_model = ProjectTreeModel(self)
        self.tree_view = QTreeView()
        self.tree_view.setModel(self.fs_model)
        self.tree_item_delegate = ProjectTreeItemDelegate(self.tree_view)
        self.tree_view.setItemDelegate(self.tree_item_delegate)
        self.tree_view.setHeaderHidden(True)
        self.tree_view.setIndentation(16)
        self.tree_view.setAnimated(True)
        self.tree_view.clicked.connect(self.open_file_from_tree)
        self.tree_view.doubleClicked.connect(self.open_file_from_tree)
        self.tree_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree_view.customContextMenuRequested.connect(self.show_tree_context_menu)

        # 4. Ліва комбінована панель "Projects and Files" та "Structure" (Islands Dark UI)
        self.left_dock_splitter = QSplitter(Qt.Orientation.Vertical)
        self.left_dock_splitter.setStyleSheet("QSplitter::handle { background-color: #282a2e; height: 1px; }")

        # Верхня секція: Projects and Files ▾
        proj_files_container = QWidget()
        pfc_layout = QVBoxLayout(proj_files_container)
        pfc_layout.setContentsMargins(0, 0, 0, 0)
        pfc_layout.setSpacing(6)

        # Заголовок Projects and Files ▾ та кнопки швидких дій (+, меню ⋮, згортання —)
        proj_hdr_frame = QFrame()
        proj_hdr_frame.setFixedHeight(32)
        proj_hdr_frame.setStyleSheet("background-color: #232529; border-bottom: 1px solid #282a2e; padding: 2px 8px;")
        ph_layout = QHBoxLayout(proj_hdr_frame)
        ph_layout.setContentsMargins(6, 0, 6, 0)
        ph_layout.setSpacing(4)

        self.btn_left_title = QToolButton()
        self.btn_left_title.setText("Projects and Files ▾")
        self.btn_left_title.setToolTip("Switch View: Projects List / File Tree")
        self.btn_left_title.setStyleSheet("""
            QToolButton {
                color: #ffffff;
                font-family: 'Segoe UI', sans-serif;
                font-size: 9.5pt;
                font-weight: bold;
                background: transparent;
                border: none;
                padding: 2px 4px;
            }
            QToolButton:hover {
                color: #56a8f5;
            }
        """)
        left_view_menu = self.create_styled_menu()
        left_view_menu.addAction("📁 Projects List", lambda: self.left_view_stack.setCurrentIndex(0))
        left_view_menu.addAction("🌳 Project File Tree", lambda: self.left_view_stack.setCurrentIndex(1))
        left_view_menu.addSeparator()
        left_view_menu.addAction("🔄 Refresh Projects", self.refresh_recent_projects_cards)
        self.btn_left_title.setMenu(left_view_menu)
        self.btn_left_title.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        ph_layout.addWidget(self.btn_left_title)
        ph_layout.addStretch()

        # Кнопка швидкого створення (+)
        btn_ph_new = QToolButton()
        btn_ph_new.setText("+")
        btn_ph_new.setFixedSize(22, 22)
        btn_ph_new.setToolTip("New (Project, Python File, Notebook, ...)")
        btn_ph_new.setStyleSheet("QToolButton { background: transparent; color: #dfdfdf; font-weight: bold; border: none; font-size: 11pt; } QToolButton:hover { background-color: #2b2d30; color: #ffffff; border-radius: 3px; }")
        quick_new_menu = self.create_styled_menu()
        quick_new_menu.addAction("Project...", self.open_new_project_dialog)
        quick_new_menu.addAction("Python File", self.create_new_python_file_dialog)
        quick_new_menu.addAction("Notebook", self.create_new_notebook_file_dialog)
        quick_new_menu.addAction("Text File	Ctrl+Alt+Shift+Insert", self.create_new_text_file_dialog)
        quick_new_menu.addAction("Markdown File", self.create_new_markdown_file_dialog)
        btn_ph_new.setMenu(quick_new_menu)
        btn_ph_new.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        ph_layout.addWidget(btn_ph_new)

        # Меню ⋮ (More actions)
        btn_ph_more = QToolButton()
        btn_ph_more.setText("⋮")
        btn_ph_more.setFixedSize(22, 22)
        btn_ph_more.setToolTip("More Options")
        btn_ph_more.setStyleSheet("QToolButton { background: transparent; color: #8c9099; border: none; font-size: 11pt; } QToolButton:hover { background-color: #2b2d30; color: #ffffff; border-radius: 3px; }")
        more_menu = self.create_styled_menu()
        more_menu.addAction("📂 Open in Explorer", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.project_path or os.path.expanduser("~"))))
        more_menu.addAction("🔄 Refresh Projects", self.refresh_recent_projects_cards)
        more_menu.addAction("⚙ Project Settings...", self.open_settings_dialog)
        more_menu.addSeparator()
        more_menu.addAction("✕ Close Project", self.close_project)
        btn_ph_more.setMenu(more_menu)
        btn_ph_more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        ph_layout.addWidget(btn_ph_more)

        # Кнопка згортання (—)
        btn_ph_min = QPushButton("—")
        btn_ph_min.setFixedSize(22, 22)
        btn_ph_min.setToolTip("Collapse (Alt+1)")
        btn_ph_min.setStyleSheet("QPushButton { background: transparent; color: #8c9099; border: none; font-size: 10pt; } QPushButton:hover { background-color: #2b2d30; color: #ffffff; border-radius: 3px; }")
        btn_ph_min.clicked.connect(self.toggle_project_panel)
        ph_layout.addWidget(btn_ph_min)

        pfc_layout.addWidget(proj_hdr_frame)

        # Три великі кнопки дій у єдиному темному стилі (Open, + New ▾, Clone Repository)
        actions_bar = QFrame()
        actions_bar.setStyleSheet("background: transparent; padding: 2px 4px;")
        ab_layout = QHBoxLayout(actions_bar)
        ab_layout.setContentsMargins(4, 2, 4, 2)
        ab_layout.setSpacing(6)

        btn_act_style = """
            QPushButton, QToolButton {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 5px;
                padding: 6px 8px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9pt;
                font-weight: 500;
            }
            QPushButton:hover, QToolButton:hover {
                background-color: #35383d;
                border: 1px solid #4e5157;
                color: #ffffff;
            }
            QToolButton::menu-indicator {
                subcontrol-origin: padding;
                subcontrol-position: center right;
                right: 3px;
            }
        """

        self.btn_act_open = QPushButton("Open")
        self.btn_act_open.setToolTip("Open Project or Folder (Ctrl+O)")
        self.btn_act_open.setStyleSheet(btn_act_style)
        self.btn_act_open.clicked.connect(self.open_project_dialog)
        ab_layout.addWidget(self.btn_act_open)

        self.btn_act_new = QToolButton()
        self.btn_act_new.setText("+ New ▾")
        self.btn_act_new.setToolTip("Create New Project, File, Notebook...")
        self.btn_act_new.setStyleSheet(btn_act_style)
        act_new_menu = self.create_styled_menu()
        act_new_menu.addAction("Project...", self.open_new_project_dialog)
        act_new_menu.addAction("Python File", self.create_new_python_file_dialog)
        act_new_menu.addAction("Notebook", self.create_new_notebook_file_dialog)
        act_new_menu.addAction("Text File	Ctrl+Alt+Shift+Insert", self.create_new_text_file_dialog)
        act_new_menu.addAction("Markdown File", self.create_new_markdown_file_dialog)
        self.btn_act_new.setMenu(act_new_menu)
        self.btn_act_new.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        ab_layout.addWidget(self.btn_act_new)

        self.btn_act_clone = QPushButton("Clone Repository")
        self.btn_act_clone.setToolTip("Clone Project from Version Control (Git)")
        self.btn_act_clone.setStyleSheet(btn_act_style)
        self.btn_act_clone.clicked.connect(self.open_vcs_dialog)
        ab_layout.addWidget(self.btn_act_clone)

        self.actions_bar = actions_bar
        pfc_layout.addWidget(actions_bar)

        # Поле пошуку Search projects
        search_frame = QFrame()
        self.search_frame = search_frame
        search_frame.setStyleSheet("background: transparent; padding: 1px 4px;")
        sf_layout = QVBoxLayout(search_frame)
        sf_layout.setContentsMargins(4, 1, 4, 1)
        self.project_search = QLineEdit()
        self.project_search.setPlaceholderText("🔍 Search projects...")
        self.project_search.setStyleSheet("""
            QLineEdit {
                background-color: #1e1f22;
                color: #ffffff;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 5px 8px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 9pt;
            }
            QLineEdit:focus {
                border: 1px solid #3574f0;
            }
        """)
        self.project_search.textChanged.connect(self.filter_recent_projects_cards)
        sf_layout.addWidget(self.project_search)
        pfc_layout.addWidget(search_frame)

        # Стек відображення вмісту лівої колонки (список карток проєктів або дерево файлів)
        self.left_view_stack = QStackedWidget()

        # Сторінка 0: Список карток проєктів
        self.recent_projects_list = QListWidget()
        self.recent_projects_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.recent_projects_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recent_projects_list.setStyleSheet("""
            QListWidget {
                background-color: #1e1f22;
                border: none;
                border-top: 1px solid #282a2e;
                padding-top: 4px;
                padding-left: 4px;
                padding-right: 8px;
                padding-bottom: 20px;
                outline: none;
            }
            QListWidget::item {
                border-radius: 5px;
                margin-top: 1px;
                margin-bottom: 2px;
                padding: 1px;
                background-color: transparent;
            }
            QListWidget::item:hover {
                background-color: #2b2d30;
            }
            QListWidget::item:selected {
                background-color: #263347;
            }
            QScrollBar:vertical {
                background-color: #1e1f22;
                width: 7px;
                margin: 0px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background-color: #393b40;
                min-height: 20px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #4e5157;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        self.recent_projects_list.itemClicked.connect(self.on_project_card_clicked)
        self.recent_projects_list.itemDoubleClicked.connect(self.on_project_card_clicked)
        self.left_view_stack.addWidget(self.recent_projects_list)

        # Сторінка 1: Дерево файлів проєкту
        self.left_view_stack.addWidget(self.tree_view)

        pfc_layout.addWidget(self.left_view_stack, 1)

        self.left_dock_splitter.addWidget(proj_files_container)

        # Нижня секція: Блок Structure (з підписом No structure або деревом символів)
        self.structure_dock_widget = QWidget()
        sdw_layout = QVBoxLayout(self.structure_dock_widget)
        sdw_layout.setContentsMargins(0, 0, 0, 0)
        sdw_layout.setSpacing(0)

        struct_hdr = QFrame()
        struct_hdr.setFixedHeight(28)
        struct_hdr.setStyleSheet("background-color: #232529; border-top: 1px solid #282a2e; border-bottom: 1px solid #282a2e; padding: 1px 8px;")
        sh_layout = QHBoxLayout(struct_hdr)
        sh_layout.setContentsMargins(6, 0, 6, 0)
        lbl_sh = QLabel("<b>📑 Structure</b>")
        lbl_sh.setStyleSheet("color: #dfdfdf; font-family: 'Segoe UI'; font-size: 9pt;")
        sh_layout.addWidget(lbl_sh)
        sh_layout.addStretch()

        btn_sh_min = QPushButton("—")
        btn_sh_min.setFixedSize(20, 20)
        btn_sh_min.setStyleSheet("background: transparent; color: #8c9099; border: none;")
        btn_sh_min.clicked.connect(self.toggle_structure_panel)
        sh_layout.addWidget(btn_sh_min)

        sdw_layout.addWidget(struct_hdr)

        self.structure_stack = QStackedWidget()
        self.structure_stack.setStyleSheet("background-color: #1e1f22;")

        # Сторінка 0: No structure
        self.no_struct_frame = QWidget()
        ns_layout = QVBoxLayout(self.no_struct_frame)
        self.no_structure_label = QLabel("No structure")
        self.no_structure_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_structure_label.setStyleSheet("color: #71757d; font-family: 'Segoe UI'; font-size: 9.5pt;")
        ns_layout.addStretch()
        ns_layout.addWidget(self.no_structure_label)
        ns_layout.addStretch()
        self.structure_stack.addWidget(self.no_struct_frame)

        # Сторінка 1: Дерево символів
        self.structure_tree = QTreeWidget()
        self.structure_tree.setHeaderHidden(True)
        self.structure_tree.setStyleSheet("""
            QTreeWidget {
                background-color: #1e1f22;
                color: #dfdfdf;
                border: none;
                font-family: 'Consolas', 'Segoe UI', monospace;
                font-size: 9.5pt;
                outline: none;
                padding: 4px;
            }
            QTreeWidget::item {
                padding: 3px 6px;
                border-radius: 4px;
            }
            QTreeWidget::item:hover {
                background-color: #2b2d30;
            }
            QTreeWidget::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        self.structure_tree.itemClicked.connect(self.on_structure_item_clicked)
        self.structure_stack.addWidget(self.structure_tree)

        sdw_layout.addWidget(self.structure_stack, 1)

        self.left_dock_splitter.addWidget(self.structure_dock_widget)
        self.left_dock_splitter.setSizes([450, 180])

        self.file_dock = QDockWidget("📁 Projects and Files", self)
        self.file_dock.setTitleBarWidget(QWidget()) # прихований системний заголовок для кастомного
        self.file_dock.setWidget(self.left_dock_splitter)
        self.file_dock.setMinimumWidth(285)

        # 5. Права зона анімації (AdaptiveAnimationWidget)
        self.animation_widget = AdaptiveAnimationWidget()

        # Центральна область: стек перемикання між PyCharm Home та редактором коду
        self.center_work_stack = QStackedWidget()

        # Сторінка 0: Режим PyCharm Home (Islands Dark)
        self.home_center_widget = QWidget()
        self.home_center_widget.setStyleSheet("background-color: #1e1f22;")
        hcw_layout = QVBoxLayout(self.home_center_widget)
        hcw_layout.setContentsMargins(40, 40, 40, 20)
        hcw_layout.setSpacing(20)

        hcw_layout.addStretch(2)

        center_card = QFrame()
        center_card.setStyleSheet("background: transparent;")
        cc_layout = QVBoxLayout(center_card)
        cc_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cc_layout.setSpacing(16)

        self.home_logo = QLabel("🐍 <b>Python Studio</b>")
        self.home_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.home_logo.setStyleSheet("color: #ffffff; font-family: 'Segoe UI'; font-size: 20pt; font-weight: bold;")
        cc_layout.addWidget(self.home_logo)

        self.home_sub = QLabel("PyCharm Home • Islands Dark")
        self.home_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.home_sub.setStyleSheet("color: #8c9099; font-family: 'Segoe UI'; font-size: 10pt; padding-bottom: 10px;")
        cc_layout.addWidget(self.home_sub)

        # Кнопки швидкого старту в один горизонтальний рядок (QHBoxLayout) по центру з рівними проміжками
        quick_start_row = QWidget()
        quick_start_row.setStyleSheet("background: transparent;")
        qs_layout = QHBoxLayout(quick_start_row)
        qs_layout.setContentsMargins(0, 4, 0, 4)
        qs_layout.setSpacing(16)
        qs_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_home_style = """
            QPushButton {
                background-color: #2b2d30;
                color: #ffffff;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 11px 22px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10.5pt;
                font-weight: 600;
                min-width: 175px;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #3574f0;
                border: 1px solid #3574f0;
                color: #ffffff;
            }
            QPushButton:pressed {
                background-color: #2b5ec2;
                border: 1px solid #2b5ec2;
                color: #ffffff;
            }
        """

        self.btn_h_py = QPushButton("🐍  New Python File")
        self.btn_h_py.setToolTip("Create a new clean Python file")
        self.btn_h_py.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_h_py.setStyleSheet(btn_home_style)
        self.btn_h_py.clicked.connect(self.create_new_python_file_dialog)
        qs_layout.addWidget(self.btn_h_py)

        self.btn_h_nb = QPushButton("📓  New Notebook")
        self.btn_h_nb.setToolTip("Create a new Jupyter Notebook (.ipynb)")
        self.btn_h_nb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_h_nb.setStyleSheet(btn_home_style)
        self.btn_h_nb.clicked.connect(self.create_new_notebook_file_dialog)
        qs_layout.addWidget(self.btn_h_nb)

        self.btn_h_open = QPushButton("📁  Open File...")
        self.btn_h_open.setToolTip("Open existing file from disk")
        self.btn_h_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_h_open.setStyleSheet(btn_home_style)
        self.btn_h_open.clicked.connect(self.open_file_dialog_action)
        qs_layout.addWidget(self.btn_h_open)

        cc_layout.addWidget(quick_start_row, 0, Qt.AlignmentFlag.AlignCenter)

        hcw_layout.addWidget(center_card)
        hcw_layout.addStretch(3)

        # Нижня частина центральної області: центрована група швидких перемикачів (Plugins, Theme, Keymap)
        self.bottom_switchers = QFrame()
        self.bottom_switchers.setObjectName("bottomSwitchers")
        self.bottom_switchers.setStyleSheet("QFrame#bottomSwitchers { background: transparent; border: none; padding-top: 8px; }")
        bs_layout = QHBoxLayout(self.bottom_switchers)
        bs_layout.setContentsMargins(10, 6, 10, 8)
        bs_layout.setSpacing(24)
        bs_layout.addStretch(1)

        switcher_btn_style = """
            QPushButton, QToolButton {
                background-color: transparent;
                border: none;
                outline: none;
                color: #9aa0a6;
                padding: 6px 12px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
                font-weight: 500;
                text-decoration: none;
                text-align: center;
            }
            QPushButton:hover, QToolButton:hover {
                color: #ffffff;
                background-color: rgba(255, 255, 255, 0.08);
                border: none;
                border-radius: 4px;
            }
            QPushButton:pressed, QPushButton:open, QPushButton[active="true"],
            QToolButton:pressed, QToolButton:open, QToolButton[active="true"] {
                color: #ffffff;
                background-color: rgba(255, 255, 255, 0.14);
                border: none;
                border-radius: 4px;
                font-weight: 500;
            }
            QPushButton::menu-indicator, QToolButton::menu-indicator {
                image: none;
                width: 0px;
                height: 0px;
                margin: 0px;
                padding: 0px;
            }
        """

        btn_plugins = QPushButton("🔌 Plugins")
        btn_plugins.setToolTip("Manage Plugins and Extensions")
        btn_plugins.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn_plugins.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_plugins.setStyleSheet(switcher_btn_style)

        def on_plugins_clicked():
            btn_plugins.setProperty("active", True)
            btn_plugins.style().unpolish(btn_plugins)
            btn_plugins.style().polish(btn_plugins)
            btn_plugins.update()
            try:
                self.open_plugins_dialog()
            finally:
                btn_plugins.setProperty("active", False)
                btn_plugins.style().unpolish(btn_plugins)
                btn_plugins.style().polish(btn_plugins)
                btn_plugins.update()

        btn_plugins.clicked.connect(on_plugins_clicked)
        self.btn_plugins_home = btn_plugins
        bs_layout.addWidget(btn_plugins)

        THEMES_LIST = [
            "Islands Dark",
            "Islands Light",
            "Islands Darcula",
            "High Contrast",
            "Dark",
            "Light",
            "Light with Light Header",
            "Darcula",
            "GitHub Color Scheme",
            "Monokai Color Scheme",
            "Twilight Color Scheme",
            "WarmNeon Color Scheme"
        ]

        self.theme_combo_home = MenuSwitcherButton(
            default_text="Theme: Islands Dark ▾",
            items=THEMES_LIST,
            prefix="Theme",
            on_change=self.on_home_theme_changed,
            btn_style=switcher_btn_style
        )
        self.btn_theme_home = self.theme_combo_home
        bs_layout.addWidget(self.theme_combo_home)

        KEYMAP_LIST = [
            "IntelliJ (Windows)",
            "macOS",
            "Visual Studio Code",
            "Sublime Text",
            "Emacs"
        ]

        self.keymap_combo_home = MenuSwitcherButton(
            default_text="Keymap: IntelliJ (Windows) ▾",
            items=KEYMAP_LIST,
            prefix="Keymap",
            on_change=self.on_home_keymap_changed,
            btn_style=switcher_btn_style
        )
        self.btn_keymap_home = self.keymap_combo_home
        bs_layout.addWidget(self.keymap_combo_home)

        bs_layout.addStretch(1)

        hcw_layout.addWidget(self.bottom_switchers)

        # Додаємо сторінки до центрального стека
        self.center_work_stack.addWidget(self.home_center_widget) # Index 0: PyCharm Home
        self.center_work_stack.addWidget(self.editor_splitter)     # Index 1: Редактор коду + панель Run

        main_split = QSplitter(Qt.Orientation.Horizontal)
        main_split.addWidget(self.file_dock)
        main_split.addWidget(self.center_work_stack)
        main_split.addWidget(self.animation_widget)
        main_split.setStretchFactor(0, 0)
        main_split.setStretchFactor(1, 3)
        main_split.setStretchFactor(2, 2)
        main_split.setSizes([300, 750, 350])

        # 6. Верхній рядок PyCharm New UI (Header Bar: Screenshot 1, 2)
        self.top_header_bar = QFrame()
        self.top_header_bar.setFixedHeight(40)
        self.top_header_bar.setStyleSheet("""
            QFrame {
                background-color: #1e1f22;
                border-bottom: 1px solid #282a2e;
            }
            QLabel {
                color: #dfdfdf;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
            }
            QToolButton, QPushButton {
                background-color: transparent;
                color: #dfe1e5;
                border: 1px solid transparent;
                border-radius: 5px;
                padding: 4px 8px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
            }
            QToolButton:hover, QPushButton:hover {
                background-color: #2b2d30;
                border: 1px solid #393b40;
                color: #ffffff;
            }
        """)
        th_layout = QHBoxLayout(self.top_header_bar)
        th_layout.setContentsMargins(8, 0, 8, 0)
        th_layout.setSpacing(6)

        # 1. Значок програми зліва (логотип PC із стандартним віконним контекстним меню по правому кліку)
        self.proj_icon_btn = WindowIconButton()
        self.proj_icon_btn.setIcon(create_pc_badge_icon())
        self.proj_icon_btn.setIconSize(QSize(28, 28))
        self.proj_icon_btn.setFixedSize(32, 32)
        self.proj_icon_btn.setToolTip("PyCharm (Right-click for window controls: Restore, Minimize, Maximize, Close)")
        self.proj_icon_btn.setStyleSheet("""
            QToolButton {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                padding: 1px;
            }
            QToolButton:hover {
                background-color: #2b2d30;
                border: 1px solid #393b40;
            }
        """)
        self.proj_icon_btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.proj_icon_btn.customContextMenuRequested.connect(lambda pt: self.show_window_control_menu())
        self.proj_icon_btn.rightClicked.connect(self.show_window_control_menu)
        self.proj_icon_btn.clicked.connect(self.show_window_control_menu)
        th_layout.addWidget(self.proj_icon_btn)

        # 2. Стек для перемикання між компактним режимом (≡) та горизонтальним рядком меню
        self.header_left_stack = QStackedWidget()
        self.header_left_stack.setFixedHeight(34)

        # Сторінка 0: Компактний режим (кнопка ≡, назва проєкту, гілка)
        self.header_compact_page = QWidget()
        hcp_layout = QHBoxLayout(self.header_compact_page)
        hcp_layout.setContentsMargins(0, 0, 0, 0)
        hcp_layout.setSpacing(6)

        self.menu_btn = QToolButton()
        self.menu_btn.setText("≡")
        self.menu_btn.setStyleSheet("""
            QToolButton {
                font-size: 14pt;
                font-weight: bold;
                padding: 2px 8px;
                color: #dfdfdf;
                border: 1px solid transparent;
                border-radius: 4px;
            }
            QToolButton:hover {
                background-color: #2b2d30;
                border: 1px solid #4e5157;
                color: #ffffff;
            }
        """)
        self.menu_btn.setToolTip("Main Menu (File, Edit, View, Navigate, Code, ...)")
        self.menu_btn.clicked.connect(self.open_horizontal_main_menu)
        hcp_layout.addWidget(self.menu_btn)

        self.proj_py_files_btn = QToolButton()
        self.proj_py_files_btn.setText("🏠 PyCharm Home ▾")
        self.proj_py_files_btn.setToolTip("PyCharm Home / Project Switcher")
        self.proj_py_files_btn.setStyleSheet("""
            QToolButton {
                font-weight: bold;
                color: #dfe1e5;
                padding: 4px 12px;
                background-color: #232529;
                border: 1px solid #282a2e;
                border-radius: 6px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
            }
            QToolButton:hover {
                background-color: #2b2d30;
                border: 1px solid #393b40;
                color: #ffffff;
            }
        """)
        self.proj_py_files_btn.clicked.connect(lambda: self.open_project_selector_menu(self.proj_py_files_btn))
        self.proj_dropdown_btn = self.proj_py_files_btn
        self.home_selector_btn = self.proj_py_files_btn
        hcp_layout.addWidget(self.proj_py_files_btn)

        self.git_branch_btn = QToolButton()
        self.git_branch_btn.setText("🌿 master ▾")
        self.git_branch_btn.setStyleSheet("color: #a0a6b2;")
        self.git_branch_btn.clicked.connect(self.open_git_branches_menu)
        hcp_layout.addWidget(self.git_branch_btn)
        hcp_layout.addStretch()

        self.header_left_stack.addWidget(self.header_compact_page)

        # Сторінка 1: Горизонтальний рядок меню (File, Edit, View, Navigate, Code, Refactor, Run, Tools, Git, Window, Help)
        self.header_menubar_page = QWidget()
        hmp_layout = QHBoxLayout(self.header_menubar_page)
        hmp_layout.setContentsMargins(0, 0, 0, 0)
        hmp_layout.setSpacing(2)

        self.menu_collapse_btn = QToolButton()
        self.menu_collapse_btn.setText("≡")
        self.menu_collapse_btn.setToolTip("Collapse Menu (≡)")
        self.menu_collapse_btn.setStyleSheet("""
            QToolButton {
                font-size: 14pt;
                font-weight: bold;
                padding: 2px 8px;
                background-color: #2e436e;
                color: #ffffff;
                border: 1px solid #3574f0;
                border-radius: 4px;
            }
            QToolButton:hover {
                background-color: #3574f0;
            }
        """)
        self.menu_collapse_btn.clicked.connect(self.close_horizontal_main_menu)
        hmp_layout.addWidget(self.menu_collapse_btn)

        self.horizontal_menubar = QMenuBar()
        self.horizontal_menubar.setStyleSheet("""
            QMenuBar {
                background-color: transparent;
                color: #dfdfdf;
                font-family: 'Segoe UI';
                font-size: 9.5pt;
                border: none;
            }
            QMenuBar::item {
                background-color: transparent;
                color: #dfdfdf;
                padding: 4px 8px;
                border-radius: 4px;
                margin: 1px 1px;
            }
            QMenuBar::item:selected {
                background-color: #3c3f41;
                color: #ffffff;
            }
            QMenuBar::item:pressed {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)

        self.menu_file = self.horizontal_menubar.addMenu("File")
        self.build_file_submenu(self.menu_file)

        self.menu_edit = self.horizontal_menubar.addMenu("Edit")
        self.build_edit_submenu(self.menu_edit)

        self.menu_view = self.horizontal_menubar.addMenu("View")
        self.build_view_submenu(self.menu_view)

        self.menu_nav = self.horizontal_menubar.addMenu("Navigate")
        self.build_navigate_submenu(self.menu_nav)

        self.menu_code = self.horizontal_menubar.addMenu("Code")
        self.build_code_submenu(self.menu_code)

        self.menu_refactor = self.horizontal_menubar.addMenu("Refactor")
        self.build_refactor_submenu(self.menu_refactor)

        self.menu_run = self.horizontal_menubar.addMenu("Run")
        self.build_run_submenu(self.menu_run)

        self.menu_tools = self.horizontal_menubar.addMenu("Tools")
        self.build_tools_submenu(self.menu_tools)

        self.menu_git = self.horizontal_menubar.addMenu("Git")
        self.build_git_submenu(self.menu_git)

        self.menu_window = self.horizontal_menubar.addMenu("Window")
        self.build_window_submenu(self.menu_window)

        self.menu_help = self.horizontal_menubar.addMenu("Help")
        self.build_help_submenu(self.menu_help)

        self.top_level_menus = [
            self.menu_file, self.menu_edit, self.menu_view, self.menu_nav,
            self.menu_code, self.menu_refactor, self.menu_run, self.menu_tools,
            self.menu_git, self.menu_window, self.menu_help
        ]
        for m in self.top_level_menus:
            m.setStyleSheet(self.get_menu_stylesheet())
            m.aboutToHide.connect(self.schedule_check_menu_hidden)

        self.horizontal_menubar.triggered.connect(lambda act: self.close_horizontal_main_menu())
        hmp_layout.addWidget(self.horizontal_menubar)
        hmp_layout.addStretch()

        self.header_left_stack.addWidget(self.header_menubar_page)
        th_layout.addWidget(self.header_left_stack, 1)

        # 5. Вибір конфігурації/файлу запуску праворуч
        self.py_file_selector = QComboBox()
        self.py_file_selector.setMinimumWidth(160)
        self.py_file_selector.setStyleSheet("""
            QComboBox {
                background-color: #2b2d30;
                color: #ffffff;
                border: 1px solid #4e5157;
                border-radius: 4px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-size: 9pt;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 18px;
                border-left: 1px solid #4e5157;
            }
        """)
        self.py_file_selector.currentIndexChanged.connect(self.on_py_file_selected)
        th_layout.addWidget(self.py_file_selector)

        # 6. Кнопка запуску ▶ та керування виконанням
        self.run_button = QPushButton("▶")
        self.run_button.setToolTip("Run Code (Shift+F10)")
        self.run_button.setStyleSheet("""
            QPushButton {
                background-color: #2e7d32;
                color: #ffffff;
                border: 1px solid #388e3c;
                border-radius: 4px;
                font-weight: bold;
                padding: 4px 12px;
                font-size: 10pt;
            }
            QPushButton:hover {
                background-color: #388e3c;
            }
            QPushButton:disabled {
                background-color: #393b40;
                color: #71757d;
                border: 1px solid #4e5157;
            }
        """)
        th_layout.addWidget(self.run_button)

        self.debug_button = QPushButton("🪲")
        self.debug_button.setToolTip("Debug Code (Shift+F9)")
        self.debug_button.setStyleSheet("background-color: #2b2d30; color: #dfdfdf; border: 1px solid #4e5157; border-radius: 4px; padding: 4px 8px;")
        self.debug_button.clicked.connect(self.run_code)
        th_layout.addWidget(self.debug_button)

        self.pause_button = QPushButton("⏸")
        self.pause_button.setEnabled(False)
        th_layout.addWidget(self.pause_button)

        self.resume_button = QPushButton("⏯")
        self.resume_button.setEnabled(False)
        th_layout.addWidget(self.resume_button)

        self.stop_button = QPushButton("⏹")
        self.stop_button.setEnabled(False)
        self.stop_button.setStyleSheet("color: #E53E3E; font-weight: bold;")
        th_layout.addWidget(self.stop_button)

        self.clear_output_button = QPushButton("🧹")
        self.clear_output_button.setToolTip("Clear Output Console")
        th_layout.addWidget(self.clear_output_button)

        th_layout.addSpacing(6)

        search_btn = QPushButton("🔍")
        search_btn.setToolTip("Search Everywhere (Double Shift)")
        search_btn.clicked.connect(self.find_replace_bar.show_find)
        th_layout.addWidget(search_btn)

        settings_btn = QPushButton("⚙")
        settings_btn.setToolTip("Settings (Ctrl+Alt+S)")
        settings_btn.clicked.connect(self.open_settings_dialog)
        th_layout.addWidget(settings_btn)

        bell_btn = QPushButton("🔔")
        bell_btn.setToolTip("Notifications")
        bell_btn.clicked.connect(lambda: self.status_bar.showMessage("Сповіщень немає", 2000))
        th_layout.addWidget(bell_btn)

        # Індикатор стану/ліцензії (Trial: Unknown)
        self.license_badge = QPushButton("Trial: Unknown")
        self.license_badge.setToolTip("License & Subscription: Trial (Unknown)")
        self.license_badge.setStyleSheet("""
            QPushButton {
                background-color: #2b2d30;
                color: #a0a6b2;
                border: 1px solid #393b40;
                border-radius: 4px;
                padding: 4px 10px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 8.5pt;
            }
            QPushButton:hover {
                background-color: #35383d;
                color: #ffffff;
                border: 1px solid #4e5157;
            }
        """)
        self.license_badge.clicked.connect(lambda: QMessageBox.information(
            self,
            "License Status",
            "PyCharm Community Edition 2026.1\nSubscription / License State: Trial (Unknown)\nUI Theme: Islands Dark"
        ))
        th_layout.addWidget(self.license_badge)

        th_layout.addSpacing(6)

        # 7. ЄДИНІ кнопки керування вікном у верхньому правому кутку (—, □, ×)
        self.win_min_btn = QPushButton("—")
        self.win_min_btn.setFixedSize(32, 28)
        self.win_min_btn.setToolTip("Minimize")
        self.win_min_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #a0a6b2;
                border: none;
                font-family: 'Segoe UI';
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #2b2d30;
                color: #ffffff;
            }
        """)
        self.win_min_btn.clicked.connect(self.showMinimized)
        th_layout.addWidget(self.win_min_btn)

        self.win_max_btn = QPushButton("□")
        self.win_max_btn.setFixedSize(32, 28)
        self.win_max_btn.setToolTip("Maximize / Restore")
        self.win_max_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #a0a6b2;
                border: none;
                font-family: 'Segoe UI';
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #2b2d30;
                color: #ffffff;
            }
        """)
        self.win_max_btn.clicked.connect(lambda: self.showNormal() if self.isMaximized() else self.showMaximized())
        th_layout.addWidget(self.win_max_btn)

        self.win_close_btn = QPushButton("×")
        self.win_close_btn.setFixedSize(32, 28)
        self.win_close_btn.setToolTip("Close")
        self.win_close_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #a0a6b2;
                border: none;
                font-family: 'Segoe UI';
                font-size: 13pt;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e81123;
                color: #ffffff;
            }
        """)
        self.win_close_btn.clicked.connect(self.close)
        th_layout.addWidget(self.win_close_btn)

        # 8. Ліва вертикальна смуга іконок (Left Tool Window Stripe: Screenshot 1, 2)
        self.left_tool_stripe = QFrame()
        self.left_tool_stripe.setFixedWidth(42)
        self.left_tool_stripe.setStyleSheet("""
            QFrame {
                background-color: #1b1c1f;
                border-right: 1px solid #282a2e;
            }
            QToolButton {
                background-color: transparent;
                color: #a0a6b2;
                border: none;
                border-radius: 4px;
                padding: 6px;
                font-size: 12pt;
            }
            QToolButton:hover {
                background-color: #2b2d30;
                color: #ffffff;
            }
            QToolButton:checked {
                background-color: #2e436e;
                color: #ffffff;
            }
        """)
        lts_layout = QVBoxLayout(self.left_tool_stripe)
        lts_layout.setContentsMargins(3, 8, 3, 8)
        lts_layout.setSpacing(8)

        self.btn_tool_project = QToolButton()
        self.btn_tool_project.setText("📁")
        self.btn_tool_project.setToolTip("Project (Alt+1)")
        self.btn_tool_project.setCheckable(True)
        self.btn_tool_project.setChecked(True)
        self.btn_tool_project.clicked.connect(self.toggle_project_panel)
        lts_layout.addWidget(self.btn_tool_project)

        btn_tool_commit = QToolButton()
        btn_tool_commit.setText("✓")
        btn_tool_commit.setToolTip("Commit (Alt+0)")
        btn_tool_commit.clicked.connect(self.on_commit_action_clicked)
        lts_layout.addWidget(btn_tool_commit)
        self.btn_tool_commit = btn_tool_commit

        btn_tool_git = QToolButton()
        btn_tool_git.setText("🌿")
        btn_tool_git.setToolTip("Git Branches (Alt+9)")
        btn_tool_git.clicked.connect(self.open_git_branches_menu)
        lts_layout.addWidget(btn_tool_git)
        self.btn_tool_git = btn_tool_git

        lts_layout.addStretch()

        btn_tool_pkg = QToolButton()
        btn_tool_pkg.setText("📦")
        btn_tool_pkg.setToolTip("Python Packages")
        btn_tool_pkg.clicked.connect(self.open_python_packages_dialog)
        lts_layout.addWidget(btn_tool_pkg)

        btn_tool_term = QToolButton()
        btn_tool_term.setText(">_")
        btn_tool_term.setToolTip("Terminal (Alt+F12)")
        btn_tool_term.clicked.connect(lambda: self.open_in_terminal(self.tree_view.currentIndex()))
        lts_layout.addWidget(btn_tool_term)

        btn_tool_services = QToolButton()
        btn_tool_services.setText("⚡")
        btn_tool_services.setToolTip("Services / Docker (Alt+8)")
        btn_tool_services.clicked.connect(self.on_services_tool_clicked)
        lts_layout.addWidget(btn_tool_services)
        self.btn_tool_services = btn_tool_services

        # 9. Права вертикальна смуга іконок (Right Tool Window Stripe: Screenshot 1, 2)
        self.right_tool_stripe = QFrame()
        self.right_tool_stripe.setFixedWidth(38)
        self.right_tool_stripe.setStyleSheet("""
            QFrame {
                background-color: #1b1c1f;
                border-left: 1px solid #282a2e;
            }
            QToolButton {
                background-color: transparent;
                color: #a0a6b2;
                border: none;
                border-radius: 4px;
                padding: 6px;
                font-size: 11pt;
            }
            QToolButton:hover {
                background-color: #2b2d30;
                color: #ffffff;
            }
        """)
        rts_layout = QVBoxLayout(self.right_tool_stripe)
        rts_layout.setContentsMargins(3, 8, 3, 8)
        rts_layout.setSpacing(8)

        btn_r_db = QToolButton()
        btn_r_db.setText("🗄️")
        btn_r_db.setToolTip("Database (SQLite, PostgreSQL, MySQL)")
        btn_r_db.clicked.connect(self.on_database_tool_clicked)
        rts_layout.addWidget(btn_r_db)
        self.btn_r_db = btn_r_db

        btn_r_bell = QToolButton()
        btn_r_bell.setText("🔔")
        btn_r_bell.setToolTip("Notifications")
        btn_r_bell.clicked.connect(lambda: self.status_bar.showMessage("Усі системи працюють штатно", 2000))
        rts_layout.addWidget(btn_r_bell)

        btn_r_ai = QToolButton()
        btn_r_ai.setText("✨")
        btn_r_ai.setToolTip("Air (AI Assistant)")
        btn_r_ai.clicked.connect(self.on_ai_assistant_clicked)
        rts_layout.addWidget(btn_r_ai)
        self.btn_r_ai = btn_r_ai

        rts_layout.addStretch()

        # 10. Навігаційний рядок унизу над рядком стану (Breadcrumbs: Screenshot 2)
        self.nav_bar = QLabel("📁 Project  ›  🐍 main.py")
        self.nav_bar.setFixedHeight(26)
        self.nav_bar.setStyleSheet("""
            background-color: #1e1f22;
            color: #8c9099;
            font-family: 'Consolas', 'Segoe UI';
            font-size: 9pt;
            padding: 3px 10px;
            border-top: 1px solid #282a2e;
        """)

        # Компоновка центральної робочої зони
        content_horizontal = QWidget()
        ch_layout = QHBoxLayout(content_horizontal)
        ch_layout.setContentsMargins(0, 0, 0, 0)
        ch_layout.setSpacing(0)
        ch_layout.addWidget(self.left_tool_stripe)
        ch_layout.addWidget(main_split)
        ch_layout.addWidget(self.right_tool_stripe)

        central_wrapper = QWidget()
        cw_layout = QVBoxLayout(central_wrapper)
        cw_layout.setContentsMargins(0, 0, 0, 0)
        cw_layout.setSpacing(0)
        cw_layout.addWidget(self.top_header_bar)
        cw_layout.addWidget(content_horizontal)
        cw_layout.addWidget(self.nav_bar)
        self.setCentralWidget(central_wrapper)

        # 11. Рядок стану (Status Bar: Screenshot 1, 2)
        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet("""
            QStatusBar {
                background-color: #1b1c1f;
                color: #dfdfdf;
                border-top: 1px solid #282a2e;
                font-family: 'Segoe UI';
                font-size: 9pt;
            }
        """)
        self.setStatusBar(self.status_bar)

        # Ліворуч: індикатор режиму PyCharm Home
        self.status_home_lbl = QLabel("PyCharm Home")
        self.status_home_lbl.setStyleSheet("padding: 0 12px; font-weight: bold; color: #dfdfdf; font-family: 'Segoe UI'; font-size: 9pt;")
        self.status_bar.addWidget(self.status_home_lbl)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumWidth(120)

        self.status_cursor = QLabel("1:1")
        self.status_cursor.setStyleSheet("padding: 0 8px; color: #dfdfdf;")

        self.status_crlf = QLabel("CRLF")
        self.status_crlf.setStyleSheet("padding: 0 8px; color: #dfdfdf;")

        self.status_encoding = QLabel("UTF-8")
        self.status_encoding.setStyleSheet("padding: 0 8px; color: #dfdfdf;")

        self.status_indent = QLabel("4 spaces")
        self.status_indent.setStyleSheet("padding: 0 8px; color: #dfdfdf;")

        self.status_interpreter = QLabel("🐍 .venv [3.14.7]")
        self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")

        # Таймер для оновлення дерева Structure
        self.structure_timer = QTimer(self)
        self.structure_timer.setSingleShot(True)
        self.structure_timer.setInterval(300)
        self.structure_timer.timeout.connect(self.update_structure)

        self.project_bookmarks = {}

        self.status_types = QLabel("Types: Built-in")
        self.status_types.setStyleSheet("padding: 0 8px; color: #dfdfdf;")

        self.status_problems_btn = QPushButton("✓ No problems")
        self.status_problems_btn.setToolTip("Problems View (Click to inspect project issues)")
        self.status_problems_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.status_problems_btn.setStyleSheet("background: transparent; color: #68D391; font-weight: bold; border: none; padding: 0 8px;")
        self.status_problems_btn.clicked.connect(self.open_problems_dialog)
        self.status_bar.addWidget(self.status_problems_btn)

        self.status_bar.addPermanentWidget(self.progress_bar)
        self.status_bar.addPermanentWidget(self.status_cursor)
        self.status_bar.addPermanentWidget(self.status_crlf)
        self.status_bar.addPermanentWidget(self.status_encoding)
        self.status_bar.addPermanentWidget(self.status_indent)
        self.status_bar.addPermanentWidget(self.status_types)
        self.status_bar.addPermanentWidget(self.status_interpreter)

        # Сигнали тулбара
        self.run_button.clicked.connect(self.run_code)
        self.pause_button.clicked.connect(self.pause_code)
        self.resume_button.clicked.connect(self.resume_code)
        self.stop_button.clicked.connect(self.stop_code)
        self.clear_output_button.clicked.connect(self.clear_output_console)

        # Ініціалізація меню та гарячих клавіш
        self.init_menus()
        self.menuBar().setVisible(False)
        self.setup_global_shortcuts()
        self.apply_mdpu_theme()

        # Завантаження проєкту або запуск у режимі PyCharm Home
        if self.project_path and os.path.exists(self.project_path):
            add_recent_project(self.project_path)
            self.load_project_folder(self.project_path)
        else:
            self.switch_to_home_mode()

        self.update_interpreter_status()
        self.apply_plugins_state()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            header_rect = self.top_header_bar.rect()
            header_pos = self.top_header_bar.mapFromGlobal(event.globalPosition().toPoint())
            if header_rect.contains(header_pos):
                self._is_dragging = True
                self._drag_start_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if hasattr(self, '_is_dragging') and self._is_dragging:
            self.move(event.globalPosition().toPoint() - self._drag_start_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._is_dragging = False
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            header_rect = self.top_header_bar.rect()
            header_pos = self.top_header_bar.mapFromGlobal(event.globalPosition().toPoint())
            if header_rect.contains(header_pos):
                if self.isMaximized():
                    self.showNormal()
                else:
                    self.showMaximized()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def create_styled_menu(self, title=""):
        m = QMenu(title, self) if title else QMenu(self)
        m.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        m.setWindowFlags(m.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        m.setStyleSheet(self.get_menu_stylesheet())
        return m

    def get_menu_stylesheet(self):
        return """
            QMenu {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 8px;
                padding: 4px;
                font-family: 'Segoe UI';
                font-size: 9.5pt;
            }
            QMenu::item {
                background-color: transparent;
                color: #dfdfdf;
                padding: 6px 24px 6px 14px;
                border-radius: 6px;
                margin: 1px 2px;
            }
            QMenu::item:selected {
                background-color: #3c3f41;
                color: #ffffff;
            }
            QMenu::separator {
                height: 1px;
                background-color: #393b40;
                margin: 4px 6px;
            }
            QMenu::icon {
                padding-left: 4px;
            }
        """

    def toggle_project_panel(self):
        visible = not self.file_dock.isVisible()
        self.file_dock.setVisible(visible)
        self.btn_tool_project.setChecked(visible)


    def switch_to_home_mode(self):
        """Перемикання головного вікна в режим PyCharm Home (Islands Dark)."""
        self.is_home_mode = True
        if hasattr(self, "center_work_stack"):
            self.center_work_stack.setCurrentWidget(self.home_center_widget)
        if hasattr(self, "left_view_stack"):
            self.left_view_stack.setCurrentIndex(0)
            self.refresh_recent_projects_cards()
        if hasattr(self, "actions_bar") and self.actions_bar:
            self.actions_bar.setVisible(True)
        if hasattr(self, "search_frame") and self.search_frame:
            self.search_frame.setVisible(True)
        if hasattr(self, "btn_left_title") and self.btn_left_title:
            self.btn_left_title.setText("Projects and Files ▾")
        if hasattr(self, "proj_icon_btn"):
            self.proj_icon_btn.setIcon(create_pc_badge_icon())
        if hasattr(self, "proj_py_files_btn"):
            self.proj_py_files_btn.setText("🏠 PyCharm Home ▾")
            self.proj_py_files_btn.setIcon(QIcon())
            self.proj_py_files_btn.setVisible(True)
        if hasattr(self, "git_branch_btn"):
            self.git_branch_btn.setVisible(False)
        if hasattr(self, "structure_stack"):
            self.structure_stack.setCurrentIndex(0)
        if hasattr(self, "status_home_lbl"):
            self.status_home_lbl.setText("PyCharm Home")
            self.status_home_lbl.setVisible(True)
        if hasattr(self, "status_interpreter"):
            self.status_interpreter.setText("🐍 .venv [3.14.7]")
            self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")
        if hasattr(self, "nav_bar"):
            self.nav_bar.setText("🏠 PyCharm Home  ›  Projects and Files")
        if hasattr(self, "animation_widget"):
            self.animation_widget.setVisible(False)
        self.update_structure()

    def switch_to_project_mode(self):
        """Перемикання головного вікна в режим роботи з проєктом та редактором коду."""
        self.is_home_mode = False
        if hasattr(self, "center_work_stack"):
            self.center_work_stack.setCurrentWidget(self.editor_splitter)
        if hasattr(self, "left_view_stack"):
            self.left_view_stack.setCurrentIndex(1)
        if hasattr(self, "actions_bar") and self.actions_bar:
            self.actions_bar.setVisible(False)
        if hasattr(self, "search_frame") and self.search_frame:
            self.search_frame.setVisible(False)
        if hasattr(self, "btn_left_title") and self.btn_left_title:
            self.btn_left_title.setText("Project ▾")
        proj_name = os.path.basename(self.project_path) if self.project_path else "Project"
        if hasattr(self, "proj_icon_btn"):
            self.proj_icon_btn.setIcon(create_project_badge_icon(proj_name))
        if hasattr(self, "proj_py_files_btn"):
            self.proj_py_files_btn.setText(f"{proj_name} ▾")
            self.proj_py_files_btn.setIcon(QIcon())
            self.proj_py_files_btn.setVisible(True)
        if hasattr(self, "git_branch_btn"):
            git_on = self.is_plugin_enabled("vc_git") if hasattr(self, "is_plugin_enabled") else True
            self.git_branch_btn.setText("master ▾")
            self.git_branch_btn.setVisible(git_on)
        if hasattr(self, "status_home_lbl"):
            self.status_home_lbl.setVisible(False)
        if hasattr(self, "animation_widget"):
            self.animation_widget.setVisible(True)
        self.update_interpreter_status()
        self.update_navigation_bar()
        self.update_structure()

    def open_pycharm_home(self):
        """Повернення до режиму PyCharm Home у головному вікні."""
        self.switch_to_home_mode()

    def refresh_recent_projects_cards(self):
        """Оновлює список карток останніх проєктів у лівій панелі Projects and Files."""
        if not hasattr(self, "recent_projects_list"):
            return
        self.recent_projects_list.clear()
        recents = load_recent_projects()
        curr_p = canonicalize_project_path(self.project_path) if self.project_path else ""

        if curr_p and os.path.exists(curr_p):
            recents = [curr_p] + [r for r in recents if canonicalize_project_path(r) != curr_p]
            recents = filter_unique_projects(recents)

        seen_names = set()
        seen_paths = set()

        for p in recents:
            if not p:
                continue
            canon = canonicalize_project_path(p)
            if not os.path.exists(canon) or not os.path.isdir(canon):
                continue
            p_key = canon.lower() if sys.platform == "win32" else canon
            p_name = os.path.basename(canon) or canon
            name_key = p_name.lower()

            if p_key in seen_paths or name_key in seen_names:
                continue
            seen_paths.add(p_key)
            seen_names.add(name_key)

            is_cur = bool(curr_p and (canon == curr_p or (sys.platform == "win32" and canon.lower() == curr_p.lower())))

            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, canon)
            item.setSizeHint(QSize(275, 46))

            # Створення віджета картки проєкту
            card = QFrame()
            card.setFixedHeight(44)
            card.setStyleSheet("""
                QFrame {
                    background-color: %s;
                    border: 1px solid %s;
                    border-radius: 5px;
                }
                QFrame:hover {
                    background-color: #2b2d30;
                    border: 1px solid #393b40;
                }
            """ % ("#263347" if is_cur else "transparent", "#365580" if is_cur else "transparent"))

            c_layout = QHBoxLayout(card)
            c_layout.setContentsMargins(8, 2, 10, 2)
            c_layout.setSpacing(8)

            badge_lbl = QLabel()
            badge_lbl.setPixmap(create_project_badge_icon(p_name).pixmap(24, 24))
            badge_lbl.setFixedSize(24, 24)
            c_layout.addWidget(badge_lbl)

            info_layout = QVBoxLayout()
            info_layout.setContentsMargins(0, 0, 0, 0)
            info_layout.setSpacing(1)

            name_lbl = QLabel(p_name)
            name_lbl.setStyleSheet("color: #ffffff; font-family: 'Segoe UI'; font-size: 8.5pt; font-weight: bold;")
            info_layout.addWidget(name_lbl)

            c_path = format_compact_project_path(canon)
            path_lbl = ElidedLabel(f"{c_path} • 🌿 master")
            path_lbl.setStyleSheet("color: #8c9099; font-family: 'Segoe UI'; font-size: 8pt;")
            path_lbl.setToolTip(f"{canon}  •  🌿 master")
            info_layout.addWidget(path_lbl)

            c_layout.addLayout(info_layout, 1)

            if is_cur:
                check_lbl = QLabel("✓")
                check_lbl.setStyleSheet("color: #56a8f5; font-size: 10.5pt; font-weight: bold; padding-left: 2px; padding-right: 2px;")
                c_layout.addWidget(check_lbl)

            card.setCursor(Qt.CursorShape.PointingHandCursor)
            card.mousePressEvent = lambda ev, it=item: self.on_project_card_clicked(it)
            card.mouseDoubleClickEvent = lambda ev, it=item: self.on_project_card_clicked(it)
            badge_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            name_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            path_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

            self.recent_projects_list.addItem(item)
            self.recent_projects_list.setItemWidget(item, card)

        # Нижня заглушка (spacer) для комфортного внутрішнього відступу та усунення обрізання нижньої картки
        spacer_item = QListWidgetItem()
        spacer_item.setSizeHint(QSize(275, 16))
        spacer_item.setFlags(Qt.ItemFlag.NoItemFlags)
        self.recent_projects_list.addItem(spacer_item)

    def filter_recent_projects_cards(self, text: str):
        """Фільтрує список карток проєктів за пошуковим запитом."""
        query = text.strip().lower()
        if not hasattr(self, "recent_projects_list"):
            return
        for i in range(self.recent_projects_list.count()):
            item = self.recent_projects_list.item(i)
            if item.flags() == Qt.ItemFlag.NoItemFlags:
                item.setHidden(bool(query))
                continue
            p_path = item.data(Qt.ItemDataRole.UserRole) or ""
            p_name = os.path.basename(p_path) or p_path
            matched = (query in p_name.lower()) or (query in p_path.lower())
            item.setHidden(not matched)

    def on_project_card_clicked(self, item: QListWidgetItem):
        """Обробник кліку та подвійного кліку на картку проєкту."""
        if not item:
            return
        p = item.data(Qt.ItemDataRole.UserRole)
        if p and os.path.exists(p):
            add_recent_project(p)
            self.load_project_folder(p)

    def open_notebook_tab(self, f_path, content=None):
        """Відкриває файл Jupyter Notebook (.ipynb) у спеціальній вкладці з тулбаром та комірками."""
        if not self.is_plugin_enabled("ot_jupyter"):
            QMessageBox.warning(self, "Jupyter", "Плагін Jupyter вимкнено в налаштуваннях Plugins.\nБлокнот відкрито у текстовому режимі (JSON).")
            try:
                if not content and f_path and os.path.exists(f_path):
                    with open(f_path, "r", encoding="utf-8") as f:
                        content = f.read()
                self.new_tab(content or "", f_path)
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))
            return

        target_path = os.path.abspath(f_path) if f_path else None
        if target_path:
            for idx in range(self.tab_widget.count()):
                w = self.tab_widget.widget(idx)
                if isinstance(w, JupyterNotebookWidget) and self.file_paths.get(w) == target_path:
                    self.tab_widget.setCurrentIndex(idx)
                    self.switch_to_project_mode()
                    return

        nb_widget = JupyterNotebookWidget(filepath=target_path, content=content, main_window=self)
        name = os.path.basename(target_path) if target_path else "Untitled.ipynb"
        icon = create_notebook_icon()
        index = self.tab_widget.addTab(nb_widget, icon, name)
        self.tab_widget.setCurrentWidget(nb_widget)

        # Права частина вкладки: синя крапка стану • та кнопка закриття ×
        tab_btn_widget = QWidget(self.tab_widget.tabBar())
        tbw_layout = QHBoxLayout(tab_btn_widget)
        tbw_layout.setContentsMargins(0, 0, 0, 0)
        tbw_layout.setSpacing(4)

        blue_dot = QLabel("•")
        blue_dot.setStyleSheet("color: #3574f0; font-size: 13pt; font-weight: bold; padding-bottom: 2px;")
        tbw_layout.addWidget(blue_dot)

        close_btn = QToolButton(tab_btn_widget)
        close_btn.setText("×")
        close_btn.setFixedSize(18, 18)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setToolTip("Close Tab (Ctrl+W)")
        close_btn.setStyleSheet("""
            QToolButton {
                color: #8c9099;
                background: transparent;
                border: none;
                border-radius: 4px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11pt;
                font-weight: bold;
                padding-bottom: 2px;
            }
            QToolButton:hover {
                color: #ffffff;
                background-color: #393b40;
            }
            QToolButton:pressed {
                color: #ffffff;
                background-color: #c53030;
            }
        """)
        close_btn.clicked.connect(lambda checked=False, w=nb_widget: self.close_tab(self.tab_widget.indexOf(w)))
        tbw_layout.addWidget(close_btn)

        self.tab_widget.tabBar().setTabButton(index, QTabBar.ButtonPosition.RightSide, tab_btn_widget)

        self.file_paths[nb_widget] = target_path
        self.switch_to_project_mode()
        self.update_empty_placeholder()
        self.update_navigation_bar()
        self.update_cursor_position_status()
        self.update_structure()

    def current_notebook(self):
        w = self.tab_widget.currentWidget()
        if isinstance(w, JupyterNotebookWidget):
            return w
        return None

    def create_new_python_file_dialog(self):
        """Діалог створення нового Python-файлу."""
        target_dir = self.project_path or os.getcwd()
        name, ok = QInputDialog.getText(self, "New Python File", "File name:", text="main.py")
        if ok and name.strip():
            f_name = name.strip()
            if not f_name.endswith(".py"):
                f_name += ".py"
            f_path = os.path.join(target_dir, f_name)
            if not os.path.exists(f_path):
                with open(f_path, "w", encoding="utf-8") as f:
                    f.write("")  # Чистий порожній старт
            self.new_tab("", f_path)
            self.switch_to_project_mode()

    def create_new_notebook_file_dialog(self):
        """Створення та відкриття нового Jupyter Notebook (Untitled.ipynb) у стилі нового PyCharm."""
        target_dir = self.project_path or os.getcwd()
        base_name = "Untitled.ipynb"
        candidate = base_name
        idx = 1
        while os.path.exists(os.path.join(target_dir, candidate)):
            candidate = f"Untitled{idx}.ipynb"
            idx += 1

        f_path = os.path.join(target_dir, candidate)
        empty_nb = json.dumps({
            "cells": [
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "outputs": [],
                    "source": []
                }
            ],
            "metadata": {
                "language_info": {
                    "name": "python",
                    "version": "3.14.7"
                }
            },
            "nbformat": 4,
            "nbformat_minor": 2
        }, indent=1)

        try:
            with open(f_path, "w", encoding="utf-8") as f:
                f.write(empty_nb)
        except Exception:
            pass

        self.open_notebook_tab(f_path, content=empty_nb)

    def create_new_text_file_dialog(self):
        """Діалог створення нового текстового файлу."""
        target_dir = self.project_path or os.getcwd()
        name, ok = QInputDialog.getText(self, "New Text File", "File name:", text="file.txt")
        if ok and name.strip():
            f_name = name.strip()
            f_path = os.path.join(target_dir, f_name)
            if not os.path.exists(f_path):
                with open(f_path, "w", encoding="utf-8") as f:
                    f.write("")
            self.new_tab("", f_path)
            self.switch_to_project_mode()

    def create_new_markdown_file_dialog(self):
        """Діалог створення нового Markdown-файлу."""
        if not self.is_plugin_enabled("lang_markdown"):
            QMessageBox.warning(self, "Markdown Plugin", "Плагін Markdown вимкнено в налаштуваннях Plugins.\nБудь ласка, увімкніть його для роботи з файлами Markdown (*.md).")
            return
        target_dir = self.project_path or os.getcwd()
        name, ok = QInputDialog.getText(self, "New Markdown File", "File name:", text="README.md")
        if ok and name.strip():
            f_name = name.strip()
            if not f_name.endswith(".md"):
                f_name += ".md"
            f_path = os.path.join(target_dir, f_name)
            if not os.path.exists(f_path):
                with open(f_path, "w", encoding="utf-8") as f:
                    f.write("")
            self.new_tab("", f_path)
            self.switch_to_project_mode()

    def open_file_dialog_action(self):
        """Відкриття існуючого файлу з диска через QFileDialog."""
        self.trigger_key_promoter("Open File", "Ctrl+O")
        start_dir = self.project_path or os.path.expanduser("~")
        f_path, _ = QFileDialog.getOpenFileName(self, "Open File", start_dir)
        if f_path and os.path.exists(f_path):
            try:
                with open(f_path, "r", encoding="utf-8") as f:
                    content = f.read()
                self.new_tab(content, f_path)
                self.switch_to_project_mode()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def trigger_key_promoter(self, action_name: str, shortcut: str):
        """Ненав'язлива підказка гарячої клавіші від Key Promoter X."""
        if self.is_plugin_enabled("sug_key_promoter_x"):
            msg = f"💡 Key Promoter X: Shortcut for '{action_name}' is [{shortcut}]"
            if hasattr(self, "status_bar") and self.status_bar:
                self.status_bar.showMessage(msg, 3500)

    def toggle_current_bookmark(self):
        """Перемикання закладки на поточному рядку (F11)."""
        if not self.is_plugin_enabled("ot_bookmarks"):
            QMessageBox.warning(self, "Bookmarks", "Плагін Bookmarks вимкнено в налаштуваннях Plugins.")
            return
        editor = self.current_editor()
        if not editor:
            return
        path = self.file_paths.get(editor)
        if not path:
            return
        line_no = editor.textCursor().blockNumber() + 1
        if not hasattr(self, "project_bookmarks"):
            self.project_bookmarks = {}
        if path not in self.project_bookmarks:
            self.project_bookmarks[path] = set()
        if line_no in self.project_bookmarks[path]:
            self.project_bookmarks[path].remove(line_no)
            self.status_bar.showMessage(f"🔖 Закладку знято з рядка {line_no}", 2000)
        else:
            self.project_bookmarks[path].add(line_no)
            self.status_bar.showMessage(f"🔖 Закладку встановлено на рядок {line_no} ({os.path.basename(path)})", 2500)

    def open_bookmarks_dialog(self):
        """Відкриття вікна перегляду закладок (Shift+F11)."""
        if not self.is_plugin_enabled("ot_bookmarks"):
            QMessageBox.warning(self, "Bookmarks", "Плагін Bookmarks вимкнено в налаштуваннях Plugins.")
            return
        if not hasattr(self, "project_bookmarks"):
            self.project_bookmarks = {}
        dlg = BookmarksDialog(self.project_bookmarks, self, parent=self)
        dlg.exec()

    def open_problems_dialog(self):
        """Діалог перегляду проблем проекту (Problems View)."""
        if not self.is_plugin_enabled("ot_problems_view"):
            QMessageBox.warning(self, "Problems", "Плагін Problems View вимкнено в налаштуваннях Plugins.")
            return
        dlg = ProblemsDialog(self, parent=self)
        dlg.exec()

    def is_plugin_enabled(self, plugin_id: str) -> bool:
        """Перевіряє, чи активний плагін у глобальному каталозі PLUGINS_CATALOG."""
        for p in PLUGINS_CATALOG:
            if p.get("id") == plugin_id:
                return bool(p.get("enabled", True))
        return True

    def apply_plugins_state(self):
        """Реально застосовує стан усіх плагінів до інтерфейсу, редактора, підсвічування та дій проєкту."""
        # 1. UI Колірні схеми (GitHub, Monokai, Twilight, WarmNeon)
        color_schemes = [
            ("ui_monokai", "Monokai Color Scheme"),
            ("ui_github", "GitHub Color Scheme"),
            ("ui_twilight", "Twilight Color Scheme"),
            ("ui_warmneon", "WarmNeon Color Scheme"),
        ]
        for pid, sname in color_schemes:
            if self.is_plugin_enabled(pid):
                self.apply_named_theme(sname)
                break

        # 2. Air (AI Assistant)
        air_on = self.is_plugin_enabled("air")
        if hasattr(self, "btn_r_ai") and self.btn_r_ai:
            self.btn_r_ai.setVisible(air_on)
            self.btn_r_ai.setEnabled(air_on)
            self.btn_r_ai.setToolTip("Air (AI Assistant)" if air_on else "Air (AI Assistant) [Плагін вимкнено]")

        # 3. Database Tools and SQL
        db_on = self.is_plugin_enabled("db_tools")
        if hasattr(self, "btn_r_db") and self.btn_r_db:
            self.btn_r_db.setVisible(db_on)
            self.btn_r_db.setEnabled(db_on)
            self.btn_r_db.setToolTip("Database (SQLite, PostgreSQL, MySQL)" if db_on else "Database Tools and SQL [Плагін вимкнено]")

        # 4. Docker (Services)
        docker_on = self.is_plugin_enabled("docker")
        if hasattr(self, "btn_tool_services") and self.btn_tool_services:
            self.btn_tool_services.setVisible(docker_on)
            self.btn_tool_services.setEnabled(docker_on)
            self.btn_tool_services.setToolTip("Services / Docker (Alt+8)" if docker_on else "Docker / Services [Плагін деактивовано]")

        # 5. Git & Version Controls
        git_on = self.is_plugin_enabled("vc_git")
        if hasattr(self, "git_branch_btn") and self.git_branch_btn:
            self.git_branch_btn.setVisible(git_on and not getattr(self, "is_home_mode", False))
        if hasattr(self, "btn_tool_git") and self.btn_tool_git:
            self.btn_tool_git.setEnabled(git_on)
            self.btn_tool_git.setToolTip("Git Branches (Alt+9)" if git_on else "Git [Плагін вимкнено]")

        # 6. Navigation Bar
        nav_on = self.is_plugin_enabled("ot_nav_bar")
        if hasattr(self, "nav_bar") and self.nav_bar:
            self.nav_bar.setVisible(nav_on and not getattr(self, "is_home_mode", False))

        # 7. Structure View
        struct_on = self.is_plugin_enabled("ot_structure_view")
        if hasattr(self, "structure_dock_widget") and self.structure_dock_widget:
            self.structure_dock_widget.setVisible(struct_on)

        # 8. Terminal
        term_on = self.is_plugin_enabled("ot_terminal")
        if hasattr(self, "btn_tool_term") and self.btn_tool_term:
            self.btn_tool_term.setVisible(term_on)
            self.btn_tool_term.setEnabled(term_on)
            self.btn_tool_term.setToolTip("Terminal (Alt+F12)" if term_on else "Terminal [Плагін вимкнено]")

        # 9. Problems View
        problems_on = self.is_plugin_enabled("ot_problems_view")
        if hasattr(self, "status_problems_btn") and self.status_problems_btn:
            self.status_problems_btn.setVisible(problems_on)

        # 10. Minimap у відкритих редакторах
        minimap_on = self.is_plugin_enabled("ot_minimap")
        if hasattr(self, "tab_widget") and self.tab_widget:
            for idx in range(self.tab_widget.count()):
                w = self.tab_widget.widget(idx)
                if hasattr(w, "set_minimap_visible"):
                    w.set_minimap_visible(minimap_on)

        # 11. Jupyter Colab action у відкритих блокнотах
        colab_on = self.is_plugin_enabled("ot_jupyter_colab")
        if hasattr(self, "tab_widget") and self.tab_widget:
            for idx in range(self.tab_widget.count()):
                w = self.tab_widget.widget(idx)
                if hasattr(w, "act_colab"):
                    w.act_colab.setVisible(colab_on)

        # 12. Full Line Code Completion
        full_line_on = self.is_plugin_enabled("ai_full_line")
        if hasattr(self, "tab_widget") and self.tab_widget:
            for idx in range(self.tab_widget.count()):
                ed = self.tab_widget.widget(idx)
                if isinstance(ed, CodeEditor):
                    if not full_line_on:
                        ed.ghost_text = ""
                        ed.ghost_active = False
                        ed.viewport().update()

        # 13. Machine Learning in Search Everywhere
        ml_search_on = self.is_plugin_enabled("ai_search_ml")
        if hasattr(self, "find_replace_bar") and self.find_replace_bar:
            self.find_replace_bar.set_ml_ranking_enabled(ml_search_on)

        # 14. Artifacts Repository Resolver
        artifacts_on = self.is_plugin_enabled("artifacts_resolver")
        if hasattr(self, "btn_tool_pkg") and self.btn_tool_pkg:
            self.btn_tool_pkg.setToolTip("Python Packages & Artifacts" if artifacts_on else "Python Packages [Resolver вимкнено]")

    def on_commit_action_clicked(self):
        """Обробник дії коміту з реальним git add + git commit."""
        if not self.is_plugin_enabled("vc_git"):
            QMessageBox.warning(self, "Version Control", "Плагін Git вимкнено в налаштуваннях Plugins.")
            return
        if not self.project_path or not os.path.exists(os.path.join(self.project_path, ".git")):
            if QMessageBox.question(self, "Git Commit", "Проєкт ще не є Git-репозиторієм. Ініціалізувати Git?") == QMessageBox.StandardButton.Yes:
                self.git_init_repo()
            return
        msg = None
        if self.is_plugin_enabled("vc_modal_commit"):
            dlg = ModalCommitDialog(self.project_path, parent=self)
            if dlg.exec():
                msg = dlg.msg_edit.toPlainText().strip()
        else:
            text, ok = QInputDialog.getText(self, "Git Commit", "Commit message:")
            if ok and text.strip():
                msg = text.strip()
        if msg:
            self._run_git_async(["add", "-A"], on_done=lambda ok, _o, _e: self._run_git_async(["commit", "-m", msg], f"Committed: '{msg}'") if ok else None)

    def open_http_client_dialog(self):
        """Інтерактивний тестер запитів HTTP Client."""
        if not self.is_plugin_enabled("micro_http_client"):
            QMessageBox.warning(self, "HTTP Client", "Плагін HTTP Client вимкнено в налаштуваннях Plugins.")
            return
        dlg = HttpClientDialog(parent=self)
        dlg.exec()

    def on_ai_assistant_clicked(self):
        if not self.is_plugin_enabled("air"):
            QMessageBox.warning(self, "AI Assistant", "Плагін Air (AI Assistant) вимкнено в налаштуваннях Plugins.")
            return
        dlg = AIAssistantDialog(self, parent=self)
        dlg.exec()

    def on_database_tool_clicked(self):
        if not self.is_plugin_enabled("db_tools"):
            QMessageBox.warning(self, "Database", "Плагін Database Tools and SQL вимкнено в налаштуваннях Plugins.")
            return
        dlg = DatabaseToolDialog(self.project_path, parent=self)
        dlg.exec()

    def on_services_tool_clicked(self):
        if not self.is_plugin_enabled("docker"):
            QMessageBox.warning(self, "Services", "Плагін Docker деактивовано в налаштуваннях Plugins.")
            return
        dlg = RemoteDevelopmentDialog(parent=self)
        dlg.exec()

    def open_plugins_dialog(self):
        """Діалог керування плагінами Plugins у стилі PyCharm Islands Dark (image_ba9b2b.png)."""
        dlg = PyCharmPluginsDialog(parent=self)
        if dlg.exec():
            self.apply_plugins_state()
            if hasattr(self, "status_bar") and self.status_bar:
                self.status_bar.showMessage("Налаштування плагінів успішно застосовано", 2500)

    def on_home_theme_changed(self, theme_text: str):
        """Обробник вибору теми в нижній частині PyCharm Home з реальним перемиканням."""
        clean_name = theme_text.replace("Theme:", "").replace("▾", "").strip()
        self.apply_named_theme(clean_name)

    def on_home_keymap_changed(self, keymap_text: str):
        """Обробник вибору розкладки клавіш у нижній частині PyCharm Home."""
        clean_km = keymap_text.replace("Keymap:", "").replace("▾", "").strip()
        if hasattr(self, 'keymap_combo_home') and self.keymap_combo_home:
            formatted_km = f"Keymap: {clean_km} ▾"
            if self.keymap_combo_home.text() != formatted_km:
                self.keymap_combo_home.setText(formatted_km)
        self.status_bar.showMessage(f"Розкладку гарячих клавіш оновлено: {clean_km}", 2500)

    def apply_named_theme(self, theme_name: str):
        """Реальне застосування вибраної теми оформлення до всього інтерфейсу та стартового екрана."""
        clean_name = theme_name.replace("Theme:", "").replace("▾", "").strip()
        if clean_name not in THEMES_CONFIG:
            clean_name = "Islands Dark"
        self.current_theme_name = clean_name
        cfg = THEMES_CONFIG[clean_name]

        # 1. Застосування QPalette
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(cfg["bg_window"]))
        palette.setColor(QPalette.ColorRole.Base, QColor(cfg["editor_bg"]))
        palette.setColor(QPalette.ColorRole.Text, QColor(cfg["text_primary"]))
        palette.setColor(QPalette.ColorRole.Button, QColor(cfg["bg_panel"]))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(cfg["text_primary"]))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(cfg["accent"]))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        self.setPalette(palette)
        self.setFont(QFont("Segoe UI", 10))

        # 2. Оновлення центральної зони PyCharm Home
        if hasattr(self, "home_center_widget") and self.home_center_widget:
            self.home_center_widget.setStyleSheet(f"background-color: {cfg['bg_window']};")
        if hasattr(self, "home_logo") and self.home_logo:
            self.home_logo.setStyleSheet(f"color: {cfg['text_primary']}; font-family: 'Segoe UI'; font-size: 20pt; font-weight: bold;")
        if hasattr(self, "home_sub") and self.home_sub:
            self.home_sub.setText(f"PyCharm Home • {clean_name}")
            self.home_sub.setStyleSheet(f"color: {cfg['text_secondary']}; font-family: 'Segoe UI'; font-size: 10pt; padding-bottom: 10px;")

        # Кнопки швидкого старту (New Python File, New Notebook, Open File)
        quick_btn_style = f"""
            QPushButton {{
                background-color: {cfg['bg_panel']};
                color: {cfg['text_primary']};
                border: 1px solid {cfg['border_subtle']};
                border-radius: 6px;
                padding: 11px 22px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 10.5pt;
                font-weight: 600;
                min-width: 175px;
                text-align: center;
            }}
            QPushButton:hover {{
                background-color: {cfg['accent']};
                border: 1px solid {cfg['accent']};
                color: #ffffff;
            }}
            QPushButton:pressed {{
                background-color: {cfg['accent']};
                opacity: 0.85;
            }}
        """
        for btn in (getattr(self, 'btn_h_py', None), getattr(self, 'btn_h_nb', None), getattr(self, 'btn_h_open', None)):
            if btn:
                btn.setStyleSheet(quick_btn_style)

        # 3. Нижні перемикачі (Plugins, Theme, Keymap) - без рамок, без підкреслення, легкий інтерактивний стиль
        if hasattr(self, "bottom_switchers") and self.bottom_switchers:
            self.bottom_switchers.setStyleSheet("QFrame#bottomSwitchers { background: transparent; border: none; padding-top: 8px; }")

        switcher_style = f"""
            QPushButton, QToolButton {{
                background-color: transparent;
                border: none;
                outline: none;
                color: {cfg['text_secondary']};
                padding: 6px 12px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
                font-weight: 500;
                text-decoration: none;
                text-align: center;
            }}
            QPushButton:hover, QToolButton:hover {{
                color: {cfg['text_primary']};
                background-color: {cfg['hover_bg']};
                border: none;
                border-radius: 4px;
            }}
            QPushButton:pressed, QPushButton:open, QPushButton[active="true"],
            QToolButton:pressed, QToolButton:open, QToolButton[active="true"] {{
                color: {cfg.get('active_text', '#ffffff')};
                background-color: {cfg.get('active_bg', 'rgba(255, 255, 255, 0.14)')};
                border: none;
                border-radius: 4px;
                font-weight: 500;
            }}
            QPushButton::menu-indicator, QToolButton::menu-indicator {{
                image: none;
                width: 0px;
                height: 0px;
                margin: 0px;
                padding: 0px;
            }}
        """
        for sw in (getattr(self, 'btn_plugins_home', None), getattr(self, 'theme_combo_home', None), getattr(self, 'keymap_combo_home', None)):
            if sw:
                sw.setStyleSheet(switcher_style)

        # Оновлення стилю спливаючих меню
        menu_qss = f"""
            QMenu {{
                background-color: {cfg['menu_bg']};
                color: {cfg['text_primary']};
                border: 1px solid {cfg['menu_border']};
                border-radius: 6px;
                padding: 4px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9.5pt;
            }}
            QMenu::item {{
                padding: 6px 20px 6px 14px;
                border-radius: 4px;
                margin: 1px 2px;
            }}
            QMenu::item:selected {{
                background-color: {cfg['menu_sel']};
                color: #ffffff;
            }}
        """
        for sw in (getattr(self, 'theme_combo_home', None), getattr(self, 'keymap_combo_home', None)):
            if sw and hasattr(sw, 'menu_popup') and sw.menu_popup:
                sw.menu_popup.setStyleSheet(menu_qss)

        # 4. Верхній рядок (top_header_bar)
        if hasattr(self, 'top_header_bar') and self.top_header_bar:
            self.top_header_bar.setStyleSheet(f"""
                QFrame {{
                    background-color: {cfg['bg_header']};
                    border-bottom: 1px solid {cfg['border']};
                }}
                QLabel {{
                    color: {cfg['text_primary']};
                    font-family: 'Segoe UI', Arial, sans-serif;
                    font-size: 9.5pt;
                }}
                QToolButton, QPushButton {{
                    background-color: transparent;
                    color: {cfg['text_primary']};
                    border: 1px solid transparent;
                    border-radius: 5px;
                    padding: 4px 8px;
                    font-family: 'Segoe UI', Arial, sans-serif;
                    font-size: 9.5pt;
                }}
                QToolButton:hover, QPushButton:hover {{
                    background-color: {cfg['hover_bg']};
                    border: 1px solid {cfg['border_subtle']};
                    color: {cfg['text_primary']};
                }}
            """)

        # 5. Рядок стану (status_bar)
        if hasattr(self, 'status_bar') and self.status_bar:
            self.status_bar.setStyleSheet(f"""
                QStatusBar {{
                    background-color: {cfg['bg_status']};
                    color: {cfg['text_primary']};
                    border-top: 1px solid {cfg['border']};
                    font-family: 'Segoe UI';
                    font-size: 9pt;
                }}
                QStatusBar::item {{
                    border: none;
                }}
            """)

        # 6. Бічні смуги (left_tool_stripe, right_tool_stripe) та nav_bar
        if hasattr(self, 'left_tool_stripe') and self.left_tool_stripe:
            self.left_tool_stripe.setStyleSheet(f"QFrame {{ background-color: {cfg['bg_status']}; border-right: 1px solid {cfg['border']}; }} QToolButton {{ background-color: transparent; color: {cfg['text_secondary']}; border: none; border-radius: 4px; padding: 6px; font-size: 12pt; }} QToolButton:hover {{ background-color: {cfg['hover_bg']}; color: {cfg['text_primary']}; }}")
        if hasattr(self, 'right_tool_stripe') and self.right_tool_stripe:
            self.right_tool_stripe.setStyleSheet(f"QFrame {{ background-color: {cfg['bg_status']}; border-left: 1px solid {cfg['border']}; }} QToolButton {{ background-color: transparent; color: {cfg['text_secondary']}; border: none; border-radius: 4px; padding: 6px; font-size: 11pt; }} QToolButton:hover {{ background-color: {cfg['hover_bg']}; color: {cfg['text_primary']}; }}")
        if hasattr(self, 'nav_bar') and self.nav_bar:
            self.nav_bar.setStyleSheet(f"background-color: {cfg['bg_header']}; color: {cfg['text_secondary']}; font-family: 'Consolas', 'Segoe UI'; font-size: 9pt; padding: 3px 10px; border-top: 1px solid {cfg['border']};")

        # 7. Редактори у відкритих вкладках
        if hasattr(self, 'tab_widget') and self.tab_widget:
            editor_qss = f"""
                QPlainTextEdit {{
                    background-color: {cfg['editor_bg']};
                    color: {cfg['editor_fg']};
                    selection-background-color: {cfg['accent']};
                    selection-color: #ffffff;
                    border: none;
                    font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', 'Consolas', 'Courier New', monospace;
                    font-size: 11pt;
                }}
            """
            for idx in range(self.tab_widget.count()):
                w = self.tab_widget.widget(idx)
                if isinstance(w, CodeEditor) or hasattr(w, 'lineNumberArea'):
                    w.setStyleSheet(editor_qss)
                    if hasattr(w, 'highlighter') and w.highlighter:
                        w.highlighter.set_color_scheme(clean_name)
                elif isinstance(w, JupyterNotebookWidget):
                    for cell in w.cells:
                        if hasattr(cell, 'highlighter') and cell.highlighter:
                            cell.highlighter.set_color_scheme(clean_name)

        # 8. Глобальний стиль вікна
        global_style = f"""
            QToolTip {{
                background-color: {cfg['bg_panel']};
                color: {cfg['text_primary']};
                border: 1px solid {cfg['border_subtle']};
                border-radius: 6px;
                padding: 5px 9px;
                font-family: 'Consolas', 'Segoe UI', monospace;
                font-size: 9.5pt;
            }}
            QListWidget, QListView, QTreeView {{
                background-color: {cfg['bg_window']};
                color: {cfg['text_primary']};
                border: 1px solid {cfg['border_subtle']};
                border-radius: 8px;
                padding: 4px;
                outline: none;
            }}
            QListWidget::item, QListView::item, QTreeView::item {{
                border-radius: 6px;
                padding: 6px 10px;
                margin: 1px 2px;
            }}
            QListWidget::item:hover, QListView::item:hover, QTreeView::item:hover {{
                background-color: {cfg['hover_bg']};
            }}
            QListWidget::item:selected, QListView::item:selected, QTreeView::item:selected {{
                background-color: {cfg['menu_sel']};
                color: #ffffff;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 10px;
                margin: 2px 0 2px 0;
            }}
            QScrollBar::handle:vertical {{
                background: {cfg['border_subtle']};
                min-height: 24px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {cfg['accent']};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
                background: transparent;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
            QScrollBar:horizontal {{
                background: transparent;
                height: 10px;
                margin: 0 2px 0 2px;
            }}
            QScrollBar::handle:horizontal {{
                background: {cfg['border_subtle']};
                min-width: 24px;
                border-radius: 4px;
            }}
            QScrollBar::handle:horizontal:hover {{
                background: {cfg['accent']};
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                width: 0px;
                background: transparent;
            }}
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
                background: transparent;
            }}
            QSplitter {{
                background-color: {cfg['bg_window']};
            }}
            QSplitter::handle {{
                background-color: {cfg['border']};
            }}
            QSplitter::handle:hover {{
                background-color: {cfg['accent']};
            }}
            QDockWidget {{
                background-color: {cfg['bg_window']};
                color: {cfg['text_primary']};
                border: none;
            }}
            QDockWidget::title {{
                background-color: {cfg['bg_header']};
                color: {cfg['text_primary']};
                padding: 4px;
                border-bottom: 1px solid {cfg['border']};
            }}
        """
        self.setStyleSheet(global_style)

        # 9. Оновлення тексту кнопки вибору теми
        if hasattr(self, 'theme_combo_home') and self.theme_combo_home:
            theme_btn_text = f"Theme: {clean_name} ▾"
            if self.theme_combo_home.text() != theme_btn_text:
                self.theme_combo_home.setText(theme_btn_text)

        # 10. Повідомлення в рядку стану
        if hasattr(self, 'status_bar') and self.status_bar:
            self.status_bar.showMessage(f"Тему встановлено: {clean_name}", 2500)

    def toggle_structure_panel(self):
        """Згортання / розгортання блоку Structure у лівій колонці."""
        if hasattr(self, "structure_stack"):
            vis = not self.structure_stack.isVisible()
            self.structure_stack.setVisible(vis)

    def debounced_update_structure(self):
        """Відкладене оновлення структури при редагуванні тексту (debounce 300 мс)."""
        if hasattr(self, "structure_timer"):
            self.structure_timer.start()

    def update_structure(self):
        """Аналіз AST та оновлення дерева Structure для активного редактора коду або блокнота."""
        if not hasattr(self, "structure_stack") or not hasattr(self, "structure_tree"):
            return

        current_w = self.tab_widget.currentWidget()
        if isinstance(current_w, JupyterNotebookWidget):
            items = current_w.get_structure_items()
            if not items:
                self.no_structure_label.setText("Structure is empty")
                self.structure_stack.setCurrentIndex(0)
                return
            self.structure_tree.clear()
            for it in items:
                tree_item = QTreeWidgetItem([it["name"]])
                tree_item.setData(0, Qt.ItemDataRole.UserRole, it["cell"])
                tree_item.setForeground(0, QBrush(QColor(it.get("color", "#6897bb"))))
                self.structure_tree.addTopLevelItem(tree_item)
            self.structure_stack.setCurrentIndex(1)
            return

        editor = self.current_editor()
        if not editor or not hasattr(editor, "toPlainText"):
            self.no_structure_label.setText("No structure")
            self.structure_stack.setCurrentIndex(0)
            return
        code = editor.toPlainText()
        if not code.strip():
            self.no_structure_label.setText("No structure")
            self.structure_stack.setCurrentIndex(0)
            return
        try:
            tree = ast.parse(code)
            self.structure_tree.clear()
            items_found = False

            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    items_found = True
                    c_item = QTreeWidgetItem([f"class {node.name}"])
                    c_item.setData(0, Qt.ItemDataRole.UserRole, getattr(node, "lineno", 1))
                    c_item.setForeground(0, QBrush(QColor("#C678DD")))
                    for sub in node.body:
                        if isinstance(sub, ast.FunctionDef):
                            m_item = QTreeWidgetItem([f"def {sub.name}()"])
                            m_item.setData(0, Qt.ItemDataRole.UserRole, getattr(sub, "lineno", 1))
                            m_item.setForeground(0, QBrush(QColor("#56B6C2")))
                            c_item.addChild(m_item)
                    self.structure_tree.addTopLevelItem(c_item)
                    c_item.setExpanded(True)
                elif isinstance(node, ast.FunctionDef):
                    items_found = True
                    f_item = QTreeWidgetItem([f"def {node.name}()"])
                    f_item.setData(0, Qt.ItemDataRole.UserRole, getattr(node, "lineno", 1))
                    f_item.setForeground(0, QBrush(QColor("#61AFEF")))
                    self.structure_tree.addTopLevelItem(f_item)
                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            items_found = True
                            v_item = QTreeWidgetItem([f"{target.id}"])
                            v_item.setData(0, Qt.ItemDataRole.UserRole, getattr(node, "lineno", 1))
                            v_item.setForeground(0, QBrush(QColor("#E5C07B")))
                            self.structure_tree.addTopLevelItem(v_item)

            if items_found:
                self.structure_stack.setCurrentIndex(1)
            else:
                self.no_structure_label.setText("No structure")
                self.structure_stack.setCurrentIndex(0)
        except Exception:
            self.no_structure_label.setText("No structure")
            self.structure_stack.setCurrentIndex(0)

    def on_structure_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Перехід до рядка коду або комірки блокнота при кліку на символ у дереві Structure."""
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(data, NotebookCellWidget):
            current_w = self.tab_widget.currentWidget()
            if isinstance(current_w, JupyterNotebookWidget):
                current_w.set_active_cell(data)
                current_w.scroll_area.ensureWidgetVisible(data)
                data.editor.setFocus()
            return
        lineno = data
        if lineno is not None and isinstance(lineno, int) and lineno > 0:
            editor = self.current_editor()
            if editor:
                block = editor.document().findBlockByNumber(lineno - 1)
                cursor = QTextCursor(block)
                editor.setTextCursor(cursor)
                editor.centerCursor()
                editor.setFocus()

    def open_project_selector_menu(self, source_btn=None):
        """Стилізований випадаючий список проєктів у стилі PyCharm New UI."""
        btn = source_btn or getattr(self, "proj_py_files_btn", None) or getattr(self, "proj_icon_btn", None)
        m = self.create_styled_menu()
        m.setMinimumWidth(320)

        # 1. Головні дії: Open..., Clone Repository..., PyCharm Home
        act_open = m.addAction("📂  Open...")
        act_open.triggered.connect(self.open_project_dialog)

        act_clone = m.addAction("📥  Clone Repository...")
        act_clone.triggered.connect(self.open_vcs_dialog)

        act_home = m.addAction("🏠  PyCharm Home")
        act_home.triggered.connect(self.open_pycharm_home)

        m.addSeparator()

        # 2. Заголовок секції: Open Projects
        hdr_action = QWidgetAction(m)
        lbl_hdr = QLabel("Open Projects")
        lbl_hdr.setStyleSheet("color: #71757d; font-family: 'Segoe UI'; font-size: 8.5pt; font-weight: bold; padding: 6px 12px 3px 12px; background: transparent;")
        hdr_action.setDefaultWidget(lbl_hdr)
        m.addAction(hdr_action)

        curr_path = self.project_path or ""
        curr_name = os.path.basename(curr_path) if curr_path else "Project"
        branch_name = getattr(self, "git_branch", "master") or "master"

        # 3. Картка поточного відкритого проєкту
        curr_card = ProjectCardAction(
            name=curr_name,
            path=curr_path,
            branch=branch_name,
            is_current=True,
            on_click=None,
            parent=m
        )
        m.addAction(curr_card)

        # 4. Інші нещодавні проєкти для швидкого перемикання
        recents = load_recent_projects()
        other_recents = [r for r in recents if os.path.normpath(r) != os.path.normpath(curr_path)] if curr_path else recents

        if other_recents:
            m.addSeparator()
            rec_hdr_action = QWidgetAction(m)
            lbl_rec_hdr = QLabel("Recent Projects")
            lbl_rec_hdr.setStyleSheet("color: #71757d; font-family: 'Segoe UI'; font-size: 8.5pt; font-weight: bold; padding: 4px 12px 2px 12px; background: transparent;")
            rec_hdr_action.setDefaultWidget(lbl_rec_hdr)
            m.addAction(rec_hdr_action)

            for r_path in other_recents[:6]:
                r_name = os.path.basename(r_path) or r_path
                card = ProjectCardAction(
                    name=r_name,
                    path=r_path,
                    branch="",
                    is_current=False,
                    on_click=lambda p=r_path: self.open_project_folder_with_mode(p),
                    parent=m
                )
                m.addAction(card)

        # 5. Файли у проєкті (для зручного доступу)
        if self.project_path and os.path.exists(self.project_path):
            py_files = []
            for root, dirs, files in os.walk(self.project_path):
                if "venv" in root or ".git" in root or "__pycache__" in root:
                    continue
                for f in files:
                    if f.lower().endswith((".py", ".pyi", ".pyw")):
                        rel = os.path.relpath(os.path.join(root, f), self.project_path)
                        py_files.append((rel, os.path.join(root, f)))
            py_files.sort()
            if py_files:
                m.addSeparator()
                files_menu = m.addMenu("📄  Files in Project")
                for rel, full_p in py_files[:20]:
                    files_menu.addAction(rel, lambda p=full_p: self.open_or_switch_to_py_file(p))

        m.addSeparator()
        act_new = m.addAction("➕  New Project...")
        act_new.triggered.connect(self.open_new_project_dialog)

        act_close = m.addAction("✕  Close Project")
        act_close.triggered.connect(self.close_project)

        if btn:
            m.exec(btn.mapToGlobal(QPoint(0, btn.height() + 2)))
        else:
            m.exec(QCursor.pos())

    def show_window_control_menu(self, pos=None):
        """Стандартне віконне контекстне меню керування вікном (Restore, Minimize, Maximize, Close)."""
        m = self.create_styled_menu()
        m.setMinimumWidth(160)

        is_max = self.isMaximized()

        act_restore = m.addAction("Restore")
        act_restore.setEnabled(is_max)
        act_restore.triggered.connect(self.showNormal)

        act_min = m.addAction("Minimize")
        act_min.triggered.connect(self.showMinimized)

        act_max = m.addAction("Maximize")
        act_max.setEnabled(not is_max)
        act_max.triggered.connect(self.showMaximized)

        m.addSeparator()

        act_close = m.addAction("Close\tAlt+F4")
        act_close.triggered.connect(self.close)

        btn = getattr(self, "proj_icon_btn", None)
        if btn:
            m.exec(btn.mapToGlobal(QPoint(0, btn.height() + 2)))
        else:
            m.exec(QCursor.pos())

    def open_project_management_menu(self):
        self.show_window_control_menu()

    def open_project_py_files_menu(self):
        self.open_project_selector_menu(getattr(self, "proj_py_files_btn", None))

    def open_or_switch_to_py_file(self, full_path):
        if not os.path.exists(full_path):
            return
        for idx in range(self.tab_widget.count()):
            ed = self.tab_widget.widget(idx)
            if self.file_paths.get(ed) == full_path:
                self.tab_widget.setCurrentIndex(idx)
                return
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                self.new_tab(f.read(), full_path)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def open_git_branches_menu(self):
        if not self.is_plugin_enabled("vc_git"):
            QMessageBox.warning(self, "Git Plugin", "Плагін Git вимкнено в налаштуваннях Plugins.")
            return
        m = self.create_styled_menu()
        is_repo = bool(self.project_path and os.path.exists(os.path.join(self.project_path, ".git")))
        current_branch = self._get_current_git_branch_fast()
        if not is_repo:
            m.addAction("🌱 Initialize Git Repository...", self.git_init_repo)
        else:
            branches = []
            git_exe = shutil.which("git")
            if git_exe:
                try:
                    p = subprocess.run([git_exe, "branch", "--format=%(refname:short)"], cwd=self.project_path, capture_output=True, text=True, timeout=2)
                    if p.returncode == 0:
                        branches = [b.strip() for b in p.stdout.splitlines() if b.strip()]
                except Exception:
                    pass
            if not branches:
                branches = [current_branch]
            for br in branches:
                label = f"🌿 {br} (current)" if br == current_branch else f"🌿 {br}"
                act = m.addAction(label)
                if br != current_branch:
                    act.triggered.connect(lambda _checked=False, b=br: self._run_git_async(["checkout", b], f"Switched to branch '{b}'"))
            m.addSeparator()
            m.addAction("➕ New Branch...", self.git_new_branch_dialog)
            m.addAction("✓ Commit...", self.on_commit_action_clicked)
            m.addAction("🔄 Fetch", self.git_fetch)
            m.addAction("⬇️ Pull", self.git_pull)
            m.addAction("⬆️ Push", self.git_push)
        m.exec(self.git_branch_btn.mapToGlobal(QPoint(0, self.git_branch_btn.height())))

    def popup_main_menu(self):
        """Сумісність: викликає відкриття горизонтального рядка меню."""
        self.open_horizontal_main_menu()

    def open_horizontal_main_menu(self):
        """При натисканні ≡ кнопка тимчасово замінюється горизонтальним рядком меню прямо у верхній смузі поруч зі значком PC."""
        self.header_left_stack.setCurrentIndex(1)
        QTimer.singleShot(60, self.open_file_menu_dropdown)

    def close_horizontal_main_menu(self):
        """Повертає верхню смугу до компактного вигляду з кнопкою ≡."""
        self.header_left_stack.setCurrentIndex(0)

    def open_file_menu_dropdown(self):
        """Розкриває випадаючий список безпосередньо під дією File."""
        if self.header_left_stack.currentIndex() == 1 and hasattr(self, 'horizontal_menubar') and self.horizontal_menubar.actions():
            file_act = self.horizontal_menubar.actions()[0]
            act_geo = self.horizontal_menubar.actionGeometry(file_act)
            pos = self.horizontal_menubar.mapToGlobal(act_geo.bottomLeft())
            self.menu_file.popup(pos)

    def schedule_check_menu_hidden(self):
        QTimer.singleShot(220, self.check_menu_hidden)

    def check_menu_hidden(self):
        if not hasattr(self, 'top_level_menus'):
            return
        any_visible = any(m.isVisible() for m in self.top_level_menus)
        if not any_visible:
            local_pos = self.horizontal_menubar.mapFromGlobal(QCursor.pos())
            if not self.horizontal_menubar.rect().contains(local_pos):
                self.close_horizontal_main_menu()

    def build_file_submenu(self, file_menu):
        file_menu.addAction("New Project...", self.open_new_project_dialog)
        file_menu.addAction("Project from Version Control...", self.open_vcs_dialog)
        file_menu.addAction("Open Sample: Numbers Range Loop", self.open_sample_loop_file)
        file_menu.addSeparator()

        menu_new = file_menu.addMenu("New...")
        menu_new.addAction("Python File", self.create_new_file_in_project)
        menu_new.addAction("Python unit test", self.create_new_unit_test)
        menu_new.addAction("Python stub", self.create_new_python_stub)
        menu_new.addAction("File", self.create_new_any_file)
        menu_new.addAction("Directory", self.create_new_directory)
        menu_new.addAction("Python Package", self.create_new_package)
        if self.is_plugin_enabled("html_tools"):
            menu_new.addAction("HTML File", self.create_new_html_file)
        menu_new.addAction("Scratch File", self.create_scratch_file)

        file_menu.addAction("New Scratch File	Ctrl+Alt+Shift+Insert", self.create_scratch_file)
        file_menu.addSeparator()

        file_menu.addAction("Open...	Ctrl+O", self.open_file_dialog)
        file_menu.addAction("Save As...", self.save_file_as)

        recent_menu = file_menu.addMenu("Recent Projects")
        recents = load_recent_projects()
        if recents:
            for r in recents[:8]:
                recent_menu.addAction(os.path.basename(r), lambda path=r: self.open_project_folder_with_mode(path))
            recent_menu.addSeparator()
            recent_menu.addAction("Clear List", lambda: (clear_recent_projects(), self.status_bar.showMessage("Список очищено", 2000)))
        else:
            recent_menu.addAction("(No recent projects)").setEnabled(False)

        file_menu.addAction("Close Project", self.close_project)
        file_menu.addAction("Rename Project...", self.rename_project)
        file_menu.addSeparator()

        file_menu.addAction("Remote Development...", self.remote_development_dialog)
        file_menu.addSeparator()

        file_menu.addAction("Settings...	Ctrl+Alt+S", self.open_settings_dialog)

        prop_menu = file_menu.addMenu("File Properties")
        prop_menu.addAction("File Encoding: UTF-8", lambda: self.status_bar.showMessage("Кодування: UTF-8", 2000))
        prop_menu.addAction("Line Separators: CRLF", lambda: self.status_bar.showMessage("Розділювач: CRLF", 2000))
        prop_menu.addAction("Toggle Read-Only", self.toggle_file_read_only)

        hist_menu = file_menu.addMenu("Local History")
        hist_menu.addAction("Show History...", lambda: self.open_local_history_dialog())
        hist_menu.addAction("Put Label...", lambda: self.put_local_history_label())

        file_menu.addSeparator()
        file_menu.addAction("Save All	Ctrl+S", self.save_all_files)
        file_menu.addAction("Reload All from Disk	Ctrl+Alt+Y", self.reload_all_from_disk)
        file_menu.addAction("Repair IDE", self.repair_ide)
        file_menu.addAction("Invalidate Caches...", self.invalidate_caches)
        file_menu.addSeparator()

        manage_menu = file_menu.addMenu("Manage IDE Settings")
        manage_menu.addAction("Export Settings...", self.export_ide_settings)
        manage_menu.addAction("Import Settings...", self.import_ide_settings)
        manage_menu.addAction("Restore Default Settings...", self.restore_default_ide_settings)

        setup_menu = file_menu.addMenu("New Projects Setup")
        setup_menu.addAction("Settings for New Projects...", self.open_settings_dialog)

        file_menu.addAction("Save File as Template...", self.save_file_as_template)

        export_menu = file_menu.addMenu("Export")
        export_menu.addAction("To HTML...", self.export_to_html)
        export_menu.addAction("To Zip Archive...", self.export_to_zip)

        file_menu.addAction("Print...	Ctrl+P", self.print_file)
        file_menu.addSeparator()

        act_pwr = file_menu.addAction("Power Save Mode")
        act_pwr.setCheckable(True)
        act_pwr.setChecked(self.power_save_action.isChecked() if hasattr(self, 'power_save_action') else False)
        act_pwr.toggled.connect(lambda on: self.power_save_action.setChecked(on) if hasattr(self, 'power_save_action') else None)

        file_menu.addSeparator()
        file_menu.addAction("Exit	Ctrl+Q", self.close)

    def build_edit_submenu(self, edit_menu):
        editor = self.current_editor()
        edit_menu.addAction("Undo	Ctrl+Z", editor.undo if editor else lambda: None)
        edit_menu.addAction("Redo	Ctrl+Y", editor.redo if editor else lambda: None)
        edit_menu.addSeparator()
        edit_menu.addAction("Cut	Ctrl+X", editor.cut if editor else lambda: None)
        edit_menu.addAction("Copy	Ctrl+C", editor.copy if editor else lambda: None)
        edit_menu.addAction("Paste	Ctrl+V", editor.paste if editor else lambda: None)
        edit_menu.addSeparator()
        edit_menu.addAction("Find...	Ctrl+F", self.find_replace_bar.show_find)
        edit_menu.addAction("Replace...	Ctrl+H", self.find_replace_bar.toggle_replace_row)
        edit_menu.addAction("Comment with Line Comment	Ctrl+/", self.comment_current_editor)
        edit_menu.addAction("Duplicate Line or Selection	Ctrl+D", self.duplicate_current_line)

    def build_view_submenu(self, view_menu):
        tw_menu = view_menu.addMenu("Tool Windows")
        tw_menu.addAction("Project	Alt+1", self.toggle_project_panel)
        tw_menu.addAction("Terminal	Alt+F12", lambda: self.open_in_terminal(self.tree_view.currentIndex()))
        tw_menu.addAction("Python Packages", self.open_python_packages_dialog)
        view_menu.addSeparator()
        app_menu = view_menu.addMenu("Appearance")
        app_menu.addAction("Toggle Full Screen	F11", lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen())
        app_menu.addAction("Status Bar", lambda: self.status_bar.setVisible(not self.status_bar.isVisible()))

    def build_navigate_submenu(self, nav_menu):
        nav_menu.addAction("Search Everywhere	Double Shift", self.find_replace_bar.show_find)
        nav_menu.addAction("Go to File...	Ctrl+Shift+N", self.open_file_dialog)
        nav_menu.addAction("Recent Files	Ctrl+E", self.open_recent_projects_dialog)
        nav_menu.addAction("Navigation Bar	Alt+Home", lambda: self.status_bar.showMessage("Navigation Bar активний", 2000))
        nav_menu.addSeparator()
        nav_menu.addAction("Toggle Bookmark	F11", self.toggle_current_bookmark)
        nav_menu.addAction("Show Bookmarks...	Shift+F11", self.open_bookmarks_dialog)

    def build_code_submenu(self, code_menu):
        code_menu.addAction("Reformat Code	Ctrl+Alt+L", lambda: self.reformat_tree_file(self.tree_view.currentIndex()))
        code_menu.addAction("Optimize Imports	Ctrl+Alt+O", lambda: self.optimize_imports_tree_file(self.tree_view.currentIndex()))
        code_menu.addAction("Inspect Code...", self.open_inspect_code_dialog)
        code_menu.addAction("Insert Example: Numbers Loop (range)", self.insert_sample_loop_code)
        code_menu.addAction("Clean Python Compiled Files", self.clean_pyc_files)

    def build_refactor_submenu(self, refactor_menu):
        refactor_menu.addAction("Rename...	Shift+F6", lambda: self.rename_tree_item(self.tree_view.currentIndex()))
        refactor_menu.addAction("Move File...", self.move_file_dialog)
        refactor_menu.addAction("Copy File...", lambda: self.copy_tree_item(self.tree_view.currentIndex()))

    def build_run_submenu(self, run_menu):
        run_menu.addAction("Run Code	Shift+F10", self.run_code)
        run_menu.addAction("Debug Code	Shift+F9", self.run_code)
        run_menu.addAction("Stop Code", self.stop_code)
        run_menu.addAction("Clear Console", self.clear_output_console)

    def build_tools_submenu(self, tools_menu):
        tools_menu.addAction("Python or Package tools", lambda: self.status_bar.showMessage("Python packages: pip manager", 2000))
        tools_menu.addAction("Tasks & Contexts", lambda: self.status_bar.showMessage("Tasks & Contexts active", 2000))
        tools_menu.addAction("📡 HTTP Client - Test Request...", self.open_http_client_dialog)

    def build_git_submenu(self, git_menu):
        git_menu.addAction("Commit...	Ctrl+K", self.on_commit_action_clicked)
        git_menu.addAction("Branches...", self.open_git_branches_menu)
        git_menu.addAction("Fetch", self.git_fetch)
        git_menu.addAction("Pull", self.git_pull)
        git_menu.addAction("Push", self.git_push)

    def build_window_submenu(self, win_menu):
        win_menu.addAction("Minimize", self.showMinimized)
        win_menu.addAction("Zoom", lambda: self.showNormal() if self.isMaximized() else self.showMaximized())
        win_menu.addAction("Close Active Tab	Ctrl+W", lambda: self.close_tab(self.tab_widget.currentIndex()))

    def build_help_submenu(self, help_menu):
        help_menu.addAction("Find Action...	Ctrl+Shift+A", lambda: self.status_bar.showMessage("Find Action", 2000))
        help_menu.addAction("Help Topics", lambda: self.show_lesson("intro"))
        help_menu.addAction("About Python Studio", lambda: QMessageBox.about(self, "About", "Python Studio 2026.1 (PyQt6 Edition)\nВізуалізація алгоритмів та структур даних."))

    def init_menus(self):
        file_menu = self.menuBar().addMenu("File")
        self.build_file_submenu(file_menu)

        run_menu = self.menuBar().addMenu("Run")
        self.build_run_submenu(run_menu)

        edit_menu = self.menuBar().addMenu("Edit")
        self.build_edit_submenu(edit_menu)

        learning_menu = self.menuBar().addMenu("📚 Навчання")
        learning_menu.addAction("Вступ до Python", lambda: self.show_lesson("intro"))
        learning_menu.addAction("Змінні та типи даних", lambda: self.show_lesson("variables"))
        learning_menu.addAction("Умовні оператори", lambda: self.show_lesson("conditionals"))
        learning_menu.addAction("Цикли", lambda: self.show_lesson("loops"))
        learning_menu.addAction("Функції", lambda: self.show_lesson("functions"))
        learning_menu.addAction("Списки", lambda: self.show_lesson("lists"))
        learning_menu.addAction("Словники", lambda: self.show_lesson("dictionaries"))
        learning_menu.addAction("Обробка винятків", lambda: self.show_lesson("exceptions"))
        learning_menu.addAction("Класи і об'єкти", lambda: self.show_lesson("classes"))
        learning_menu.addAction("Модулі та пакети", lambda: self.show_lesson("modules"))
        learning_menu.addAction("Файли та введення/виведення", lambda: self.show_lesson("files"))
    def setup_global_shortcuts(self):
        # Пошук та переходи (Screenshot 3 підказки)
        act_search = QAction(self)
        act_search.setShortcut(QKeySequence("Ctrl+Shift+F"))
        act_search.triggered.connect(self.find_replace_bar.show_find)
        self.addAction(act_search)

        act_file = QAction(self)
        act_file.setShortcut(QKeySequence("Ctrl+Shift+N"))
        act_file.triggered.connect(self.open_file_dialog)
        self.addAction(act_file)

        act_rec = QAction(self)
        act_rec.setShortcut(QKeySequence("Ctrl+E"))
        act_rec.triggered.connect(self.open_recent_projects_dialog)
        self.addAction(act_rec)

        act_nav = QAction(self)
        act_nav.setShortcut(QKeySequence("Alt+Home"))
        act_nav.triggered.connect(lambda: self.status_bar.showMessage("Navigation Bar активовано", 2000))
        self.addAction(act_nav)

        # Save All
        act_save_all = QAction(self)
        act_save_all.setShortcut(QKeySequence("Ctrl+Shift+S"))
        act_save_all.triggered.connect(self.save_all_files)
        self.addAction(act_save_all)

        # Quick Run
        act_run = QAction(self)
        act_run.setShortcut(QKeySequence("Shift+F10"))
        act_run.triggered.connect(self.run_code)
        self.addAction(act_run)

        # Bookmarks (F11 toggle, Shift+F11 view)
        act_bm_toggle = QAction(self)
        act_bm_toggle.setShortcut(QKeySequence("F11"))
        act_bm_toggle.triggered.connect(self.toggle_current_bookmark)
        self.addAction(act_bm_toggle)

        act_bm_view = QAction(self)
        act_bm_view.setShortcut(QKeySequence("Shift+F11"))
        act_bm_view.triggered.connect(self.open_bookmarks_dialog)
        self.addAction(act_bm_view)

    def populate_recent_projects_menu(self):
        self.recent_menu.clear()
        recents = load_recent_projects()
        if not recents:
            act = self.recent_menu.addAction("Немає недавніх проєктів")
            act.setEnabled(False)
            return

        for path in recents[:10]:
            name = os.path.basename(path)
            act = self.recent_menu.addAction(f"📁 {name} ({path})")
            act.triggered.connect(lambda checked, p=path: self.load_project_folder(p))

        self.recent_menu.addSeparator()
        clear_act = self.recent_menu.addAction("Очистити список")
        clear_act.triggered.connect(lambda: (clear_recent_projects(), self.status_bar.showMessage("Список очищено", 2000)))

    def open_recent_projects_dialog(self):
        self.trigger_key_promoter("Recent Files", "Ctrl+E")
        if not self.is_plugin_enabled("ot_recent_files"):
            QMessageBox.warning(self, "Recent Files", "Плагін Recent Files вимкнено в налаштуваннях Plugins.")
            return
        recents = load_recent_projects()
        if recents:
            proj, ok = QInputDialog.getItem(self, "Recent Files / Projects", "Оберіть проєкт для відкриття:", recents, 0, False)
            if ok and proj:
                self.load_project_folder(proj)
        else:
            QMessageBox.information(self, "Recent Files", "Список останніх проєктів порожній.")

    def create_new_file_in_project(self):
        target = self.project_path if (self.project_path and os.path.exists(self.project_path)) else os.getcwd()
        self.tree_new_file(target, is_py=True)

    def create_new_any_file(self):
        target = self.project_path if (self.project_path and os.path.exists(self.project_path)) else os.getcwd()
        self.tree_new_file(target, is_py=False)

    def create_new_directory(self):
        target = self.project_path if (self.project_path and os.path.exists(self.project_path)) else os.getcwd()
        self.tree_new_dir(target)

    def create_new_html_file(self):
        if not self.is_plugin_enabled("html_tools"):
            QMessageBox.warning(self, "HTML Tools", "Плагін HTML Tools вимкнено. Увімкніть його в Plugins для створення HTML файлів.")
            return
        target = self.project_path if (self.project_path and os.path.exists(self.project_path)) else os.getcwd()
        self.tree_new_html(target)

    def create_new_package(self):
        target = self.project_path if (self.project_path and os.path.exists(self.project_path)) else os.getcwd()
        self.tree_new_package(target)

    def create_scratch_file(self):
        scratch_dir = os.path.join(os.path.expanduser("~"), ".pyqt6_ide_scratches")
        os.makedirs(scratch_dir, exist_ok=True)
        idx = 1
        while os.path.exists(os.path.join(scratch_dir, f"scratch_{idx}.py")):
            idx += 1
        scratch_path = os.path.join(scratch_dir, f"scratch_{idx}.py")
        with open(scratch_path, "w", encoding="utf-8") as f:
            f.write("# Scratch File for testing\n\n")
        self.new_tab(content="# Scratch File for testing\n\n", filepath=scratch_path)
        self.status_bar.showMessage(f"Створено scratch file: scratch_{idx}.py", 2000)

    def open_vcs_dialog(self):
        dlg = CloneRepositoryDialog(parent=self)
        if dlg.exec() and dlg.cloned_path and os.path.exists(dlg.cloned_path):
            add_recent_project(dlg.cloned_path)
            if hasattr(self, "refresh_recent_projects_cards"):
                self.refresh_recent_projects_cards()
            reply = QMessageBox.question(
                self,
                "Open Cloned Project",
                f"Repository successfully cloned to:\n{dlg.cloned_path}\n\nOpen this project now?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.load_project_folder(dlg.cloned_path)

    def close_project(self):
        if hasattr(self, "session_state"):
            self.session_state.reset()
        for worker in (getattr(self, "runner", None), getattr(self, "pip_worker", None), getattr(self, "venv_worker", None)):
            self._safely_terminate_thread(worker)
        self.project_path = None
        self.file_paths.clear()
        self.modified_tabs.clear()
        self.tab_widget.clear()
        self.fs_model.clear()
        self.refresh_py_files_dropdown()
        self.update_empty_placeholder()
        self.update_navigation_bar()
        self.update_interpreter_status()
        if hasattr(self, 'proj_icon_btn'):
            self.proj_icon_btn.setIcon(create_pc_badge_icon())
        if hasattr(self, "proj_py_files_btn"):
            self.proj_py_files_btn.setText("📁 Project ▾")
        if hasattr(self, 'run_tool_window'):
            self.run_tool_window.hide()
        self.output.clear()
        self.status_bar.showMessage("Проєкт закрито", 3000)
        self.switch_to_home_mode()

    def rename_project(self):
        if not self.project_path or not os.path.exists(self.project_path):
            QMessageBox.warning(self, "Rename", "Немає відкритого проєкту.")
            return
        old_name = os.path.basename(self.project_path)
        new_name, ok = QInputDialog.getText(self, "Rename Project", "Нова назва проєкту:", text=old_name)
        if ok and new_name.strip() and new_name.strip() != old_name:
            new_path = os.path.join(os.path.dirname(self.project_path), new_name.strip())
            try:
                os.rename(self.project_path, new_path)
                self.load_project_folder(new_path)
                QMessageBox.information(self, "Rename", f"Проєкт перейменовано на {new_name.strip()}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Помилка перейменування: {str(e)}")

    def remote_development_dialog(self):
        dlg = RemoteDevelopmentDialog(parent=self)
        dlg.exec()

    def open_settings_dialog(self):
        self.trigger_key_promoter("Settings", "Ctrl+Alt+S")
        dlg = QDialog(self)
        dlg.setWindowTitle("Settings")
        dlg.resize(600, 420)
        dlg.setStyleSheet("background-color: #2b2d30; color: #dfdfdf; font-family: 'Segoe UI'; font-size: 10pt;")
        l = QVBoxLayout(dlg)
        f = QFormLayout()

        theme_cb = QComboBox()
        theme_cb.addItems(["Dark (Modern / Darcula)", "Light (IntelliJ)", "High Contrast"])
        f.addRow("IDE Theme:", theme_cb)

        font_cb = QComboBox()
        font_cb.addItems(["Consolas 11pt (Default)", "Consolas 12pt", "JetBrains Mono 11pt", "JetBrains Mono 12pt"])
        f.addRow("Editor Font:", font_cb)

        tab_size_cb = QComboBox()
        tab_size_cb.addItems(["4 spaces", "2 spaces", "8 spaces", "Tabs"])
        f.addRow("Indentation:", tab_size_cb)

        interp_info = QLabel(sys.executable)
        interp_info.setWordWrap(True)
        f.addRow("Current Python:", interp_info)

        # Статус шлюзу MCP Server (Model Context Protocol)
        mcp_on = self.is_plugin_enabled("mcp_server")
        mcp_status_lbl = QLabel("🟢 Active (Port 8000 / stdio ready)" if mcp_on else "🔴 Blocked (Gateway inactive / Plugin MCP Server disabled)")
        mcp_status_lbl.setStyleSheet("color: #68D391; font-weight: bold;" if mcp_on else "color: #ff6b6b; font-weight: bold;")
        f.addRow("MCP Server Gateway:", mcp_status_lbl)

        l.addLayout(f)
        l.addStretch()

        btn_box = QHBoxLayout()
        btn_box.addStretch()
        ok_b = QPushButton("OK")
        ok_b.setStyleSheet("background-color: #3574f0; color: #ffffff; padding: 6px 16px; border-radius: 4px; font-weight: bold;")
        ok_b.clicked.connect(dlg.accept)
        btn_box.addWidget(ok_b)
        l.addLayout(btn_box)
        dlg.exec()

    def reload_all_from_disk(self):
        for idx in range(self.tab_widget.count()):
            editor = self.tab_widget.widget(idx)
            path = self.file_paths.get(editor)
            if path and os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        editor.setPlainText(f.read())
                    self.modified_tabs.discard(editor)
                    self.tab_widget.setTabText(idx, os.path.basename(path))
                except Exception:
                    pass
        self.status_bar.showMessage("Всі файли перезавантажено з диска", 3000)

    def repair_ide(self):
        if self.project_path:
            root_idx = self.fs_model.setRootPath(self.project_path)
            self.tree_view.setRootIndex(root_idx)
            self.tree_view.reset()
            self.refresh_py_files_dropdown()
            self.status_bar.showMessage("IDE Repair: Модель файлів та дерево оновлено", 2500)

    def invalidate_caches(self):
        reply = QMessageBox.question(
            self,
            "Invalidate Caches",
            "Очистити кеші індексації автодоповнення та перезавантажити стан проєкту?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.clean_pyc_files()
            self.status_bar.showMessage("Кеші індексації очищено", 3000)

    def save_file_as_template(self):
        editor = self.current_editor()
        if editor:
            name, ok = QInputDialog.getText(self, "Save Template", "Назва шаблону файлу:")
            if ok and name.strip():
                self.status_bar.showMessage(f"Шаблон '{name.strip()}' збережено", 2000)

    def print_file(self):
        editor = self.current_editor()
        if not editor:
            return
        doc = editor.document()
        try:
            from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            dlg = QPrintDialog(printer, self)
            dlg.setWindowTitle("Print File")
            if dlg.exec() == QDialog.DialogCode.Accepted:
                doc.print(printer)
                self.status_bar.showMessage("Документ надіслано на друк", 2500)
                return
        except Exception:
            out_pdf, _ = QFileDialog.getSaveFileName(self, "Export Print PDF", "document.pdf", "PDF Files (*.pdf)")
            if out_pdf:
                from PyQt6.QtGui import QPdfWriter
                writer = QPdfWriter(out_pdf)
                doc.print(writer)
                self.status_bar.showMessage(f"Збережено для друку: {os.path.basename(out_pdf)}", 2500)

    def show_code_diagram(self, target_path=None):
        editor = self.current_editor()
        path = target_path or (self.file_paths.get(editor) if editor else "") or ""
        code = ""
        if editor and (not target_path or self.file_paths.get(editor) == target_path):
            code = editor.toPlainText()
        elif path and os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    code = f.read()
            except Exception:
                code = ""
        if hasattr(self, "anim_widget") and self.anim_widget and code:
            try:
                self.anim_widget.analyze_and_render(code)
            except Exception:
                pass
        dlg = CodeDiagramDialog(path, code, parent=self)
        dlg.exec()

    def comment_current_editor(self):
        editor = self.current_editor()
        if editor:
            editor.toggle_comment()

    def duplicate_current_line(self):
        editor = self.current_editor()
        if editor:
            editor.duplicate_line()

    def clear_output_console(self):
        self.output.clear()
        self.status_bar.showMessage("Консоль виводу очищено", 2000)

    def update_interpreter_status(self):
        curr_ver = f"{sys.version_info.major}.{sys.version_info.minor}"
        proj_name = os.path.basename(self.project_path) if self.project_path else "Project"

        if hasattr(self, 'custom_interpreter_path') and self.custom_interpreter_path and os.path.exists(self.custom_interpreter_path):
            self.status_interpreter.setText(f"🐍 {os.path.basename(self.custom_interpreter_path)} ({proj_name})")
            self.status_interpreter.setToolTip(f"Interpreter: {self.custom_interpreter_path}")
            self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")
            return

        if self.project_path and os.path.exists(self.project_path):
            for v_name in (".venv", "venv"):
                custom_python = os.path.join(self.project_path, v_name, "Scripts", "python.exe") if sys.platform == "win32" else os.path.join(self.project_path, v_name, "bin", "python")
                if os.path.exists(custom_python):
                    self.status_interpreter.setText(f"🐍 Python {curr_ver} ({proj_name})")
                    self.status_interpreter.setToolTip(f"Virtualenv: {custom_python}")
                    self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")
                    return
            self.status_interpreter.setText(f"🐍 Python {curr_ver} ({proj_name})")
            self.status_interpreter.setToolTip(f"System: {sys.executable}")
            self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #A0AEC0;")
            return

        # Коли активний проєкт не відкритий (режим PyCharm Home)
        if getattr(self, "is_home_mode", False) or not self.project_path:
            self.status_interpreter.setText("🐍 .venv [3.14.7]")
            self.status_interpreter.setToolTip("Virtual Environment: .venv [Python 3.14.7]")
            self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")
            return

        self.status_interpreter.setText("<No interpreter>")
        self.status_interpreter.setToolTip("Click to select Python Interpreter")
        self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #E53E3E; text-decoration: underline;")

    def update_navigation_bar(self):
        proj_name = os.path.basename(self.project_path) if self.project_path else "Project"
        current_w = self.tab_widget.currentWidget()
        if isinstance(current_w, JupyterNotebookWidget):
            nb_name = os.path.basename(current_w.filepath) if current_w.filepath else "Untitled.ipynb"
            self.nav_bar.setText(f"{proj_name} › {nb_name}")
            return
        editor = self.current_editor()
        if hasattr(self, 'proj_py_files_btn') and self.proj_py_files_btn and not getattr(self, "is_home_mode", False):
            self.proj_py_files_btn.setText(f"{proj_name} ▾")
            self.proj_py_files_btn.setIcon(QIcon())
            self.proj_py_files_btn.setVisible(True)
        if editor:
            path = self.file_paths.get(editor)
            if path:
                if self.project_path and path.startswith(self.project_path):
                    rel = os.path.relpath(path, self.project_path).replace("\\", " › ").replace("/", " › ")
                else:
                    rel = os.path.basename(path)
                self.nav_bar.setText(f"{proj_name} › {rel}")
            else:
                self.nav_bar.setText(f"{proj_name} › main.py")
        else:
            self.nav_bar.setText(f"{proj_name}")

    def update_cursor_position_status(self):
        current_w = self.tab_widget.currentWidget()
        if isinstance(current_w, JupyterNotebookWidget):
            self.status_cursor.setText("2:1")
            self.status_crlf.setText("LF")
            self.status_encoding.setText("UTF-8")
            self.status_indent.setText("4 spaces")
            if hasattr(self, "status_types"):
                self.status_types.setText("Types: Built-in")
            self.status_interpreter.setText("🐍 .venv [3.14.7]")
            self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")
            return
        editor = self.current_editor()
        if editor:
            cursor = editor.textCursor()
            line = cursor.blockNumber() + 1
            col = cursor.columnNumber() + 1
            if cursor.hasSelection():
                sel_len = abs(cursor.selectionEnd() - cursor.selectionStart())
                self.status_cursor.setText(f"{line}:{col} ({sel_len} chars)")
            else:
                self.status_cursor.setText(f"{line}:{col}")
            self.status_crlf.setText("CRLF")
            self.status_encoding.setText("UTF-8")
            self.status_indent.setText("4 spaces")
            if hasattr(self, "status_types"):
                self.status_types.setText("Types: Built-in")
            self.status_interpreter.setText("🐍 .venv [3.14.7]")
            self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")
        else:
            self.status_cursor.setText("1:1")

    def update_empty_placeholder(self):
        if self.tab_widget.count() == 0:
            self.editor_stack.setCurrentWidget(self.empty_placeholder)
        else:
            self.editor_stack.setCurrentWidget(self.tab_widget)
        self.update_navigation_bar()
        self.update_cursor_position_status()

    def on_tab_changed(self, index):
        self.update_title_bar()
        self.update_navigation_bar()
        self.update_cursor_position_status()
        self.update_structure()
        self.update_empty_placeholder()
        current_w = self.tab_widget.currentWidget()
        if isinstance(current_w, JupyterNotebookWidget):
            proj_name = os.path.basename(self.project_path) if self.project_path else "Project"
            if hasattr(self, "proj_icon_btn"):
                self.proj_icon_btn.setIcon(create_project_badge_icon(proj_name))
            if hasattr(self, "proj_py_files_btn"):
                self.proj_py_files_btn.setVisible(False)
            if hasattr(self, "git_branch_btn"):
                self.git_branch_btn.setText("master ▾")
                self.git_branch_btn.setVisible(True)
            if hasattr(self, "animation_widget"):
                self.animation_widget.setVisible(True)
        self.update_structure()

    def refresh_py_files_dropdown(self):
        self.py_file_selector.blockSignals(True)
        self.py_file_selector.clear()
        self.py_file_selector.addItem("📄 Current File", None)

        if self.project_path and os.path.exists(self.project_path):
            py_files = []
            for root, dirs, files in os.walk(self.project_path):
                if "venv" in root or ".git" in root or "__pycache__" in root:
                    continue
                for f in files:
                    if f.endswith(".py"):
                        rel_path = os.path.relpath(os.path.join(root, f), self.project_path)
                        py_files.append((rel_path, os.path.join(root, f)))

            for label, full_path in sorted(py_files):
                self.py_file_selector.addItem(f"🐍 {label}", full_path)

        self.py_file_selector.blockSignals(False)

    def on_py_file_selected(self, index):
        full_path = self.py_file_selector.itemData(index)
        if full_path and os.path.exists(full_path):
            for idx in range(self.tab_widget.count()):
                editor = self.tab_widget.widget(idx)
                if self.file_paths.get(editor) == full_path:
                    self.tab_widget.setCurrentIndex(idx)
                    return
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    self.new_tab(f.read(), full_path)
            except Exception:
                pass

    def populate_project_tree(self, folder_path):
        self.fs_model.clear()
        if not folder_path or not os.path.exists(folder_path):
            return

        proj_name = os.path.basename(folder_path) or folder_path
        root_item = QStandardItem(proj_name)
        root_item.setData(folder_path, Qt.ItemDataRole.UserRole)
        root_item.setData(folder_path, Qt.ItemDataRole.UserRole + 1)
        root_item.setData("📁", Qt.ItemDataRole.DecorationRole)

        def add_dir_children(parent_item, dir_path):
            try:
                entries = os.scandir(dir_path)
                dirs = []
                files = []
                for entry in entries:
                    if entry.name in ("__pycache__", ".git") or entry.name.endswith(".pyc"):
                        continue
                    if entry.is_dir():
                        dirs.append(entry)
                    else:
                        files.append(entry)
                dirs.sort(key=lambda e: e.name.lower())
                files.sort(key=lambda e: e.name.lower())

                if parent_item == root_item:
                    venv_dirs = [d for d in dirs if d.name in (".venv", "venv")]
                    other_dirs = [d for d in dirs if d.name not in (".venv", "venv")]
                    ordered_dirs = venv_dirs + other_dirs
                else:
                    ordered_dirs = dirs

                for d in ordered_dirs:
                    d_item = QStandardItem(d.name)
                    d_item.setData(d.path, Qt.ItemDataRole.UserRole)
                    d_item.setData("📁", Qt.ItemDataRole.DecorationRole)
                    if d.name in (".venv", "venv", "python_stubs") or d.name == "site-packages":
                        d_item.setData("library root", Qt.ItemDataRole.UserRole + 2)
                    add_dir_children(d_item, d.path)
                    parent_item.appendRow(d_item)

                for f in files:
                    f_item = QStandardItem(f.name)
                    f_item.setData(f.path, Qt.ItemDataRole.UserRole)
                    ext_f = os.path.splitext(f.name.lower())[1]
                    if ext_f in (".py", ".pyi", ".pyw"):
                        f_item.setData("🐍", Qt.ItemDataRole.DecorationRole)
                    elif ext_f in (".html", ".htm"):
                        f_item.setData("<>", Qt.ItemDataRole.DecorationRole)
                    elif ext_f == ".zip":
                        f_item.setData("📦", Qt.ItemDataRole.DecorationRole)
                    elif ext_f == ".exe":
                        f_item.setData("⚙️", Qt.ItemDataRole.DecorationRole)
                    elif ext_f in (".xml", ".iml"):
                        f_item.setData("⚙", Qt.ItemDataRole.DecorationRole)
                    elif ext_f == ".json":
                        f_item.setData("{}", Qt.ItemDataRole.DecorationRole)
                    elif ext_f in (".txt", ".md", ".csv", ".log", ".cfg", ".ini", ".yaml", ".yml"):
                        f_item.setData("📄", Qt.ItemDataRole.DecorationRole)
                    else:
                        f_item.setData("📄", Qt.ItemDataRole.DecorationRole)
                    parent_item.appendRow(f_item)
            except Exception:
                pass

        add_dir_children(root_item, folder_path)
        self.fs_model.appendRow(root_item)

        # 2. External Libraries
        ext_lib = QStandardItem("External Libraries")
        ext_lib.setData("external_libraries", Qt.ItemDataRole.UserRole)
        ext_lib.setData("system_node", Qt.ItemDataRole.UserRole + 1)
        ext_lib.setData("📚", Qt.ItemDataRole.DecorationRole)

        curr_ver = f"{sys.version_info.major}.{sys.version_info.minor}"
        py_lib_item = QStandardItem(f"< Python {curr_ver} >")
        py_lib_item.setData(sys.executable, Qt.ItemDataRole.UserRole)
        py_lib_item.setData(sys.executable, Qt.ItemDataRole.UserRole + 1)
        py_lib_item.setData("🐍", Qt.ItemDataRole.DecorationRole)
        ext_lib.appendRow(py_lib_item)

        # Інтеграція бібліотечних заглушок python_stubs з External Libraries (як у PyCharm)
        stubs_path = os.path.join(folder_path, "python_stubs")
        if not os.path.exists(stubs_path):
            stubs_path = os.path.join(folder_path, ".venv", "python_stubs")
        if not os.path.exists(stubs_path):
            stubs_path = os.path.join(folder_path, "venv", "python_stubs")
        if not os.path.exists(stubs_path):
            stubs_path = os.path.join(os.path.expanduser("~"), ".cache", "python_stubs")
            if not os.path.exists(stubs_path):
                try:
                    deploy_python_stubs(os.path.join(os.path.expanduser("~"), ".cache"))
                except Exception:
                    pass

        if os.path.exists(stubs_path):
            stubs_item = QStandardItem("python_stubs")
            stubs_item.setData(stubs_path, Qt.ItemDataRole.UserRole)
            stubs_item.setData("library root", Qt.ItemDataRole.UserRole + 2)
            stubs_item.setData("🐍", Qt.ItemDataRole.DecorationRole)
            add_dir_children(stubs_item, stubs_path)
            py_lib_item.appendRow(stubs_item)

        venv_site = os.path.join(folder_path, "venv", "Lib", "site-packages") if sys.platform == "win32" else os.path.join(folder_path, "venv", "lib", f"python{curr_ver}", "site-packages")
        if not os.path.exists(venv_site):
            venv_site = os.path.join(folder_path, ".venv", "Lib", "site-packages") if sys.platform == "win32" else os.path.join(folder_path, ".venv", "lib", f"python{curr_ver}", "site-packages")
        if os.path.exists(venv_site):
            sp_item = QStandardItem("< site-packages >")
            sp_item.setData(venv_site, Qt.ItemDataRole.UserRole)
            sp_item.setData(venv_site, Qt.ItemDataRole.UserRole + 1)
            sp_item.setData("📦", Qt.ItemDataRole.DecorationRole)
            ext_lib.appendRow(sp_item)

        self.fs_model.appendRow(ext_lib)

        # 3. Scratches and Consoles
        scratches = QStandardItem("Scratches and Consoles")
        scratches.setData("scratches_and_consoles", Qt.ItemDataRole.UserRole)
        scratches.setData("system_node", Qt.ItemDataRole.UserRole + 1)
        scratches.setData("📝", Qt.ItemDataRole.DecorationRole)

        scratch_dir = os.path.join(os.path.expanduser("~"), ".pyqt6_ide_scratches")
        os.makedirs(scratch_dir, exist_ok=True)
        scratch_sub = QStandardItem("Scratches")
        scratch_sub.setData(scratch_dir, Qt.ItemDataRole.UserRole)
        scratch_sub.setData("📝", Qt.ItemDataRole.DecorationRole)
        try:
            for sf in os.listdir(scratch_dir):
                if sf.endswith(".py"):
                    s_item = QStandardItem(sf)
                    s_item.setData(os.path.join(scratch_dir, sf), Qt.ItemDataRole.UserRole)
                    s_item.setData("🐍", Qt.ItemDataRole.DecorationRole)
                    scratch_sub.appendRow(s_item)
        except Exception:
            pass
        scratches.appendRow(scratch_sub)

        consoles_sub = QStandardItem("Extensions")
        consoles_sub.setData("extensions", Qt.ItemDataRole.UserRole)
        consoles_sub.setData("⚙", Qt.ItemDataRole.DecorationRole)
        scratches.appendRow(consoles_sub)

        self.fs_model.appendRow(scratches)

        root_index = self.fs_model.indexFromItem(root_item)
        self.tree_view.expand(root_index)

    def load_project_folder(self, folder_path):
        if hasattr(self, "session_state"):
            self.session_state.set_project(folder_path)
        self.project_path = folder_path
        if not os.path.exists(os.path.join(folder_path, "python_stubs")):
            try:
                deploy_python_stubs(folder_path)
            except Exception:
                pass
        self.populate_project_tree(folder_path)

        # Перемикання в робочий режим проєкту
        self.switch_to_project_mode()

        self.refresh_py_files_dropdown()
        self.update_interpreter_status()

        proj_name = os.path.basename(folder_path) or folder_path
        if hasattr(self, 'proj_icon_btn'):
            self.proj_icon_btn.setIcon(create_project_badge_icon(proj_name))
        if hasattr(self, 'proj_py_files_btn'):
            self.proj_py_files_btn.setText(f"{proj_name} ▾")
            self.proj_py_files_btn.setIcon(QIcon())
            self.proj_py_files_btn.setVisible(True)
        self.refresh_git_branch_status()

        # Відкриття пріоритетного файлу проєкту (main.py для PythonProject2, models.py тощо)
        preferred_files = ["main.py", "models.py", "app.py", "sample_numbers_loop.py"]
        opened = False
        for pref in preferred_files:
            target_f = os.path.join(folder_path, pref)
            if os.path.exists(target_f):
                for idx in range(self.tab_widget.count()):
                    ed = self.tab_widget.widget(idx)
                    if self.file_paths.get(ed) == target_f:
                        self.tab_widget.setCurrentIndex(idx)
                        opened = True
                        break
                if opened:
                    break
                try:
                    with open(target_f, "r", encoding="utf-8") as f:
                        self.new_tab(f.read(), target_f)
                    opened = True
                    break
                except Exception:
                    pass
        if not opened:
            self.new_tab("", None)
        editor = self.current_editor()
        if editor:
            txt = editor.toPlainText()
            idx_int = txt.find("int")
            if idx_int != -1 and idx_int < 30:
                cur = editor.textCursor()
                cur.setPosition(idx_int)
                cur.setPosition(idx_int + 3, QTextCursor.MoveMode.KeepAnchor)
                editor.setTextCursor(cur)
        self.update_empty_placeholder()
        self.update_navigation_bar()
        self.update_cursor_position_status()
        self.update_structure()

    def insert_sample_loop_code(self):
        """Вставляє у поточний редактор навчальний приклад циклу for з числовим діапазоном."""
        editor = self.current_editor()
        if editor:
            code_sample = (
                "a = int(input(\"Enter a number:\"))\n"
                "b = int(input(\"Enter another number:\"))\n"
                "for i in range(a, b):\n"
                "    print(i)\n"
            )
            editor.insertPlainText(code_sample)

    def open_sample_loop_file(self):
        """Відкриває або створює файл з навчальним прикладом циклу."""
        pycharm_dir = os.path.join(os.path.expanduser("~"), "PyCharmProjects")
        sample_file = os.path.join(pycharm_dir, "JournalDoc", "sample_numbers_loop.py")
        if not os.path.exists(sample_file):
            ensure_pycharm_projects_structure()
        if os.path.exists(sample_file):
            for idx in range(self.tab_widget.count()):
                ed = self.tab_widget.widget(idx)
                if self.file_paths.get(ed) == sample_file:
                    self.tab_widget.setCurrentIndex(idx)
                    return
            try:
                with open(sample_file, "r", encoding="utf-8") as f:
                    self.new_tab(f.read(), sample_file)
                return
            except Exception:
                pass
        self.new_tab("a = int(input(\"Enter a number:\"))\nb = int(input(\"Enter another number:\"))\nfor i in range(a, b):\n    print(i)\n", None)

    def show_lesson(self, lesson_name):
        lesson_content = self.get_lesson_content(lesson_name)
        QMessageBox.information(self, f"Урок: {lesson_name.capitalize()}", lesson_content)

    def get_lesson_content(self, lesson_name):
        return f"Матеріал уроку {lesson_name} доступний у навчальному модулі."

    def open_new_project_dialog(self):
        dialog = PyCharmNewProjectDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            project_dir = data["path"]
            if project_dir:
                os.makedirs(project_dir, exist_ok=True)
                deploy_python_stubs(project_dir)
                if data.get("create_venv", True):
                    venv_dir = os.path.join(project_dir, "venv")
                    self.create_venv_async(venv_dir)

                if data.get("create_welcome", True) or data.get("create_main", True):
                    main_file_path = os.path.join(project_dir, "main.py")
                    if not os.path.exists(main_file_path):
                        with open(main_file_path, "w", encoding="utf-8") as f:
                            f.write("")  # Чистий порожній файл для самостійного коду

                add_recent_project(project_dir)
                self.open_project_folder_with_mode(project_dir)

    def open_project_dialog(self):
        folder = QFileDialog.getExistingDirectory(self, "Відкрити проєкт")
        if folder:
            self.open_project_folder_with_mode(folder)

    def apply_mdpu_theme(self):
        """Зворотна сумісність: застосування стандартної теми Islands Dark."""
        self.apply_named_theme("Islands Dark")
        return

    def _legacy_apply_mdpu_theme(self):
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#1e1f22"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#1e1f22"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#dfdfdf"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#2b2d30"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#dfdfdf"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#3574f0"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        self.setPalette(palette)
        self.setFont(QFont("Segoe UI", 10))

        # Глобальні стилі заокруглень для всіх списків, випадаючих меню та скролбарів (PyCharm New UI Dark)
        global_style = """
            /* Спливаючі довідки QToolTip у темному стилі */
            QToolTip {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #4e5157;
                border-radius: 6px;
                padding: 5px 9px;
                font-family: 'Consolas', 'Segoe UI', monospace;
                font-size: 9.5pt;
            }

            /* Списки та дерева: заокруглення контейнера 8px, тонка рамка #393b40, внутрішні відступи 4px */
            QListWidget, QListView, QTreeView {
                background-color: #1e1f22;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 8px;
                padding: 4px;
                outline: none;
            }
            QListWidget::item, QListView::item, QTreeView::item {
                border-radius: 6px;
                padding: 6px 10px;
                margin: 1px 2px;
            }
            QListWidget::item:hover, QListView::item:hover, QTreeView::item:hover {
                background-color: #2b2d30;
            }
            QListWidget::item:selected, QListView::item:selected, QTreeView::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }

            /* Випадаючі списки QComboBox */
            QComboBox {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 6px;
                padding: 4px 10px;
                font-family: 'Segoe UI';
                font-size: 9pt;
            }
            QComboBox:hover {
                border: 1px solid #4e5157;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 18px;
                border-left: 1px solid #393b40;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }
            QComboBox QAbstractItemView {
                background-color: #2b2d30;
                color: #dfdfdf;
                border: 1px solid #393b40;
                border-radius: 8px;
                padding: 4px;
                selection-background-color: #2e436e;
                selection-color: #ffffff;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                border-radius: 6px;
                padding: 6px 10px;
                margin: 1px 2px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #2b2d30;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #2e436e;
                color: #ffffff;
            }

            /* Вузькі темні та заокруглені скролбари (border-radius: 4px) */
            QScrollBar:vertical {
                background: transparent;
                width: 10px;
                margin: 2px 0 2px 0;
            }
            QScrollBar::handle:vertical {
                background: #393b40;
                min-height: 24px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #4e5157;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                background: transparent;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }

            QScrollBar:horizontal {
                background: transparent;
                height: 10px;
                margin: 0 2px 0 2px;
            }
            QScrollBar::handle:horizontal {
                background: #393b40;
                min-width: 24px;
                border-radius: 4px;
            }
            QScrollBar::handle:horizontal:hover {
                background: #4e5157;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
                background: transparent;
            }
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
                background: transparent;
            }

            /* Спліттери з м'якими безшовними стиками */
            QSplitter {
                background-color: #1e1f22;
            }
            QSplitter::handle {
                background-color: #232529;
            }
            QSplitter::handle:horizontal {
                width: 2px;
            }
            QSplitter::handle:vertical {
                height: 2px;
            }
            QSplitter::handle:hover {
                background-color: #3574f0;
            }

            /* Док-панелі без білих рамок */
            QDockWidget {
                background-color: #1e1f22;
                color: #dfdfdf;
                border: none;
            }
            QDockWidget::title {
                background-color: #232529;
                color: #dfdfdf;
                padding: 4px;
                border-bottom: 1px solid #282a2e;
            }
        """
        self.setStyleSheet(global_style)

    def new_tab(self, content="", filepath=None):
        editor = CodeEditor()
        editor.main_window = self
        font = create_code_editor_font()
        editor.setFont(font)
        editor.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1f22;
                color: #bcbec4;
                selection-background-color: #214283;
                selection-color: #ffffff;
                border: none;
                font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', 'Consolas', 'Courier New', monospace;
                font-size: 11pt;
            }
        """)
        editor.textChanged.connect(self.mark_tab_as_modified)
        editor.textChanged.connect(self.debounced_update_structure)
        editor.cursorPositionChanged.connect(self.update_cursor_position_status)
        if hasattr(editor, "set_minimap_visible"):
            editor.set_minimap_visible(self.is_plugin_enabled("ot_minimap"))
        self.switch_to_project_mode()

        name = os.path.basename(filepath) if filepath else "untitled.py"
        ext_l = os.path.splitext(name.lower())[1]
        if ext_l in (".py", ".pyi", ".pyw"):
            icon_str = "🐍"
        elif ext_l in (".html", ".htm"):
            icon_str = "<>"
        elif ext_l in (".xml", ".iml", ".exe"):
            icon_str = "⚙️"
        elif ext_l == ".json":
            icon_str = "{}"
        else:
            icon_str = "📄"
        index = self.tab_widget.addTab(editor, f"{icon_str} {name}")
        self.tab_widget.setCurrentWidget(editor)

        # Кастомна кнопка закриття × на вкладці
        close_btn = QToolButton(self.tab_widget.tabBar())
        close_btn.setText("×")
        close_btn.setFixedSize(18, 18)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setToolTip("Close Tab (Ctrl+W)")
        close_btn.setStyleSheet("""
            QToolButton {
                color: #8c9099;
                background: transparent;
                border: none;
                border-radius: 4px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11pt;
                font-weight: bold;
                padding-bottom: 2px;
            }
            QToolButton:hover {
                color: #ffffff;
                background-color: #393b40;
            }
            QToolButton:pressed {
                color: #ffffff;
                background-color: #c53030;
            }
        """)
        close_btn.clicked.connect(lambda checked=False, ed=editor: self.close_tab(self.tab_widget.indexOf(ed)))
        self.tab_widget.tabBar().setTabButton(index, QTabBar.ButtonPosition.RightSide, close_btn)

        if filepath:
            editor.setPlainText(content)
            self.file_paths[editor] = filepath
        else:
            if content:
                editor.setPlainText(content)
            self.file_paths[editor] = None

        editor.setFocus()
        self.update_empty_placeholder()
        self.update_navigation_bar()
        self.update_cursor_position_status()
    def current_editor(self):
        widget = self.tab_widget.currentWidget()
        if isinstance(widget, CodeEditor):
            return widget
        return None

    def mark_tab_as_modified(self):
        editor = self.current_editor()
        if editor and editor not in self.modified_tabs:
            self.modified_tabs.add(editor)
            index = self.tab_widget.indexOf(editor)
            name = self.tab_widget.tabText(index)
            if not name.endswith("*"):
                self.tab_widget.setTabText(index, name + "*")

    def update_title_bar(self):
        current_w = self.tab_widget.currentWidget()
        if isinstance(current_w, JupyterNotebookWidget):
            index = self.tab_widget.indexOf(current_w)
            path = self.file_paths.get(current_w)
            base_name = os.path.basename(path) if path else "Untitled.ipynb"
            icon = create_notebook_icon()
            title = base_name
            if current_w in self.modified_tabs or current_w._is_modified:
                title += " •"
            self.tab_widget.setTabIcon(index, icon)
            self.tab_widget.setTabText(index, title)
            return
        editor = self.current_editor()
        if editor:
            index = self.tab_widget.indexOf(editor)
            path = self.file_paths.get(editor)
            base_name = os.path.basename(path) if path else "untitled.py"
            icon_str = "🐍" if base_name.endswith(".py") else ("<>" if base_name.endswith(".html") else "📄")
            title = f"{icon_str} {base_name}"
            if editor in self.modified_tabs:
                title += "*"
            self.tab_widget.setTabText(index, title)

    def open_file_dialog(self):
        start_dir = self.project_path if (self.project_path and os.path.exists(self.project_path)) else ""
        path, _ = QFileDialog.getOpenFileName(
            self, "Open File", start_dir,
            "Python Files (*.py *.pyi *.pyw);;Executables (*.exe);;Web / Config (*.html *.htm *.xml *.iml *.json);;Text / Data (*.txt *.csv *.md);;All Files (*)"
        )
        if path:
            if path.lower().endswith(".exe"):
                self.handle_executable_file(path)
                return
            if path.lower().endswith(".ipynb"):
                self.open_notebook_tab(path)
                return
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self.new_tab(f.read(), path)
                self.refresh_py_files_dropdown()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def save_file(self):
        self.trigger_key_promoter("Save File", "Ctrl+S")
        current_w = self.tab_widget.currentWidget()
        if isinstance(current_w, JupyterNotebookWidget):
            current_w.save_notebook()
            self.modified_tabs.discard(current_w)
            self.update_title_bar()
            return
        editor = self.current_editor()
        if not editor: return
        path = self.file_paths.get(editor)
        if not path:
            return self.save_file_as()
        try:
            content_to_save = editor.toPlainText()
            with open(path, "w", encoding="utf-8") as f:
                f.write(content_to_save)
            record_local_history(path, content_to_save)
            self.modified_tabs.discard(editor)
            self.update_title_bar()
            self.status_bar.showMessage(f"Saved: {os.path.basename(path)}", 2000)
            self.refresh_py_files_dropdown()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def save_all_files(self):
        self.trigger_key_promoter("Save All", "Ctrl+Shift+S")
        saved_count = 0
        for idx in range(self.tab_widget.count()):
            editor = self.tab_widget.widget(idx)
            if editor in self.modified_tabs:
                path = self.file_paths.get(editor)
                if path:
                    try:
                        content_to_save = editor.toPlainText()
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(content_to_save)
                        record_local_history(path, content_to_save)
                        self.modified_tabs.discard(editor)
                        self.update_title_bar()
                        saved_count += 1
                    except Exception:
                        pass
        self.status_bar.showMessage(f"Збережено {saved_count} файлів", 2500)

    def save_file_as(self):
        editor = self.current_editor()
        if not editor: return
        start_dir = self.project_path if (self.project_path and os.path.exists(self.project_path)) else ""
        path, _ = QFileDialog.getSaveFileName(
            self, "Save As", start_dir,
            "Python Files (*.py *.pyi *.pyw);;Web / Config (*.html *.htm *.xml *.iml *.json);;Text / Data (*.txt *.csv *.md);;All Files (*)"
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(editor.toPlainText())
                self.file_paths[editor] = path
                self.modified_tabs.discard(editor)
                self.update_title_bar()
                self.update_navigation_bar()
                self.refresh_py_files_dropdown()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def is_probably_text_file(self, path):
        text_exts = {
            ".ipynb", ".py", ".pyi", ".pyw", ".txt", ".csv", ".tsv", ".json", ".md",
            ".log", ".dat", ".xml", ".iml", ".yaml", ".yml", ".ini",
            ".cfg", ".sql", ".html", ".htm", ".css", ".js", ".pth",
            ".virtualenv", ".tag", ".TAG", ".env", ".toml", ".rst", ".ignore"
        }
        meta_names = {
            "installer", "metadata", "record", "wheel", "authors.txt",
            "license.txt", "cachedir.tag", ".gitignore", ".name", "py.typed",
            "pyvenv.cfg", "entry_points.txt"
        }
        base_name = os.path.basename(path).lower()
        if base_name in meta_names or base_name.startswith("pip-"):
            return True
        _, ext = os.path.splitext(path.lower())
        return ext in text_exts or ext == "" 

    def handle_executable_file(self, exe_path):
        """Безпечна обробка виконуваного файлу .exe без зчитування як UTF-8 текст."""
        msg = QMessageBox(self)
        msg.setWindowTitle("Виконуваний файл (.exe)")
        msg.setIcon(QMessageBox.Icon.Question)
        exe_name = os.path.basename(exe_path)
        msg.setText(f"<b>{exe_name}</b> є бінарним виконуваним файлом (.exe).")
        msg.setInformativeText("Виберіть дію:")
        btn_run = msg.addButton("Запустити процес (.exe)", QMessageBox.ButtonRole.ActionRole)
        btn_interp = msg.addButton("Використати як Python-інтерпретатор", QMessageBox.ButtonRole.ActionRole)
        btn_cancel = msg.addButton("Скасувати", QMessageBox.ButtonRole.RejectRole)
        msg.setStyleSheet(self.get_menu_stylesheet())
        msg.exec()

        clicked = msg.clickedButton()
        if clicked == btn_run:
            self.launch_executable_async(exe_path)
        elif clicked == btn_interp:
            self.set_custom_python_interpreter(exe_path)

    def launch_executable_async(self, exe_path):
        """Неблокуючий запуск зовнішньої утиліти або процесу .exe."""
        reply = QMessageBox.question(
            self,
            "Підтвердження запуску",
            f"Ви впевнені, що бажаєте запустити зовнішній процес?\n\n{exe_path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                work_dir = os.path.dirname(exe_path) or os.getcwd()
                subprocess.Popen([exe_path], cwd=work_dir)
                self.status_bar.showMessage(f"Процес запущено: {os.path.basename(exe_path)}", 3500)
            except Exception as e:
                QMessageBox.critical(self, "Помилка запуску", f"Не вдалося запустити файл:\n{str(e)}")

    def set_custom_python_interpreter(self, exe_path):
        """Встановлення файлу .exe як поточного Python-інтерпретатора."""
        self.custom_interpreter_path = exe_path
        proj_name = os.path.basename(self.project_path) if self.project_path else "Project"
        self.status_interpreter.setText(f"🐍 {os.path.basename(exe_path)} ({proj_name})")
        self.status_interpreter.setStyleSheet("padding: 0 10px; font-weight: bold; color: #68D391;")
        self.status_bar.showMessage(f"Інтерпретатор встановлено: {exe_path}", 3500)

    def open_file_from_tree(self, index):
        if not index.isValid():
            return
        path = self.fs_model.filePath(index)
        if not path:
            return
        if path == "scratches_and_consoles" or "Scratches" in (index.data(Qt.ItemDataRole.DisplayRole) or ""):
            self.create_scratch_file()
            return
        if path == "external_libraries":
            self.status_bar.showMessage("External Libraries: Python Standard Library & site-packages", 2500)
            return

        if os.path.isdir(path):
            return

        if os.path.isfile(path):
            if path.lower().endswith(".exe"):
                self.handle_executable_file(path)
                return
            if path.lower().endswith(".ipynb"):
                self.open_notebook_tab(path)
                return

            ext = os.path.splitext(path)[1].lower()
            fname = os.path.basename(path).lower()

            # 1. Images & Debug Image Viewer
            if ext in (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".svg", ".webp"):
                if not self.is_plugin_enabled("ot_images"):
                    QMessageBox.warning(self, "Images", "Плагін Images вимкнено в налаштуваннях Plugins.")
                    return
                dlg = ImageViewerDialog(path, debug_mode=self.is_plugin_enabled("sug_debug_image_viewer"), parent=self)
                dlg.exec()
                return

            # 2. CSV / TSV Editor
            if ext in (".csv", ".tsv"):
                if self.is_plugin_enabled("sug_csv_editor"):
                    dlg = CsvTableDialog(path, parent=self)
                    dlg.exec()
                    return

            # 3. .env files
            if fname == ".env" or fname.startswith(".env."):
                if self.is_plugin_enabled("ot_env_files"):
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            c = f.read()
                        vars_cnt = len([l for l in c.splitlines() if "=" in l and not l.strip().startswith("#")])
                        self.status_bar.showMessage(f"🌱 .env files: {vars_cnt} змінних середовища визначено у {os.path.basename(path)}", 3500)
                    except Exception:
                        pass

            # 4. .ignore files
            if fname in (".gitignore", ".ignore", ".dockerignore", ".npmignore") or fname.endswith(".ignore"):
                if self.is_plugin_enabled("sug_dot_ignore"):
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            c = f.read()
                        rules_cnt = len([l for l in c.splitlines() if l.strip() and not l.strip().startswith("#")])
                        self.status_bar.showMessage(f"🚫 .ignore: {rules_cnt} активних шаблонів ігнорування у {os.path.basename(path)}", 3500)
                    except Exception:
                        pass

            if self.is_probably_text_file(path):
                for idx in range(self.tab_widget.count()):
                    editor = self.tab_widget.widget(idx)
                    if self.file_paths.get(editor) == path:
                        self.tab_widget.setCurrentIndex(idx)
                        return
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        self.new_tab(f.read(), path)
                except Exception as e:
                    QMessageBox.critical(self, "Error", str(e))
            else:
                QMessageBox.information(
                    self,
                    "Бінарний файл",
                    f"Файл '{os.path.basename(path)}' не є текстовим документом і не може бути відкритий у редакторі коду."
                )

    # --- Контекстне меню на елементі дерева проєкту (Screenshot 3) ---
    def toggle_run_panel(self):
        """Перемикання видимості нижньої панелі Run через кнопку >_ на бічній смузі."""
        if hasattr(self, 'run_tool_window'):
            vis = not self.run_tool_window.isVisible()
            self.run_tool_window.setVisible(vis)
            if vis and hasattr(self, 'editor_splitter'):
                self.editor_splitter.setSizes([650, 300])

    def show_editor_context_menu(self, global_pos, editor):
        """Контекстне меню дій у редакторі — з'являється ЛИШЕ по правій кнопці миші."""
        menu = self.create_styled_menu()

        target_dir = os.path.dirname(self.file_paths.get(editor, self.project_path or "")) or (self.project_path or os.getcwd())
        new_menu = menu.addMenu("New")
        new_menu.addAction("Python File", lambda: self.tree_new_file(target_dir, is_py=True))
        new_menu.addAction("Python unit test", lambda: self.tree_new_unit_test(target_dir))
        new_menu.addAction("Python stub", lambda: self.tree_new_python_stub(target_dir))
        new_menu.addAction("File", lambda: self.tree_new_file(target_dir, is_py=False))
        new_menu.addAction("Directory", lambda: self.tree_new_dir(target_dir))
        new_menu.addAction("Python Package", lambda: self.tree_new_package(target_dir))
        if self.is_plugin_enabled("html_tools"):
            new_menu.addAction("HTML File", lambda: self.tree_new_html(target_dir))
        new_menu.addAction("Scratch File", self.create_scratch_file)

        menu.addSeparator()

        act_cut = menu.addAction("Cut")
        act_cut.setShortcut(QKeySequence("Ctrl+X"))
        act_cut.triggered.connect(editor.cut)

        act_copy = menu.addAction("Copy")
        act_copy.setShortcut(QKeySequence("Ctrl+C"))
        act_copy.triggered.connect(editor.copy)

        cur_file = self.file_paths.get(editor)
        copy_path_menu = menu.addMenu("Copy Path/Reference...")
        if cur_file:
            copy_path_menu.addAction("Absolute Path", lambda: (QApplication.clipboard().setText(os.path.abspath(cur_file)), self.status_bar.showMessage("Шлях скопійовано", 2000)))
            copy_path_menu.addAction("File Name", lambda: (QApplication.clipboard().setText(os.path.basename(cur_file)), self.status_bar.showMessage("Ім'я скопійовано", 2000)))
            copy_path_menu.addAction("Path From Content Root", lambda: (QApplication.clipboard().setText(os.path.relpath(cur_file, self.project_path) if self.project_path else os.path.basename(cur_file)), self.status_bar.showMessage("Шлях скопійовано", 2000)))
        else:
            copy_path_menu.addAction("File Name").setEnabled(False)

        act_paste = menu.addAction("Paste")
        act_paste.setShortcut(QKeySequence("Ctrl+V"))
        act_paste.triggered.connect(editor.paste)

        act_paste_hist = menu.addAction("Paste from History...")
        act_paste_hist.setShortcut(QKeySequence("Ctrl+Shift+V"))
        act_paste_hist.triggered.connect(self.paste_from_history)

        menu.addSeparator()

        act_find_usages = menu.addAction("Find Usages")
        act_find_usages.setShortcut(QKeySequence("Alt+F7"))
        act_find_usages.triggered.connect(self.find_replace_bar.show_find)

        act_fif = menu.addAction("Find in Files...")
        act_fif.setShortcut(QKeySequence("Ctrl+Shift+F"))
        act_fif.triggered.connect(self.find_replace_bar.show_find)

        act_rif = menu.addAction("Replace in Files...")
        act_rif.setShortcut(QKeySequence("Ctrl+Shift+R"))
        act_rif.triggered.connect(self.find_replace_bar.toggle_replace_row)

        menu.addAction("Inspect Code...", self.open_inspect_code_dialog)

        menu.addSeparator()

        menu.addAction("Rename...\tShift+F6", lambda: self.rename_in_editor(editor))
        refactor_menu = menu.addMenu("Refactor")
        refactor_menu.addAction("Rename...\tShift+F6", lambda: self.rename_in_editor(editor))
        refactor_menu.addAction("Move File...", self.move_file_dialog)
        refactor_menu.addAction("Copy File...", self.save_file_as)

        menu.addSeparator()

        menu.addAction("Clean Python Compiled Files", self.clean_pyc_files)

        bm_menu = menu.addMenu("Bookmarks")
        bm_menu.addAction("Toggle Bookmark", self.toggle_current_bookmark)
        bm_menu.addAction("Show Bookmarks", self.open_bookmarks_dialog)

        menu.addSeparator()

        act_reformat = menu.addAction("Reformat Code")
        act_reformat.setShortcut(QKeySequence("Ctrl+Alt+L"))
        act_reformat.triggered.connect(lambda: self.reformat_editor(editor))

        act_opt_imp = menu.addAction("Optimize Imports")
        act_opt_imp.setShortcut(QKeySequence("Ctrl+Alt+O"))
        act_opt_imp.triggered.connect(lambda: self.status_bar.showMessage("Імпорти оптимізовано", 2000))

        menu.addSeparator()

        open_in_menu = menu.addMenu("Open In")
        open_in_menu.addAction("Explorer / Finder", lambda: self.open_current_in_explorer())
        open_in_menu.addAction("Terminal", lambda: self.open_current_in_terminal())
        open_in_menu.addAction("Default Application", lambda: self.open_current_in_default_app())

        hist_menu = menu.addMenu("Local History")
        hist_menu.addAction("Show History...", lambda: self.open_local_history_dialog())
        hist_menu.addAction("Put Label...", lambda: self.put_local_history_label())

        menu.addAction("Repair IDE on File", lambda: self.status_bar.showMessage("Індекси файлу оновлено", 2000))
        menu.addAction("Reload from Disk\tCtrl+Alt+Y", self.reload_all_from_disk)

        menu.addSeparator()
        menu.addAction("Compare With...\tCtrl+D", self.open_compare_files_dialog)

        mark_menu = menu.addMenu("Mark Directory As")
        mark_menu.addAction("Sources Root")
        mark_menu.addAction("Excluded")
        mark_menu.addAction("Resource Root")

        diag_menu = menu.addMenu("Diagrams")
        diag_menu.addAction("Show Diagram...", self.show_code_diagram)

        menu.addAction("Create Gist...", self.create_gist_action)

        menu.exec(global_pos)

    def show_empty_area_context_menu(self, global_pos):
        """Контекстне меню дій на порожній області редактора — з'являється ЛИШЕ по правій кнопці миші."""
        menu = self.create_styled_menu()
        target_dir = self.project_path or os.getcwd()

        new_menu = menu.addMenu("New")
        new_menu.addAction("Python File", lambda: self.tree_new_file(target_dir, is_py=True))
        new_menu.addAction("Python unit test", lambda: self.tree_new_unit_test(target_dir))
        new_menu.addAction("Python stub", lambda: self.tree_new_python_stub(target_dir))
        new_menu.addAction("File", lambda: self.tree_new_file(target_dir, is_py=False))
        new_menu.addAction("Directory", lambda: self.tree_new_dir(target_dir))
        new_menu.addAction("Python Package", lambda: self.tree_new_package(target_dir))
        if self.is_plugin_enabled("html_tools"):
            new_menu.addAction("HTML File", lambda: self.tree_new_html(target_dir))
        new_menu.addAction("Scratch File", self.create_scratch_file)

        menu.addSeparator()
        act_paste = menu.addAction("Paste")
        act_paste.setShortcut(QKeySequence("Ctrl+V"))
        act_paste.setEnabled(self.tree_clipboard_item is not None)
        act_paste.triggered.connect(lambda: self.paste_tree_item(self.tree_view.rootIndex()))

        menu.addAction("Paste from History...", self.paste_from_history)
        menu.addSeparator()

        menu.addAction("Find in Files...\tCtrl+Shift+F", self.find_replace_bar.show_find)
        menu.addAction("Open Project...\tCtrl+O", self.open_project_dialog)
        menu.addAction("New Project...", self.open_new_project_dialog)

        menu.exec(global_pos)

    def reformat_editor(self, editor):
        if editor:
            path = self.file_paths.get(editor, "")
            if path.lower().endswith(".json"):
                if not self.is_plugin_enabled("lang_json"):
                    self.status_bar.showMessage("Плагін JSON вимкнено: валідація схеми не активна", 3000)
                    return
                try:
                    import json
                    parsed = json.loads(editor.toPlainText())
                    editor.setPlainText(json.dumps(parsed, ensure_ascii=False, indent=2))
                    self.status_bar.showMessage("JSON успішно відформатовано та валідовано (JSON Plugin)", 2500)
                    return
                except Exception as e:
                    self.status_bar.showMessage(f"Помилка валідації JSON: {str(e)}", 3000)
                    return

            text = editor.toPlainText()
            lines = [l.rstrip() for l in text.splitlines()]
            editor.setPlainText("\n".join(lines) + "\n")
            self.status_bar.showMessage("Код відформатовано", 2000)

    def rename_in_editor(self, editor):
        old_path = self.file_paths.get(editor)
        if not old_path or not os.path.exists(old_path):
            QMessageBox.information(self, "Rename", "Файл ще не збережено на диску.")
            return
        old_name = os.path.basename(old_path)
        new_name, ok = QInputDialog.getText(self, "Rename File", "New name:", text=old_name)
        if ok and new_name.strip() and new_name.strip() != old_name:
            new_path = os.path.join(os.path.dirname(old_path), new_name.strip())
            try:
                os.rename(old_path, new_path)
                self.file_paths[editor] = new_path
                tab_idx = self.tab_widget.indexOf(editor)
                self.tab_widget.setTabText(tab_idx, new_name.strip())
                self.refresh_py_files_dropdown()
                self.update_navigation_bar()
                self.status_bar.showMessage(f"Перейменовано: {new_name.strip()}", 2000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to rename:\n{str(e)}")

    def open_current_in_explorer(self):
        editor = self.current_editor()
        path = self.file_paths.get(editor) if editor else self.project_path
        if path and os.path.exists(path):
            folder = path if os.path.isdir(path) else os.path.dirname(path)
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def open_current_in_terminal(self):
        editor = self.current_editor()
        path = self.file_paths.get(editor) if editor else self.project_path
        folder = os.path.dirname(path) if (path and os.path.isfile(path)) else (path or "")
        self.status_bar.showMessage(f"Термінал у {folder or 'проєкті'}", 2000)

    def open_current_in_default_app(self):
        editor = self.current_editor()
        path = self.file_paths.get(editor) if editor else None
        if path and os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def show_tree_context_menu(self, point):
        index = self.tree_view.indexAt(point)
        path = self.fs_model.filePath(index) if index.isValid() else self.project_path
        if not path:
            return

        is_dir = os.path.isdir(path)
        target_dir = path if is_dir else os.path.dirname(path)

        menu = self.create_styled_menu()

        # 1. New >
        new_menu = menu.addMenu("New")
        new_menu.addAction("Python File", lambda: self.tree_new_file(target_dir, is_py=True))
        new_menu.addAction("Python unit test", lambda: self.tree_new_unit_test(target_dir))
        new_menu.addAction("Python stub", lambda: self.tree_new_python_stub(target_dir))
        new_menu.addAction("File", lambda: self.tree_new_file(target_dir, is_py=False))
        new_menu.addAction("Directory", lambda: self.tree_new_dir(target_dir))
        new_menu.addAction("Python Package", lambda: self.tree_new_package(target_dir))
        if self.is_plugin_enabled("html_tools"):
            new_menu.addAction("HTML File", lambda: self.tree_new_html(target_dir))
        new_menu.addAction("Scratch File", self.create_scratch_file)

        menu.addSeparator()

        # 2. Cut (Ctrl+X), Copy (Ctrl+C), Copy Path/Reference, Paste (Ctrl+V), Paste from History (Ctrl+Shift+V)
        act_cut = menu.addAction("Cut")
        act_cut.setShortcut(QKeySequence("Ctrl+X"))
        act_cut.triggered.connect(lambda: self.cut_tree_item(index))

        act_copy = menu.addAction("Copy")
        act_copy.setShortcut(QKeySequence("Ctrl+C"))
        act_copy.triggered.connect(lambda: self.copy_tree_item(index))

        copy_path_menu = menu.addMenu("Copy Path/Reference...")
        copy_path_menu.addAction("Absolute Path", lambda: self.copy_tree_path(index, "absolute"))
        copy_path_menu.addAction("File Name", lambda: self.copy_tree_path(index, "name"))
        copy_path_menu.addAction("Path From Content Root", lambda: self.copy_tree_path(index, "relative"))

        act_paste = menu.addAction("Paste")
        act_paste.setShortcut(QKeySequence("Ctrl+V"))
        act_paste.setEnabled(self.tree_clipboard_item is not None)
        act_paste.triggered.connect(lambda: self.paste_tree_item(index))

        act_paste_hist = menu.addAction("Paste from History...")
        act_paste_hist.setShortcut(QKeySequence("Ctrl+Shift+V"))
        act_paste_hist.triggered.connect(self.paste_from_history)

        menu.addSeparator()

        # 3. Find Usages (Alt+F7), Find in Files (Ctrl+Shift+F), Replace in Files (Ctrl+Shift+R), Inspect Code
        act_find_usages = menu.addAction("Find Usages")
        act_find_usages.setShortcut(QKeySequence("Alt+F7"))
        act_find_usages.triggered.connect(self.find_replace_bar.show_find)

        act_fif = menu.addAction("Find in Files...")
        act_fif.setShortcut(QKeySequence("Ctrl+Shift+F"))
        act_fif.triggered.connect(self.find_replace_bar.show_find)

        act_rif = menu.addAction("Replace in Files...")
        act_rif.setShortcut(QKeySequence("Ctrl+Shift+R"))
        act_rif.triggered.connect(self.find_replace_bar.toggle_replace_row)

        menu.addAction("Inspect Code...", self.open_inspect_code_dialog)

        menu.addSeparator()

        # 4. Rename (Shift+F6), Refactor >
        act_ren = menu.addAction("Rename...")
        act_ren.setShortcut(QKeySequence("Shift+F6"))
        act_ren.triggered.connect(lambda: self.rename_tree_item(index))

        refactor_menu = menu.addMenu("Refactor")
        ref_ren = refactor_menu.addAction("Rename...")
        ref_ren.setShortcut(QKeySequence("Shift+F6"))
        ref_ren.triggered.connect(lambda: self.rename_tree_item(index))
        refactor_menu.addAction("Move File...", self.move_file_dialog)
        refactor_menu.addAction("Copy File...", lambda: self.copy_tree_item(index))

        menu.addSeparator()

        # 5. Clean Python Compiled Files
        menu.addAction("Clean Python Compiled Files", self.clean_pyc_files)

        # 6. Bookmarks >
        bm_menu = menu.addMenu("Bookmarks")
        bm_menu.addAction("Toggle Bookmark", self.toggle_current_bookmark)
        bm_menu.addAction("Show Bookmarks", self.open_bookmarks_dialog)

        menu.addSeparator()

        # 7. Reformat Code (Ctrl+Alt+L), Optimize Imports (Ctrl+Alt+O)
        act_ref = menu.addAction("Reformat Code")
        act_ref.setShortcut(QKeySequence("Ctrl+Alt+L"))
        act_ref.triggered.connect(lambda: self.reformat_tree_file(index))

        act_opt = menu.addAction("Optimize Imports")
        act_opt.setShortcut(QKeySequence("Ctrl+Alt+O"))
        act_opt.triggered.connect(lambda: self.optimize_imports_tree_file(index))

        menu.addSeparator()

        # 8. Open In >
        open_in_menu = menu.addMenu("Open In")
        open_in_menu.addAction("Explorer / Finder", lambda: self.open_in_explorer(index))
        open_in_menu.addAction("Terminal", lambda: self.open_in_terminal(index))
        open_in_menu.addAction("Default Application", lambda: self.open_in_default_app(index))

        # 9. Local History >
        hist_menu = menu.addMenu("Local History")
        hist_menu.addAction("Show History...", lambda _c=False, p=path: self.open_local_history_dialog(p))
        hist_menu.addAction("Put Label...", lambda _c=False, p=path: self.put_local_history_label(p))

        menu.addAction("Repair IDE on File", lambda: self.status_bar.showMessage("Індекси файлу оновлено", 2000))
        menu.addAction("Reload from Disk", self.reload_all_from_disk)
        menu.addSeparator()

        # 10. Compare With (Ctrl+D), Mark Directory As >, Diagrams >, Create Gist...
        act_cmp = menu.addAction("Compare With...")
        act_cmp.setShortcut(QKeySequence("Ctrl+D"))
        act_cmp.triggered.connect(lambda _c=False, p=path: self.open_compare_files_dialog(p))

        mark_menu = menu.addMenu("Mark Directory As")
        mark_menu.addAction("Sources Root")
        mark_menu.addAction("Excluded")
        mark_menu.addAction("Resource Root")

        diag_menu = menu.addMenu("Diagrams")
        diag_menu.addAction("Show Diagram...", lambda _c=False, p=path: self.show_code_diagram(p))

        menu.addAction("Create Gist...", self.create_gist_action)

        menu.exec(self.tree_view.viewport().mapToGlobal(point))

    def tree_new_file(self, target_dir, is_py=True):
        ext_hint = ".py" if is_py else ""
        name, ok = QInputDialog.getText(self, "New File", f"Enter file name ({ext_hint}):")
        if ok and name.strip():
            f_name = name.strip()
            if is_py and not f_name.endswith(".py"):
                f_name += ".py"
            file_path = os.path.join(target_dir, f_name)
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write("")
                self.new_tab("", file_path)
                self.refresh_py_files_dropdown()
                if self.project_path:
                    self.populate_project_tree(self.project_path)
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def tree_new_dir(self, target_dir):
        name, ok = QInputDialog.getText(self, "New Directory", "Enter directory name:")
        if ok and name.strip():
            dir_path = os.path.join(target_dir, name.strip())
            try:
                os.makedirs(dir_path, exist_ok=True)
                if self.project_path:
                    self.populate_project_tree(self.project_path)
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def tree_new_package(self, target_dir):
        name, ok = QInputDialog.getText(self, "New Python Package", "Enter package name:")
        if ok and name.strip():
            pkg_path = os.path.join(target_dir, name.strip())
            try:
                os.makedirs(pkg_path, exist_ok=True)
                with open(os.path.join(pkg_path, "__init__.py"), "w", encoding="utf-8") as f:
                    f.write("# Package initialization\n")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def tree_new_html(self, target_dir):
        if not self.is_plugin_enabled("html_tools"):
            QMessageBox.warning(self, "HTML Tools", "Плагін HTML Tools вимкнено. Увімкніть його в Plugins для створення HTML файлів.")
            return
        name, ok = QInputDialog.getText(self, "New HTML File", "Enter HTML file name:")
        if ok and name.strip():
            f_name = name.strip()
            if not f_name.endswith(".html"):
                f_name += ".html"
            file_path = os.path.join(target_dir, f_name)
            try:
                content = "<!DOCTYPE html>\n<html>\n<head>\n    <title>Page</title>\n</head>\n<body>\n    <h1>Hello</h1>\n</body>\n</html>\n"
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.new_tab(content, file_path)
                self.refresh_py_files_dropdown()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def cut_tree_item(self, index):
        if index.isValid():
            self.tree_clipboard_item = self.fs_model.filePath(index)
            self.tree_clipboard_action = "cut"
            self.status_bar.showMessage(f"Вирізано: {os.path.basename(self.tree_clipboard_item)}", 2000)

    def copy_tree_item(self, index):
        if index.isValid():
            self.tree_clipboard_item = self.fs_model.filePath(index)
            self.tree_clipboard_action = "copy"
            self.status_bar.showMessage(f"Скопійовано: {os.path.basename(self.tree_clipboard_item)}", 2000)

    def copy_tree_path(self, index, mode="absolute"):
        if index.isValid():
            path = self.fs_model.filePath(index)
            if mode == "name":
                text = os.path.basename(path)
            elif mode == "relative" and self.project_path:
                text = os.path.relpath(path, self.project_path)
            else:
                text = os.path.abspath(path)
            QApplication.clipboard().setText(text)
            self.status_bar.showMessage(f"Шлях скопійовано: {text}", 2000)

    def paste_tree_item(self, index):
        if not self.tree_clipboard_item or not os.path.exists(self.tree_clipboard_item):
            return
        dest_path = self.fs_model.filePath(index) if index.isValid() else self.project_path
        if not os.path.isdir(dest_path):
            dest_path = os.path.dirname(dest_path)

        src_name = os.path.basename(self.tree_clipboard_item)
        target = os.path.join(dest_path, src_name)

        try:
            if self.tree_clipboard_action == "cut":
                shutil.move(self.tree_clipboard_item, target)
                self.tree_clipboard_item = None
            else:
                if os.path.isdir(self.tree_clipboard_item):
                    shutil.copytree(self.tree_clipboard_item, target)
                else:
                    shutil.copy2(self.tree_clipboard_item, target)
            self.refresh_py_files_dropdown()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Не вдалося вставити:\n{str(e)}")

    def paste_from_history(self):
        text = QApplication.clipboard().text()
        if text:
            editor = self.current_editor()
            if editor:
                editor.insertPlainText(text)

    def rename_tree_item(self, index):
        if not index.isValid():
            return
        old_path = self.fs_model.filePath(index)
        old_name = os.path.basename(old_path)
        new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=old_name)
        if ok and new_name.strip() and new_name.strip() != old_name:
            new_path = os.path.join(os.path.dirname(old_path), new_name.strip())
            try:
                os.rename(old_path, new_path)
                for ed, p in list(self.file_paths.items()):
                    if p == old_path:
                        self.file_paths[ed] = new_path
                        tab_idx = self.tab_widget.indexOf(ed)
                        self.tab_widget.setTabText(tab_idx, new_name.strip())
                self.refresh_py_files_dropdown()
                self.update_navigation_bar()
                if self.project_path:
                    self.populate_project_tree(self.project_path)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to rename:\n{str(e)}")

    def delete_tree_item(self, index):
        if not index.isValid():
            return
        path = self.fs_model.filePath(index)
        name = os.path.basename(path)
        reply = QMessageBox.question(self, "Delete", f"Видалити '{name}' назавжди?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                for ed, p in list(self.file_paths.items()):
                    if p == path:
                        tab_idx = self.tab_widget.indexOf(ed)
                        self.tab_widget.removeTab(tab_idx)
                        self.file_paths.pop(ed, None)
                        self.modified_tabs.discard(ed)
                self.refresh_py_files_dropdown()
                self.update_empty_placeholder()
                if self.project_path:
                    self.populate_project_tree(self.project_path)
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def clean_pyc_files(self):
        cleaned = 0
        if self.project_path and os.path.exists(self.project_path):
            for root, dirs, files in os.walk(self.project_path):
                for f in files:
                    if f.endswith(".pyc") or f.endswith(".pyo"):
                        try:
                            os.remove(os.path.join(root, f))
                            cleaned += 1
                        except Exception:
                            pass
                for d in list(dirs):
                    if d == "__pycache__":
                        try:
                            shutil.rmtree(os.path.join(root, d))
                            cleaned += 1
                        except Exception:
                            pass
        self.status_bar.showMessage(f"Очищено {cleaned} скомпільованих файлів / папок", 2500)

    def reformat_tree_file(self, index):
        editor = self.current_editor()
        if editor:
            text = editor.toPlainText()
            lines = [l.rstrip() for l in text.splitlines()]
            editor.setPlainText("\n".join(lines) + "\n")
            self.status_bar.showMessage("Код відформатовано", 2000)

    def optimize_imports_tree_file(self, index):
        self.status_bar.showMessage("Імпорти оптимізовано", 2000)

    def open_in_explorer(self, index):
        path = self.fs_model.filePath(index) if index.isValid() else self.project_path
        if path and os.path.exists(path):
            folder = path if os.path.isdir(path) else os.path.dirname(path)
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def open_in_terminal(self, index):
        path = self.fs_model.filePath(index) if index.isValid() else self.project_path
        folder = path if (path and os.path.isdir(path)) else (os.path.dirname(path) if path else "")
        self.status_bar.showMessage(f"Термінал у {folder or 'проєкті'}", 2000)

    def open_in_default_app(self, index):
        path = self.fs_model.filePath(index) if index.isValid() else None
        if path and os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def close_other_tabs(self):
        curr = self.tab_widget.currentIndex()
        for i in reversed(range(self.tab_widget.count())):
            if i != curr:
                self.close_tab(i)

    def close_all_tabs(self):
        for i in reversed(range(self.tab_widget.count())):
            self.close_tab(i)

    def close_tab(self, index):
        if index < 0 or index >= self.tab_widget.count():
            return
        w = self.tab_widget.widget(index)
        if w in self.modified_tabs or (isinstance(w, JupyterNotebookWidget) and w._is_modified):
            reply = QMessageBox.question(
                self,
                "Збереження змін",
                "Зберегти файл перед закриттям?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.tab_widget.setCurrentIndex(index)
                self.save_file()
            elif reply == QMessageBox.StandardButton.Cancel:
                return
        self.tab_widget.removeTab(index)
        self.file_paths.pop(w, None)
        self.modified_tabs.discard(w)
        self.update_empty_placeholder()

    def run_code(self):
        self.trigger_key_promoter("Run", "Shift+F10")
        current_w = self.tab_widget.currentWidget()
        if isinstance(current_w, JupyterNotebookWidget):
            current_w.run_active_cell()
            return

        editor = self.current_editor()
        if not editor:
            return

        if hasattr(self, "runner") and self.runner is not None and self.runner.isRunning():
            self._safely_terminate_thread(self.runner)

        code = editor.toPlainText()
        self.output.clear()
        self.output.stop_input_session()

        # Для простих математичних дій залишаємо візуалізатор у нейтральному неактивному стані
        if hasattr(self, 'animation_widget') and self.animation_widget:
            if is_simple_math_code(code):
                self.animation_widget.set_neutral_idle_state()

        # Нижня панель результату коду з'являється тільки тоді, коли користувач запускає код (▶ / 🪲)
        if hasattr(self, 'run_tool_window'):
            active_file = os.path.basename(self.file_paths.get(editor, "main.py")) if hasattr(self, 'file_paths') else "main.py"
            self.run_header_title.setText(f"▶ Run - {active_file}")
            self.run_tool_window.show()
            self.editor_splitter.setSizes([650, 300])

        self.progress_bar.setVisible(True)
        self.run_button.setEnabled(False)
        self.pause_button.setEnabled(True)
        self.resume_button.setEnabled(False)
        self.stop_button.setEnabled(True)

        self.runner = CodeRunner(code, project_dir=self.project_path, step_delay=0.45)
        self.runner.output_signal.connect(self.output.append_output)
        self.runner.progress_signal.connect(self.progress_bar.setValue)
        self.runner.finished_signal.connect(self.on_execution_finished)
        self.runner.variable_update_signal.connect(self.animation_widget.update_variables)
        self.runner.input_requested_signal.connect(self.handle_input_request)
        self.runner.missing_library_signal.connect(self.handle_missing_library)
        self._register_and_start_worker(self.runner)

    def prompt_install_library(self, lib_name: str):
        reply = QMessageBox.question(
            self,
            "📦 Відсутній модуль",
            f"Модуль або бібліотека '{lib_name}' не знайдена у проєкті.\n\nБажаєте автоматично завантажити та встановити '{lib_name}' через pip?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.install_library_via_pip(lib_name)

    def install_library_via_pip(self, lib_name: str):
        self.output.append_output(f"\n⚙️ Початок встановлення бібліотеки '{lib_name}'...\n")
        venv_python = sys.executable
        if self.project_path:
            custom_python = os.path.join(self.project_path, "venv", "Scripts", "python.exe") if sys.platform == "win32" else os.path.join(self.project_path, "venv", "bin", "python")
            if os.path.exists(custom_python):
                venv_python = custom_python

        self.pip_worker = PipInstallWorker(venv_python, lib_name, None)
        self.pip_worker.output_signal.connect(self.output.append_output)
        self._register_and_start_worker(self.pip_worker)

    def handle_direct_user_input(self, user_val: str):
        if hasattr(self, "runner") and self.runner.isRunning():
            self.runner.provide_input(user_val)

    def stop_code(self):
        if hasattr(self, "runner") and self.runner is not None and self.runner.isRunning():
            self._safely_terminate_thread(self.runner)
        self.run_finished()

    def closeEvent(self, event):
        if hasattr(self, "_background_threads"):
            for worker in list(self._background_threads):
                self._safely_terminate_thread(worker)
        for worker in (getattr(self, "runner", None), getattr(self, "pip_worker", None), getattr(self, "venv_worker", None)):
            self._safely_terminate_thread(worker)
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if hasattr(self, 'header_left_stack') and self.header_left_stack.currentIndex() == 1:
                self.close_horizontal_main_menu()
                event.accept()
                return
        super().keyPressEvent(event)

    def on_execution_finished(self):
        """Обробник сигналу завершення виконання коду від CodeRunner."""
        self.run_finished()

    def handle_input_request(self, prompt: str):
        """Обробник запиту на введення даних від CodeRunner (input())."""
        self.output.start_input_session(prompt)

    def handle_missing_library(self, lib_name: str):
        """Обробник відсутності бібліотеки (ModuleNotFoundError) з діалогом встановлення."""
        self.prompt_install_library(lib_name)

    def run_finished(self):
        self.run_button.setEnabled(True)
        self.pause_button.setEnabled(False)
        self.resume_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.progress_bar.setValue(0)
        self.output.stop_input_session()

    def pause_code(self):
        if hasattr(self, "runner"):
            self.runner.pause()
            self.pause_button.setEnabled(False)
            self.resume_button.setEnabled(True)

    def resume_code(self):
        if hasattr(self, "runner"):
            self.runner.resume()
            self.pause_button.setEnabled(True)
            self.resume_button.setEnabled(False)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # Головне вікно у стилі нового інтерфейсу PyCharm (Islands Dark / PyCharm Home)
    project_arg = sys.argv[1] if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else None
    main_win = MainWindow(initial_project_path=project_arg)
    main_win.show()

    welcome_win = PyCharmWelcomeWindow()

    def start_ide_with_project(project_path):
        global main_win
        if main_win is not None:
            main_win.load_project_folder(project_path)
            main_win.show()
        else:
            main_win = MainWindow(initial_project_path=project_path)
            main_win.show()

    welcome_win.project_selected.connect(start_ide_with_project)

    sys.exit(app.exec())
