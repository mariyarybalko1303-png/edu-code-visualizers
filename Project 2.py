import sys
import re
import random
import copy

from PyQt5.QtWidgets import (
    QComboBox,
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QPushButton, QGraphicsView, QGraphicsScene,
    QGraphicsObject, QLabel, QSlider, QGroupBox, QSplitter
)
from PyQt5.QtCore import (
    QTimer, Qt, QRectF, QPointF, QPropertyAnimation, QParallelAnimationGroup,
    QSequentialAnimationGroup, QEasingCurve
)
from PyQt5.QtGui import QBrush, QColor, QFont, QPen, QPainter


class AnimatedArrayBlock(QGraphicsObject):
    """Графічний елемент комірки масиву з підтримкою виділення рамки, кольору та текстових значень."""
    def __init__(self, text="", width=65.0, height=40.0, 
                 bg_color="#ffcc66", text_color="#000000", parent=None):
        super().__init__(parent)
        self._width = float(width)
        self._height = float(height)
        self._text = str(text)

        self._bg_color = QColor(bg_color)
        self._text_color = QColor(text_color)
        self._border_color = QColor("#333333")
        self._font = QFont("Arial", 12)

    def boundingRect(self):
        pen_width = 1.0
        return QRectF(-pen_width / 2, -pen_width / 2, 
                      self._width + pen_width, self._height + pen_width)

    def paint(self, painter, option, widget=None):
        rect = QRectF(0, 0, self._width, self._height)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(self._border_color, 1))
        painter.setBrush(QBrush(self._bg_color))
        painter.drawRect(rect)

        painter.setPen(QPen(self._text_color))
        painter.setFont(self._font)
        painter.drawText(rect, Qt.AlignCenter, self._text)

    def set_bg_color(self, color):
        self._bg_color = QColor(color)
        self.update()

    def set_text_color(self, color):
        self._text_color = QColor(color)
        self.update()

    def set_text(self, text):
        self._text = str(text)
        self.update()


