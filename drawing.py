import subprocess
import os
import shutil
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties, fontManager

import numpy as np
from ._clipping import clip_curves
from ._labels import LabelAxes, velocity_label
from .global_drawing import GLOBAL_DRAWING


def _stix_math_font():
    # Prefer TrueType outlines for Matplotlib's Type 42 PDF embedding.
    for face in fontManager.ttflist:
        if face.name == "STIX Two Math" and face.fname.lower().endswith(".ttf"):
            return FontProperties(fname=face.fname).get_fontconfig_pattern()
    return "STIX Two Math"


class Drawing:
    def __init__(self):
        self.last_point = None
        self.config = {'font': 'stix',
                       'fontsize': 34,
                       'lw': 3.2,
                       'process_lw': 2.5,
                       'dot_size': None,  # 8 for process endpoints, 6 for State
                       'dots_all': False,
                       'arrows_all': False,
                       'aspect': 1,
                       'xlim': [0, 11.2],
                       'ylim': [0, 11.2],
                       'xname': '',
                       'yname': '',
                       'yname_y': None,
                       'xname_x': None,
                       'xname_ofst': None,
                       'yname_ofst': None,
                       'xaxis': True,   # draw the horizontal axis
                       'yaxis': True,   # draw the vertical axis
                       'zero': True,
                       'zero_x': 0,
                       'zero_ofst': None,
                       'axes_arrow_scale': 0.75,     # Scale axes arrows by a factor
                       'arrow_size': 27,          # Default arrows size for processes
                       'tick_width': None,
                       'tick_length': None,
                       'center_x': None,
                       'center_y': None,
                       'center': None,
                       'y_gap': None,
                       'y_gap_size': 0.05,
                       }
        self.grid_config = {}  # Initialization of grid_config as an empty dictionary.
        self._axes_drawn = False
        self.fig = None
        self.ax = None

    def __enter__(self):
        GLOBAL_DRAWING.set(self)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if GLOBAL_DRAWING.drawing is self:
                GLOBAL_DRAWING.release_drawing(render=exc_type is None)
        finally:
            if self.fig is not None:
                plt.close(self.fig)

    def __iadd__(self, process):
        self.add_process(process)
        return self

    def update_rcParams(self):
        tick_length = self.config['tick_length'] if self.config['tick_length'] is not None else 6.5
        tick_width = self.config['tick_width'] if self.config['tick_width'] is not None else 2
        plt.rcParams.update({
            "font.size": self.config['fontsize'],
            "xtick.major.size": tick_length,
            "ytick.major.size": tick_length,
            "xtick.major.width": tick_width,
            "ytick.major.width": tick_width,
        })
        if 'stix' in self.config.get('font', ''):
            plt.rcParams.update({
                "text.usetex": False,
                "mathtext.fontset": "custom",
                "mathtext.it": "STIX Two Text:italic",
                "mathtext.rm": _stix_math_font(),
                "mathtext.sf": "STIX Two Text",
                "font.sans-serif": "STIX Two Text",
            })
        else:
            plt.rcParams.update({
                "text.usetex": True,
                "font.family": "serif",
                "text.latex.preamble": "\n".join([
                    r"\usepackage[T2A]{fontenc}",
                    r"\usepackage[utf8]{inputenc}",
                    r"\usepackage[russian]{babel}",
                    r"\IfFileExists{ls1stix2.fd}{"
                    r"\DeclareFontEncoding{LS1}{}{}"
                    r"\DeclareFontSubstitution{LS1}{stix2}{m}{n}"
                    r"\DeclareSymbolFont{plotnikstix}{LS1}{stix2}{m}{it}"
                    r'\DeclareMathSymbol{\plotnikvelocity}{\mathord}{plotnikstix}{"76}'
                    r"}{\newcommand{\plotnikvelocity}{\mathnormal{v}}}",
                    r"\DeclareUnicodeCharacter{1D463}{\ensuremath{\plotnikvelocity}}",
                ])
            })

        # Create figure and axes
        self.fig, self.ax = plt.subplots(subplot_kw={'axes_class': LabelAxes})
        self._axes_drawn = False

        # Hide standard spines of a figure
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['bottom'].set_visible(False)
        self.ax.spines['left'].set_visible(False)
        # Set zero at bottom left
        self.ax.spines['bottom'].set_position('zero')
        self.ax.spines['left'].set_position('zero')

        self.ax.set_xticks(self.config.get('xticks', []))
        self.ax.set_yticks(self.config.get('yticks', []))
        
    def set_config(self, **kwargs):
        self.config.update(kwargs)
        self.update_rcParams()

    def add_process(self, process):
        if GLOBAL_DRAWING.drawing is self and process in GLOBAL_DRAWING.processes:
            GLOBAL_DRAWING.release_processes(through=process)
        else:
            self._plot_process(process)

    def _plot_process(self, process):
        if self.ax is None:
            raise Exception("Axes not initialized.") 
        process.config = self.config  # Set config for the process
        if process.start is None and self.last_point is not None:
            # Use last point from the previous process
            # as an initial point for this process
            process.at(*self.last_point)

        # Plot the process
        process.plot(self.ax, self.config)

        for index, axis in enumerate('xy'):
            ticks = {}
            for name, label in process.tick_labels[axis].items():
                point = getattr(process, name)
                if point is not None:
                    ticks[point[index]] = label
            if ticks:
                self._add_ticks(axis, ticks, ticks.values())
        
        # Add aditional lines (tox, toy, tozero)
        for line_type, line_part, color, ls, lw in process.extra_lines:
            start_x, start_y = process.start if process.start else (None, None)
            end_x, end_y = process.end if process.end else (None, None)

            if line_type == 'x':
                if line_part in ['both', 'start'] and start_x is not None:
                    self.ax.plot([start_x, start_x], [start_y, 0], color=color, linestyle=ls, linewidth=lw)
                if line_part in ['both', 'end'] and end_x is not None:
                    self.ax.plot([end_x, end_x], [end_y, 0], color=color, linestyle=ls, linewidth=lw)
            # Similarly for 'y'
            elif line_type == 'y':
                if line_part in ['both', 'start'] and start_y is not None:
                    self.ax.plot([start_x, 0], [start_y, start_y], color=color, linestyle=ls, linewidth=lw)
                if line_part in ['both', 'end'] and end_y is not None:
                    self.ax.plot([end_x, 0], [end_y, end_y], color=color, linestyle=ls, linewidth=lw)
            # Similarly for 'zero'
            elif line_type == 'zero':
                if line_part in ['both', 'start'] and start_x is not None and start_y is not None:
                    self.ax.plot([0, start_x], [0, start_y], color=color, linestyle=ls, linewidth=lw)
                if line_part in ['both', 'end'] and end_x is not None and end_y is not None:
                    self.ax.plot([0, end_x], [0, end_y], color=color, linestyle=ls, linewidth=lw)

        # Update the last point so the next process can use it as its starting point.
        if process.end is not None:
            self.last_point = process.end 

    def grid(self, step=None, step_x=None, step_y=None, ls='-', color='#777777',
             lw=0.9, zorder=-9, Nx=None, Ny=None, x_start=None, x_end=None,
             y_start=None, y_end=None, *, square=False):
        # Ignore step_x и step_y, if 'step' is set
        if step is not None:
            if step_x is not None or step_y is not None:
                print("Warning: 'step_x' and 'step_y' are ignored because 'step' is set.")
            step_x = step_y = step

        # Default grid configuration (step_x, step_y, y_end, x_end, Nx, Ny)
        default_step = 1
        if step_x is None:
            step_x = default_step
        if step_y is None:
            step_y = default_step
        if step_x <= 0 or step_y <= 0:
            raise ValueError("Grid steps must be positive.")
        if square:
            self.config['aspect'] = step_x / step_y
        if Nx is not None:
            self.grid_config['Nx'] = Nx
        if Ny is not None:
            self.grid_config['Ny'] = Ny
        if x_start is not None:
            self.grid_config['x_start'] = x_start
        if x_end is not None:
            self.grid_config['x_end'] = x_end
        if y_start is not None:
            self.grid_config['y_start'] = y_start
        if y_end is not None:
            self.grid_config['y_end'] = y_end
        if step is not None:
            self.grid_config['step_x'] = self.grid_config['step_y'] = step
        if step_x is not None:
            self.grid_config['step_x'] = step_x
        if step_y is not None:
            self.grid_config['step_y'] = step_y

        self.grid_config.update({'ls': ls, 'color': color, 'lw': lw, 'zorder': zorder})
        self.config['grid'] = True

    # Draw a grid
    def _add_grid(self):
        xlim = self.config.get('xlim', self.ax.get_xlim())
        ylim = self.config.get('ylim', self.ax.get_ylim())

        grid_config = self.grid_config
        Nx = grid_config.get('Nx', int((xlim[1] - xlim[0]) // grid_config.get('step_x', 5)) - 1)
        Ny = grid_config.get('Ny', int((ylim[1] - ylim[0]) // grid_config.get('step_y', 5)))

        # Calculate range and step for a grid
        x_step = grid_config['step_x']
        y_step = grid_config['step_y']

        x_start = grid_config.get('x_start', max(xlim[0], 0 - (Nx // 2) * x_step) )
        x_end = grid_config.get('x_end', min(xlim[1], x_start + Nx * x_step) )
        if ylim[0] >= 0:
            y_start = grid_config.get('y_start', y_step * (ylim[0] // y_step) )
        else:
            y_start = grid_config.get('y_start', y_step * (ylim[0] // y_step+1) )
        y_end = grid_config.get('y_end', min(ylim[1], y_start + Ny * y_step) )

        # Draw vertical lines
        for x in np.arange(x_start, x_end + grid_config['step_x'], grid_config['step_x']):
            if x != 0 and xlim[0] <= x <= min(xlim[1], x_end):  # Учитываем x_end и игнорируем линию, совпадающую с осью Y
                self.ax.plot([x, x], [y_start, y_end], linestyle=grid_config['ls'], 
                             color=grid_config['color'], linewidth=grid_config['lw'], 
                             zorder=grid_config['zorder'], clip_on=False)

        # Draw horizontal lines
        for y in np.arange(y_start, y_end + y_step, y_step):
            if y != 0 and ylim[0] <= y <= min(ylim[1], y_end):  # Учитываем y_end и игнорируем линию, совпадающую с осью X
                self.ax.plot([x_start, x_end], [y, y], linestyle=grid_config['ls'], 
                             color=grid_config['color'], linewidth=grid_config['lw'], 
                             zorder=grid_config['zorder'], clip_on=False)

    def _add_ticks(self, axis, positions, names=None, *, direction=None, bbox=None):
        """Merge with the existing Matplotlib ticks without duplicating shared endpoints."""
        current = self.ax.xaxis if axis == 'x' else self.ax.yaxis
        set_ticks = self.ax.set_xticks if axis == 'x' else self.ax.set_yticks
        positions = list(positions)
        if names is None:
            names = [None] * len(positions)
        if len(names) != len(positions):
            raise ValueError("Provide one label per tick position.")
        existing = current.get_majorticklocs()
        labels = dict(zip(existing, current.get_major_formatter().format_ticks(existing)))
        for value, name in zip(positions, names):
            labels[value] = name if name is not None else f'${str(value).replace(".", "{,}")}$'
        ticks = set_ticks(list(labels), list(labels.values()))
        if direction in ('in', 'out', 'inout'):
            self.ax.tick_params(axis=axis, direction=direction)
        if bbox is not None:
            # Matplotlib draws each axis as a unit. Keep label backgrounds
            # above ordinary plot lines, as for standalone ax.text labels.
            current.set_zorder(max(current.get_zorder(), 3))
        for pos, tick in zip(labels, ticks):
            if pos in positions:
                if direction == 0:
                    tick.tick1line.set_markersize(0)
                if bbox is not None:
                    tick.label1.set_bbox(bbox)

    def add_xticks(self, xticks, names=None, bg=False, bgcolor='white', bgsize=None, direction='out'):
        bbox = None
        if bg:
            pad = 0.1 if bgsize is None else bgsize
            bbox = dict(boxstyle=f'round,pad={pad}', facecolor=bgcolor, edgecolor='none')
        self._add_ticks('x', xticks, names, direction=direction, bbox=bbox)

    def add_yticks(self, yticks, names=None, direction='out'):
        self._add_ticks('y', yticks, names, direction=direction)

    @staticmethod
    def _ink_top(text, fontsize):
        """Height of the actual glyphs above the baseline, in points.

        va='top' aligns the layout box, which leaves the font's ascent as an extra
        gap above short glyphs ('t' sinks, 'F' does not). Measuring the ink makes the
        visual gap the same for any label."""
        try:
            tp = TextPath((0, 0), velocity_label(text), size=fontsize,
                          prop=FontProperties(), usetex=False)
            ext = tp.get_extents()
            if ext.height > 0:
                return ext.y1
        except Exception:
            pass
        return fontsize * 0.7   # cap-height fallback

    def _prepare_figure(self):
        """Finish a drawing for display or export without duplicating its axes."""
        if GLOBAL_DRAWING.drawing is self:
            GLOBAL_DRAWING.release_processes()
        if not self._axes_drawn:
            self._draw_axes()
            self._axes_drawn = True
        # New curves may have been added since the previous show or save.
        clip_curves(self.ax, self.config['xlim'], self.config['ylim'])

    def _draw_axes(self):
        xlen = self.config['xlim'][1] - self.config['xlim'][0]
        ylen = self.config['ylim'][1] - self.config['ylim'][0]
        lw = self.config['lw']*0.8

        xlim, ylim = self.config['xlim'], self.config['ylim']
        self.ax.set_xlim(xlim)
        self.ax.set_ylim(ylim)
        self.ax.set_aspect(self.config['aspect'])

        axes_arrow_scale = self.config.get('axes_arrow_scale', 0.75)
        # mutation_scale in pts keeps arrowhead physically consistent across all xlim/aspect values.
        # ax.annotate places the tip exactly at xy; FancyArrowPatch+mutation_aspect misplaces it.
        arrow_ms = self.config['fontsize'] / 2 * axes_arrow_scale
        ap_kw = dict(lw=lw, color='k', mutation_scale=arrow_ms, shrinkA=0, shrinkB=0)
        arrowstyle_axes = "-|>,head_length=1,head_width=0.4"

        # Convert arrowhead length (arrow_ms pts) to data units so the arrowhead
        # base sits exactly at xlim[1]/ylim[1] and the tip extends beyond.
        self.ax.apply_aspect()  # finalise axes box after set_aspect
        _tr = self.ax.transData
        _pxpt = self.fig.dpi / 72  # pixels per point
        _ox, _oy = _tr.transform((xlim[0], ylim[0]))
        _ex, _ey = _tr.transform((xlim[1], ylim[1]))
        _ax_px_w = abs(_ex - _ox)
        _ax_px_h = abs(_ey - _oy)
        head_data_x = arrow_ms * _pxpt * xlen / _ax_px_w if _ax_px_w else 0
        head_data_y = arrow_ms * _pxpt * ylen / _ax_px_h if _ax_px_h else 0

        # Consistent y-position for xtick labels and xname:
        # tick_length (pts) + tick_pad + cap_height below x-axis, same formula for both.
        _tick_len_pts = self.config['tick_length'] if self.config['tick_length'] is not None else 6.5
        _xtick_pts = _tick_len_pts + plt.rcParams.get('xtick.major.pad', 3.5) + self.config['fontsize'] * 0.7
        _x0d = _tr.transform((0, 0))
        _xtick_y = _tr.inverted().transform((_x0d[0], _x0d[1] - _xtick_pts * _pxpt))[1]
        # top edge position for a label hugging the x axis: same gap as ytick labels use
        _xname_pts = _tick_len_pts + plt.rcParams.get('xtick.major.pad', 3.5)

        # Does the x axis carry any tick labels? With the default ScalarFormatter the
        # texts appear only at draw time, so tick positions are the best signal; when
        # labels were set explicitly (including empty strings) they are authoritative.
        _xfmt = self.ax.xaxis.get_major_formatter()
        if isinstance(_xfmt, ScalarFormatter):
            # labels are generated at draw time, so tick positions are what we can check
            _has_xtick_labels = bool(len(self.ax.get_xticks()))
        else:
            # labels were set explicitly (possibly to empty strings)
            _has_xtick_labels = any(t.get_text().strip() for t in self.ax.get_xticklabels())

        # Shared baseline for everything written under the x axis when there is no row
        # of tick labels to join: the gap from the axis is measured on the tallest ink
        # in that row (usually the '0'), and the x name sits on the same baseline, so a
        # descender like 'p' hangs below it instead of dragging the whole row down.
        _row_ink = 0.0
        if self.config['xname']:
            _row_ink = self._ink_top(self.config['xname'], self.config['fontsize'])
        if self.config.get('zero', True):
            _row_ink = max(_row_ink, self._ink_top('$0$', self.config['fontsize']))
        _row_y = _tr.inverted().transform(
            (_x0d[0], _x0d[1] - (_xname_pts + _row_ink) * _pxpt))[1]

        # Consistent x-position for ytick labels and yname (display-space formula).
        _ytick_pts = _tick_len_pts + plt.rcParams.get('ytick.major.pad', 3.5)
        _y0d = _tr.transform((0, 0))
        _ytick_x = _tr.inverted().transform((_y0d[0] - _ytick_pts * _pxpt, _y0d[1]))[0]

        # X axis
        draw_xaxis = self.config.get('xaxis', True)
        x_gap = self.config.get('x_gap', None)
        x_gap_size = self.config.get('x_gap_size', 0.05) * xlen
        x_gap_margin = x_gap_size * 0.5

        if not draw_xaxis:
            pass
        elif x_gap is not None:
            self.ax.plot([xlim[0], x_gap - x_gap_size / 2 - x_gap_margin], [0, 0],
                         'k-', lw=lw, clip_on=False, zorder=5)
            self.ax.annotate('',
                xy=(xlim[1] + head_data_x, 0),
                xytext=(x_gap + x_gap_size / 2 + x_gap_margin, 0),
                xycoords='data', textcoords='data',
                arrowprops=dict(arrowstyle=arrowstyle_axes, **ap_kw),
                annotation_clip=False)
            dot_size = lw * 1.2
            self.ax.plot(x_gap - x_gap_size / 2, 0, 'ko', markersize=dot_size, clip_on=False)
            self.ax.plot(x_gap, 0, 'ko', markersize=dot_size, clip_on=False)
            self.ax.plot(x_gap + x_gap_size / 2, 0, 'ko', markersize=dot_size, clip_on=False)
            self.ax.plot(x_gap - x_gap_size / 2 - x_gap_margin, 0, 'w|', markersize=dot_size * 1.5, clip_on=False, linewidth=lw)
            self.ax.plot(x_gap + x_gap_size / 2 + x_gap_margin, 0, 'w|', markersize=dot_size * 1.5, clip_on=False, linewidth=lw)
        else:
            self.ax.annotate('',
                xy=(xlim[1] + head_data_x, 0), xytext=(xlim[0], 0),
                xycoords='data', textcoords='data',
                arrowprops=dict(arrowstyle=arrowstyle_axes, **ap_kw),
                annotation_clip=False)

        # Y axis
        draw_yaxis = self.config.get('yaxis', True)
        y_gap = self.config['y_gap']
        y_gap_size = self.config['y_gap_size'] * ylen
        gap_margin = y_gap_size * 0.5

        if not draw_yaxis:
            pass
        elif y_gap is not None:
            self.ax.plot([0, 0], [ylim[0], y_gap - y_gap_size / 2 - gap_margin],
                         'k-', lw=lw, clip_on=False, zorder=5)
            self.ax.annotate('',
                xy=(0, ylim[1] + head_data_y),
                xytext=(0, y_gap + y_gap_size / 2 + gap_margin),
                xycoords='data', textcoords='data',
                arrowprops=dict(arrowstyle=arrowstyle_axes, **ap_kw),
                annotation_clip=False)
            dot_size = lw * 1.2
            self.ax.plot(0, y_gap - y_gap_size / 2, 'ko', markersize=dot_size, clip_on=False)
            self.ax.plot(0, y_gap, 'ko', markersize=dot_size, clip_on=False)
            self.ax.plot(0, y_gap + y_gap_size / 2, 'ko', markersize=dot_size, clip_on=False)
            self.ax.plot(0, y_gap - y_gap_size / 2 - gap_margin, 'w|', markersize=dot_size * 1.5, clip_on=False, linewidth=lw)
            self.ax.plot(0, y_gap + y_gap_size / 2 + gap_margin, 'w|', markersize=dot_size * 1.5, clip_on=False, linewidth=lw)
        else:
            self.ax.annotate('',
                xy=(0, ylim[1] + head_data_y), xytext=(0, ylim[0]),
                xycoords='data', textcoords='data',
                arrowprops=dict(arrowstyle=arrowstyle_axes, **ap_kw),
                annotation_clip=False)
       

        # Draw grid
        # Essential to do it before xname, yname, otherwise they may be shifted
        if self.config.get('grid', False):
            self._add_grid()

        # Align the top of yname and the right edge of xname with their arrow tips.
        # yname_y / xname_x override the arrow-tip anchor to a specific coordinate.
        # yname_ofst / xname_ofst allow fully manual placement via ax.text offset from arrow tip.
        if self.config['yname'] is not None:
            if self.config['yname_ofst'] is not None:
                yname_offset_x, yname_offset_y = self.config['yname_ofst']
                self.ax.text(-yname_offset_x, ylim[1] + head_data_y + yname_offset_y,
                             self.config['yname'], ha='right', va='top',
                             fontsize=self.config['fontsize'])
            else:
                if self.config['yname_y'] is not None:
                    y_pos, va = self.config['yname_y'], 'center'
                else:
                    # top of the glyphs level with the arrow tip. Anchoring by the
                    # baseline minus the measured ink height keeps that true for a
                    # low 'x' as well as for a tall 'F' (va='top' would sink both by
                    # the font ascent).
                    _tip = self.ax.transData.transform((0, ylim[1] + head_data_y))[1]
                    _ink = self._ink_top(self.config['yname'], self.config['fontsize'])
                    y_pos = _tr.inverted().transform((_x0d[0], _tip - _ink * _pxpt))[1]
                    va = 'baseline'
                self.ax.text(_ytick_x, y_pos,
                             self.config['yname'], ha='right', va=va,
                             fontsize=self.config['fontsize'])

        if self.config['xname'] is not None:
            if self.config['xname_ofst'] is not None:
                xname_offset_x, xname_offset_y = self.config['xname_ofst']
                self.ax.text(xlim[1] + head_data_x + xname_offset_x, -xname_offset_y,
                             self.config['xname'], ha='right', va='top',
                             fontsize=self.config['fontsize'])
            else:
                # default: the label ends where the arrow ends, mirroring the y name
                # whose top edge is level with its arrow tip
                x_pos = self.config['xname_x'] if self.config['xname_x'] is not None else xlim[1] + head_data_x
                ha = 'center' if self.config['xname_x'] is not None else 'right'
                if _has_xtick_labels:
                    # sit on the same baseline as the xtick labels
                    y_pos, va_x = _xtick_y, 'baseline'
                else:
                    # no tick-label row to join: sit on the shared baseline computed
                    # above, which keeps the same gap from the axis as yname has
                    y_pos, va_x = _row_y, 'baseline'
                self.ax.text(x_pos, y_pos,
                             self.config['xname'], ha=ha, va=va_x,
                             fontsize=self.config['fontsize'])


        # Add a zero at the origin if the 'zero' parameter is set to True. If
        # zero_ofst is set, then zero is added via ax.text(). Otherwise, it is
        # added as an x-axis label without a tick mark.
        # 'zero_x' shifts zero to the left.
        # Use zero=False in set_config to remove zero
        if self.config.get('zero', True):
            zero_ofst = self.config.get('zero_ofst', [0.3, 0.3])

            if self.config['zero_ofst'] is None and not _has_xtick_labels:
                # No matplotlib tick labels to join: draw the zero as text on the shared
                # baseline (the tick machinery anchors labels by the top of their box,
                # which would put the zero lower than the x name).
                self.ax.text(-self.config.get('zero_x', 0), _row_y, '$0$',
                             fontsize=self.config['fontsize'], ha='center', va='baseline')

            elif self.config['zero_ofst'] is None:
                current_xticks = self.ax.get_xticks()
                position = -self.config['zero_x']
                if 0 not in current_xticks and position not in current_xticks:
                    self._add_ticks('x', [position], ['$0$'], direction=0)

            else:
                # Use zero_ofst for positioning zero with ax.text()
                self.ax.text(-zero_ofst[0], -zero_ofst[1], '$0$',
                             fontsize=self.config['fontsize'], ha='right',
                             va='baseline')

    def show(self):
        self._prepare_figure()
        plt.show()

    def save(self, filename, crop=False, **kwargs):
        self._prepare_figure()
        for ax in self.fig.axes:
            ax.margins(x=0, y=0, tight=True)
            ax.set_facecolor("white")

        self.fig.patch.set_facecolor("white")

        options = dict(bbox_inches="tight", pad_inches=0, facecolor="white",
                       edgecolor="white", transparent=False)
        self.fig.savefig(filename, **{**options, **kwargs})

        # Trim whitespace using Inkscape if 'crop' is True (SVG only).
        # Removes paths named patch_1, patch_2 (they only add a whitespace margin)
        # and fits the canvas to the drawing.
        if crop:
            if not str(filename).lower().endswith('.svg'):
                print("Warning: crop=True works with SVG files only, skipped.")
                return
            filename = os.fspath(filename)
            inkscape = shutil.which('inkscape') or '/Applications/Inkscape.app/Contents/MacOS/inkscape'
            if not os.path.exists(inkscape) and shutil.which(inkscape) is None:
                print("Warning: crop=True requires Inkscape, skipped.")
                return
            # --batch-process closes Inkscape after the actions are done. Without it
            # Inkscape keeps running (there is no 'quit-inkscape' action outside the GUI)
            # and macOS then reports it as unexpectedly quit on the next launch.
            try:
                res = subprocess.run([
                    inkscape,
                    '--batch-process',
                    '--actions',
                    'select-by-id:patch_1,patch_2;delete;select-all:all;'
                    'fit-canvas-to-selection;export-filename:' + filename + ';export-do;',
                    filename,
                ], timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                if res.returncode != 0:
                    print("Warning: Inkscape crop failed, file saved uncropped.")
                    print(res.stderr.decode(errors='replace').strip())
            except subprocess.TimeoutExpired:
                print("Warning: Inkscape did not finish in time, file saved uncropped.")