class CartoonAnimationHandler:
    """Обробник плавної анімації появи, видалення та пульсації блоків із налаштовуваною тривалістю."""
    @staticmethod
    def animate_push_back(block_item, target_pos, duration=320):
        block_item.setTransformOriginPoint(block_item.boundingRect().center())
        block_item.setPos(target_pos)
        block_item.setOpacity(1.0)
        block_item.setScale(0.0)

        scale_anim = QPropertyAnimation(block_item, b"scale")
        scale_anim.setDuration(duration)
        scale_anim.setStartValue(0.0)
        scale_anim.setEndValue(1.0)
        scale_anim.setEasingCurve(QEasingCurve.OutBounce)
        return scale_anim

    @staticmethod
    def animate_pop(block_item, scene, duration=300):
        block_item.setTransformOriginPoint(block_item.boundingRect().center())
        group = QParallelAnimationGroup()

        scale_anim = QPropertyAnimation(block_item, b"scale")
        scale_anim.setDuration(duration)
        scale_anim.setStartValue(block_item.scale())
        scale_anim.setEndValue(0.0)
        scale_anim.setEasingCurve(QEasingCurve.InBack)

        opacity_anim = QPropertyAnimation(block_item, b"opacity")
        opacity_anim.setDuration(duration)
        opacity_anim.setStartValue(block_item.opacity())
        opacity_anim.setEndValue(0.0)

        group.addAnimation(scale_anim)
        group.addAnimation(opacity_anim)
        group.finished.connect(lambda: scene.removeItem(block_item) if block_item.scene() else None)
        return group

    @staticmethod
    def animate_change(block_item, new_value, new_bg_color="#ff9999", duration=320):
        block_item.setTransformOriginPoint(block_item.boundingRect().center())
        block_item.set_bg_color(new_bg_color)
        block_item.set_text(new_value)

        seq_group = QSequentialAnimationGroup()
        grow_anim = QPropertyAnimation(block_item, b"scale")
        grow_anim.setDuration(max(10, duration // 2))
        grow_anim.setStartValue(1.0)
        grow_anim.setEndValue(1.2)
        grow_anim.setEasingCurve(QEasingCurve.OutQuad)

        shrink_anim = QPropertyAnimation(block_item, b"scale")
        shrink_anim.setDuration(max(10, duration // 2))
        shrink_anim.setStartValue(1.2)
        shrink_anim.setEndValue(1.0)
        shrink_anim.setEasingCurve(QEasingCurve.OutBack)

        seq_group.addAnimation(grow_anim)
        seq_group.addAnimation(shrink_anim)
        return seq_group


class AdaptiveAnimationWidget(QWidget):
    """Графічна сцена візуалізації з одночасним відображенням багатьох масивів, синхронізацією анімацій та метрик."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)

        self.array_rows = {}  # { arr_name: {'label': text_item, 'blocks': [{'item': block, 'value': val}, ...]} }
        self.static_items = []

        self.block_width = 65.0
        self.block_height = 40.0
        self.spacing = 8.0
        self.base_x = 75.0
        self.base_y = 165.0
        self.active_animation_group = None
        self.anim_duration = 300

        self.metrics_item = None
        self.temp_block = None
        self.temp_label = None

    def set_animation_speed(self, step_interval_ms):
        """Адаптація тривалості анімації під інтервал таймера відтворення."""
        self.anim_duration = max(80, int(step_interval_ms * 0.75))

    def reset(self):
        if self.active_animation_group and self.active_animation_group.state() == QParallelAnimationGroup.Running:
            self.active_animation_group.stop()
        self.scene.clear()
        self.array_rows.clear()
        self.static_items.clear()
        self.metrics_item = None
        self.temp_block = None
        self.temp_label = None

    def clear_static_layer(self):
        for item in self.static_items:
            if item.scene() == self.scene:
                self.scene.removeItem(item)
        self.static_items.clear()

    def get_target_pos(self, index, row_idx=0):
        row_y = self.base_y + row_idx * (self.block_height + 45.0)
        return QPointF(self.base_x + index * (self.block_width + self.spacing), row_y)

    def finalize_running_animations(self):
        """Завершення активних анімацій перед початком нового кроку для уникнення «стрибків» блоків."""
        if self.active_animation_group and self.active_animation_group.state() == QParallelAnimationGroup.Running:
            self.active_animation_group.stop()
        for row_data in self.array_rows.values():
            for block_data in row_data['blocks']:
                item = block_data['item']
                item.setScale(1.0)
                item.setOpacity(1.0)

    def update_variables(self, new_values, step_description="", show_sum_avg=False, 
                         count_metric=None, max_indices=None, current_max_val=None, 
                         temp_val=None, pair_indices=None, show_capacity_size=False,
                         capacity_metric=None, size_metric=None, search_index=None, 
                         found_index=None, binary_range=None, binary_mid=None,
                         pivot_index=None, current_min_val=None, min_indices=None,
                         extra_vars=None, precision=2, has_sum=None, has_avg=None, active_row=None):
        self.clear_static_layer()
        self.finalize_running_animations()
        
        anim_group = QParallelAnimationGroup(self)

        # Normalize new_values to dict {arr_name: list_of_vals}
        if isinstance(new_values, dict):
            arr_dict = new_values
        elif isinstance(new_values, list):
            curr_name = list(self.array_rows.keys())[0] if self.array_rows else "a"
            arr_dict = {curr_name: new_values}
        else:
            arr_dict = {}

        # Динамічний лівий відступ (base_x) для назв масивів (запобігання накладанню на блоки)
        max_lbl_w = 45.0
        for aname in arr_dict.keys():
            lbl_text = f"{aname}:"
            calc_w = len(lbl_text) * 10.5
            try:
                from PyQt5.QtGui import QFontMetrics
                fm = QFontMetrics(QFont("Consolas", 12, QFont.Bold))
                calc_w = max(calc_w, float(fm.horizontalAdvance(lbl_text) if hasattr(fm, 'horizontalAdvance') else fm.width(lbl_text)))
            except Exception:
                pass
            if calc_w > max_lbl_w:
                max_lbl_w = calc_w
        self.base_x = max(75.0, 15.0 + max_lbl_w + 16.0)

        # 1. Текстовий коментар до кроку (автоматичне перенесення рядків та адаптація шрифту)
        desc_h = 24.0
        if step_description:
            desc_item = self.scene.addText(str(step_description))
            desc_item.setFont(QFont("Consolas", 11, QFont.Bold))
            desc_item.setDefaultTextColor(QColor("#2c3e50"))
            if hasattr(desc_item, 'setTextWidth'):
                desc_item.setTextWidth(750.0)
            try:
                desc_h = float(desc_item.boundingRect().height())
            except Exception:
                desc_h = 24.0
            desc_item.setPos(15.0, self.base_y - 110.0)
            self.static_items.append(desc_item)

        # 2. Метрики — відображаються контекстно
        metrics_parts = []
        if show_capacity_size:
            cap_str = f"Місткість (Capacity): {capacity_metric}" if capacity_metric is not None else ""
            total_elements = sum(len(v) for v in arr_dict.values())
            sz_str = f"Кількість (Size): {size_metric}" if size_metric is not None else f"Кількість (Size): {total_elements}"
            joined_cs = " | ".join(filter(None, [cap_str, sz_str]))
            metrics_parts.append(joined_cs)

        effective_has_sum = has_sum if has_sum is not None else show_sum_avg
        effective_has_avg = has_avg if has_avg is not None else False

        # Прив'язка рядка метрик до поточних змінних суми (sum / total / mainSum тощо)
        sum_metrics = []
        avg_metrics = []
        if extra_vars:
            for k, v in extra_vars.items():
                k_lower = k.lower()
                v_str = f"{v:.{precision}f}".rstrip('0').rstrip('.') if isinstance(v, float) else f"{v}"
                if k_lower in ("sum", "total"):
                    sum_metrics.append(f"Поточна сума ({k}): {v_str}")
                elif "sum" in k_lower or "total" in k_lower:
                    if "positive" in k_lower or "pos" in k_lower:
                        label = f"Сума додатних ({k})"
                    elif "negative" in k_lower or "neg" in k_lower:
                        label = f"Сума від'ємних ({k})"
                    elif "even" in k_lower:
                        label = f"Сума парних ({k})"
                    elif "odd" in k_lower:
                        label = f"Сума непарних ({k})"
                    else:
                        label = k
                    sum_metrics.append(f"{label}: {v_str}")
                elif "avg" in k_lower or "mean" in k_lower or "average" in k_lower:
                    avg_metrics.append(f"Сер ({k}): {v_str}")

        if sum_metrics:
            metrics_parts.append(" | ".join(sum_metrics))

        if avg_metrics:
            metrics_parts.append(" | ".join(avg_metrics))

        # Counters / Лічильники
        active_cnts = []
        if extra_vars:
            for k, v in extra_vars.items():
                k_lower = k.lower()
                if any(cw in k_lower for cw in ("count", "counter", "matched", "num_")) and k_lower not in ("count_metric", "capacity", "size"):
                    active_cnts.append(f"{k}: {v}")
        if active_cnts:
            metrics_parts.append(" | ".join(active_cnts))
        elif count_metric is not None and not show_capacity_size:
            metrics_parts.append(f"Кількість за умовою: {count_metric}")

        if current_min_val is not None:
            idxs_str = f" [індекси: {', '.join(map(str, min_indices))}]" if min_indices else ""
            v_str = f"{current_min_val:.{precision}f}".rstrip('0').rstrip('.') if isinstance(current_min_val, float) else f"{current_min_val}"
            metrics_parts.append(f"Мінімум (Min): {v_str}{idxs_str}")

        if current_max_val is not None:
            idxs_str = f" [індекси: {', '.join(map(str, max_indices))}]" if max_indices else ""
            v_str = f"{current_max_val:.{precision}f}".rstrip('0').rstrip('.') if isinstance(current_max_val, float) else f"{current_max_val}"
            metrics_parts.append(f"Максимум (Max): {v_str}{idxs_str}")

        if found_index is not None:
            metrics_parts.append(f"Знайдено індекс: {found_index}")
        elif binary_mid is not None and binary_range is not None:
            metrics_parts.append(f"Діапазон: [{binary_range[0]}...{binary_range[1]}] | mid: {binary_mid}")

        if metrics_parts:
            metrics_str = "   |   ".join(metrics_parts)
            metrics_y = max(self.base_y - 42.0, (self.base_y - 110.0) + desc_h + 8.0)
            if not self.metrics_item:
                self.metrics_item = self.scene.addText(metrics_str)
                self.metrics_item.setFont(QFont("Consolas", 10, QFont.Bold))
                self.metrics_item.setDefaultTextColor(QColor("#16a085"))
                if hasattr(self.metrics_item, 'setTextWidth'):
                    self.metrics_item.setTextWidth(780.0)
                self.metrics_item.setPos(15.0, metrics_y)
            else:
                self.metrics_item.setFont(QFont("Consolas", 10, QFont.Bold))
                if hasattr(self.metrics_item, 'setTextWidth'):
                    self.metrics_item.setTextWidth(780.0)
                self.metrics_item.setPos(15.0, metrics_y)
                self.metrics_item.setPlainText(metrics_str)
                self.metrics_item.setVisible(True)
        else:
            if self.metrics_item:
                self.metrics_item.setVisible(False)

        # 3. Блок буферної змінної temp
        if temp_val is not None:
            temp_pos = QPointF(self.base_x + 40, self.base_y - 150)
            if not self.temp_block:
                self.temp_label = self.scene.addText("temp:")
                self.temp_label.setFont(QFont("Consolas", 11, QFont.Bold))
                self.temp_label.setDefaultTextColor(QColor("#8e44ad"))
                self.temp_label.setPos(self.base_x - 15, self.base_y - 142)

                self.temp_block = AnimatedArrayBlock(
                    text=temp_val, width=self.block_width, height=self.block_height,
                    bg_color="#9b59b6", text_color="#ffffff"
                )
                self.scene.addItem(self.temp_block)
                anim = CartoonAnimationHandler.animate_push_back(self.temp_block, temp_pos, duration=self.anim_duration)
                anim.start()
            else:
                self.temp_block.set_text(temp_val)
                self.temp_block.set_bg_color("#9b59b6")
                CartoonAnimationHandler.animate_change(self.temp_block, temp_val, "#8e44ad", duration=self.anim_duration).start()
        else:
            if self.temp_block:
                CartoonAnimationHandler.animate_pop(self.temp_block, self.scene, duration=self.anim_duration).start()
                self.temp_block = None
            if self.temp_label:
                self.scene.removeItem(self.temp_label)
                self.temp_label = None

        # Identify active target array if explicitly passed or mentioned in description
        active_target_arr = active_row
        if not active_target_arr:
            for aname in sorted(arr_dict.keys(), key=len, reverse=True):
                # aname e.g. "matrix[1]"
                if aname in step_description or f"{aname}[" in step_description or f"{aname}." in step_description or f"({aname})" in step_description or f"[{aname}]" in step_description:
                    active_target_arr = aname
                    break

        # Remove rows for arrays no longer present
        existing_names = list(self.array_rows.keys())
        for aname in existing_names:
            if aname not in arr_dict:
                row_info = self.array_rows.pop(aname)
                if row_info['label'].scene() == self.scene:
                    self.scene.removeItem(row_info['label'])
                for bdata in row_info['blocks']:
                    if bdata['item'].scene() == self.scene:
                        self.scene.removeItem(bdata['item'])

        max_idx_set = set(max_indices) if max_indices else set()
        pair_idx_set = set(pair_indices) if pair_indices else set()

        def compute_cell_color(col_idx, active_flag):
            if active_flag and pivot_index is not None and col_idx == pivot_index:
                return "#e74c3c"  # Pivot (Red)
            elif active_flag and found_index is not None and col_idx == found_index:
                return "#2ecc71"  # Match (Green)
            elif active_flag and binary_mid is not None and col_idx == binary_mid:
                return "#e67e22"  # Mid (Orange)
            elif active_flag and binary_range is not None:
                if binary_range[0] <= col_idx <= binary_range[1]:
                    return "#3498db"  # Range (Blue)
                else:
                    return "#bdc3c7"  # Out of range (Gray)
            elif active_flag and search_index is not None and col_idx == search_index:
                return "#f1c40f"  # Scanning (Yellow)
            elif active_flag and col_idx in pair_idx_set:
                desc_lower = step_description.lower()
                if ("головн" in desc_lower or "main" in desc_lower) and "secondary" not in desc_lower and "above" not in desc_lower and "below" not in desc_lower and "побічн" not in desc_lower:
                    return "#1abc9c"  # Головна діагональ (Смарагдово-бірюзовий / Emerald Turquoise)
                elif "побічн" in desc_lower or "secondary" in desc_lower:
                    return "#e67e22"  # Побічна діагональ (Яскравий бурштиново-помаранчевий / Amber Orange)
                elif "над головн" in desc_lower or "above" in desc_lower:
                    return "#3498db"  # Над головною діагоналлю (Синій / Bright Blue)
                elif "під головн" in desc_lower or "below" in desc_lower:
                    return "#9b59b6"  # Під головною діагоналлю (Аметистовий / Purple)
                else:
                    return "#e056fd"  # Звичайний обмін / пара порівняння (Пурпуровий)
            elif active_flag and col_idx in max_idx_set:
                return "#f39c12"  # Max (Gold)
            else:
                return "#33ccff"  # Standard (Cyan)

        # Render rows for each array
        for row_idx, (arr_name, vals) in enumerate(arr_dict.items()):
            row_y = self.base_y + row_idx * (self.block_height + 45.0)

            if arr_name not in self.array_rows:
                lbl = self.scene.addText(f"{arr_name}:")
                lbl.setFont(QFont("Consolas", 12, QFont.Bold))
                lbl.setDefaultTextColor(QColor("#2c3e50"))
                lbl.setPos(-145.0, row_y + 8.0)
                self.array_rows[arr_name] = {'label': lbl, 'blocks': []}
            else:
                lbl = self.array_rows[arr_name]['label']
                lbl.setPos(-145.0, row_y + 8.0)
                lbl.setPlainText(f"{arr_name}:")

            blocks_list = self.array_rows[arr_name]['blocks']
            old_count = len(blocks_list)
            new_count = len(vals)
            min_len = min(old_count, new_count)

            is_active_row = (active_target_arr is None or arr_name == active_target_arr)

            for i in range(min_len):
                block_data = blocks_list[i]
                block_item = block_data['item']
                old_val = block_data['value']
                new_val = vals[i]

                target_color = compute_cell_color(i, is_active_row)

                if old_val != new_val:
                    block_data['value'] = new_val
                    pulse_anim = CartoonAnimationHandler.animate_change(block_item, new_val, target_color, duration=self.anim_duration)
                    anim_group.addAnimation(pulse_anim)
                else:
                    block_item.set_bg_color(target_color)

            if new_count > old_count:
                for i in range(old_count, new_count):
                    val = vals[i]
                    target_pos = self.get_target_pos(i, row_idx=row_idx)
                    color = compute_cell_color(i, is_active_row)
                    new_block = AnimatedArrayBlock(text=val, width=self.block_width, height=self.block_height, bg_color=color)
                    self.scene.addItem(new_block)
                    bounce_anim = CartoonAnimationHandler.animate_push_back(new_block, target_pos, duration=self.anim_duration)
                    anim_group.addAnimation(bounce_anim)
                    blocks_list.append({'item': new_block, 'value': val})

            elif new_count < old_count:
                blocks_to_remove = blocks_list[new_count:]
                self.array_rows[arr_name]['blocks'] = blocks_list[:new_count]
                for block_data in blocks_to_remove:
                    block_item = block_data['item']
                    block_item.set_bg_color("#e74c3c")
                    anim_group.addAnimation(CartoonAnimationHandler.animate_pop(block_item, self.scene, duration=self.anim_duration))

            for i, block_data in enumerate(blocks_list):
                if i < len(vals):
                    block_data['value'] = vals[i]
                    block_data['item'].set_text(vals[i])
                target_pos = self.get_target_pos(i, row_idx=row_idx)
                if block_data['item'].pos() != target_pos:
                    block_data['item'].setPos(target_pos)

        self.active_animation_group = anim_group
        anim_group.start()
class CppIterator:
    def __init__(self, container_name, index, is_reverse=False):
        self.container_name = container_name
        self.index = index
        self.is_reverse = is_reverse

    def clone(self):
        return CppIterator(self.container_name, self.index, self.is_reverse)


class CppUniversalEngine:
    def get_arrays_snapshot(self):
        """Знімок усіх наявних масивів у системі (включаючи 1D, 2D, 3D та багатовимірні) для відображення у UI."""
        res = {}
        for k, v in self.arrays.items():
            if isinstance(v, list):
                if len(v) > 0 and isinstance(v[0], list):
                    if len(v[0]) > 0 and isinstance(v[0][0], list):
                        # 3D Масив: tensor[i][j]
                        for i, layer in enumerate(v):
                            for j, row in enumerate(layer):
                                res[f"{k}[{i}][{j}]"] = list(row)
                    else:
                        # 2D Масив / Матриця: matrix[i]
                        for i, row in enumerate(v):
                            res[f"{k}[{i}]"] = list(row)
                else:
                    res[k] = list(v)
            else:
                res[k] = [v]
        return res


    def make_step(self, desc, pair=None, search_idx=None, found_idx=None, bin_range=None, bin_mid=None, pivot_idx=None, active_row=None):
        extra_vars = {}
        for k, v in self.variables.items():
            k_lower = k.lower()
            if any(kw in k_lower for kw in ("count", "counter", "matched", "num_")) or (("sum" in k_lower or "total" in k_lower or "avg" in k_lower or "mean" in k_lower or "average" in k_lower) and k_lower not in ("curr_sum", "sum_val")):
                if k_lower not in ("i", "j", "n", "capacity", "size"):
                    extra_vars[k] = v

        cur_t = None if self.is_in_loop_or_sorting() else self.temp_val
        return (
            self.get_arrays_snapshot(),
            str(desc),
            self.has_sum_avg,
            self.condition_count,
            list(self.max_indices) if self.max_indices else None,
            self.current_max_val,
            cur_t,
            pair,
            self.has_capacity_size,
            self.current_capacity,
            self.current_size,
            search_idx,
            found_idx,
            bin_range,
            bin_mid,
            pivot_idx,
            self.current_min_val,
            list(self.min_indices) if self.min_indices else None,
            extra_vars,
            getattr(self, "precision", 2),
            self.has_sum,
            self.has_avg,
            active_row
        )


    @staticmethod
    def split_top_level(s):
        """Розбиття аргументів верхнього рівня за комами з урахуванням вкладених дужок."""
        parts = []
        curr = []
        depth = 0
        for ch in s:
            if ch in '([{<':
                depth += 1
                curr.append(ch)
            elif ch in ')]}>':
                depth -= 1
                curr.append(ch)
            elif ch == ',' and depth == 0:
                parts.append(''.join(curr).strip())
                curr = []
            else:
                curr.append(ch)
        if curr:
            parts.append(''.join(curr).strip())
        return parts

    def resolve_container_target(self, expr_str):
        """
        Універсальне визначення цільового контейнера для сортування, реверсу або обміну.
        Підтримує:
          - 'v' (1D вектор / масив)
          - 'v.begin()', 'v.rbegin()', 'std::begin(v)', 'std::rbegin(v)'
          - 'matrix[0]' (рядок 2D вектора / матриці)
          - 'matrix[1].begin()', 'matrix[1].rbegin()'
        Повертає: (disp_name, list_reference, is_reverse)
        """
        s = expr_str.strip()
        is_rev = bool(re.search(r'\b(?:c?rbegin|c?rend)\b', s))

        # Row with std::begin(matrix[0]):
        m_std_row_it = re.match(r'^(?:std::)?(?:c?begin|c?end|c?rbegin|c?rend)\s*\(\s*([a-zA-Z_]\w*)\s*\[([^\]]+)\]\s*\)$', s)
        if m_std_row_it:
            aname = m_std_row_it.group(1)
            r_idx = int(self.eval_expression(m_std_row_it.group(2)))
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                if 0 <= r_idx < len(self.arrays[aname]):
                    return f"{aname}[{r_idx}]", self.arrays[aname][r_idx], is_rev

        # 1. Рядок 2D вектора з ітератором: matrix[0].begin()
        m_row_it = re.match(r'^([a-zA-Z_]\w*)\s*\[([^\]]+)\]\.(?:c?begin|c?end|c?rbegin|c?rend)\s*\(\s*\)$', s)
        if m_row_it:
            aname = m_row_it.group(1)
            r_idx = int(self.eval_expression(m_row_it.group(2)))
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                if 0 <= r_idx < len(self.arrays[aname]):
                    return f"{aname}[{r_idx}]", self.arrays[aname][r_idx], is_rev

        # 2. Рядок 2D вектора: matrix[0]
        m_row = re.match(r'^([a-zA-Z_]\w*)\s*\[([^\]]+)\]$', s)
        if m_row:
            aname = m_row.group(1)
            r_idx = int(self.eval_expression(m_row.group(2)))
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                if 0 <= r_idx < len(self.arrays[aname]):
                    return f"{aname}[{r_idx}]", self.arrays[aname][r_idx], is_rev

        # 3. 1D ітераторний метод: v.begin(), v.rbegin()
        m_it = re.match(r'^([a-zA-Z_]\w*)\.(?:c?begin|c?end|c?rbegin|c?rend)\s*\(\s*\)$', s)
        if m_it:
            cname = m_it.group(1)
            if cname in self.arrays:
                return cname, self.arrays[cname], is_rev

        # 4. std::begin(v), std::rbegin(v)
        m_std_it = re.match(r'^(?:std::)?(?:c?begin|c?end|c?rbegin|c?rend)\s*\(\s*([a-zA-Z_]\w*)\s*\)$', s)
        if m_std_it:
            cname = m_std_it.group(1)
            if cname in self.arrays:
                return cname, self.arrays[cname], is_rev

        # 5. Пряма назва контейнера: 'v'
        if s in self.arrays:
            return s, self.arrays[s], is_rev

        # 6. Fallback до main_array_name
        return s, self.arrays.get(s, self.arrays.get(self.main_array_name, None)), is_rev

    def run_quicksort_visualizer(self, cname, low, high, steps):
        disp_name, arr, _ = self.resolve_container_target(cname)
        if arr is None or not isinstance(arr, list):
            return
        if low >= high or low < 0 or high >= len(arr):
            return

        pivot_idx = high
        pivot_val = arr[pivot_idx]

        cur_temp = None

        steps.append((
            self.get_arrays_snapshot(),
            f"QuickSort: Обрано опорний елемент (pivot) = {disp_name}[{pivot_idx}] ({pivot_val}) для діапазону [{low}...{high}]",
            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_temp, None,
            self.has_capacity_size, self.current_capacity, self.current_size, None, None, [low, high], None, pivot_idx
        ))

        i = low - 1
        for j in range(low, high):
            self.active_pair = [j, pivot_idx]
            steps.append((
                self.get_arrays_snapshot(),
                f"QuickSort: Порівняння {disp_name}[{j}] ({arr[j]}) з pivot ({pivot_val})",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_temp, self.active_pair,
                self.has_capacity_size, self.current_capacity, self.current_size, None, None, [low, high], None, pivot_idx
            ))

            if arr[j] <= pivot_val:
                i += 1
                if i != j:
                    self.active_pair = [i, j]
                    old_i, old_j = arr[i], arr[j]
                    arr[i], arr[j] = old_j, old_i
                    steps.append((
                        self.get_arrays_snapshot(),
                        f"QuickSort: {disp_name}[{j}] <= pivot ({pivot_val}). Обмін {disp_name}[{i}] ({old_i}) <-> {disp_name}[{j}] ({old_j})",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_temp, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, [low, high], None, pivot_idx
                    ))

        pi = i + 1
        if pi != high:
            self.active_pair = [pi, high]
            old_pi, old_h = arr[pi], arr[high]
            arr[pi], arr[high] = old_h, old_pi
            steps.append((
                self.get_arrays_snapshot(),
                f"QuickSort: Встановлення pivot ({pivot_val}) на фінальну позицію [{pi}]",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_temp, self.active_pair,
                self.has_capacity_size, self.current_capacity, self.current_size, None, None, [low, high], None, pi
            ))
        else:
            steps.append((
                self.get_arrays_snapshot(),
                f"QuickSort: Pivot ({pivot_val}) вже на правильній позиції [{pi}]",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_temp, None,
                self.has_capacity_size, self.current_capacity, self.current_size, None, None, [low, high], None, pi
            ))

        self.temp_val = None
        self.active_pair = None
        self.loop_depth = 0
        self.in_sorting = False

        self.run_quicksort_visualizer(cname, low, pi - 1, steps)
        self.run_quicksort_visualizer(cname, pi + 1, high, steps)


    """
    Універсальний симулятор та інтерпретатор коду C++20:
    - Стек областей видимості (Scope Stack) для коректної обробки вкладених блоків та змінних
    - Динамічні безпечні ліміти ітерацій відповідно до розмірів масивів
    - Дійсна діагностика синтаксису з виведенням попереджень та помилок обчислення
    - Підтримка всіх видів сортування, бінарного/лінійного пошуків, векторів та стандартних бібліотек C++20
    """
    
    @staticmethod
    def parse_nested_array(init_str):
        """Перетворення списку ініціалізації C++ {{1, 2}, {3, 4}} у вкладений список Python."""
        s = init_str.strip().rstrip(';').strip()
        if not s:
            return []
        py_str = re.sub(r'\{', '[', s)
        py_str = re.sub(r'\}', ']', py_str)
        while py_str.count('[') < py_str.count(']') and py_str.endswith(']'):
            py_str = py_str[:-1].strip()
        try:
            return eval(py_str, {"__builtins__": {}})
        except Exception:
            return []

    @staticmethod
    def create_empty_multidim(dims, fill=0):
        """Створення порожнього багатовимірного масиву за заданими розмірностями."""
        if not dims:
            return fill
        if len(dims) == 1:
            return [fill] * dims[0]
        return [CppUniversalEngine.create_empty_multidim(dims[1:], fill) for _ in range(dims[0])]

    def __init__(self):
        self.scopes = [{}]  # Стек областей видимості
        self.type_aliases = {}
        self.iterators = {}
        self.arrays = {}
        self.main_array_name = "arr"
        self.random_min = 1
        self.random_max = 100
        self.is_real_dist = False
        self.has_sum = False
        self.has_avg = False
        self.has_sum_avg = False
        self.has_count = False
        self.has_max_search = False
        self.has_capacity_size = False
        self.has_linear_search = False
        self.has_binary_search = False
        self.condition_count = None
        self.max_indices = []
        self.current_max_val = None
        self.temp_val = None
        self.active_pair = None
        self.loop_depth = 0
        self.in_sorting = False
        self.current_capacity = None
        self.current_size = None
        self.vector_capacities = {}
        self.float_arrays = set()
        self.distributions = {}
        self.generators = set()
        self.random_seed = None
        self.search_index = None
        self.found_index = None
        self.search_target = None
        self.binary_range = None
        self.binary_mid = None
        self.current_min_val = None
        self.min_indices = []
        self.precision = 2
        self.fixed_format = False
        self.last_eval_error = None


    def pad_multidim(self, vals, dims, default_val=0):
        if not dims:
            return vals
        if len(dims) == 2 and isinstance(vals, list) and len(vals) == 1 and isinstance(vals[0], list) and len(vals[0]) > 0 and isinstance(vals[0][0], list):
            vals = vals[0]
        if len(dims) == 1:
            target_len = dims[0]
            res = list(vals)[:target_len] if isinstance(vals, (list, tuple)) else []
            while len(res) < target_len:
                res.append(default_val)
            return res
        elif len(dims) == 2:
            target_rows, target_cols = dims[0], dims[1]
            res = []
            vals_list = list(vals) if isinstance(vals, (list, tuple)) else []
            for r in range(target_rows):
                row_vals = vals_list[r] if r < len(vals_list) and isinstance(vals_list[r], (list, tuple)) else []
                padded_row = list(row_vals)[:target_cols]
                while len(padded_row) < target_cols:
                    padded_row.append(default_val)
                res.append(padded_row)
            return res
        elif len(dims) == 3:
            target_d1, target_d2, target_d3 = dims[0], dims[1], dims[2]
            res = []
            vals_list = list(vals) if isinstance(vals, (list, tuple)) else []
            for i in range(target_d1):
                layer = vals_list[i] if i < len(vals_list) and isinstance(vals_list[i], (list, tuple)) else []
                layer_list = list(layer) if isinstance(layer, (list, tuple)) else []
                layer_res = []
                for j in range(target_d2):
                    row = layer_list[j] if j < len(layer_list) and isinstance(layer_list[j], (list, tuple)) else []
                    padded_row = list(row)[:target_d3]
                    while len(padded_row) < target_d3:
                        padded_row.append(default_val)
                    layer_res.append(padded_row)
                res.append(layer_res)
            return res
        return vals

    def parse_std_array_type(self, type_str):
        dims = []
        curr = type_str.strip()
        elem_type = "int"
        while True:
            m = re.match(r"^(?:std\s*::\s*)?array\s*<\s*(.+)\s*,\s*([^>]+)\s*>$", curr)
            if not m:
                elem_type = curr.strip()
                break
            inner_type = m.group(1).strip()
            dim_expr = m.group(2).strip()
            dim_val = int(self.eval_expression(dim_expr))
            dims.append(dim_val)
            curr = inner_type
        return dims, elem_type

    def parse_num(self, val):
        if isinstance(val, (set, list, tuple)):
            if len(val) > 0:
                val = list(val)[0]
            else:
                return 0
        if isinstance(val, bool):
            return val
        if isinstance(val, float):
            return int(val) if val.is_integer() else round(val, 4)
        if isinstance(val, int):
            return val
        if isinstance(val, str):
            val_clean = val.strip().strip({}).strip()
            try:
                f = float(val_clean)
                return int(f) if f.is_integer() else round(f, 4)
            except ValueError:
                pass
        return val

    def eval_int(self, expr_str):
        val = self.parse_num(self.eval_expression(expr_str))
        try:
            return int(val)
        except (ValueError, TypeError):
            return 0

    @property
    def variables(self):
        """Агрегований словник усіх діючих змінних з урахуванням вкладених областей видимості."""
        res = {}
        for scope in self.scopes:
            res.update(scope)
        return res

    def push_scope(self):
        """Створення нової вкладеної області видимості (наприклад, при вході у блок циклу чи умови)."""
        self.scopes.append({})

    def pop_scope(self):
        """Вихід із вкладеної області видимості з очищенням її локальних змінних."""
        if len(self.scopes) > 1:
            self.scopes.pop()

    def get_var(self, name, default=0):
        """Пошук значення змінної, починаючи з найближчої вкладеної області видимості."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return default

    def set_var(self, name, val, is_decl=False):
        """Присвоєння значення змінній у відповідній області видимості."""
        if is_decl or not self.scopes:
            self.scopes[-1][name] = val
        else:
            for scope in reversed(self.scopes):
                if name in scope:
                    scope[name] = val
                    return
            self.scopes[-1][name] = val

    def clean_code(self, source):
        prec_m = re.search(r"(?:std\s*::\s*)?setprecision\s*\(\s*(\d+)\s*\)", source)
        if prec_m:
            self.precision = int(prec_m.group(1))
            self.fixed_format = "fixed" in source.lower()
        else:
            self.precision = 2
            self.fixed_format = False

        no_block_comments = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
        no_line_comments = re.sub(r"//.*", "", no_block_comments)
        no_cin_stmts = re.sub(r"\b(?:std\s*::\s*)?cin\s*>>\s*[^;]+;", "", no_line_comments)

        # 1. Extract all using type aliases e.g. using Alias = Target;
        self.type_aliases = {}
        for m_u in re.finditer(r"\busing\s+([a-zA-Z_]\w*)\s*=\s*([^;]+);", no_cin_stmts):
            alias = m_u.group(1).strip()
            target = m_u.group(2).strip()
            for k, v in list(self.type_aliases.items()):
                target = re.sub(rf"\b{k}\b", v, target)
            self.type_aliases[alias] = target

        normalized_code = re.sub(r"\busing\s+[a-zA-Z_]\w*\s*=\s*[^;]+;", "", no_cin_stmts)
        normalized_code = re.sub(r"\busing\s+namespace\s+\w+\s*;", "", normalized_code)
        for alias, target in list(self.type_aliases.items()):
            normalized_code = re.sub(rf"\b{alias}\b", target, normalized_code)

        normalized_code = re.sub(r"\bstd\s*::\s*size_t\b", "size_t", normalized_code)

        def repl_comma_decls(m):
            type_str = m.group(1)
            rest = m.group(2)
            if "{" in rest:
                return m.group(0)
            parts = rest.split(",")
            out = []
            for p in parts:
                p = p.strip().rstrip(";")
                if p:
                    if not p.startswith(type_str):
                        p = f"{type_str} {p}"
                    out.append(p)
            return "; ".join(out) + ";"

        def repl_uniform_init(m):
            qual, type_name, var_name, init_val = m.group(1) or "", m.group(2), m.group(3), m.group(4).strip()
            if "{" in init_val or "[" in var_name or "array" in type_name:
                return m.group(0)
            if not init_val:
                init_val = "0.0" if type_name in ("double", "float") else "0"
            return f"{qual}{type_name} {var_name} = {init_val};"

        normalized_code = re.sub(
            r"\b(constexpr\s+|const\s+)?(long\s+long|long|short|char|int|double|float|auto|bool|size_t)\s+([a-zA-Z_]\w*)\s*\{\s*([^}]*)\s*\}\s*;",
            repl_uniform_init,
            normalized_code
        )

        normalized = re.sub(r"\b(long\s+long|long|short|char|int|double|float|auto|bool|size_t)\s+([a-zA-Z_]\w*\s*=[^;]+);?", repl_comma_decls, normalized_code)

        cleaned_lines = []
        for line in normalized.splitlines():
            l = line.strip()
            if l.startswith("#"):
                continue
            cleaned_lines.append(line)
        return " ".join(cleaned_lines)

    def detect_features(self, code):
        code_lower = code.lower()
        self.has_temp_in_code = bool(re.search(r"\btemp\b", code_lower))
        self.is_sorting_context = bool(re.search(r"\b(pass|swapped|indexmin|index_min|sort)\b", code_lower))
        self.has_sum = bool(re.search(r"\b(sum|total|accumulate)\b|\b\w*sum\w*\b", code_lower))
        self.has_avg = bool(re.search(r"\b(avg|average|mean)\b", code_lower))
        self.has_sum_avg = self.has_sum or self.has_avg
        self.has_count = bool(re.search(r"\b(count|counter|matched|count_if)\b", code_lower))
        self.has_max_search = bool(re.search(r"\b(max|maxval|max_val|max_element|maximum)\b", code_lower))
        self.has_capacity_size = bool(re.search(r"\b(capacity|cap|actual_size|vector|push_back|pop_back|reserve|resize|shrink_to_fit)\b", code_lower))
        self.has_binary_search = bool(re.search(r"\b(binary_search|binarysearch|mid|low|high)\b", code_lower))
        self.has_linear_search = bool(re.search(r"\b(find|search|target|key)\b|==\s*target|target\s*==", code_lower)) and not self.has_binary_search
        self.has_quicksort = bool(re.search(r"\b(quick_sort|quicksort|partition|pivot)\b", code_lower))

    def resolve_iterator_expr(self, expr_str):
        expr = expr_str.strip()

        next_m = re.match(r"(?:std::)?next\s*\((.*)\)", expr)
        if next_m:
            args = [a.strip() for a in next_m.group(1).split(',')]
            base_it = self.resolve_iterator_expr(args[0])
            offset = int(self.eval_expression(args[1])) if len(args) > 1 else 1
            if isinstance(base_it, CppIterator):
                res = base_it.clone()
                res.index += (-offset if res.is_reverse else offset)
                return res

        prev_m = re.match(r"(?:std::)?prev\s*\((.*)\)", expr)
        if prev_m:
            args = [a.strip() for a in prev_m.group(1).split(',')]
            base_it = self.resolve_iterator_expr(args[0])
            offset = int(self.eval_expression(args[1])) if len(args) > 1 else 1
            if isinstance(base_it, CppIterator):
                res = base_it.clone()
                res.index -= (-offset if res.is_reverse else offset)
                return res

        begin_m = re.match(r"(?:std::)?begin\s*\(\s*(\w+)\s*\)", expr)
        if begin_m:
            return CppIterator(begin_m.group(1), 0, False)

        end_m = re.match(r"(?:std::)?end\s*\(\s*(\w+)\s*\)", expr)
        if end_m:
            cname = end_m.group(1)
            return CppIterator(cname, len(self.arrays.get(cname, [])), False)

        rbegin_m = re.match(r"(?:std::)?rbegin\s*\(\s*(\w+)\s*\)", expr)
        if rbegin_m:
            cname = rbegin_m.group(1)
            return CppIterator(cname, len(self.arrays.get(cname, [])) - 1, True)

        rend_m = re.match(r"(?:std::)?rend\s*\(\s*(\w+)\s*\)", expr)
        if rend_m:
            return CppIterator(rend_m.group(1), -1, True)

        method_m = re.match(r"(\w+)\.(begin|end|rbegin|rend)\s*\(\s*\)", expr)
        if method_m:
            cname, mname = method_m.group(1), method_m.group(2)
            c_len = len(self.arrays.get(cname, []))
            if mname == "begin": return CppIterator(cname, 0, False)
            if mname == "end": return CppIterator(cname, c_len, False)
            if mname == "rbegin": return CppIterator(cname, c_len - 1, True)
            if mname == "rend": return CppIterator(cname, -1, True)

        if "+" in expr or "-" in expr:
            op = "+" if "+" in expr else "-"
            parts = expr.split(op, 1)
            left_it = self.resolve_iterator_expr(parts[0])
            if isinstance(left_it, CppIterator):
                offset = int(self.eval_expression(parts[1]))
                res = left_it.clone()
                if op == "+":
                    res.index += (-offset if res.is_reverse else offset)
                else:
                    res.index -= (-offset if res.is_reverse else offset)
                return res

        if expr in self.iterators:
            return self.iterators[expr].clone()

        return None

    def is_in_loop_or_sorting(self):
        """Повертає True, якщо виконання зараз відбувається всередині циклу (for/while/do-while) або сортування."""
        return (getattr(self, "loop_depth", 0) > 0) or getattr(self, "in_sorting", False)

    def is_float_array(self, name):
        """Визначення, чи містить масив дійсні числа (double/float)."""
        if name in getattr(self, "float_arrays", set()):
            return True
        arr = self.arrays.get(name, [])
        if arr:
            first = arr[0]
            while isinstance(first, list) and first:
                first = first[0]
            if isinstance(first, float):
                return True
        return getattr(self, "is_real_dist", False)

    def get_sizeof(self, target_expr):
        """
        Обчислення розміру в байтах sizeof(...) відповідно до C++20:
        - Базові типи: sizeof(int)=4, sizeof(double)=8, sizeof(char)=1, sizeof(short)=2, sizeof(long long)=8, sizeof(size_t)=8
        - Одновимірні масиви: sizeof(a) = len(a) * sizeof(elem), sizeof(a[0]) = sizeof(elem)
        - Багатовимірні масиви:
            sizeof(matrix) = rows * cols * sizeof(elem)
            sizeof(matrix[0]) = cols * sizeof(elem) (розмір одного рядка)
            sizeof(matrix[0][0]) = sizeof(elem)
            sizeof(tensor) = d1 * d2 * d3 * sizeof(elem)
        - Ідіома кількості елементів: sizeof(a) / sizeof(a[0])
        """
        target = target_expr.strip()
        type_sizes = {
            "int": 4, "short": 2, "short int": 2, "long": 8, "long int": 8,
            "long long": 8, "long long int": 8, "float": 4, "double": 8,
            "char": 1, "bool": 1, "size_t": 8, "std::size_t": 8, "auto": 4
        }
        if target in type_sizes:
            return type_sizes[target]

        # 3D елемент: tensor[i][j][k]
        m3 = re.match(r"^(\w+)\s*\[([^\]]+)\]\s*\[([^\]]+)\]\s*\[([^\]]+)\]$", target)
        if m3:
            aname = m3.group(1)
            return 8 if self.is_float_array(aname) else 4

        # 2D доступ: matrix[i][j] (елемент) або tensor[i][j] (1D рядок 3D-тензора)
        m2 = re.match(r"^(\w+)\s*\[([^\]]+)\]\s*\[([^\]]+)\]$", target)
        if m2:
            aname = m2.group(1)
            elem_size = 8 if self.is_float_array(aname) else 4
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                arr = self.arrays[aname]
                if arr and isinstance(arr[0], list) and arr[0] and isinstance(arr[0][0], list):
                    # 3D: tensor[i][j] є 1D рядком
                    return len(arr[0][0]) * elem_size
            return elem_size

        # 1D доступ: a[i] (елемент), matrix[i] (рядок 2D) або tensor[i] (шар 3D)
        m1 = re.match(r"^(\w+)\s*\[([^\]]+)\]$", target)
        if m1:
            aname = m1.group(1)
            elem_size = 8 if self.is_float_array(aname) else 4
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                arr = self.arrays[aname]
                if arr and isinstance(arr[0], list):
                    if arr[0] and isinstance(arr[0][0], list):
                        # 3D шар: rows * cols * elem_size
                        return len(arr[0]) * len(arr[0][0]) * elem_size
                    else:
                        # 2D рядок: cols * elem_size
                        return len(arr[0]) * elem_size
            return elem_size

        # Весь масив / контейнер: sizeof(a), sizeof(matrix), sizeof(tensor)
        if target in self.arrays and isinstance(self.arrays[target], list):
            arr = self.arrays[target]
            elem_size = 8 if self.is_float_array(target) else 4
            if arr and isinstance(arr[0], list):
                if arr[0] and isinstance(arr[0][0], list):
                    return len(arr) * len(arr[0]) * len(arr[0][0]) * elem_size
                else:
                    return len(arr) * len(arr[0]) * elem_size
            else:
                return len(arr) * elem_size

        # Скалярна змінна: sizeof(x)
        if target in self.variables:
            v = self.get_var(target)
            return 8 if isinstance(v, float) else 4

        return 4

    def eval_expression(self, expr_str):
        expr = str(expr_str).strip()
        if not expr:
            return 0

        # Підтримка оператора sizeof(...) у виразах C++20
        expr = re.sub(r'\bsizeof\s*\(([^)]+)\)|\bsizeof\s+([a-zA-Z_]\w*(?:\[[^\]]+\])*)',
                      lambda m: str(self.get_sizeof(m.group(1) or m.group(2))), expr)

        has_float = "double" in expr or "float" in expr or "." in expr or getattr(self, "is_real_dist", False)

        # C++ цілочисельне ділення / N -> // N лише якщо немає дійсних чисел або явного приведення до float/double
        if not has_float:
            expr = re.sub(r"/\s*(\d+)", r"// \1", expr)

        self.last_eval_error = None

        # std::max_element
        max_el_m = re.search(r"(?:std::)?max_element\s*\(([^,]+),\s*([^)]+)\)", expr)
        if max_el_m:
            it1 = self.resolve_iterator_expr(max_el_m.group(1))
            cname = it1.container_name if isinstance(it1, CppIterator) else self.main_array_name
            if cname in self.arrays and self.arrays[cname]:
                arr = self.arrays[cname]
                m_val = max(arr)
                self.current_max_val = m_val
                self.max_indices = [idx for idx, x in enumerate(arr) if x == m_val]
                expr = expr.replace(max_el_m.group(0), str(m_val))

        # std::min_element
        min_el_m = re.search(r"(?:std::)?min_element\s*\(([^,]+),\s*([^)]+)\)", expr)
        if min_el_m:
            it1 = self.resolve_iterator_expr(min_el_m.group(1))
            cname = it1.container_name if isinstance(it1, CppIterator) else self.main_array_name
            if cname in self.arrays and self.arrays[cname]:
                arr = self.arrays[cname]
                m_val = min(arr)
                self.current_min_val = m_val
                self.min_indices = [idx for idx, x in enumerate(arr) if x == m_val]
                expr = expr.replace(min_el_m.group(0), str(m_val))

        # std::count_if та std::count
        count_if_m = re.search(r"(?:std::)?count_if\s*\(([^,]+),\s*([^,]+),\s*\[[^\]]*\]\s*\([^\)]*\)\s*\{?\s*return\s*([^;}]+);?\s*\}?\s*\)", expr)
        if count_if_m:
            it1 = self.resolve_iterator_expr(count_if_m.group(1))
            cond_template = count_if_m.group(3).strip()
            cname = it1.container_name if isinstance(it1, CppIterator) else self.main_array_name
            if cname in self.arrays:
                arr = self.arrays[cname]
                matched = 0
                for item in arr:
                    cond_eval = re.sub(r"\b[a-zA-Z_]\w*\b", str(item), cond_template)
                    try:
                        if eval(cond_eval):
                            matched += 1
                    except Exception:
                        pass
                self.condition_count = matched
                expr = expr.replace(count_if_m.group(0), str(matched))

        count_m = re.search(r"(?:std::)?count\s*\(([^,]+),\s*([^,]+),\s*([^)]+)\)", expr)
        if count_m:
            it1 = self.resolve_iterator_expr(count_m.group(1))
            val_to_count = self.eval_expression(count_m.group(3))
            cname = it1.container_name if isinstance(it1, CppIterator) else self.main_array_name
            if cname in self.arrays:
                matched = self.arrays[cname].count(val_to_count)
                self.condition_count = matched
                expr = expr.replace(count_m.group(0), str(matched))

        # std::accumulate
        accum_m = re.search(r"(?:std::)?accumulate\s*\(([^,]+),\s*([^,]+),\s*([^)]+)\)", expr)
        if accum_m:
            it1 = self.resolve_iterator_expr(accum_m.group(1))
            it2 = self.resolve_iterator_expr(accum_m.group(2))
            init_val = self.eval_expression(accum_m.group(3))
            cname = it1.container_name if isinstance(it1, CppIterator) else self.main_array_name
            if cname in self.arrays:
                arr = self.arrays[cname]
                start_i = it1.index if isinstance(it1, CppIterator) else 0
                end_i = it2.index if isinstance(it2, CppIterator) else len(arr)
                sum_val = init_val + sum(arr[start_i:end_i])
                expr = expr.replace(accum_m.group(0), str(sum_val))

        dist_fn = re.search(r"(?:std::)?distance\s*\(([^,]+),\s*([^)]+)\)", expr)
        if dist_fn:
            it1 = self.resolve_iterator_expr(dist_fn.group(1))
            it2 = self.resolve_iterator_expr(dist_fn.group(2))
            if isinstance(it1, CppIterator) and isinstance(it2, CppIterator):
                val_dist = abs(it2.index - it1.index)
                expr = expr.replace(dist_fn.group(0), str(val_dist))

        for it_name, it_obj in self.iterators.items():
            if it_obj.container_name in self.arrays:
                arr = self.arrays[it_obj.container_name]
                curr_val = arr[it_obj.index] if 0 <= it_obj.index < len(arr) else 0
                expr = re.sub(rf"\*\s*{it_name}\b", str(curr_val), expr)

        expr = re.sub(r"\*\s*\(\s*(\w+)\s*\+\s*([^)]+)\)", r"\1[\2]", expr)

        # 3D Array access tensor[i][j][k] або tensor.at(i).at(j).at(k)
        def repl_3d_access(m):
            aname = m.group(1)
            r1 = m.group(2) or m.group(3)
            r2 = m.group(4) or m.group(5)
            r3 = m.group(6) or m.group(7)
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                try:
                    i1, i2, i3 = int(self.eval_expression(r1)), int(self.eval_expression(r2)), int(self.eval_expression(r3))
                    return str(self.arrays[aname][i1][i2][i3])
                except Exception:
                    pass
            return m.group(0)
        expr = re.sub(r"\b(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", repl_3d_access, expr)

        # 2D Array access matrix[i][j] або matrix.at(i).at(j) (Слайд 12)
        def repl_2d_access(m):
            aname = m.group(1)
            r1 = m.group(2) or m.group(3)
            r2 = m.group(4) or m.group(5)
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                try:
                    i1, i2 = int(self.eval_expression(r1)), int(self.eval_expression(r2))
                    return str(self.arrays[aname][i1][i2])
                except Exception:
                    pass
            return m.group(0)
        expr = re.sub(r"\b(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", repl_2d_access, expr)

        # 1D Array access arr[i]
        def repl_array_access(m):
            aname = m.group(1)
            raw_i = m.group(2) or m.group(3)
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                try:
                    eval_idx = int(self.eval_expression(raw_i))
                    arr_ref = self.arrays[aname]
                    if 0 <= eval_idx < len(arr_ref):
                        return str(arr_ref[eval_idx])
                except Exception:
                    pass
            return m.group(0)
        expr = re.sub(r"\b(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", repl_array_access, expr)

        for name, arr in self.arrays.items():
            if isinstance(arr, list) and len(arr) > 0 and isinstance(arr[0], list):
                expr = re.sub(rf"\b(?:std\s*::\s*)?(?:s)?size\s*\(\s*{name}\s*\[[^\]]+\]\s*\)", str(len(arr[0])), expr)
                expr = re.sub(rf"\b(?:std\s*::\s*)?(?:s)?size\s*\(\s*{name}\s*\)", str(len(arr)), expr)
            elif isinstance(arr, list):
                expr = re.sub(rf"\b(?:std\s*::\s*)?(?:s)?size\s*\(\s*{name}\s*\)", str(len(arr)), expr)
            if arr:
                expr = re.sub(rf"\b{name}\.front\s*\(\s*\)", str(arr[0]), expr)
                expr = re.sub(rf"\b{name}\.back\s*\(\s*\)", str(arr[-1]), expr)
            expr = re.sub(rf"\b{name}\.size\s*\(\s*\)", str(len(arr)), expr)
            expr = re.sub(rf"\b{name}\.empty\s*\(\s*\)", str(len(arr) == 0), expr)
            expr = re.sub(rf"\b{name}\.capacity\s*\(\s*\)", str(self.vector_capacities.get(name, self.current_capacity or len(arr))), expr)

        expr = re.sub(r"\(\s*(?:double|float|int)\s*\)", "", expr)
        expr = re.sub(r"static_cast\s*<\s*(?:double|float)\s*>\s*\(([^)]+)\)", r"float(\1)", expr)
        expr = re.sub(r"static_cast\s*<\s*int\s*>\s*\(([^)]+)\)", r"int(\1)", expr)

        # Generator & Distribution properties (.min(), .max())
        for dname, (dmin, dmax, is_real) in list(self.distributions.items()):
            expr = re.sub(rf'\b{dname}\.min\s*\(\s*\)', str(dmin), expr)
            expr = re.sub(rf'\b{dname}\.max\s*\(\s*\)', str(dmax), expr)

        for gname in list(self.generators):
            expr = re.sub(rf'\b{gname}\.min\s*\(\s*\)', '0', expr)
            expr = re.sub(rf'\b{gname}\.max\s*\(\s*\)', '4294967295', expr)

        expr = re.sub(r'\b(?:std\s*::\s*)?mt19937(?:::min\s*\(\s*\)|\.min\s*\(\s*\))', '0', expr)
        expr = re.sub(r'\b(?:std\s*::\s*)?mt19937(?:::max\s*\(\s*\)|\.max\s*\(\s*\))', '4294967295', expr)
        expr = re.sub(r'\b(?:std\s*::\s*)?mt19937_64(?:::min\s*\(\s*\)|\.min\s*\(\s*\))', '0', expr)
        expr = re.sub(r'\b(?:std\s*::\s*)?mt19937_64(?:::max\s*\(\s*\)|\.max\s*\(\s*\))', '18446744073709551615', expr)

        # Distribution calls by name: dist(gen), reals(generator), etc.
        def repl_dist_call(m):
            dname = m.group(1)
            if dname in self.distributions:
                dmin, dmax, is_real = self.distributions[dname]
                if is_real:
                    return str(round(random.uniform(dmin, dmax), getattr(self, "precision", 2)))
                else:
                    return str(random.randint(int(dmin), int(dmax)))
            return m.group(0)

        if self.distributions:
            d_names_re = '|'.join(map(re.escape, self.distributions.keys()))
            expr = re.sub(rf'\b({d_names_re})\s*\(\s*(?:[a-zA-Z_]\w*)?\s*\)', repl_dist_call, expr)

        # Direct generator calls: gen(), generator()
        for gname in list(self.generators):
            expr = re.sub(rf'\b{gname}\s*\(\s*\)', lambda _: str(random.randint(int(self.random_min), int(self.random_max))), expr)

        expr = re.sub(r"\brand\s*\(\s*\)", str(random.randint(0, 32767)), expr)
        expr = re.sub(r"\b\w*dist\w*\s*\(\s*\w*\s*\)", f"__random_val()", expr, flags=re.IGNORECASE)

        env = {
            "__random_val": lambda: round(random.uniform(self.random_min, self.random_max), 2) if getattr(self, "is_real_dist", False) else random.randint(int(self.random_min), int(self.random_max)),
            "true": True,
            "false": False,
            "bool": bool,
            "size_t": int,
            "float": float,
            "double": float,
            "int": int,
            "nullptr": 0,
            "NULL": 0
        }
        env.update(self.variables)

        if self.main_array_name in self.arrays:
            env.setdefault("N", len(self.arrays[self.main_array_name]))
            env.setdefault("n", len(self.arrays[self.main_array_name]))

        try:
            res = eval(expr, {"__builtins__": {}}, env)
            return self.parse_num(res)
        except Exception as e:
            self.last_eval_error = f"Обчислення '{expr_str}': {e}"
            if "dist" in expr or "gen" in expr:
                return round(random.uniform(self.random_min, self.random_max), 2) if getattr(self, "is_real_dist", False) else random.randint(int(self.random_min), int(self.random_max))
            return 0

    def run(self, code_text):
        self.scopes = [{}]
        self.iterators.clear()
        self.arrays.clear()
        self.main_array_name = "arr"
        self.random_min, self.random_max = 1, 100
        self.is_real_dist = False
        self.has_sum = False
        self.has_avg = False
        self.condition_count = None
        self.max_indices = []
        self.current_max_val = None
        self.temp_val = None
        self.active_pair = None
        self.current_capacity = None
        self.current_size = None
        self.vector_capacities.clear()
        self.float_arrays.clear()
        self.search_index = None
        self.found_index = None
        self.search_target = None
        self.binary_range = None
        self.binary_mid = None
        self.current_min_val = None
        self.min_indices = []
        self.precision = 2
        self.fixed_format = False
        self.last_eval_error = None
        steps = []

        code = self.clean_code(code_text)
        self.detect_features(code)

        self.distributions.clear()
        self.generators = {'gen', 'generator', 'rng', 'engine'}
        self.random_seed = None

        # 1. Parse Generators: std::mt19937, std::mt19937_64, std::default_random_engine
        gen_pattern = r'\b(?:std\s*::\s*)?(?:mt19937(?:_64)?|default_random_engine)\s+([a-zA-Z_]\w*)(?:\s*(?:\{\s*([^}]*)\s*\}|\(\s*([^)]*)\s*\)))?;?'
        for m_gen in re.finditer(gen_pattern, code):
            g_name = m_gen.group(1)
            self.generators.add(g_name)
            raw_seed = (m_gen.group(2) or m_gen.group(3) or "").strip()
            if raw_seed:
                if re.search(r'\b(?:rd|seed)\s*\(\s*\)', raw_seed) or "random_device" in raw_seed:
                    random.seed()
                    self.random_seed = None
                else:
                    try:
                        seed_val = int(self.eval_expression(raw_seed))
                        random.seed(seed_val)
                        self.random_seed = seed_val
                    except Exception:
                        random.seed()
            else:
                random.seed(5489)
                self.random_seed = 5489

        # 2. Parse Distributions: uniform_int_distribution, uniform_real_distribution
        dist_pattern = r'\b(?:std\s*::\s*)?(uniform_(?:int|real)_distribution)\s*(?:<\s*([a-zA-Z_]\w*)\s*>)?\s*([a-zA-Z_]\w*)\s*(?:\{\s*([^}]*)\s*\}|\(\s*([^)]*)\s*\))'
        for m_d in re.finditer(dist_pattern, code):
            d_kind = m_d.group(1)
            t_name = (m_d.group(2) or "").strip()
            d_name = m_d.group(3).strip()
            args_str = (m_d.group(4) or m_d.group(5) or "").strip()
            is_real = ("real" in d_kind) or (t_name in ("double", "float"))
            d_min, d_max = (1.0, 100.0) if is_real else (1, 100)
            if args_str:
                args = [a.strip() for a in args_str.split(",") if a.strip()]
                if len(args) >= 2:
                    try:
                        d_min = float(self.eval_expression(args[0])) if is_real else int(self.eval_expression(args[0]))
                        d_max = float(self.eval_expression(args[1])) if is_real else int(self.eval_expression(args[1]))
                    except Exception:
                        pass
                elif len(args) == 1:
                    try:
                        d_max = float(self.eval_expression(args[0])) if is_real else int(self.eval_expression(args[0]))
                        d_min = 0.0 if is_real else 0
                    except Exception:
                        pass
            self.distributions[d_name] = (d_min, d_max, is_real)
            self.random_min = d_min
            self.random_max = d_max
            self.is_real_dist = is_real

        main_match = re.search(r"int\s+main\s*\([^)]*\)\s*\{(.*)\}", code, re.DOTALL)
        body = main_match.group(1) if main_match else code

        # Автоматичне створення тестового масиву, якщо немає явного оголошення
        has_decl = bool(re.search(r"(?:int|auto|vector|array)\s+\w+\s*\[|\bvector\b|\barray\s*<|\bto_array\b", body))
        if not has_decl and ("a[" in body or "arr[" in body or "binary" in body or "mid" in body or "quick" in body or "pivot" in body):
            var_guess = "a" if "a[" in body else "arr"
            self.main_array_name = var_guess
            self.arrays[var_guess] = [5, 12, 18, 25, 33, 47, 56, 68, 79, 91]
            self.set_var("N", len(self.arrays[var_guess]), is_decl=True)
            self.set_var("n", len(self.arrays[var_guess]), is_decl=True)
            self.current_capacity = len(self.arrays[var_guess])
            self.current_size = len(self.arrays[var_guess])
            steps.append((self.get_arrays_snapshot(), f"Вхідний відсортований масив: {var_guess} = [5, 12, 18, 25, 33, 47, 56, 68, 79, 91]", False, None, None, None, None, None, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))

        self.execute_block(body, steps)
        if self.current_size is not None and self.main_array_name in self.arrays and len(self.arrays[self.main_array_name]) > self.current_size:
            self.arrays[self.main_array_name] = self.arrays[self.main_array_name][:self.current_size]
            steps.append((self.get_arrays_snapshot(),
                f"Результат обробки / відбору за умовою: відібрано {self.current_size} елементів = {self.arrays[self.main_array_name]}",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
            ))

        # Фінальний крок обчисленого середнього значення (mean / avg)
        avg_var = None
        for vk, vv in self.variables.items():
            if any(aw in vk.lower() for aw in ("avg", "mean", "average")) and vk.lower() not in ("avg_vals", "all_vals"):
                avg_var = (vk, vv)
                break

        sum_val = None
        cnt_val = None
        for sk, sv in self.variables.items():
            if sk.lower() in ("sum", "total") or "sum" in sk.lower():
                sum_val = sv
                break
        for ck, cv in self.variables.items():
            if ck.lower() in ("count", "counter", "cnt", "matched", "k") or "count" in ck.lower():
                cnt_val = cv
                break

        if avg_var is not None:
            vk, vv = avg_var
            v_flt = f"{vv:.{getattr(self, 'precision', 2)}f}".rstrip('0').rstrip('.') if isinstance(vv, float) else f"{vv}"
            info_parts = []
            if sum_val is not None:
                info_parts.append(f"сума = {sum_val}")
            if cnt_val is not None:
                info_parts.append(f"кількість = {cnt_val}")
            info_str = f" ({', '.join(info_parts)})" if info_parts else ""
            final_desc = f"Обчислено середнє значення ({vk}): {v_flt}{info_str}"
            if not steps or steps[-1][1] != final_desc:
                steps.append(self.make_step(final_desc))
        elif getattr(self, "has_avg", False) and sum_val is not None and cnt_val is not None and cnt_val > 0:
            calc_mean = round(sum_val / cnt_val, getattr(self, 'precision', 2))
            self.set_var("mean", calc_mean)
            v_flt = f"{calc_mean:.{getattr(self, 'precision', 2)}f}".rstrip('0').rstrip('.') if isinstance(calc_mean, float) else f"{calc_mean}"
            final_desc = f"Обчислено середнє значення (mean): {v_flt} (сума = {sum_val}, кількість = {cnt_val})"
            steps.append(self.make_step(final_desc))

        if len(steps) == 1 and self.variables:
            def fmt_val(v):
                if v is True: return "true"
                if v is False: return "false"
                return str(v)
            summary_vars = [f"{k} = {fmt_val(v)}" for k, v in self.variables.items() if k not in ("N", "n", "i", "j", "pass", "r")]
            if summary_vars:
                steps.append(self.make_step(f"Результат обчислень: {', '.join(summary_vars)}"))

        return steps

    def clean_condition(self, cond_str):
        c_clean = str(cond_str)
        c_clean = re.sub(r'!\s*\(\s*(?:std\s*::\s*)?cin\s*>>\s*[^)]+\)', ' False ', c_clean)
        c_clean = re.sub(r'!\s*(?:std\s*::\s*)?cin\s*>>\s*\w+', ' False ', c_clean)
        c_clean = re.sub(r'(?:std\s*::\s*)?cin\s*>>\s*[^&|()]+', ' True ', c_clean)
        c_clean = re.sub(r"!=", "__NOT_EQUAL__", c_clean)
        c_clean = re.sub(r"&&", " and ", c_clean)
        c_clean = re.sub(r"\|\|", " or ", c_clean)
        c_clean = re.sub(r"!", " not ", c_clean)
        c_clean = re.sub(r"__NOT_EQUAL__", " != ", c_clean)
        c_clean = re.sub(r"\btrue\b", " True ", c_clean)
        c_clean = re.sub(r"\bfalse\b", " False ", c_clean)
        # Підтримка оператора sizeof(...) в умовах
        c_clean = re.sub(r'\bsizeof\s*\(([^)]+)\)|\bsizeof\s+([a-zA-Z_]\w*(?:\[[^\]]+\])*)',
                         lambda m: str(self.get_sizeof(m.group(1) or m.group(2))), c_clean)

        # 3D Array access tensor[i][j][k]
        def repl_3d_cond(m):
            aname, r1, r2, r3 = m.group(1), m.group(2), m.group(3), m.group(4)
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                try:
                    i1, i2, i3 = int(self.eval_expression(r1)), int(self.eval_expression(r2)), int(self.eval_expression(r3))
                    return str(self.arrays[aname][i1][i2][i3])
                except Exception:
                    pass
            return m.group(0)
        c_clean = re.sub(r"\b(\w+)\s*\[([^\]]+)\]\s*\[([^\]]+)\]\s*\[([^\]]+)\]", repl_3d_cond, c_clean)

        # 2D Array access matrix[i][j]
        def repl_2d_cond(m):
            aname, r1, r2 = m.group(1), m.group(2), m.group(3)
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                try:
                    i1, i2 = int(self.eval_expression(r1)), int(self.eval_expression(r2))
                    return str(self.arrays[aname][i1][i2])
                except Exception:
                    pass
            return m.group(0)
        c_clean = re.sub(r"\b(\w+)\s*\[([^\]]+)\]\s*\[([^\]]+)\]", repl_2d_cond, c_clean)

        def repl_arr(m):
            aname = m.group(1)
            raw_i = m.group(2) or m.group(3)
            if aname in self.arrays and isinstance(self.arrays[aname], list):
                try:
                    eval_idx = int(self.eval_expression(raw_i))
                    arr_ref = self.arrays[aname]
                    if 0 <= eval_idx < len(arr_ref):
                        return str(arr_ref[eval_idx])
                except Exception:
                    pass
            return m.group(0)
        c_clean = re.sub(r"\b(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", repl_arr, c_clean)

        for k, v in self.variables.items():
            c_clean = re.sub(rf"\b{k}\b", str(v), c_clean)

        for name, arr in self.arrays.items():
            if isinstance(arr, list) and len(arr) > 0 and isinstance(arr[0], list):
                c_clean = re.sub(rf"\b(?:std\s*::\s*)?(?:s)?size\s*\(\s*{name}\s*\[[^\]]+\]\s*\)", str(len(arr[0])), c_clean)
                c_clean = re.sub(rf"\b(?:std\s*::\s*)?(?:s)?size\s*\(\s*{name}\s*\)", str(len(arr)), c_clean)
            elif isinstance(arr, list):
                c_clean = re.sub(rf"\b(?:std\s*::\s*)?(?:s)?size\s*\(\s*{name}\s*\)", str(len(arr)), c_clean)
            c_clean = re.sub(rf"\b{name}\.size\s*\(\s*\)", str(len(arr)), c_clean)
            c_clean = re.sub(rf"\b{name}\.empty\s*\(\s*\)", str(len(arr) == 0), c_clean)
            c_clean = re.sub(rf"\b{name}\.capacity\s*\(\s*\)", str(self.vector_capacities.get(name, self.current_capacity or len(arr))), c_clean)

        return c_clean

    def run_do_while_loop(self, body_str, cond_str, steps):
        self.loop_depth = getattr(self, "loop_depth", 0) + 1
        try:
            arr_len = len(self.arrays.get(self.main_array_name, [10]))
            max_safety = max(1500, arr_len * arr_len * 10)
            count = 0
            while count < max_safety:
                self.push_scope()
                self.execute_block(body_str, steps)
                self.pop_scope()
                if getattr(self, "has_break", False):
                    self.has_break = False
                    break
                c_clean = self.clean_condition(cond_str)
                try:
                    if not eval(c_clean):
                        break
                except Exception:
                    break
                count += 1
        finally:
            self.loop_depth = max(0, self.loop_depth - 1)

    def run_while_loop(self, cond_str, body_str, steps):
        self.loop_depth = getattr(self, "loop_depth", 0) + 1
        try:
            self._run_while_loop_impl(cond_str, body_str, steps)
        finally:
            self.loop_depth = max(0, self.loop_depth - 1)

    def _run_while_loop_impl(self, cond_str, body_str, steps):
        arr_len = len(self.arrays.get(self.main_array_name, [10]))
        max_safety = max(1500, arr_len * arr_len * 10)
        count = 0
        while count < max_safety:
            c_clean = self.clean_condition(cond_str)
            try:
                if not eval(c_clean):
                    break
            except Exception:
                break

            if self.found_index is not None and "break" in body_str:
                break

            self.push_scope()
            self.execute_block(body_str, steps)
            self.pop_scope()
            count += 1

    def execute_block(self, block_str, steps):
        def extract_sub_body(s_str, start_idx):
            idx_cur = start_idx
            len_s = len(s_str)
            while idx_cur < len_s and s_str[idx_cur].isspace():
                idx_cur += 1
            if idx_cur < len_s and s_str[idx_cur] == '{':
                depth = 1
                j = idx_cur + 1
                while j < len_s and depth > 0:
                    if s_str[j] == '{': depth += 1
                    elif s_str[j] == '}': depth -= 1
                    j += 1
                return s_str[idx_cur + 1 : j - 1], j
            else:
                rem = s_str[idx_cur:].lstrip()
                if rem.startswith("for") or rem.startswith("while") or rem.startswith("if"):
                    p_start = s_str.find("(", idx_cur)
                    if p_start != -1:
                        depth_p = 1
                        kp = p_start + 1
                        while kp < len_s and depth_p > 0:
                            if s_str[kp] == '(': depth_p += 1
                            elif s_str[kp] == ')': depth_p -= 1
                            kp += 1
                        sub_b, next_k = extract_sub_body(s_str, kp)
                        if rem.startswith("if"):
                            temp_k = next_k
                            while temp_k < len_s and s_str[temp_k].isspace():
                                temp_k += 1
                            if s_str[temp_k:].startswith("else") and (temp_k + 4 == len_s or not s_str[temp_k + 4].isalnum()):
                                else_sub_b, next_k2 = extract_sub_body(s_str, temp_k + 4)
                                return s_str[idx_cur:next_k2], next_k2
                        return s_str[idx_cur:next_k], next_k
                j = s_str.find(';', idx_cur)
                return (s_str[idx_cur : j + 1] if j != -1 else ""), (j + 1 if j != -1 else len_s)

        i = 0
        n = len(block_str)

        while i < n:
            while i < n and block_str[i].isspace():
                i += 1
            if i >= n:
                break

            if block_str[i:].startswith("while"):
                m_while = re.match(r"while\s*\(", block_str[i:])
                if m_while:
                    start_cond = i + m_while.end()
                    depth_p = 1
                    k_p = start_cond
                    while k_p < n and depth_p > 0:
                        if block_str[k_p] == '(': depth_p += 1
                        elif block_str[k_p] == ')': depth_p -= 1
                        k_p += 1
                    condition_str = block_str[start_cond:k_p-1]
                    while_body, i = extract_sub_body(block_str, k_p)
                    self.run_while_loop(condition_str, while_body, steps)
                    continue

            if block_str[i:].startswith("if"):
                m_if = re.match(r"if\s*\(", block_str[i:])
                if m_if:
                    start_cond = i + m_if.end()
                    depth_p = 1
                    k_p = start_cond
                    while k_p < n and depth_p > 0:
                        if block_str[k_p] == '(': depth_p += 1
                        elif block_str[k_p] == ')': depth_p -= 1
                        k_p += 1
                    condition_str = block_str[start_cond:k_p-1]
                    if_body, i = extract_sub_body(block_str, k_p)
                    
                    # Перевірка наявності гілки else / else if
                    else_body = ""
                    temp_i = i
                    while temp_i < n and block_str[temp_i].isspace():
                        temp_i += 1
                    if block_str[temp_i:].startswith("else") and (temp_i + 4 == n or not block_str[temp_i + 4].isalnum()):
                        else_body, i = extract_sub_body(block_str, temp_i + 4)

                    self.run_if_condition(condition_str, if_body, steps, else_stmt=else_body)
                    continue

            if block_str[i:].startswith("do"):
                m_do = re.match(r"do\b", block_str[i:])
                if m_do:
                    do_body, i = extract_sub_body(block_str, i + m_do.end())
                    while i < n and block_str[i].isspace():
                        i += 1
                    if block_str[i:].startswith("while"):
                        m_w = re.match(r"while\s*\(", block_str[i:])
                        if m_w:
                            start_w = i + m_w.end()
                            depth_p = 1
                            k_p = start_w
                            while k_p < n and depth_p > 0:
                                if block_str[k_p] == '(': depth_p += 1
                                elif block_str[k_p] == ')': depth_p -= 1
                                k_p += 1
                            w_cond = block_str[start_w:k_p-1]
                            semi_w = block_str.find(';', k_p)
                            i = semi_w + 1 if semi_w != -1 else k_p
                            self.run_do_while_loop(do_body, w_cond, steps)
                            continue

            if block_str[i:].startswith("for"):
                m_for = re.match(r"for\s*\(", block_str[i:])
                if m_for:
                    start_cond = i + m_for.end()
                    depth_p = 1
                    k_p = start_cond
                    while k_p < n and depth_p > 0:
                        if block_str[k_p] == '(': depth_p += 1
                        elif block_str[k_p] == ')': depth_p -= 1
                        k_p += 1
                    header = block_str[start_cond:k_p-1]
                    body_stmt, i = extract_sub_body(block_str, k_p)
                    self.run_for_loop(header, body_stmt, steps)
                    continue

            semi_pos = block_str.find(';', i)
            if semi_pos == -1:
                stmt = block_str[i:].strip()
                i = n
            else:
                stmt = block_str[i:semi_pos].strip()
                i = semi_pos + 1

            if stmt:
                self.execute_statement(stmt, steps)

    def run_if_condition(self, cond_expr, body_stmt, steps, else_stmt=""):
        cond_clean = self.clean_condition(cond_expr)

        def repl_arr(m):
            aname = m.group(1)
            raw_i = m.group(2) or m.group(3)
            if aname in self.arrays:
                try:
                    eval_idx = int(self.eval_expression(raw_i))
                    arr_ref = self.arrays[aname]
                    if 0 <= eval_idx < len(arr_ref):
                        return str(arr_ref[eval_idx])
                except Exception:
                    pass
            return m.group(0)

        cond_clean = re.sub(r"\b(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", repl_arr, cond_clean)
        for k, v in self.variables.items():
            cond_clean = re.sub(rf"\b{k}\b", str(v), cond_clean)

        try:
            cond_result = bool(eval(cond_clean))
        except Exception:
            cond_result = False

        cond_arr_match = re.search(r"\b(\w+)\s*(?:\[|\.at\()", cond_expr)
        target_arr_name = cond_arr_match.group(1) if (cond_arr_match and cond_arr_match.group(1) in self.arrays) else self.main_array_name
        curr_arr = list(self.arrays.get(target_arr_name, []))
        
        is_binary_match = bool(re.search(r"mid", cond_expr.lower()) and "==" in cond_expr)
        is_binary_less_or_more = bool(re.search(r"mid", cond_expr.lower()) and ("<" in cond_expr or ">" in cond_expr))
        is_search_cond = bool(re.search(r"==\s*target|target\s*==|==\s*key|key\s*==", cond_expr) and ("[" in cond_expr or ".at" in cond_expr)) and not is_binary_match
        cond_l = cond_expr.lower()
        has_max_kw = bool(re.search(r"\bmax(?:row|col|_r|_c|_row|_col|val|_val)?\b", cond_l))
        has_min_kw = bool(re.search(r"\bmin(?:row|col|_r|_c|_row|_col|val|_val)?\b", cond_l))
        is_min_cond = (bool(re.search(r"<\s*\w*(?:\[(?:index)?min|\.at\((?:index)?min|\bmin\b)|\bmin\b\s*>", cond_l)) or (has_min_kw and not has_max_kw and ("<" in cond_l or ">" in cond_l)))
        is_max_cond = (bool(re.search(r">\s*\w*(?:\[(?:index)?max|\.at\((?:index)?max|\bmax\b)|\bmax\b\s*<", cond_l)) or (has_max_kw and not has_min_kw and (">" in cond_l or "<" in cond_l)))
        if "min <" in cond_l and not is_max_cond:
            is_max_cond = True
            is_min_cond = False
        is_sort_cond = bool(re.search(r"\[[^\]]+\]\s*[><]\s*[^[]*\[[^\]]+\]|\.at\([^)]+\)\s*[><]\s*[^.]*\.at\([^)]+\)", cond_expr)) and not is_min_cond and not is_max_cond
        is_filter_cond = bool(re.search(r">\s*0|<\s*0|%\s*2\s*==|!=\s*0|count\s*<|size\s*<|capacity", cond_expr.lower())) and not is_min_cond and not is_max_cond and not is_sort_cond

        curr_i = None
        idx_search_match = re.search(r"\[\s*(\w+)\s*\]|\.at\s*\(\s*(\w+)\s*\)", cond_expr)
        if idx_search_match:
            raw_v = idx_search_match.group(1) or idx_search_match.group(2)
            curr_i = self.get_var(raw_v, None) if not raw_v.isdigit() else int(raw_v)

        if is_search_cond and curr_i is not None and 0 <= curr_i < len(curr_arr):
            self.search_index = curr_i

        comp_pair = None
        active_step_row = None
        # 1. 2D array row comparison / extremum search
        m2_matches = re.findall(r"(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", cond_expr)
        if m2_matches:
            aname0 = m2_matches[0][0]
            if aname0 in self.arrays and isinstance(self.arrays[aname0], list):
                try:
                    r0 = int(self.eval_expression(m2_matches[0][1] or m2_matches[0][2]))
                    c0 = int(self.eval_expression(m2_matches[0][3] or m2_matches[0][4]))
                    if 0 <= r0 < len(self.arrays[aname0]):
                        target_arr_name = f"{aname0}[{r0}]"
                        active_step_row = target_arr_name
                        curr_arr = list(self.arrays[aname0][r0])
                        comp_pair = [c0, c0]
                        if len(m2_matches) >= 2 and m2_matches[0][0] == m2_matches[1][0]:
                            r1 = r0
                            r2 = int(self.eval_expression(m2_matches[1][1] or m2_matches[1][2]))
                            c1 = c0
                            c2 = int(self.eval_expression(m2_matches[1][3] or m2_matches[1][4]))
                            if r1 == r2:
                                comp_pair = [c1, c2]
                            elif c1 == c2:
                                # Column comparison: both rows participate
                                comp_pair = [c1, c1]
                                active_step_row = None
                except Exception:
                    pass

        # 2. 1D comparison e.g. a[j] > a[j+1], a.at(j) > a.at(j+1), a[j] < a[indexMin]
        if comp_pair is None:
            raw_matches = re.findall(r"(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", cond_expr)
            if len(raw_matches) >= 2 and raw_matches[0][0] == raw_matches[1][0]:
                try:
                    target_arr_name = raw_matches[0][0]
                    idx1 = int(self.eval_expression(raw_matches[0][1] or raw_matches[0][2]))
                    idx2 = int(self.eval_expression(raw_matches[1][1] or raw_matches[1][2]))
                    comp_pair = [idx1, idx2]
                except Exception:
                    pass
            elif len(raw_matches) == 1 and (is_min_cond or is_max_cond):
                try:
                    target_arr_name = raw_matches[0][0]
                    idx1 = int(self.eval_expression(raw_matches[0][1] or raw_matches[0][2]))
                    for v_cand in ("indexmin", "index_min", "min_idx", "imin", "min_index",
                                   "indexmax", "index_max", "max_idx", "imax", "max_index"):
                        if v_cand in self.variables and v_cand in cond_expr.lower():
                            idx2 = int(self.get_var(v_cand))
                            comp_pair = [idx1, idx2]
                            break
                    if comp_pair is None:
                        comp_pair = [idx1, idx1]
                except Exception:
                    pass

        if comp_pair is not None:
            self.active_pair = comp_pair

        if cond_result:
            if is_binary_match:
                mid_val = int(self.get_var("mid", 0))
                self.found_index = mid_val
                steps.append((self.get_arrays_snapshot(), 
                    f"Двійковий пошук: ЕЛЕМЕНТ ЗНАЙДЕНО! {self.main_array_name}[mid={mid_val}] == target ({curr_arr[mid_val]})", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, self.found_index, self.binary_range, self.binary_mid
                ))
            elif is_binary_less_or_more:
                mid_val = int(self.get_var("mid", 0))
                steps.append((self.get_arrays_snapshot(), 
                    f"Двійковий пошук: ({cond_expr}) -> ТАК. Звуження меж пошуку.", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, self.binary_range, self.binary_mid
                ))
            elif is_search_cond:
                self.found_index = curr_i
                steps.append((self.get_arrays_snapshot(), 
                    f"Лінійний пошук: ЕЛЕМЕНТ ЗНАЙДЕНО у {target_arr_name}[{curr_i}] = {curr_arr[curr_i]}! (break)", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, self.found_index, None, None
                ))
            elif is_sort_cond:
                pair_val_desc = ""
                if self.active_pair and len(self.active_pair) == 2:
                    p1, p2 = self.active_pair[0], self.active_pair[1]
                    v1 = curr_arr[p1] if 0 <= p1 < len(curr_arr) else "?"
                    v2 = curr_arr[p2] if 0 <= p2 < len(curr_arr) else "?"
                    pair_val_desc = f" [{p1}]({v1}) та [{p2}]({v2})"
                row_label = f" ({target_arr_name})" if target_arr_name != self.main_array_name else ""
                steps.append((self.get_arrays_snapshot(), 
                    f"Порівняння пари{pair_val_desc}{row_label}: ({cond_expr}) -> ТАК. Потрібен обмін!", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))
            elif is_min_cond:
                pair_val_desc = ""
                if self.active_pair and len(self.active_pair) == 2:
                    p1, p2 = self.active_pair[0], self.active_pair[1]
                    v1 = curr_arr[p1] if 0 <= p1 < len(curr_arr) else "?"
                    v2 = curr_arr[p2] if 0 <= p2 < len(curr_arr) else "?"
                    pair_val_desc = f" [{p1}]({v1}) та [{p2}]({v2})" if p1 != p2 else f" [{p1}]({v1})"
                row_label = f" ({active_step_row})" if active_step_row else (f" ({target_arr_name})" if target_arr_name != self.main_array_name else "")
                steps.append(self.make_step(f"Порівняння{pair_val_desc}{row_label}: ({cond_expr}) -> ТАК. Знайдено менший елемент!", pair=self.active_pair, active_row=active_step_row))
            elif is_max_cond:
                pair_val_desc = ""
                if self.active_pair and len(self.active_pair) == 2:
                    p1, p2 = self.active_pair[0], self.active_pair[1]
                    v1 = curr_arr[p1] if 0 <= p1 < len(curr_arr) else "?"
                    v2 = curr_arr[p2] if 0 <= p2 < len(curr_arr) else "?"
                    pair_val_desc = f" [{p1}]({v1}) та [{p2}]({v2})" if p1 != p2 else f" [{p1}]({v1})"
                row_label = f" ({active_step_row})" if active_step_row else (f" ({target_arr_name})" if target_arr_name != self.main_array_name else "")
                steps.append(self.make_step(f"Порівняння{pair_val_desc}{row_label}: ({cond_expr}) -> ТАК. Знайдено більший елемент!", pair=self.active_pair, active_row=active_step_row))
            
            self.push_scope()
            self.execute_block(body_stmt, steps)
            self.pop_scope()

            if "low" in self.variables and "high" in self.variables:
                self.binary_range = [self.get_var("low"), self.get_var("high")]

            if is_min_cond:
                min_r, min_c = None, None
                for k in self.variables:
                    kl = k.lower()
                    if kl in ("minrow", "min_row", "minr", "min_r", "imin", "r_min"): min_r = int(self.get_var(k))
                    elif kl in ("mincol", "min_col", "minc", "min_c", "jmin", "c_min"): min_c = int(self.get_var(k))

                found_2d = False
                if min_r is not None and min_c is not None:
                    for aname, arr in self.arrays.items():
                        if isinstance(arr, list) and 0 <= min_r < len(arr) and isinstance(arr[min_r], list) and 0 <= min_c < len(arr[min_r]):
                            self.current_min_val = arr[min_r][min_c]
                            self.min_indices = [min_c]
                            row_tag = f"{aname}[{min_r}]"
                            steps.append(self.make_step(f"Знайдено новий мінімум у {aname}[{min_r}][{min_c}]: {self.current_min_val} [рядок {min_r}, стовпець {min_c}]", search_idx=min_c, pair=[min_c], active_row=row_tag))
                            found_2d = True
                            break

                if not found_2d:
                    for k in self.variables:
                        kl = k.lower()
                        if "min" in kl and "max" not in kl and "mid" not in kl and "row" not in kl and "col" not in kl and "r" != kl and "c" != kl:
                            val = self.get_var(k)
                            if "index" in kl or "idx" in kl:
                                if 0 <= val < len(curr_arr):
                                    self.current_min_val = curr_arr[val]
                                    self.min_indices = [i for i, x in enumerate(curr_arr) if x == self.current_min_val]
                            else:
                                self.current_min_val = val
                                self.min_indices = [i for i, x in enumerate(curr_arr) if x == self.current_min_val]
                            break
                    if active_step_row and self.active_pair:
                        col_idx = self.active_pair[0]
                        steps.append(self.make_step(f"Знайдено новий мінімум у {active_step_row}[{col_idx}]: {self.current_min_val}", search_idx=col_idx, pair=[col_idx], active_row=active_step_row))
                    else:
                        steps.append(self.make_step(f"Знайдено новий мінімум: {self.current_min_val} [індекс(и): {', '.join(map(str, self.min_indices))}]"))

            elif is_max_cond:
                max_r, max_c = None, None
                for k in self.variables:
                    kl = k.lower()
                    if kl in ("maxrow", "max_row", "maxr", "max_r", "imax", "r_max"): max_r = int(self.get_var(k))
                    elif kl in ("maxcol", "max_col", "maxc", "max_c", "jmax", "c_max"): max_c = int(self.get_var(k))

                found_2d = False
                if max_r is not None and max_c is not None:
                    for aname, arr in self.arrays.items():
                        if isinstance(arr, list) and 0 <= max_r < len(arr) and isinstance(arr[max_r], list) and 0 <= max_c < len(arr[max_r]):
                            self.current_max_val = arr[max_r][max_c]
                            self.max_indices = [max_c]
                            row_tag = f"{aname}[{max_r}]"
                            steps.append(self.make_step(f"Знайдено новий максимум у {aname}[{max_r}][{max_c}]: {self.current_max_val} [рядок {max_r}, стовпець {max_c}]", search_idx=max_c, pair=[max_c], active_row=row_tag))
                            found_2d = True
                            break

                if not found_2d:
                    for k in self.variables:
                        kl = k.lower()
                        if "max" in kl and "row" not in kl and "col" not in kl and "r" != kl and "c" != kl:
                            val = self.get_var(k)
                            if "index" in kl or "idx" in kl:
                                if 0 <= val < len(curr_arr):
                                    self.current_max_val = curr_arr[val]
                                    self.max_indices = [i for i, x in enumerate(curr_arr) if x == self.current_max_val]
                            else:
                                self.current_max_val = val
                                self.max_indices = [i for i, x in enumerate(curr_arr) if x == self.current_max_val]
                            break
                    if active_step_row and self.active_pair:
                        col_idx = self.active_pair[0]
                        steps.append(self.make_step(f"Знайдено новий максимум у {active_step_row}[{col_idx}]: {self.current_max_val}", search_idx=col_idx, pair=[col_idx], active_row=active_step_row))
                    else:
                        steps.append(self.make_step(f"Знайдено новий максимум: {self.current_max_val} [індекс(и): {', '.join(map(str, self.max_indices))}]"))
            elif is_filter_cond:
                cnt_val = self.get_var("count", self.get_var("size", self.condition_count))
                self.current_size = cnt_val
                steps.append(self.make_step(
                    f"Відбір: Умова ({cond_expr}) -> ПІДХОДИТЬ. Елемент відібрано! Кількість: {cnt_val}",
                    pair=self.active_pair, active_row=active_step_row
                ))
        else:
            if is_binary_match:
                mid_val = int(self.get_var("mid", 0))
                steps.append((self.get_arrays_snapshot(), 
                    f"Двійковий пошук: {self.main_array_name}[mid={mid_val}] ({curr_arr[mid_val]}) != target. Продовжуємо поділ навпіл.", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, self.binary_range, self.binary_mid
                ))
            elif is_search_cond:
                val_now = curr_arr[curr_i] if (curr_i is not None and 0 <= curr_i < len(curr_arr)) else ""
                steps.append((self.get_arrays_snapshot(), 
                    f"Лінійний пошук: перевірка зліва направо [{curr_i}] = {val_now} (не збігається)", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, self.search_index, None, None, None
                ))
            elif is_sort_cond:
                pair_val_desc = ""
                if self.active_pair and len(self.active_pair) == 2:
                    p1, p2 = self.active_pair[0], self.active_pair[1]
                    v1 = curr_arr[p1] if 0 <= p1 < len(curr_arr) else "?"
                    v2 = curr_arr[p2] if 0 <= p2 < len(curr_arr) else "?"
                    pair_val_desc = f" [{p1}]({v1}) та [{p2}]({v2})"
                row_label = f" ({target_arr_name})" if target_arr_name != self.main_array_name else ""
                steps.append((self.get_arrays_snapshot(), 
                    f"Порівняння пари{pair_val_desc}{row_label}: ({cond_expr}) -> НІ. Елементи вже впорядковані.", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))
                self.active_pair = None
            elif is_min_cond:
                pair_val_desc = ""
                if self.active_pair and len(self.active_pair) == 2:
                    p1, p2 = self.active_pair[0], self.active_pair[1]
                    v1 = curr_arr[p1] if 0 <= p1 < len(curr_arr) else "?"
                    v2 = curr_arr[p2] if 0 <= p2 < len(curr_arr) else "?"
                    pair_val_desc = f" [{p1}]({v1}) та [{p2}]({v2})" if p1 != p2 else f" [{p1}]({v1})"
                row_label = f" ({active_step_row})" if active_step_row else (f" ({target_arr_name})" if target_arr_name != self.main_array_name else "")
                steps.append(self.make_step(f"Порівняння{pair_val_desc}{row_label}: ({cond_expr}) -> Ні (поточний мінімум: {self.current_min_val})", pair=self.active_pair, active_row=active_step_row))
                self.active_pair = None
            elif is_max_cond:
                pair_val_desc = ""
                if self.active_pair and len(self.active_pair) == 2:
                    p1, p2 = self.active_pair[0], self.active_pair[1]
                    v1 = curr_arr[p1] if 0 <= p1 < len(curr_arr) else "?"
                    v2 = curr_arr[p2] if 0 <= p2 < len(curr_arr) else "?"
                    pair_val_desc = f" [{p1}]({v1}) та [{p2}]({v2})" if p1 != p2 else f" [{p1}]({v1})"
                row_label = f" ({active_step_row})" if active_step_row else (f" ({target_arr_name})" if target_arr_name != self.main_array_name else "")
                steps.append(self.make_step(f"Порівняння{pair_val_desc}{row_label}: ({cond_expr}) -> Ні (поточний максимум: {self.current_max_val})", pair=self.active_pair, active_row=active_step_row))
                self.active_pair = None

            if else_stmt:
                self.push_scope()
                self.execute_block(else_stmt, steps)
                self.pop_scope()
            elif is_filter_cond:
                cnt_val = self.get_var("count", self.get_var("size", self.condition_count))
                steps.append(self.make_step(
                    f"Відбір: Умова ({cond_expr}) -> НЕ підходить (пропущено).",
                    pair=self.active_pair, active_row=active_step_row
                ))

    def run_for_loop(self, header, body, steps):
        self.loop_depth = getattr(self, "loop_depth", 0) + 1
        try:
            self._run_for_loop_impl(header, body, steps)
        finally:
            self.loop_depth = max(0, self.loop_depth - 1)

    def _run_for_loop_impl(self, header, body, steps):
        if ":" in header and ";" not in header:
            var_part, cont_part = [p.strip() for p in header.split(":", 1)]
            var_name = var_part.replace("&", "").split()[-1].strip()
            cont_expr = cont_part.strip()
            arr_data = None
            if cont_expr in self.arrays:
                arr_data = self.arrays[cont_expr]
            elif isinstance(self.get_var(cont_expr, None), (list, tuple)):
                arr_data = self.get_var(cont_expr)
            else:
                m_idx = re.match(r"^([a-zA-Z_]\w*)\s*\[([^\]]+)\]$", cont_expr)
                if m_idx:
                    aname = m_idx.group(1)
                    idx_val = int(self.eval_expression(m_idx.group(2)))
                    if aname in self.arrays and 0 <= idx_val < len(self.arrays[aname]):
                        arr_data = self.arrays[aname][idx_val]
            
            if arr_data is not None and isinstance(arr_data, (list, tuple)):
                if not hasattr(self, "row_aliases"):
                    self.row_aliases = {}
                for idx in range(len(arr_data)):
                    self.push_scope()
                    self.set_var(var_name, arr_data[idx], is_decl=True)
                    if isinstance(arr_data[idx], list):
                        self.row_aliases[var_name] = f"{cont_expr}[{idx}]"
                    self.execute_block(body, steps)
                    if var_name in self.row_aliases:
                        del self.row_aliases[var_name]
                    if "&" in var_part and self.get_var(var_name) != arr_data[idx]:
                        old = arr_data[idx]
                        arr_data[idx] = self.get_var(var_name)
                        steps.append((self.get_arrays_snapshot(), f"{cont_expr}[{idx}] = {arr_data[idx]} (було {old})", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                    self.pop_scope()
            return

        parts = header.split(';')
        if len(parts) != 3:
            return

        init_part, cond_part, inc_part = [p.strip() for p in parts]
        
        is_iter_loop = False
        loop_iter_name = ""

        self.push_scope()

        if ("iterator" in init_part or "auto" in init_part) and "=" in init_part:
            lhs, rhs = init_part.split('=', 1)
            loop_iter_name = lhs.split()[-1].strip()
            it_obj = self.resolve_iterator_expr(rhs)
            if it_obj:
                self.iterators[loop_iter_name] = it_obj
                is_iter_loop = True
            else:
                iter_var = loop_iter_name
                self.set_var(iter_var, int(self.eval_expression(rhs)), is_decl=True)
        elif "=" in init_part:
            lhs, rhs = init_part.split('=', 1)
            iter_var = lhs.split()[-1].strip()
            self.set_var(iter_var, int(self.eval_expression(rhs)), is_decl=True)

        arr_len = len(self.arrays.get(self.main_array_name, [10]))
        max_safety_iterations = max(1500, arr_len * arr_len * 10)  # Гнучкий безпечний ліміт
        it_count = 0

        while it_count < max_safety_iterations:
            if self.found_index is not None and "break" in body:
                break

            if is_iter_loop and loop_iter_name in self.iterators:
                it_obj = self.iterators[loop_iter_name]
                end_match = re.search(r"!=\s*([^;]+)", cond_part)
                if end_match:
                    target_end = self.resolve_iterator_expr(end_match.group(1))
                    if target_end and it_obj.index == target_end.index:
                        break
            else:
                c_expr = self.clean_condition(cond_part)
                try:
                    if not eval(c_expr):
                        break
                except Exception:
                    break

            self.execute_block(body, steps)

            if is_iter_loop and loop_iter_name in self.iterators:
                it_obj = self.iterators[loop_iter_name]
                if "++" in inc_part:
                    it_obj.index += (-1 if it_obj.is_reverse else 1)
                elif "--" in inc_part:
                    it_obj.index -= (-1 if it_obj.is_reverse else 1)
            else:
                if "++" in inc_part:
                    vname = inc_part.replace("++", "").strip()
                    self.set_var(vname, self.get_var(vname, 0) + 1)
                elif "--" in inc_part:
                    vname = inc_part.replace("--", "").strip()
                    self.set_var(vname, self.get_var(vname, 0) - 1)
                elif "+=" in inc_part:
                    vname, step_str = inc_part.split("+=", 1)
                    vname = vname.strip()
                    self.set_var(vname, self.get_var(vname, 0) + int(self.eval_expression(step_str)))

            it_count += 1

        self.pop_scope()

    def execute_statement(self, stmt, steps):
        s = " ".join(stmt.split()).strip()
        if not s or s.startswith("cout") or s.startswith("return") or s.startswith("std::cout"):
            return
        if re.search(r"\b(?:std\s*::\s*)?cin\s*>>", s):
            return

        # Ignore random devices, engines and distribution declarations / seed setup
        if re.search(r'\b(?:std\s*::\s*)?(?:mt19937(?:_64)?|default_random_engine|random_device|uniform_(?:int|real)_distribution)\b', s):
            m_seed = re.search(r'\b(\w+)\.seed\s*\(([^)]+)\)', s)
            if m_seed:
                try:
                    s_val = int(self.eval_expression(m_seed.group(2)))
                    random.seed(s_val)
                    self.random_seed = s_val
                except Exception:
                    random.seed()
            return

        m_seed_call = re.match(r'^([a-zA-Z_]\w*)\.seed\s*\(([^)]+)\);?$', s)
        if m_seed_call and m_seed_call.group(1) in self.generators:
            try:
                s_val = int(self.eval_expression(m_seed_call.group(2)))
                random.seed(s_val)
                self.random_seed = s_val
            except Exception:
                random.seed()
            return

        # --- 3D Присвоєння: a[i][j][k] = val або a.at(i).at(j).at(k) = val ---
        m_3d_assign = re.match(r"^(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*=\s*(.+)$", s)
        if m_3d_assign:
            target_name = m_3d_assign.group(1)
            raw1 = m_3d_assign.group(2) or m_3d_assign.group(3)
            raw2 = m_3d_assign.group(4) or m_3d_assign.group(5)
            raw3 = m_3d_assign.group(6) or m_3d_assign.group(7)
            idx1 = int(self.eval_expression(raw1))
            idx2 = int(self.eval_expression(raw2))
            idx3 = int(self.eval_expression(raw3))
            val = self.parse_num(self.eval_expression(m_3d_assign.group(8)))
            is_at = ".at(" in s
            if target_name in self.arrays and isinstance(self.arrays[target_name], list):
                arr = self.arrays[target_name]
                try:
                    old = arr[idx1][idx2][idx3]
                    arr[idx1][idx2][idx3] = val
                    desc = f"{target_name}.at({idx1}).at({idx2}).at({idx3}) = {val} (було {old})" if is_at else f"{target_name}[{idx1}][{idx2}][{idx3}] = {val} (було {old})"
                    steps.append((self.get_arrays_snapshot(),
                        desc,
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                except IndexError:
                    if is_at:
                        steps.append((self.get_arrays_snapshot(),
                            f"std::out_of_range: {target_name}.at({idx1}).at({idx2}).at({idx3}) поза межами",
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
            return

        # --- Присвоєння списку/зрізу у 2D/3D масивах: temperatures[25][2] = {...}; matrix[0] = {...}; ---
        m_slice_assign = re.match(r"^(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))(?:\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\)))?\s*=\s*(?:[a-zA-Z_:<>,\s\d]*)\{([^}]*)\}\s*;?$", s)
        if m_slice_assign:
            t_name = m_slice_assign.group(1)
            raw_i1 = m_slice_assign.group(2) or m_slice_assign.group(3)
            raw_i2 = m_slice_assign.group(4) or m_slice_assign.group(5)
            i1 = int(self.eval_expression(raw_i1))
            raw_vals = m_slice_assign.group(6).strip()
            vals = [self.parse_num(self.eval_expression(x)) for x in raw_vals.split(",") if x.strip()]
            if t_name in self.arrays and isinstance(self.arrays[t_name], list):
                if raw_i2 is not None:
                    i2 = int(self.eval_expression(raw_i2))
                    if 0 <= i1 < len(self.arrays[t_name]) and 0 <= i2 < len(self.arrays[t_name][i1]):
                        old = self.arrays[t_name][i1][i2]
                        self.arrays[t_name][i1][i2] = vals
                        steps.append(self.make_step(f"{t_name}[{i1}][{i2}] = {{{', '.join(map(str, vals))}}}"))
                        return
                else:
                    if 0 <= i1 < len(self.arrays[t_name]):
                        old = self.arrays[t_name][i1]
                        self.arrays[t_name][i1] = vals
                        steps.append(self.make_step(f"{t_name}[{i1}] = {{{', '.join(map(str, vals))}}}"))
                        return

        # --- 2D Присвоєння: a[i][j] = val або a.at(i).at(j) = val (Слайд 12) ---
        m_2d_assign = re.match(r"^(\w+)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*=\s*(.+)$", s)
        if m_2d_assign:
            target_name = m_2d_assign.group(1)
            raw1 = m_2d_assign.group(2) or m_2d_assign.group(3)
            raw2 = m_2d_assign.group(4) or m_2d_assign.group(5)
            idx1 = int(self.eval_expression(raw1))
            idx2 = int(self.eval_expression(raw2))
            val = self.parse_num(self.eval_expression(m_2d_assign.group(6)))
            is_at = ".at(" in s
            if target_name in self.arrays and isinstance(self.arrays[target_name], list):
                arr = self.arrays[target_name]
                if 0 <= idx1 < len(arr) and isinstance(arr[idx1], list):
                    if 0 <= idx2 < len(arr[idx1]):
                        old = arr[idx1][idx2]
                        arr[idx1][idx2] = val
                        desc = f"{target_name}.at({idx1}).at({idx2}) = {val} (було {old})" if is_at else f"{target_name}[{idx1}][{idx2}] = {val} (було {old})"
                        steps.append((self.get_arrays_snapshot(),
                            desc,
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
                    else:
                        if is_at:
                            steps.append((self.get_arrays_snapshot(),
                                f"std::out_of_range: {target_name}.at({idx1}).at({idx2}) поза межами",
                                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                                self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                            ))
                else:
                    if is_at:
                        steps.append((self.get_arrays_snapshot(),
                            f"std::out_of_range: {target_name}.at({idx1}) поза межами",
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
            return

        # --- 2D/3D Оголошення багатовимірних масивів ---
        # Nested std::array declaration e.g. std::array<std::array<double, 4>, 3> a{};
        if "array" in s and ("<" in s):
            m_std_arr = re.search(r"^((?:std\s*::\s*)?array\s*<.+>)\s+([a-zA-Z_]\w*)(?:\s*(?:=\s*|\{\s*)(.*))?;?$", s)
            if m_std_arr:
                type_part = m_std_arr.group(1)
                name = m_std_arr.group(2)
                rest_init = m_std_arr.group(3) or ""
                dims, elem_type = self.parse_std_array_type(type_part)
                if dims and len(dims) >= 2:
                    self.main_array_name = name
                    if elem_type in ("double", "float"):
                        self.float_arrays.add(name)
                    def_val = 0.0 if elem_type in ("double", "float") else 0
                    init_vals = []
                    brace_m = re.search(r"(\{.*\})", rest_init)
                    if brace_m:
                        init_vals = self.parse_nested_array(brace_m.group(1))
                    init_vals = self.pad_multidim(init_vals, dims, def_val)
                    self.arrays[name] = init_vals
                    shape_str = "".join(f"[{d}]" for d in dims)
                    steps.append((self.get_arrays_snapshot(),
                        f"Оголошено багатовимірний std::array: {name}{shape_str}",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

        # Multidimensional C-array declaration e.g. double carrots[3][4] {}; or double carrots[][4] { ... };
        m_multidim_decl = re.search(r"(?:int|auto|double|float|long|short|char|bool|size_t)\s+([a-zA-Z_]\w*)\s*((?:\[[^\]]*\])+)", s)
        if m_multidim_decl:
            name = m_multidim_decl.group(1)
            elem_type = m_multidim_decl.group(0).split()[0]
            raw_dims = re.findall(r"\[([^\]]*)\]", m_multidim_decl.group(2))
            brace_m = re.search(r"=\s*(\{.*\})", s) or re.search(r"(\{.*\});?$", s)
            init_str = brace_m.group(1) if brace_m else ""
            
            dims = []
            for d in raw_dims:
                d_str = d.strip()
                if d_str:
                    dims.append(int(self.eval_expression(d_str)))
                else:
                    if init_str:
                        top_lists = re.findall(r"\{[^{}]*\}", init_str)
                        dims.append(len(top_lists))
                    else:
                        dims.append(1)

            if dims and len(dims) >= 2:
                self.main_array_name = name
                if "double" in elem_type or "float" in elem_type:
                    self.float_arrays.add(name)
                def_val = 0.0 if "double" in elem_type or "float" in elem_type else 0
                init_vals = []
                if brace_m:
                    init_vals = self.parse_nested_array(brace_m.group(1))
                init_vals = self.pad_multidim(init_vals, dims, def_val)
                self.arrays[name] = init_vals
                shape_str = "".join(f"[{d}]" for d in dims)
                steps.append((self.get_arrays_snapshot(),
                    f"Оголошено багатовимірний масив: {name}{shape_str}",
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))
                return
        if not s or s.startswith("cout") or s.startswith("return") or s.startswith("std::cout"):
            return
        if re.search(r"\b(?:std\s*::\s*)?cin\s*>>", s):
            return

        for cname in list(self.arrays.keys()):
            s = re.sub(rf"\b{cname}\.front\s*\(\s*\)", f"{cname}[0]", s)
            if self.arrays[cname]:
                s = re.sub(rf"\b{cname}\.back\s*\(\s*\)", f"{cname}[{len(self.arrays[cname])-1}]", s)

        # 0. std::to_array
        to_array_m = re.search(r"(?:(?:auto|(?:std\s*::\s*)?array\s*(?:<[^>]+>)?)\s+)?([a-zA-Z_]\w*)\s*=\s*(?:std\s*::\s*)?to_array\s*(?:<[^>]+>)?\s*\(\s*\{([^}]*)\}\s*\)", s)
        if to_array_m:
            name = to_array_m.group(1).strip()
            raw_vals = to_array_m.group(2).strip()
            self.main_array_name = name

            init_vals = []
            if raw_vals:
                init_vals = [self.parse_num(self.eval_expression(x)) for x in raw_vals.split(',') if x.strip()]

            sz = len(init_vals)
            self.arrays[name] = list(init_vals)
            self.set_var("N", sz, is_decl=True)
            self.set_var("n", sz, is_decl=True)
            self.current_capacity = sz
            self.current_size = sz
            steps.append((self.get_arrays_snapshot(), 
                f"Оголошено std::array (через std::to_array): {name}[{sz}] = {{{', '.join(map(str, init_vals))}}}", 
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, 
                self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
            ))
            return

        # Standalone inc/dec or compound ops (j--, j++, ++j, --j, j -= 1, j += 1)
        inc_dec_m = re.match(r"^(\+\+|--)?([a-zA-Z_]\w*)(\+\+|--)?$", s)
        if inc_dec_m and inc_dec_m.group(2) not in self.arrays:
            vname = inc_dec_m.group(2)
            op = inc_dec_m.group(1) or inc_dec_m.group(3)
            curr = self.get_var(vname, 0)
            new_val = curr + 1 if op == "++" else curr - 1
            self.set_var(vname, new_val)
            if any(kw in vname.lower() for kw in ("count", "counter", "matched", "num_")):
                self.condition_count = new_val
                steps.append(self.make_step(f"Лічильник ({vname}): {vname} = {new_val} ({'+1' if op == '++' else '-1'})"))
            return

        plus_minus_m = re.match(r"^([a-zA-Z_]\w*)\s*(\+=|-=)\s*(.+)$", s)
        if plus_minus_m and plus_minus_m.group(1) not in self.arrays:
            vname = plus_minus_m.group(1)
            op = plus_minus_m.group(2)
            rhs_str = plus_minus_m.group(3).strip()
            val_add = self.eval_expression(rhs_str)
            curr = self.get_var(vname, 0)
            new_val = self.parse_num(curr + val_add if op == "+=" else curr - val_add)
            self.set_var(vname, new_val)
            v_lower = vname.lower()
            if "sum" in v_lower or "total" in v_lower:
                m2_diag = re.search(r"([a-zA-Z_]\w*)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", rhs_str)
                pair = None
                active_row = None
                diag_lbl = ""
                if m2_diag:
                    mat_name = m2_diag.group(1)
                    r_raw = (m2_diag.group(2) or m2_diag.group(3)).strip()
                    c_raw = (m2_diag.group(4) or m2_diag.group(5)).strip()
                    if mat_name in self.arrays and isinstance(self.arrays[mat_name], list):
                        try:
                            r = int(self.eval_expression(r_raw))
                            c = int(self.eval_expression(c_raw))
                            num_rows = len(self.arrays[mat_name])
                            if 0 <= r < num_rows and isinstance(self.arrays[mat_name][r], list) and 0 <= c < len(self.arrays[mat_name][r]):
                                active_row = f"{mat_name}[{r}]"
                                pair = [c, c]
                                num_cols = len(self.arrays[mat_name][r])
                                is_square = (num_rows == num_cols and num_rows > 1)

                                # Тільки для квадратних матриць і тільки коли в коді справді робота з діагоналями
                                is_above = ("above" in v_lower) or ("над" in v_lower)
                                is_below = ("below" in v_lower) or ("під" in v_lower)

                                if is_above:
                                    diag_lbl = "над головною діагоналлю"
                                elif is_below:
                                    diag_lbl = "під головною діагоналлю"
                                elif is_square:
                                    # Діагональ тільки при квадратності та явному діагональному зверненні/змінній
                                    is_main_var = any(mw in v_lower for mw in ("mainsum", "main_sum", "maindiag", "main_diag", "diagmain", "primarydiag")) or ("main" in v_lower and "diag" in v_lower)
                                    is_sec_var = any(sw in v_lower for sw in ("secondarysum", "secondary_sum", "secsum", "sec_sum", "secdiag", "sec_diag", "pobich", "pobichna")) or ("sec" in v_lower and "diag" in v_lower)
                                    
                                    # Пряме звернення matrix[i][i] або matrix.at(i).at(i)
                                    is_exact_main_index = (r_raw == c_raw)
                                    # Звернення matrix[i][N - 1 - i]
                                    is_exact_sec_index = bool(re.search(r"-\s*" + re.escape(r_raw) + r"\b", c_raw)) or bool(re.search(r"-\s*" + re.escape(c_raw) + r"\b", r_raw))

                                    if (is_main_var or is_exact_main_index) and (r == c):
                                        diag_lbl = "головної діагоналі"
                                    elif (is_sec_var or is_exact_sec_index) and (c == num_cols - 1 - r):
                                        diag_lbl = "побічної діагоналі"
                                    elif "diag" in v_lower and (r == c):
                                        diag_lbl = "головної діагоналі"
                                    elif "diag" in v_lower and (c == num_cols - 1 - r):
                                        diag_lbl = "побічної діагоналі"
                        except Exception:
                            pass

                if "positive" in v_lower or "pos" in v_lower:
                    msg = f"Умовне накопичення (додатні): {vname} = {new_val} (+{val_add})"
                elif "negative" in v_lower or "neg" in v_lower:
                    msg = f"Умовне накопичення (від'ємні): {vname} = {new_val} ({val_add})"
                elif "even" in v_lower:
                    msg = f"Умовне накопичення (парні): {vname} = {new_val} (+{val_add})"
                elif "odd" in v_lower:
                    msg = f"Умовне накопичення (непарні): {vname} = {new_val} (+{val_add})"
                elif "total" in v_lower:
                    msg = f"Накопичення загальної суми: {vname} = {new_val} ({'+' if val_add >= 0 else ''}{val_add})"
                elif diag_lbl:
                    msg = f"Накопичення суми {diag_lbl} ({vname}): {vname} = {new_val} ({'+' if val_add >= 0 else ''}{val_add})"
                else:
                    msg = f"Накопичення суми: {vname} = {new_val} ({'+' if val_add >= 0 else ''}{val_add})"
                steps.append(self.make_step(msg, pair=pair, search_idx=(pair[0] if pair else None), active_row=active_row))
                return
            elif any(cw in v_lower for cw in ("count", "counter", "matched", "size", "actual_size")):
                self.condition_count = new_val
                self.current_size = new_val
                steps.append(self.make_step(f"Лічильник / Кількість: {vname} = {new_val}"))
                return
            return

        # Змінні: int temp = a[j], long long sumPositive{}, int i = 0, low, high, mid, target
        var_assign_m = re.match(r"^(?:(?:constexpr|const|long\s+long|long|short|char|int|double|float|auto|bool|size_t)\s+)+([a-zA-Z_]\w*)\s*(?:=\s*|\{\s*)([^{}]*)\s*\}?;?$", s) or re.match(r"^([a-zA-Z_]\w*)\s*=\s*([^;{}]+);?$", s)
        if var_assign_m and "array" not in s and "vector" not in s and "[" not in s.split("=")[0]:
            vname = var_assign_m.group(1)
            rhs = var_assign_m.group(2).rstrip(';').strip()
            if rhs in self.arrays:
                self.arrays[vname] = copy.deepcopy(self.arrays[rhs])
                self.main_array_name = vname
                self.current_size = len(self.arrays[vname])
                steps.append((self.get_arrays_snapshot(), f"Створено масив / копію: {vname} = {rhs}", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                return
            val_eval = self.parse_num(self.eval_expression(rhs))
            is_decl_flag = bool(re.search(r"\b(?:constexpr|const|int|auto|double|float|long|short|char|bool|size_t)\b", s.split("=")[0]))
            self.set_var(vname, val_eval, is_decl=is_decl_flag)

            curr_arr = list(self.arrays.get(self.main_array_name, []))

            if "temp" in vname.lower():
                idx_m = re.search(r"\[([^\]]+)\]", rhs) or re.search(r"\.at\s*\(([^)]+)\)", rhs)
                if self.is_in_loop_or_sorting():
                    # Слово temp у циклі чи сортуванні: візуалізація НЕ відображає temp
                    self.temp_val = None
                    if idx_m:
                        first_i = int(self.eval_expression(idx_m.group(1)))
                        self.active_pair = [first_i, min(first_i + 1, len(curr_arr) - 1)]
                    return
                else:
                    # temp окремо: візуалізація відображає temp
                    self.temp_val = self.parse_num(val_eval)
                    if idx_m:
                        first_i = int(self.eval_expression(idx_m.group(1)))
                        self.active_pair = [first_i, min(first_i + 1, len(curr_arr) - 1)]
                        steps.append((self.get_arrays_snapshot(), 
                            f"Збереження в буфер: temp = {self.main_array_name}[{first_i}] ({self.temp_val})", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
                    else:
                        steps.append((self.get_arrays_snapshot(), 
                            f"Збереження в буфер: temp = {self.temp_val}", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
                    return

            if vname.lower() in ("mid", "middle", "m"):
                mid_idx = int(val_eval)
                self.binary_mid = mid_idx
                low_val = int(self.get_var("low", 0))
                high_val = int(self.get_var("high", len(curr_arr) - 1))
                self.binary_range = [low_val, high_val]
                val_str = curr_arr[mid_idx] if 0 <= mid_idx < len(curr_arr) else '?'
                steps.append((self.get_arrays_snapshot(), 
                    f"Двійковий пошук: обчислення mid = {mid_idx} (значення {val_str})", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, self.binary_range, self.binary_mid
                ))
                return

            if vname.lower() in ("low", "high", "left", "right", "l", "r"):
                low_val = self.get_var("low", 0)
                high_val = self.get_var("high", len(curr_arr) - 1)
                self.binary_range = [low_val, high_val]
                steps.append((self.get_arrays_snapshot(), 
                    f"Двійковий пошук: оновлено межу {vname} = {val_eval}. Новий діапазон: [{low_val}...{high_val}]", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, self.binary_range, None
                ))
                return

            if "target" in vname.lower() or "key" in vname.lower():
                self.search_target = int(val_eval)
                if "key" in vname.lower():
                    cur_temp = self.parse_num(val_eval) if getattr(self, "has_temp_in_code", False) else None
                    self.temp_val = cur_temp
                    msg_title = f"Ключ сортування вставками: {vname} = {val_eval}"
                else:
                    msg_title = f"Шукане значення для пошуку: {vname} = {val_eval}"
                steps.append((self.get_arrays_snapshot(), 
                    msg_title, 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))
                return

            if "found" in vname.lower():
                val_i = int(val_eval)
                if val_i >= 0:
                    self.found_index = val_i
                steps.append((self.get_arrays_snapshot(), 
                    f"Прапорчик пошуку: {vname} = {val_i}", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, self.found_index, None, None
                ))
                return

            if any(aw in vname.lower() for aw in ("avg", "mean", "average")):
                v_flt = f"{val_eval:.{getattr(self, 'precision', 2)}f}".rstrip('0').rstrip('.') if isinstance(val_eval, float) else f"{val_eval}"
                steps.append(self.make_step(f"Обчислено середнє ({vname}): {v_flt}"))
                return

            if any(sw in vname.lower() for sw in ("sum", "total")):
                if not is_decl_flag or ("=" in s and rhs not in ("0", "0.0", "{}", "{0}")):
                    label_s = "Обчислено загальну суму" if "total" in vname.lower() else "Накопичення суми"
                    m2_diag = re.search(r"([a-zA-Z_]\w*)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))", rhs)
                    pair = None
                    active_row = None
                    diag_lbl = ""
                    if m2_diag:
                        mat_name = m2_diag.group(1)
                        r_raw = (m2_diag.group(2) or m2_diag.group(3)).strip()
                        c_raw = (m2_diag.group(4) or m2_diag.group(5)).strip()
                        if mat_name in self.arrays and isinstance(self.arrays[mat_name], list):
                            try:
                                r = int(self.eval_expression(r_raw))
                                c = int(self.eval_expression(c_raw))
                                num_rows = len(self.arrays[mat_name])
                                if 0 <= r < num_rows and isinstance(self.arrays[mat_name][r], list) and 0 <= c < len(self.arrays[mat_name][r]):
                                    active_row = f"{mat_name}[{r}]"
                                    pair = [c, c]
                                    num_cols = len(self.arrays[mat_name][r])
                                    is_square = (num_rows == num_cols and num_rows > 1)
                                    if is_square:
                                        is_main_var = any(mw in vname.lower() for mw in ("mainsum", "main_sum", "maindiag", "main_diag", "diagmain", "primarydiag")) or ("main" in vname.lower() and "diag" in vname.lower())
                                        is_sec_var = any(sw in vname.lower() for sw in ("secondarysum", "secondary_sum", "secsum", "sec_sum", "secdiag", "sec_diag", "pobich", "pobichna")) or ("sec" in vname.lower() and "diag" in vname.lower())
                                        is_exact_main_index = (r_raw == c_raw)
                                        is_exact_sec_index = bool(re.search(r"-\s*" + re.escape(r_raw) + r"\b", c_raw)) or bool(re.search(r"-\s*" + re.escape(c_raw) + r"\b", r_raw))

                                        if (is_main_var or is_exact_main_index) and (r == c):
                                            diag_lbl = "головної діагоналі"
                                        elif (is_sec_var or is_exact_sec_index) and (c == num_cols - 1 - r):
                                            diag_lbl = "побічної діагоналі"
                            except Exception:
                                pass
                    msg = f"Накопичення суми {diag_lbl} ({vname}): {vname} = {val_eval}" if diag_lbl else f"{label_s}: {vname} = {val_eval}"
                    steps.append(self.make_step(msg, pair=pair, search_idx=(pair[0] if pair else None), active_row=active_row))
                    return

            if not is_decl_flag:
                if "symmetric" in vname.lower() or "flag" in vname.lower():
                    b_str = "true" if val_eval in (True, 1, "true", "True") else "false"
                    steps.append(self.make_step(f"Встановлено прапорець: {vname} = {b_str}"))
                    return

            return  # Return here for all other scalar variables!

        # 1. std::binary_search
        bin_search_call = re.match(r"(?:bool\s+\w+\s*=)?\s*(?:std::)?binary_search\s*\(([^,]+),\s*([^,]+),\s*([^)]+)\)", s)
        if bin_search_call:
            it1 = self.resolve_iterator_expr(bin_search_call.group(1))
            cname = it1.container_name if isinstance(it1, CppIterator) else self.main_array_name
            target_val = self.parse_num(self.eval_expression(bin_search_call.group(3)))

            if cname in self.arrays:
                arr = self.arrays[cname]
                steps.append((self.get_arrays_snapshot(), 
                    f"Запуск std::binary_search({cname}, target={target_val})", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))

                low, high = 0, len(arr) - 1
                found = False
                while low <= high:
                    mid = low + (high - low) // 2
                    self.binary_range = [low, high]
                    self.binary_mid = mid

                    steps.append((self.get_arrays_snapshot(), 
                        f"std::binary_search: діапазон [{low}...{high}], mid={mid} (значення {arr[mid]})", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, self.binary_range, self.binary_mid
                    ))

                    if arr[mid] == target_val:
                        found = True
                        steps.append((self.get_arrays_snapshot(), 
                            f"std::binary_search: ЕЛЕМЕНТ ЗНАЙДЕНО на позиції [{mid}] == {target_val}!", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, mid, self.binary_range, self.binary_mid
                        ))
                        break
                    elif arr[mid] < target_val:
                        low = mid + 1
                    else:
                        high = mid - 1

                if not found:
                    steps.append((self.get_arrays_snapshot(), 
                        f"std::binary_search: елемент {target_val} НЕ знайдено у масиві", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                return

        # 2. std::find
        find_call = re.match(r"(?:auto\s+(\w+)\s*=)?\s*(?:std::)?find\s*\(([^,]+),\s*([^,]+),\s*([^)]+)\)", s)
        if find_call:
            it1 = self.resolve_iterator_expr(find_call.group(2))
            cname = it1.container_name if isinstance(it1, CppIterator) else self.main_array_name
            target_val = self.parse_num(self.eval_expression(find_call.group(4)))

            if cname in self.arrays:
                arr = self.arrays[cname]
                steps.append((self.get_arrays_snapshot(), 
                    f"Запуск std::find({cname}): пошук значення {target_val} зліва направо", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))

                found_pos = None
                for scan_i in range(len(arr)):
                    if arr[scan_i] == target_val:
                        found_pos = scan_i
                        steps.append((self.get_arrays_snapshot(), 
                            f"std::find: ЕЛЕМЕНТ ЗНАЙДЕНО на позиції [{scan_i}] == {target_val}!", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, scan_i, None, None
                        ))
                        break
                    else:
                        steps.append((self.get_arrays_snapshot(), 
                            f"std::find: сканування [{scan_i}] = {arr[scan_i]} (!= {target_val})", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                            self.has_capacity_size, self.current_capacity, self.current_size, scan_i, None, None, None
                        ))

                if found_pos is None:
                    steps.append((self.get_arrays_snapshot(), 
                        f"std::find: елемент {target_val} НЕ знайдено", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                return

                # 3.1. quick_sort / quickSort / quicksort
        qs_call = re.match(r"^(?:(?:void|int)\s+)?(?:std\s*::\s*)?(?:quick_sort|quickSort|quicksort)\s*\((.*)\);?$", s)
        if qs_call:
            args = self.split_top_level(qs_call.group(1))
            if args:
                target_name, arr, _ = self.resolve_container_target(args[0])
                if arr is not None and isinstance(arr, list):
                    low_idx = 0
                    high_idx = len(arr) - 1
                    if len(args) >= 3:
                        try:
                            low_idx = int(self.eval_expression(args[1]))
                            high_idx = int(self.eval_expression(args[2]))
                        except Exception:
                            pass

                    steps.append((
                        self.get_arrays_snapshot(),
                        f"Запуск Quick Sort (Швидке сортування) для {target_name}[{low_idx}...{high_idx}]",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None, None
                    ))

                    self.in_sorting = True
                    try:
                        self.run_quicksort_visualizer(target_name, low_idx, high_idx, steps)
                    finally:
                        self.in_sorting = False

                    steps.append((
                        self.get_arrays_snapshot(),
                        f"Quick Sort ({target_name}): масив повністю відсортовано!",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None, None
                    ))
                    return

        # 3. std::sort / std::ranges::sort / std::stable_sort (1D & 2D вектори/масиви)
        sort_call = re.match(r"^(?:(?:void|auto)\s+)?(?:std\s*::\s*)?(?:ranges\s*::\s*)?(?:stable_)?sort\s*\((.*)\);?$", s)
        if sort_call:
            args = self.split_top_level(sort_call.group(1))
            if args:
                cname, arr, is_rev = self.resolve_container_target(args[0])
                descending = is_rev or any("greater" in a for a in args) or any("rbegin" in a for a in args)

                if arr is not None and isinstance(arr, list):
                    self.in_sorting = True
                    is_2d_rows = len(arr) > 0 and isinstance(arr[0], list)

                    steps.append((
                        self.get_arrays_snapshot(),
                        f"Запуск std::sort({cname}) {'(за спаданням)' if descending else '(за зростанням)'}",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))

                    n_len = len(arr)
                    cur_temp = None
                    for step_i in range(n_len):
                        for step_j in range(0, n_len - step_i - 1):
                            self.active_pair = [step_j, step_j + 1]
                            need_swap = (arr[step_j] < arr[step_j + 1]) if descending else (arr[step_j] > arr[step_j + 1])
                            if need_swap:
                                old_j, old_j1 = arr[step_j], arr[step_j + 1]
                                arr[step_j], arr[step_j + 1] = old_j1, old_j
                                val_s0 = f"{cname}[{step_j}] ({old_j1})" if not is_2d_rows else f"рядок {cname}[{step_j}]"
                                val_s1 = f"{cname}[{step_j+1}] ({old_j})" if not is_2d_rows else f"рядок {cname}[{step_j+1}]"
                                steps.append((
                                    self.get_arrays_snapshot(),
                                    f"std::sort: обмін {val_s0} <-> {val_s1}",
                                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val,
                                    cur_temp, self.active_pair,
                                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                                ))
                    self.in_sorting = False
                    self.temp_val = None
                    self.active_pair = None
                    steps.append((
                        self.get_arrays_snapshot(),
                        f"std::sort({cname}): масив повністю відсортовано!",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

        # 4. std::swap (вектори, елементи .at() та зрізи матриць)
        swap_util = re.match(r"^(?:std\s*::\s*)?swap\s*\((.*)\);?$", s)
        if swap_util:
            args = self.split_top_level(swap_util.group(1))
            if len(args) == 2:
                arg1, arg2 = args[0], args[1]

                # 4.1. 2D swap: matrix[0][i], matrix[0][j]
                m2_1 = re.match(r"^([a-zA-Z_]\w*)\s*\[([^\]]+)\]\s*\[([^\]]+)\]$", arg1)
                m2_2 = re.match(r"^([a-zA-Z_]\w*)\s*\[([^\]]+)\]\s*\[([^\]]+)\]$", arg2)
                if m2_1 and m2_2 and m2_1.group(1) == m2_2.group(1):
                    aname = m2_1.group(1)
                    r1 = int(self.eval_expression(m2_1.group(2)))
                    r2 = int(self.eval_expression(m2_2.group(2)))
                    c1 = int(self.eval_expression(m2_1.group(3)))
                    c2 = int(self.eval_expression(m2_2.group(3)))
                    if aname in self.arrays and r1 == r2 and isinstance(self.arrays[aname], list):
                        if 0 <= r1 < len(self.arrays[aname]):
                            row = self.arrays[aname][r1]
                            if 0 <= c1 < len(row) and 0 <= c2 < len(row):
                                self.active_pair = [c1, c2]
                                old1, old2 = row[c1], row[c2]
                                row[c1], row[c2] = old2, old1
                                steps.append((
                                    self.get_arrays_snapshot(),
                                    f"std::swap: успішно поміняно місцями {aname}[{r1}][{c1}] ({old2}) <-> {aname}[{r1}][{c2}] ({old1})",
                                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, self.active_pair,
                                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                                ))
                                self.active_pair = None
                                return

                # 4.2. 1D swap: v[i], v[j] або v.at(i), v.at(j) (та цілі рядки 2D-матриць)
                m1_1 = re.match(r"^([a-zA-Z_]\w*)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))$", arg1)
                m1_2 = re.match(r"^([a-zA-Z_]\w*)\s*(?:\[([^\]]+)\]|\.at\s*\(([^)]+)\))$", arg2)
                if m1_1 and m1_2 and m1_1.group(1) == m1_2.group(1):
                    cname = m1_1.group(1)
                    idx1 = int(self.eval_expression(m1_1.group(2) or m1_1.group(3)))
                    idx2 = int(self.eval_expression(m1_2.group(2) or m1_2.group(3)))

                    if cname in self.arrays:
                        arr = self.arrays[cname]
                        if 0 <= idx1 < len(arr) and 0 <= idx2 < len(arr):
                            if isinstance(arr[idx1], list):
                                # Обмін цілих рядків 2D-матриці (Слайд 25 / Конспект 14.3)
                                arr[idx1], arr[idx2] = arr[idx2], arr[idx1]
                                steps.append(self.make_step(f"std::swap: обмін рядків {cname}[{idx1}] <-> {cname}[{idx2}]"))
                                return
                            self.active_pair = [idx1, idx2]
                            old1, old2 = arr[idx1], arr[idx2]
                            arr[idx1], arr[idx2] = old2, old1

                            cur_t = None if self.is_in_loop_or_sorting() else self.temp_val
                            steps.append((
                                self.get_arrays_snapshot(),
                                f"std::swap: успішно поміняно місцями {cname}[{idx1}] ({old2}) <-> {cname}[{idx2}] ({old1})",
                                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_t, self.active_pair,
                                self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                            ))
                            self.active_pair = None
                            return

        # 5. Відбір result[count++] = a[i];
        filter_push = re.search(r"(\w+)\s*(?:\.at\s*\(\s*(\w+)\s*\+\+\s*\)|\[\s*(\w+)\s*\+\+\s*\])\s*=\s*(.+)", s)
        if filter_push:
            res_arr_name = filter_push.group(1)
            cnt_var_name = filter_push.group(2) or filter_push.group(3)
            val_to_add = self.parse_num(self.eval_expression(filter_push.group(4)))

            curr_cnt = self.get_var(cnt_var_name, 0)
            if res_arr_name not in self.arrays or not self.arrays[res_arr_name]:
                self.arrays[res_arr_name] = [val_to_add]
            else:
                if curr_cnt < len(self.arrays[res_arr_name]):
                    self.arrays[res_arr_name][curr_cnt] = val_to_add
                else:
                    self.arrays[res_arr_name].append(val_to_add)
            
            self.set_var(cnt_var_name, curr_cnt + 1)
            self.current_size = curr_cnt + 1

            trimmed = list(self.arrays[res_arr_name][:self.current_size])

            steps.append((self.get_arrays_snapshot(), 
                f"Відбір елемента: {res_arr_name}[{curr_cnt}] = {val_to_add} (фактична кількість: {self.current_size})", 
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
            ))
            return

        # 6. std::reverse / std::ranges::reverse (вектори, масиви та рядки матриць)
        reverse_call = re.match(r"^(?:(?:void|auto)\s+)?(?:std\s*::\s*)?(?:ranges\s*::\s*)?reverse\s*\((.*)\);?$", s)
        if reverse_call:
            args = self.split_top_level(reverse_call.group(1))
            if args:
                cname, arr, _ = self.resolve_container_target(args[0])
                if arr is not None and isinstance(arr, list):
                    left = 0
                    right = len(arr) - 1
                    if len(args) >= 2:
                        it1 = self.resolve_iterator_expr(args[0])
                        it2 = self.resolve_iterator_expr(args[1])
                        left = it1.index if isinstance(it1, CppIterator) else 0
                        right = (it2.index - 1) if isinstance(it2, CppIterator) else (len(arr) - 1)

                    steps.append((
                        self.get_arrays_snapshot(),
                        f"Запуск reverse({cname}): симетричний розворот від [{left}] до [{right}]",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))

                    while left < right:
                        self.active_pair = [left, right]
                        old_l, old_r = arr[left], arr[right]
                        arr[left], arr[right] = old_r, old_l
                        cur_t = None if self.is_in_loop_or_sorting() else self.temp_val
                        steps.append((
                            self.get_arrays_snapshot(),
                            f"Реверс: успішно обміняно {cname}[{left}] ({old_r}) <-> {cname}[{right}] ({old_l})",
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_t, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
                        left += 1
                        right -= 1

                    self.temp_val = None
                    self.active_pair = None
                    steps.append((
                        self.get_arrays_snapshot(),
                        f"Реверс масиву {cname} повністю виконано!",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

        # 7. std::advance
        advance_m = re.search(r"(?:std::)?advance\s*\(\s*(\w+)\s*,\s*([^)]+)\)", s)
        if advance_m:
            it_name = advance_m.group(1)
            dist = int(self.eval_expression(advance_m.group(2)))
            if it_name in self.iterators:
                it_obj = self.iterators[it_name]
                it_obj.index += (-dist if it_obj.is_reverse else dist)
            return

        # 8. Ітератори
        if ("iterator" in s or "auto" in s) and "=" in s and not ("vector<" in s and "::" not in s):
            lhs, rhs = s.split("=", 1)
            it_name = lhs.split()[-1].strip()
            it_obj = self.resolve_iterator_expr(rhs)
            if it_obj:
                self.iterators[it_name] = it_obj
                return

        # 9. *it = val
        deref_assign = re.match(r"^\*\s*(\w+)\s*=\s*(.+)$", s)
        if deref_assign:
            it_name = deref_assign.group(1)
            val = self.parse_num(self.eval_expression(deref_assign.group(2)))
            if it_name in self.iterators:
                it_obj = self.iterators[it_name]
                target_name = it_obj.container_name
                if target_name in self.arrays:
                    arr = self.arrays[target_name]
                    idx = it_obj.index
                    if 0 <= idx < len(arr):
                        old = arr[idx]
                        arr[idx] = val
                        steps.append((self.get_arrays_snapshot(), f"{target_name}[{idx}] = {val} (було {old})", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        for it_name in list(self.iterators.keys()):
            if re.match(rf"^(\+\+{it_name}|{it_name}\+\+)$", s):
                it_obj = self.iterators[it_name]
                it_obj.index += (-1 if it_obj.is_reverse else 1)
                return
            if re.match(rf"^(--{it_name}|{it_name}--)$", s):
                it_obj = self.iterators[it_name]
                it_obj.index -= (-1 if it_obj.is_reverse else 1)
                return
            if s.startswith(f"{it_name} +="):
                offset = int(self.eval_expression(s.split("+=", 1)[1]))
                it_obj = self.iterators[it_name]
                it_obj.index += (-offset if it_obj.is_reverse else offset)
                return
            if s.startswith(f"{it_name} -="):
                offset = int(self.eval_expression(s.split("-=", 1)[1]))
                it_obj = self.iterators[it_name]
                it_obj.index -= (-offset if it_obj.is_reverse else offset)
                return

        # 10. std::array<type, size>
        array_lib_m = re.search(r"(?:std\s*::\s*)?array\s*<\s*([\w:]+)\s*,\s*([^>]+)>\s*(\w+)", s)
        if array_lib_m:
            elem_t_lib = array_lib_m.group(1).strip()
            raw_sz = array_lib_m.group(2).strip()
            name = array_lib_m.group(3).strip()
            if "double" in elem_t_lib or "float" in elem_t_lib:
                self.float_arrays.add(name)
            self.main_array_name = name

            sz = min(max(int(self.eval_expression(raw_sz)), 0), 25)
            init_vals = []
            brace_m = re.search(r"\{([^}]*)\}", s)
            if brace_m and brace_m.group(1).strip():
                init_vals = [self.parse_num(self.eval_expression(x)) for x in brace_m.group(1).split(',') if x.strip()]

            self.arrays[name] = [0] * sz
            for idx, val in enumerate(init_vals[:sz]):
                self.arrays[name][idx] = val

            self.set_var("N", sz, is_decl=True)
            self.set_var("n", sz, is_decl=True)
            self.current_capacity = sz
            self.current_size = len(init_vals) if init_vals else sz
            steps.append((self.get_arrays_snapshot(), f"Оголошено std::array: {name}[{sz}]", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        # 11. delete[] arr;
        delete_m = re.search(r"delete\s*\[\s*\]\s*(\w+)", s)
        if delete_m:
            target_name = delete_m.group(1)
            if target_name in self.arrays:
                self.arrays[target_name].clear()
                self.current_size = 0
                steps.append((self.get_arrays_snapshot(), f"{target_name}.clear()", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        # 12. new int[N];
        new_m = re.search(r"(?:(?:int|double|float|auto)\s*\*\s*)?(\w+)\s*=\s*new\s+\w+\s*\[([^\]]*)\]", s)
        if new_m:
            name = new_m.group(1)
            raw_sz = new_m.group(2).strip()
            self.main_array_name = name

            init_vals = []
            brace_m = re.search(r"\{([^}]*)\}", s)
            if brace_m and brace_m.group(1).strip():
                init_vals = [self.parse_num(self.eval_expression(x)) for x in brace_m.group(1).split(',') if x.strip()]

            sz = int(self.eval_expression(raw_sz)) if raw_sz else (len(init_vals) if init_vals else 5)
            sz = min(max(sz, 0), 25)
            self.arrays[name] = [0] * sz
            for idx, val in enumerate(init_vals[:sz]):
                self.arrays[name][idx] = val

            self.set_var("N", sz, is_decl=True)
            self.set_var("n", sz, is_decl=True)
            self.current_capacity = sz
            self.current_size = len(init_vals) if init_vals else sz
            steps.append((self.get_arrays_snapshot(), f"Оголошено динам. масив: {name}[{sz}] (місткість: {sz})", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        # 13. arr = temp;
        ptr_assign = re.match(r"^(\w+)\s*=\s*(\w+)$", s)
        if ptr_assign:
            lhs = ptr_assign.group(1)
            rhs = ptr_assign.group(2)
            if rhs in self.arrays:
                self.arrays[lhs] = copy.deepcopy(self.arrays[rhs])
                self.main_array_name = lhs
                steps.append((self.get_arrays_snapshot(), f"Оголошено масив: {lhs}[{len(self.arrays[lhs])}]", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                return
            elif rhs in self.iterators:
                self.iterators[lhs] = self.iterators[rhs].clone()
                return
            elif rhs in self.variables:
                self.set_var(lhs, self.get_var(rhs))
                return

        # 14. std::vector (1D, 2D, 3D, дійсні та цілі числа, CTAD, auto)
        m_vec = re.match(r"^(?:(?:const|constexpr)\s+)?(?:std\s*::\s*)?vector(?:\s*<(.+)>)?\s+([a-zA-Z_]\w*)\s*(.*)$", s.rstrip(";"))
        m_vec_auto = re.match(r"^(?:auto)\s+([a-zA-Z_]\w*)\s*=\s*(?:std\s*::\s*)?vector(?:\s*<([^>]+)>)?\s*(.*)$", s.rstrip(";"))
        if (m_vec or m_vec_auto) and not s.startswith("return"):
            if m_vec_auto:
                name = m_vec_auto.group(1).strip()
                inner_type = (m_vec_auto.group(2) or "int").strip()
                rest = m_vec_auto.group(3).strip()
            else:
                inner_type = (m_vec.group(1) or "int").strip()
                name = m_vec.group(2).strip()
                rest = m_vec.group(3).strip()

            depth = inner_type.count("vector") + 1
            if depth == 1 and re.search(r"\{\s*\{", rest):
                depth = 2
            elem_type = "double" if ("double" in inner_type or "float" in inner_type or "." in rest) else "int"
            if elem_type == "double":
                self.float_arrays.add(name)
            def_val = 0.0 if elem_type == "double" else 0

            self.main_array_name = name
            arr_val = []

            if "{" in rest:
                brace_m = re.search(r"(\{.*\})", rest)
                if brace_m:
                    init_str = brace_m.group(1).strip()
                    if depth >= 2:
                        arr_val = self.parse_nested_array(init_str)
                    else:
                        raw = init_str.strip("{}").strip()
                        arr_val = [self.parse_num(self.eval_expression(x)) for x in raw.split(",") if x.strip()][:25]
            elif "(" in rest:
                paren_m = re.search(r"\((.*)\)", rest)
                if paren_m:
                    content = paren_m.group(1).strip()
                    if depth == 1:
                        args = [a.strip() for a in content.split(",")]
                        sz = min(max(int(self.eval_expression(args[0])), 0), 25)
                        val = self.parse_num(self.eval_expression(args[1])) if len(args) > 1 else def_val
                        arr_val = [val] * sz
                    elif depth == 2:
                        parts = content.split(",", 1)
                        rows = min(max(int(self.eval_expression(parts[0].strip())), 0), 25)
                        inner_paren = re.search(r"\((.*)\)", parts[1])
                        cols = 0
                        val = def_val
                        if inner_paren:
                            inner_args = [a.strip() for a in inner_paren.group(1).split(",")]
                            cols = min(max(int(self.eval_expression(inner_args[0])), 0), 25)
                            val = self.parse_num(self.eval_expression(inner_args[1])) if len(inner_args) > 1 else def_val
                        arr_val = [[val] * cols for _ in range(rows)]
            else:
                arr_val = []

            self.arrays[name] = arr_val
            sz = len(arr_val)
            self.set_var("N", sz, is_decl=True)
            self.set_var("n", sz, is_decl=True)
            cap = sz
            self.vector_capacities[name] = cap
            self.current_capacity = cap
            self.current_size = sz

            if depth == 1:
                init_desc = f" = {{{', '.join(map(str, arr_val))}}}" if arr_val else " (порожній)"
                desc = f"Оголошено std::vector: {name}[{sz}]{init_desc}"
            else:
                shape_str = f"[{len(arr_val)}][{len(arr_val[0]) if arr_val else 0}]"
                desc = f"Оголошено багатовимірний std::vector: {name}{shape_str}"

            steps.append((
                self.get_arrays_snapshot(),
                desc,
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                True, self.current_capacity, self.current_size, None, None, None, None
            ))
            return

        # Vector direct assignment v = {1, 2, 3};
        vec_assign_list = re.match(r"^([a-zA-Z_]\w*)\s*=\s*\{([^}]*)\};?$", s)
        if vec_assign_list and vec_assign_list.group(1) in self.arrays:
            target_name = vec_assign_list.group(1)
            raw_vals = vec_assign_list.group(2).strip()
            new_vals = [self.parse_num(self.eval_expression(x)) for x in raw_vals.split(',') if x.strip()]
            self.arrays[target_name] = new_vals
            self.current_size = len(new_vals)
            self.current_capacity = max(self.vector_capacities.get(target_name, 0), len(new_vals))
            self.vector_capacities[target_name] = self.current_capacity
            steps.append((
                self.get_arrays_snapshot(),
                f"{target_name} = {{{', '.join(map(str, new_vals))}}}",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                True, self.current_capacity, self.current_size, None, None, None, None
            ))
            return

        # 15. Класичний масив C: int arr[N] = {...}
        arr_decl = re.search(r"(?:int|auto|double|float)\s+(\w+)\s*\[([^\]]*)\]", s)
        if arr_decl and "=" not in s[:arr_decl.start(2)-1]:
            name = arr_decl.group(1)
            if "double" in s[:arr_decl.start(2)] or "float" in s[:arr_decl.start(2)]:
                self.float_arrays.add(name)
            raw_sz = arr_decl.group(2).strip()
            self.main_array_name = name

            init_vals = []
            brace_m = re.search(r"\{([^}]*)\}", s)
            if brace_m and brace_m.group(1).strip():
                init_vals = [self.parse_num(self.eval_expression(x)) for x in brace_m.group(1).split(',') if x.strip()]

            sz = int(self.eval_expression(raw_sz)) if raw_sz else (len(init_vals) if init_vals else 5)
            sz = min(max(sz, 0), 25)
            self.arrays[name] = [0] * sz
            for idx, val in enumerate(init_vals[:sz]):
                self.arrays[name][idx] = val

            self.set_var("N", sz, is_decl=True)
            self.set_var("n", sz, is_decl=True)
            self.current_capacity = sz
            self.current_size = len(init_vals) if init_vals else sz
            steps.append((self.get_arrays_snapshot(), f"Оголошено масив: {name}[{sz}]", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        # .fill(val) on array or loop row variable (Слайд 36)
        m_fill = re.match(r"^([a-zA-Z_]\w*(?:\s*\[[^\]]+\])*)\.fill\s*\(\s*([^)]*)\s*\);?$", s)
        if m_fill:
            t_name = m_fill.group(1).strip()
            fill_val = self.parse_num(self.eval_expression(m_fill.group(2)))
            target_list = None
            disp_name = t_name

            m_sub_row = re.match(r"^([a-zA-Z_]\w*)\s*\[([^\]]+)\]$", t_name)
            if m_sub_row:
                aname = m_sub_row.group(1)
                r_idx = int(self.eval_expression(m_sub_row.group(2)))
                if aname in self.arrays and isinstance(self.arrays[aname], list):
                    if 0 <= r_idx < len(self.arrays[aname]):
                        target_list = self.arrays[aname][r_idx]
                        disp_name = f"{aname}[{r_idx}]"
            elif t_name in self.arrays:
                target_list = self.arrays[t_name]
            elif isinstance(self.get_var(t_name, None), list):
                target_list = self.get_var(t_name)
                disp_name = getattr(self, "row_aliases", {}).get(t_name, t_name)

            if target_list is not None and isinstance(target_list, list):
                for i in range(len(target_list)):
                    old = target_list[i]
                    target_list[i] = fill_val
                    steps.append((self.get_arrays_snapshot(), f"{disp_name}[{i}] = {fill_val} (було {old})", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                return

        # 16. .at()
        at_assign_m = re.match(r"^(\w+)\.at\s*\(\s*([^)]+)\s*\)\s*=\s*(.+)$", s)
        if at_assign_m:
            target_name = at_assign_m.group(1)
            raw_idx = at_assign_m.group(2)
            raw_val = at_assign_m.group(3)
            idx = self.eval_int(raw_idx)
            val = self.parse_num(self.eval_expression(raw_val))

            if target_name in self.arrays:
                arr = self.arrays[target_name]
                if 0 <= idx < len(arr):
                    old = arr[idx]
                    arr[idx] = val
                    if "temp" in raw_val.lower():
                        steps.append((self.get_arrays_snapshot(), f"Сортування / Зсув: {target_name}.at({idx}) = temp ({val}) (завершено)", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                        self.temp_val = None
                    else:
                        steps.append((self.get_arrays_snapshot(), f"{target_name}.at({idx}) = {val} (було {old})", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                else:
                    steps.append((self.get_arrays_snapshot(), f"std::out_of_range: {target_name}.at({idx}) поза межами", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        s = re.sub(r"\*\s*\(\s*(\w+)\s*\+\s*([^)]+)\)\s*=", r"\1[\2] =", s)
        s = re.sub(r"(\w+)\.front\s*\(\s*\)\s*=", r"\1[0] =", s)

        # 17. Лічильники count++
        for cnt_alias in ("count", "counter", "matched", "size", "actual_size"):
            if re.match(rf"^(\+\+{cnt_alias}|{cnt_alias}\+\+)$", s):
                self.set_var(cnt_alias, self.get_var(cnt_alias, 0) + 1)
                self.condition_count = self.get_var(cnt_alias)
                self.current_size = self.get_var(cnt_alias)
                curr_arr = list(self.arrays.get(self.main_array_name, []))
                steps.append((self.get_arrays_snapshot(), f"Підрахунок: {cnt_alias} = {self.current_size} (+1)", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                return

        # 18. Сума +=
        plus_eq_m = re.match(r"^(\w+)\s*(\+=|-=)\s*(.+)$", s)
        if plus_eq_m:
            vname = plus_eq_m.group(1).strip()
            op = plus_eq_m.group(2)
            val_add = self.eval_expression(plus_eq_m.group(3))
            curr = self.get_var(vname, 0)
            new_val = self.parse_num(curr + val_add if op == "+=" else curr - val_add)
            self.set_var(vname, new_val)
            v_lower = vname.lower()
            if "sum" in v_lower or "total" in v_lower:
                if "positive" in v_lower or "pos" in v_lower:
                    msg = f"Умовне накопичення (додатні): {vname} = {new_val} (+{val_add})"
                elif "negative" in v_lower or "neg" in v_lower:
                    msg = f"Умовне накопичення (від'ємні): {vname} = {new_val} ({val_add})"
                elif "even" in v_lower:
                    msg = f"Умовне накопичення (парні): {vname} = {new_val} (+{val_add})"
                elif "odd" in v_lower:
                    msg = f"Умовне накопичення (непарні): {vname} = {new_val} (+{val_add})"
                elif "total" in v_lower:
                    msg = f"Накопичення загальної суми: {vname} = {new_val} ({'+' if val_add >= 0 else ''}{val_add})"
                else:
                    msg = f"Накопичення суми: {vname} = {new_val} ({'+' if val_add >= 0 else ''}{val_add})"
                steps.append(self.make_step(msg))
            elif "count" in v_lower or "size" in v_lower:
                self.condition_count = new_val
                self.current_size = new_val
                steps.append(self.make_step(f"Лічильник / Кількість: {vname} = {new_val}"))
            return

        target_name = None
        for aname in self.arrays:
            if s.startswith(aname + ".") or s.startswith(aname + "["):
                target_name = aname
                break

        # 19. Змінні: low, high, left, right, mid, middle, target, temp, maxVal та інші скалярні змінні
        if not target_name:
            if "=" in s and "[" not in s.split("=")[0] and ".at(" not in s.split("=")[0]:
                lhs, rhs = s.split("=", 1)
                is_decl_flag = bool(re.search(r"\b(?:constexpr|const|int|auto|double|float|long|short|char|bool|size_t)\b", lhs))
                vname = lhs.replace("*", "").split()[-1].strip()
                val_eval = self.parse_num(self.eval_expression(rhs))
                self.set_var(vname, val_eval, is_decl=is_decl_flag)

                # Двійковий пошук: розрахунок mid
                if vname.lower() in ("mid", "middle", "m"):
                    val_eval = self.parse_num(self.eval_expression(rhs))
                    self.set_var(vname, val_eval, is_decl=is_decl_flag)
                    self.binary_mid = val_eval
                    curr_arr = list(self.arrays.get(self.main_array_name, []))
                    low_val = self.get_var("low", 0)
                    high_val = self.get_var("high", len(curr_arr) - 1)
                    self.binary_range = [low_val, high_val]
                    steps.append((self.get_arrays_snapshot(), 
                        f"Двійковий пошук: обчислення mid = {val_eval} (значення {curr_arr[val_eval] if 0 <= val_eval < len(curr_arr) else '?'})", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, self.binary_range, self.binary_mid
                    ))
                    return

                # Двійковий пошук: зміна low або high
                if vname.lower() in ("low", "high", "left", "right", "l", "r"):
                    val_eval = self.parse_num(self.eval_expression(rhs))
                    self.set_var(vname, val_eval, is_decl=is_decl_flag)
                    curr_arr = list(self.arrays.get(self.main_array_name, []))
                    low_val = self.get_var("low", 0)
                    high_val = self.get_var("high", len(curr_arr) - 1)
                    self.binary_range = [low_val, high_val]
                    steps.append((self.get_arrays_snapshot(), 
                        f"Двійковий пошук: оновлено межу {vname} = {val_eval}. Новий діапазон: [{low_val}...{high_val}]", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, self.binary_range, None
                    ))
                    return

                if "target" in vname.lower() or "key" in vname.lower():
                    val_eval = self.parse_num(self.eval_expression(rhs))
                    self.set_var(vname, val_eval, is_decl=is_decl_flag)
                    self.search_target = val_eval
                    curr_arr = list(self.arrays.get(self.main_array_name, []))
                    steps.append((self.get_arrays_snapshot(), 
                        f"Шукане значення для пошуку: {vname} = {val_eval}", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

                if "cap" in vname.lower():
                    val_eval = self.parse_num(self.eval_expression(rhs))
                    self.set_var(vname, val_eval, is_decl=is_decl_flag)
                    self.current_capacity = val_eval
                    curr_arr = list(self.arrays.get(self.main_array_name, []))
                    steps.append((self.get_arrays_snapshot(), 
                        f"Визначено місткість (Capacity): {vname} = {val_eval}", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

                if "temp" in vname.lower():
                    val_eval = self.eval_expression(rhs)
                    self.set_var(vname, val_eval, is_decl=is_decl_flag)
                    curr_arr = list(self.arrays.get(self.main_array_name, []))

                    if self.is_in_loop_or_sorting():
                        # Слово temp у циклі чи сортуванні: візуалізація НЕ відображає temp
                        self.temp_val = None
                        idx_match = re.search(r"\[([^\]]+)\]", rhs) or re.search(r"\.at\s*\(([^)]+)\)", rhs)
                        if idx_match:
                            first_i = int(self.eval_expression(idx_match.group(1)))
                            sym_i = len(curr_arr) - 1 - first_i
                            if 0 <= first_i < len(curr_arr) and 0 <= sym_i < len(curr_arr) and first_i != sym_i:
                                self.active_pair = [min(first_i, sym_i), max(first_i, sym_i)]
                        return
                    else:
                        # temp окремо: візуалізація відображає temp
                        self.temp_val = self.parse_num(val_eval)
                        is_shift_start = bool(re.search(r"\[\s*0\s*\]|\.at\s*\(\s*0\s*\)", rhs))
                        if is_shift_start:
                            steps.append((self.get_arrays_snapshot(), 
                                f"Циклічний зсув ліворуч: збереження {self.main_array_name}[0] у temp = {self.temp_val}", 
                                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, [0],
                                self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                            ))
                            return

                        idx_match = re.search(r"\[([^\]]+)\]", rhs) or re.search(r"\.at\s*\(([^)]+)\)", rhs)
                        if idx_match:
                            first_i = int(self.eval_expression(idx_match.group(1)))
                            sym_i = len(curr_arr) - 1 - first_i
                            if 0 <= first_i < len(curr_arr) and 0 <= sym_i < len(curr_arr) and first_i != sym_i:
                                self.active_pair = [min(first_i, sym_i), max(first_i, sym_i)]
                                steps.append((self.get_arrays_snapshot(), 
                                    f"Реверс: Симетрична пара [{self.active_pair[0]}] та [{self.active_pair[1]}]. Збережено temp = {self.temp_val}", 
                                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                                ))
                                return

                        steps.append((self.get_arrays_snapshot(), 
                            f"Обмін / Сортування: збережено temp = {self.temp_val}", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
                        return

                it_try = self.resolve_iterator_expr(rhs)
                if it_try:
                    self.iterators[vname] = it_try
                else:
                    val_eval = self.eval_expression(rhs)
                    self.set_var(vname, val_eval, is_decl=is_decl_flag)
                    curr_arr = list(self.arrays.get(self.main_array_name, []))

                    if "max" in vname.lower():
                        self.current_max_val = self.parse_num(val_eval)
                        self.max_indices = [idx for idx, x in enumerate(curr_arr) if x == self.current_max_val]
                        steps.append((self.get_arrays_snapshot(), 
                            f"Ініціалізація максимуму: {vname} = {self.current_max_val}", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
                    elif "min" in vname.lower():
                        self.current_min_val = self.parse_num(val_eval)
                        self.min_indices = [idx for idx, x in enumerate(curr_arr) if x == self.current_min_val]
                        steps.append((self.get_arrays_snapshot(), 
                            f"Ініціалізація мінімуму: {vname} = {self.current_min_val}", 
                            self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                            self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                        ))
                    elif "count" in vname.lower() or "matched" in vname.lower() or "size" in vname.lower():
                        self.condition_count = int(val_eval)
                        self.current_size = int(val_eval)
                        steps.append((self.get_arrays_snapshot(), f"Кількість елементів: {vname} = {self.current_size}", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                    elif "sum" in vname.lower() or "total" in vname.lower():
                        label_s = "Обчислено загальну суму" if "total" in vname.lower() else "Обчислено суму"
                        steps.append((self.get_arrays_snapshot(), f"{label_s}: {vname} = {val_eval}", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
                    elif "avg" in vname.lower() or "mean" in vname.lower():
                        steps.append((self.get_arrays_snapshot(), f"Середнє арифметичне: {vname} = {val_eval:.2f}", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        # 2D vector row push_back: matrix[i].push_back(val)
        m_2d_push = re.match(r"^([a-zA-Z_]\w*)\s*\[([^\]]+)\]\.(?:push_back|emplace_back)\s*\((.+)\);?$", s)
        if m_2d_push:
            target_name = m_2d_push.group(1)
            row_idx = int(self.eval_expression(m_2d_push.group(2)))
            val = self.parse_num(self.eval_expression(m_2d_push.group(3)))
            if target_name in self.arrays and isinstance(self.arrays[target_name], list):
                mat = self.arrays[target_name]
                if 0 <= row_idx < len(mat) and isinstance(mat[row_idx], list):
                    mat[row_idx].append(val)
                    steps.append((
                        self.get_arrays_snapshot(),
                        f"{target_name}[{row_idx}].push_back({val})",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

        # 2D vector row pop_back: matrix[i].pop_back()
        m_2d_pop = re.match(r"^([a-zA-Z_]\w*)\s*\[([^\]]+)\]\.pop_back\s*\(\s*\);?$", s)
        if m_2d_pop:
            target_name = m_2d_pop.group(1)
            row_idx = int(self.eval_expression(m_2d_pop.group(2)))
            if target_name in self.arrays and isinstance(self.arrays[target_name], list):
                mat = self.arrays[target_name]
                if 0 <= row_idx < len(mat) and isinstance(mat[row_idx], list) and mat[row_idx]:
                    popped = mat[row_idx].pop()
                    steps.append((
                        self.get_arrays_snapshot(),
                        f"{target_name}[{row_idx}].pop_back() (вилучено {popped})",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

        # 2D vector push row: matrix.push_back({1, 2})
        m_push_row = re.match(r"^([a-zA-Z_]\w*)\.(?:push_back|emplace_back)\s*\(\s*(?:(?:std\s*::\s*)?vector\s*<[^>]+>\s*)?\{([^}]*)\}\s*\);?$", s)
        if m_push_row:
            target_name = m_push_row.group(1)
            if target_name in self.arrays and isinstance(self.arrays[target_name], list):
                row_vals = [self.parse_num(self.eval_expression(x)) for x in m_push_row.group(2).split(',') if x.strip()]
                self.arrays[target_name].append(row_vals)
                steps.append((
                    self.get_arrays_snapshot(),
                    f"{target_name}.push_back({{ {', '.join(map(str, row_vals))} }})",
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))
                return

        # 1D vector resize: v.resize(new_sz) or v.resize(new_sz, fill_val)
        m_resize = re.match(r"^([a-zA-Z_]\w*)\.resize\s*\(([^)]+)\);?$", s)
        if m_resize:
            target_name = m_resize.group(1)
            args = [a.strip() for a in m_resize.group(2).split(',')]
            new_sz = min(max(int(self.eval_expression(args[0])), 0), 25)
            fill_val = self.parse_num(self.eval_expression(args[1])) if len(args) > 1 else 0
            if target_name in self.arrays and isinstance(self.arrays[target_name], list):
                arr = self.arrays[target_name]
                old_sz = len(arr)
                if new_sz < old_sz:
                    self.arrays[target_name] = arr[:new_sz]
                elif new_sz > old_sz:
                    arr.extend([fill_val] * (new_sz - old_sz))
                self.main_array_name = target_name
                self.current_size = len(self.arrays[target_name])
                cap = max(self.vector_capacities.get(target_name, self.current_size), self.current_size)
                self.vector_capacities[target_name] = cap
                self.current_capacity = cap
                steps.append((
                    self.get_arrays_snapshot(),
                    f"{target_name}.resize({new_sz}) (розмір: {self.current_size}, місткість: {self.current_capacity})",
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                    True, self.current_capacity, self.current_size, None, None, None, None
                ))
                return

        # 1D vector reserve: v.reserve(new_cap)
        m_reserve = re.match(r"^([a-zA-Z_]\w*)\.reserve\s*\(([^)]+)\);?$", s)
        if m_reserve:
            target_name = m_reserve.group(1)
            new_cap = int(self.eval_expression(m_reserve.group(2)))
            if target_name in self.arrays:
                self.main_array_name = target_name
                cap = max(self.vector_capacities.get(target_name, 0), new_cap)
                self.vector_capacities[target_name] = cap
                self.current_capacity = cap
                self.current_size = len(self.arrays[target_name])
                steps.append((
                    self.get_arrays_snapshot(),
                    f"{target_name}.reserve({new_cap}) (місткість збільшено до {self.current_capacity})",
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                    True, self.current_capacity, self.current_size, None, None, None, None
                ))
                return

        # 1D vector shrink_to_fit: v.shrink_to_fit()
        m_shrink = re.match(r"^([a-zA-Z_]\w*)\.shrink_to_fit\s*\(\s*\);?$", s)
        if m_shrink:
            target_name = m_shrink.group(1)
            if target_name in self.arrays:
                self.main_array_name = target_name
                cap = len(self.arrays[target_name])
                self.vector_capacities[target_name] = cap
                self.current_capacity = cap
                self.current_size = len(self.arrays[target_name])
                steps.append((
                    self.get_arrays_snapshot(),
                    f"{target_name}.shrink_to_fit() (місткість зменшено до розміру: {self.current_capacity})",
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                    True, self.current_capacity, self.current_size, None, None, None, None
                ))
                return

        # 1D vector assign: v.assign(count, val)
        m_assign = re.match(r"^([a-zA-Z_]\w*)\.assign\s*\(([^)]+)\);?$", s)
        if m_assign:
            target_name = m_assign.group(1)
            args = [a.strip() for a in m_assign.group(2).split(',')]
            if len(args) == 2:
                count = min(max(int(self.eval_expression(args[0])), 0), 25)
                fill_val = self.parse_num(self.eval_expression(args[1]))
                if target_name in self.arrays:
                    self.arrays[target_name] = [fill_val] * count
                    self.main_array_name = target_name
                    self.current_size = count
                    cap = max(self.vector_capacities.get(target_name, 0), count)
                    self.vector_capacities[target_name] = cap
                    self.current_capacity = cap
                    steps.append((
                        self.get_arrays_snapshot(),
                        f"{target_name}.assign({count}, {fill_val})",
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                        True, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    return

        arr = self.arrays[target_name]

        if f"{target_name}.back()" in s and "=" in s and arr:
            s = s.replace(f"{target_name}.back()", f"{target_name}[{len(arr)-1}]")

        if ".fill" in s:
            val_expr = s[s.find("(")+1:s.rfind(")")]
            val = self.parse_num(self.eval_expression(val_expr))
            for i in range(len(arr)):
                old = arr[i]
                arr[i] = val
                steps.append((self.get_arrays_snapshot(), f"{target_name}[{i}] = {val} (було {old})", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        if ".swap" in s:
            other_m = re.search(r"\.swap\s*\(\s*(\w+)\s*\)", s)
            if other_m:
                other_name = other_m.group(1)
                if other_name in self.arrays:
                    self.arrays[target_name], self.arrays[other_name] = self.arrays[other_name], self.arrays[target_name]
                    steps.append((self.get_arrays_snapshot(), f"Оголошено масив: {target_name}[{len(self.arrays[target_name])}]", self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair, self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None))
            return

        if ".push_back" in s or ".emplace_back" in s:
            val_expr = s[s.find("(")+1:s.rfind(")")]
            val = self.parse_num(self.eval_expression(val_expr))
            arr.append(val)
            self.current_size = len(arr)
            cap = self.vector_capacities.get(target_name, len(arr))
            if len(arr) > cap:
                cap = 1 if cap == 0 else cap * 2
                while len(arr) > cap:
                    cap *= 2
            self.vector_capacities[target_name] = cap
            self.current_capacity = cap
            steps.append((
                self.get_arrays_snapshot(),
                f"{target_name}.push_back({val}) (розмір: {self.current_size}, місткість: {self.current_capacity})",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, [len(arr)-1],
                True, self.current_capacity, self.current_size, None, None, None, None
            ))
            return

        if ".pop_back" in s and arr:
            popped = arr.pop()
            self.current_size = len(arr)
            cap = self.vector_capacities.get(target_name, len(arr))
            self.current_capacity = cap
            steps.append((
                self.get_arrays_snapshot(),
                f"{target_name}.pop_back() (вилучено {popped}, новий розмір: {self.current_size})",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                True, self.current_capacity, self.current_size, None, None, None, None
            ))
            return

        if ".clear" in s:
            arr.clear()
            self.current_size = 0
            cap = self.vector_capacities.get(target_name, 0)
            self.current_capacity = cap
            steps.append((
                self.get_arrays_snapshot(),
                f"{target_name}.clear() (розмір: 0, місткість: {self.current_capacity})",
                self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, None,
                True, self.current_capacity, self.current_size, None, None, None, None
            ))
            return

        if "=" in s:
            if isinstance(arr, list) and len(arr) > 0 and isinstance(arr[0], list):
                return
            lhs, rhs = s.split("=", 1)
            b_l = lhs.find("[")
            b_r = lhs.rfind("]")
            idx = 0
            if b_l != -1 and b_r != -1:
                idx = self.eval_int(lhs[b_l+1:b_r])
            elif ".at(" in lhs:
                b_l = lhs.find(".at(")
                b_r = lhs.find(")", b_l)
                idx = self.eval_int(lhs[b_l+4:b_r])
            
            val = self.parse_num(self.eval_expression(rhs))

            if 0 <= idx < len(arr):
                old = arr[idx]
                arr[idx] = val

                is_shift_step = bool(re.search(r"\[\s*\w+\s*\+\s*1\s*\]|\.at\s*\(\s*\w+\s*\+\s*1\s*\)", rhs))
                is_shift_end = ("temp" in rhs.lower() or rhs.strip() == "") and (idx == len(arr) - 1) and not getattr(self, "is_sorting_context", False) and not (self.active_pair and len(self.active_pair) == 2 and self.active_pair[1] == idx)

                if is_shift_end:
                    steps.append((self.get_arrays_snapshot(), 
                        f"Циклічний зсув: {target_name}[{idx}] = temp ({val}). Зсув ліворуч завершено!", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, None, [idx],
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    self.temp_val = None
                    self.active_pair = None
                elif is_shift_step:
                    pair = [idx, min(idx + 1, len(arr) - 1)]
                    shift_label = f"Зсув елемента праворуч: {target_name}[{idx}] = {val}" if "j" in lhs else f"Зсув елемента: {target_name}[{idx}] = {val}"
                    cur_t = None if self.is_in_loop_or_sorting() else self.temp_val
                    steps.append((self.get_arrays_snapshot(), 
                        shift_label, 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_t, pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                elif "temp" in rhs.lower():
                    cur_t = None if self.is_in_loop_or_sorting() else self.temp_val
                    desc_s = f"Обмін / Сортування: {target_name}[{idx}] = temp ({val}). Завершено!" if not self.is_in_loop_or_sorting() else f"Обмін: {target_name}[{idx}] = {val} (завершено)"
                    steps.append((self.get_arrays_snapshot(), 
                        desc_s, 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_t, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                    self.temp_val = None
                    self.active_pair = None
                elif ("[" in rhs or ".at(" in rhs) and self.temp_val is not None:
                    cur_t = None if self.is_in_loop_or_sorting() else self.temp_val
                    steps.append((self.get_arrays_snapshot(), 
                        f"Обмін / Сортування: переміщення {target_name}[{idx}] = {val}", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, cur_t, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
                else:
                    steps.append((
                        self.get_arrays_snapshot(), 
                        f"{target_name}[{idx}] = {val} (було {old})", 
                        self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                        self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                    ))
            elif idx == len(arr) and len(arr) < 25:
                arr.append(val)
                self.current_size = len(arr)
                steps.append((
                    self.get_arrays_snapshot(), 
                    f"Додано: {target_name}[{idx}] = {val}", 
                    self.has_sum_avg, self.condition_count, list(self.max_indices), self.current_max_val, self.temp_val, self.active_pair,
                    self.has_capacity_size, self.current_capacity, self.current_size, None, None, None, None
                ))
            return


class CodeVisualizer(QWidget):
    """Головний двопанельний віджет візуалізатора з прив'язкою затримки анімацій до швидкості відтворення."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Покрокова візуалізація масивів C++")

        main_layout = QHBoxLayout()
        self.setLayout(main_layout)

        left_layout = QVBoxLayout()
        main_layout.addLayout(left_layout, 1)
        self.timer = QTimer()
        self.timer.timeout.connect(self.process_next_step)
        self.steps_queue = []
        self.current_step = 0
        self.engine = CppUniversalEngine()

        self.code_edit = QTextEdit()
        self.code_edit.setFont(QFont("Consolas", 12))
        left_layout.addWidget(self.code_edit)

        button_layout = QVBoxLayout()
        main_layout.addLayout(button_layout)
        
        self.run_button = QPushButton("▶")
        self.run_button.setFixedSize(42, 42)
        self.run_button.setFont(QFont("Arial", 14, QFont.Bold))
        self.run_button.clicked.connect(self.run_visualization)
        button_layout.addWidget(self.run_button)

        self.stop_button = QPushButton("⏹")
        self.stop_button.setFixedSize(42, 42)
        self.stop_button.setFont(QFont("Arial", 14, QFont.Bold))
        self.stop_button.setToolTip("Скинути стан")
        self.stop_button.clicked.connect(self.reset_visualizer)
        button_layout.addWidget(self.stop_button)

        button_layout.addStretch()

        self.anim_widget = AdaptiveAnimationWidget(self)
        main_layout.addWidget(self.anim_widget, 1)

        self.code_edit.textChanged.connect(self.on_code_text_changed)

    def on_code_text_changed(self):
        if not self.code_edit.toPlainText().strip():
            self.reset_visualizer()

    def reset_visualizer(self):
        self.timer.stop()
        self.anim_widget.reset()
        self.steps_queue = []
        self.current_step = 0

    def run_visualization(self):
        code_text = self.code_edit.toPlainText().strip()
        if not code_text:
            self.reset_visualizer()
            return

        self.timer.stop()
        self.anim_widget.reset()
        self.current_step = 0

        self.steps_queue = self.engine.run(code_text)

        if not self.steps_queue:
            return

        self.anim_widget.set_animation_speed(400)
        self.timer.start(400)

    def process_next_step(self):
        if self.current_step >= len(self.steps_queue):
            self.timer.stop()
            return

        if self.current_step < len(self.steps_queue):
            step_data = self.steps_queue[self.current_step]
            if isinstance(step_data, dict):
                arr_state = step_data.get('arrays', {})
                desc = step_data.get('desc', '')
                show_sum_avg = step_data.get('show_sum_avg', True)
                cnt_metric = step_data.get('cnt_metric')
                max_indices = step_data.get('max_indices')
                max_val = step_data.get('max_val')
                temp_val = step_data.get('temp_val') if getattr(self.engine, 'has_temp_in_code', False) else None
                pair_indices = step_data.get('pair')
                show_capacity_size = step_data.get('show_capacity_size', False)
                cap_metric = step_data.get('cap_metric')
                sz_metric = step_data.get('sz_metric')
                search_idx = step_data.get('search_idx')
                found_idx = step_data.get('found_idx')
                bin_range = step_data.get('bin_range')
                bin_mid = step_data.get('bin_mid')
                pivot_idx = step_data.get('pivot_idx')
                min_val = step_data.get('min_val')
                min_indices = step_data.get('min_indices')
                extra_vars = step_data.get('extra_vars')
                precision = step_data.get('precision', 2)
            else:
                arr_state = step_data[0] if len(step_data) > 0 else {}
                desc = step_data[1] if len(step_data) > 1 else ""
                show_sum_avg = step_data[2] if len(step_data) > 2 else False
                cnt_metric = step_data[3] if len(step_data) > 3 else None
                max_indices = step_data[4] if len(step_data) > 4 else None
                max_val = step_data[5] if len(step_data) > 5 else None
                temp_val = (step_data[6] if len(step_data) > 6 else None) if getattr(self.engine, 'has_temp_in_code', False) else None
                pair_indices = step_data[7] if len(step_data) > 7 else None
                show_capacity_size = step_data[8] if len(step_data) > 8 else False
                cap_metric = step_data[9] if len(step_data) > 9 else None
                sz_metric = step_data[10] if len(step_data) > 10 else None
                search_idx = step_data[11] if len(step_data) > 11 else None
                found_idx = step_data[12] if len(step_data) > 12 else None
                bin_range = step_data[13] if len(step_data) > 13 else None
                bin_mid = step_data[14] if len(step_data) > 14 else None
                pivot_idx = step_data[15] if len(step_data) > 15 else None
                min_val = step_data[16] if len(step_data) > 16 else None
                min_indices = step_data[17] if len(step_data) > 17 else None
                extra_vars = step_data[18] if len(step_data) > 18 else None
                precision = step_data[19] if len(step_data) > 19 else 2
                step_has_sum = step_data[20] if len(step_data) > 20 else getattr(self.engine, 'has_sum', False)
                step_has_avg = step_data[21] if len(step_data) > 21 else getattr(self.engine, 'has_avg', False)

            active_row = step_data[22] if len(step_data) > 22 else None
            self.anim_widget.update_variables(
                arr_state, 
                step_description=desc, 
                show_sum_avg=show_sum_avg, 
                count_metric=cnt_metric,
                max_indices=max_indices,
                current_max_val=max_val,
                temp_val=temp_val,
                pair_indices=pair_indices,
                show_capacity_size=show_capacity_size,
                capacity_metric=cap_metric,
                size_metric=sz_metric,
                search_index=search_idx,
                found_index=found_idx,
                binary_range=bin_range,
                binary_mid=bin_mid,
                pivot_index=pivot_idx,
                current_min_val=min_val,
                min_indices=min_indices,
                extra_vars=extra_vars,
                precision=precision,
                has_sum=step_has_sum,
                has_avg=step_has_avg,
                active_row=active_row
            )
            self.current_step += 1


if __name__ == "__main__":
    app = QApplication.instance() or QApplication(sys.argv)
    window = CodeVisualizer()
    window.resize(1100, 650)
    window.show()
    window.raise_()
    window.activateWindow()
    if not hasattr(sys, 'ps1'):
        sys.exit(app.exec_())
