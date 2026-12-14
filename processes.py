from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path as _Path
import numpy as np
from .global_drawing import GLOBAL_DRAWING


class _ArrowHead:
    """A FancyArrowPatch style centred along the curve in display coordinates."""

    def __init__(self, pos=0.5, reverse=False, filled=True, head_length=0.6, head_width=0.2):
        if not 0 <= pos <= 1:
            raise ValueError("Arrow pos must be between 0 and 1.")
        self.pos = pos
        self.reverse = reverse
        self.filled = filled
        self.head_length = head_length
        self.head_width = head_width

    def __call__(self, path, mutation_size, linewidth, aspect_ratio=1):
        # Matplotlib supplies the transformed path at draw time, after applying
        # the aspect ratio. Repeated points have no direction of their own.
        steps = np.diff(path.vertices, axis=0)
        lengths = np.hypot(*steps.T)
        segments = np.flatnonzero(np.isfinite(lengths) & (lengths > 0))
        if not len(segments):
            return _Path(np.empty((0, 2))), False
        ends = np.cumsum(lengths[segments])
        distance = self.pos * ends[-1]
        i = np.searchsorted(ends, distance)
        segment = segments[i]
        unit = steps[segment] / lengths[segment]
        center = path.vertices[segment + 1] - (ends[i] - distance) * unit
        if self.reverse:
            unit = -unit
        along = unit * mutation_size * self.head_length / 2
        across = np.array([-unit[1], unit[0]]) * mutation_size * self.head_width
        corners = [center - along + across, center + along, center - along - across]
        if self.filled:
            corners.append(corners[0])
        return _Path(corners, closed=self.filled), self.filled


# Process() is a parent class for
# Linear(), Power(), Iso_t(), Adiabatic(), Bezier() subclasses.
class Process:
    def __init__(self):
        self.start = None
        self.end = None
        self.color = 'k'
        self.arrow_params = {}
        self.dots_params = {'start': None, 'end': None}
        self.linestyle = '-'
        self.zorder = 1
        self.linewidth = None  # inherit the drawing's process_lw
        self.clip_on = True   # a thick slanted line usually looks better cut at the axes
        self.extra_lines = [] # to store tox(), toy(), tozero() information
        self.tick_labels = {'x': {}, 'y': {}}
        self._add_to_global_drawing()

    def _add_to_global_drawing(self):
        try:
            self.start = GLOBAL_DRAWING.last_point()
            GLOBAL_DRAWING.store_process(self)
        except ValueError:
            pass

    def at(self, start_x, start_y):
        self.start = (start_x, start_y)
        return self

    def to(self, x_or_pair, y=None):
        if isinstance(x_or_pair, tuple) and y is None:
            x, y = x_or_pair
        else:
            x, y = x_or_pair, y
        self.end = (x, y)
        return self

    def arrow(self, size=None, pos=0.5, color='black', reverse=False,
              filled=True, zorder=3, head_length=0.6, head_width=0.2):
        self.arrow_params = dict(
            size=size, color=color, zorder=zorder,
            arrowstyle=_ArrowHead(pos, reverse, filled, head_length, head_width),
        )
        return self

    def _add_arrow(self, ax, config):
        params = self.arrow_params
        size = params.get('size')
        if size is None:
            size = config['arrow_size']
        if size:
            ax.add_patch(FancyArrowPatch(
                path=_Path(np.column_stack((self.x_values, self.y_values))),
                arrowstyle=params.get('arrowstyle') or _ArrowHead(),
                mutation_scale=size, color=params.get('color', 'black'),
                zorder=params.get('zorder', 3),
            ))

    def col(self, color):
        self.color = color
        return self

    def ls(self, linestyle):
        self.linestyle = linestyle
        return self

    def lw(self, linewidth):
        self.linewidth = linewidth
        return self

    def zord(self, zorder):
        self.zorder = zorder
        return self

    def clip(self, flag=True):
        # clip(False) lets the line stick out beyond xlim/ylim
        self.clip_on = flag
        return self
    
    def dot(self, pos='end', **kwargs):
        if pos in ('both', 'start'):
            self.dots_params['start'] = kwargs
        if pos in ('both', 'end'):
            self.dots_params['end'] = kwargs
        return self

    def _add_dots(self, ax, config, linewidth):
        automatic = (config['dots_all'] and linewidth
                     and all(params is None for params in self.dots_params.values()))
        default_size = 8 if config['dot_size'] is None else config['dot_size']
        for position, params in self.dots_params.items():
            if params is None and not automatic:
                continue
            params = params or {}
            point = getattr(self, position)
            if point and None not in point:
                # A dot centred on an axis should normally be fully visible.
                ax.plot(*point, marker=params.get('marker', 'o'),
                        markersize=params.get('size', default_size),
                        color=params.get('color', 'k'), zorder=params.get('zorder', 5),
                        clip_on=params.get('clip_on', False))

    def calculate_ofst(self, point=None):
        # Check that config is accessible
        if not hasattr(self, 'config') or not self.config:
            raise ValueError("Config not set for this process.")

        xlen = self.config['xlim'][1] - self.config['xlim'][0]
        ylen = self.config['ylim'][1] - self.config['ylim'][0]

        if self.config['center'] is not None:
            center_x, center_y = self.config['center']
        else:
            center_x, center_y = self.config['center_x'], self.config['center_y']
            if center_x is None:
                center_x = sum(self.config['xlim']) / 2
            if center_y is None:
                center_y = sum(self.config['ylim']) / 2
        
        # Calculate the offset depending on the point's position
        k = self.config['fontsize'] / 27
        dx = xlen * 0.05 * k if point and point[0] >= center_x else -xlen * 0.05 * k
        dy = ylen * 0.06 * k if point and point[1] >= center_y else -ylen * 0.07 * k

        return (dx, dy)

    def label(self, text1=None, text2=None, ofst=None, start_ofst=None, end_ofst=None, 
              end_dx=None, end_dy=None, start_dx=None, start_dy=None, dx=None, dy=None):
        # Set dx and dy if they are provided
        if dx is not None:
            start_dx = end_dx = dx
        if dy is not None:
            start_dy = end_dy = dy

        # Set start_ofst and end_ofst considering individual offsets
        if start_ofst is None and (start_dx is not None or start_dy is not None):
            start_ofst = (start_dx, start_dy)

        if end_ofst is None and (end_dx is not None or end_dy is not None):
            end_ofst = (end_dx, end_dy)

        # Set ofst if it is provided
        if ofst is not None:
            start_ofst = end_ofst = ofst

        # Setting labels for State or for the start and end points
        if isinstance(self, State):
            self.start_label = {'text': text1, 'ofst': start_ofst}
        else:
            if text2 is None:
                self.start_label = {'text': text1, 'ofst': start_ofst}
            else:
                self.start_label = {'text': text1, 'ofst': start_ofst}
                self.end_label = {'text': text2, 'ofst': end_ofst}
        return self



    def _add_labels(self, ax, config):
        def add_label(point, label_data, ax, config):
            if label_data['ofst'] is None:
                dx, dy = self.calculate_ofst(point)
            else:
                dx, dy = label_data['ofst']
                # If dx or dy are not provided, use default values
                if dx is None or dy is None:
                    default_dx, default_dy = self.calculate_ofst(point)
                    dx = dx if dx is not None else default_dx
                    dy = dy if dy is not None else default_dy

            ax.text(point[0] + dx, point[1] + dy, label_data['text'],
                    fontsize=config['fontsize'], ha='center', va='center')


        if hasattr(self, 'start_label') and self.start:
            add_label(self.start, self.start_label, ax, config)

        if hasattr(self, 'end_label') and self.end:
            add_label(self.end, self.end_label, ax, config)


    def smooth_to(self, x, y, *, tangent='horizontal'):
        """Continue this curve to (x, y), matching its tangent and line style."""
        curve = Bezier().connect(self, (x, y), tangent=tangent)
        curve.linewidth = self.linewidth
        curve.linestyle = self.linestyle
        curve.color = self.color
        curve.zorder = self.zorder
        curve.clip_on = self.clip_on
        return curve

    # Endpoint tangents are available even before the first show() or save().
    def tangent_at_end(self):
        return self._tangent(self.end)

    def tangent_at_start(self):
        return self._tangent(self.start)

    def _tangent(self, point):
        if hasattr(self, 'x_values') and len(self.x_values) > 1:
            i = 0 if point is self.start else -2
            return (self.x_values[i + 1] - self.x_values[i],
                    self.y_values[i + 1] - self.y_values[i])
        return None
        

    def tox(self, type='both', color='k', ls='--', lw=1.6):
        self.extra_lines.append(('x', type, color, ls, lw))
        return self

    def toy(self, type='both', color='k', ls='--', lw=1.6):
        self.extra_lines.append(('y', type, color, ls, lw))
        return self

    def tozero(self, type='both', color='k', ls='--', lw=1.6):
        self.extra_lines.append(('zero', type, color, ls, lw))
        return self

    def _set_ticks(self, axis, labels, which):
        if which == 'both':
            which = None
        if which not in (None, 'start', 'end'):
            raise ValueError("Use which='start' or which='end'.")
        ticks = self.tick_labels[axis]
        if len(labels) == 2:
            ticks['start'], ticks['end'] = labels
        elif len(labels) == 1:
            ticks[which or 'start'] = labels[0]
        elif not labels:
            # Resolve automatic labels at render time, when both points are known.
            positions = (which,) if which else ('start', 'end')
            for name in positions:
                ticks[name] = None
        else:
            raise ValueError("Provide at most two tick labels.")
        return self

    def xtick(self, *labels, which=None):
        return self._set_ticks('x', labels, which)

    def ytick(self, *labels, which=None):
        return self._set_ticks('y', labels, which)

    def plot(self, ax, config):
        if hasattr(self, 'x_values') and hasattr(self, 'y_values'):
            linewidth = config['process_lw'] if self.linewidth is None else self.linewidth
            ax.plot(self.x_values, self.y_values, color=self.color,
                    linestyle=self.linestyle, linewidth=linewidth,
                    zorder=self.zorder, clip_on=self.clip_on)
            if self.arrow_params or (config['arrows_all'] and linewidth):
                self._add_arrow(ax, config)
            self._add_dots(ax, config, linewidth)
        # Add labels
        self._add_labels(ax, config)

class State(Process):
    def __init__(self, drawing=None):
        super().__init__()  # Call the constructor of the parent class
        self.draw_dot = False  # Flag to control the drawing of the point
        self.type = 'state'
        self.dot_params = {'size': 6, 'color': 'black'}  # Default params for the point
        self.label_text = ''
        self.label_ofst = None
        if drawing:
            self.ax = drawing.ax
            self.config = drawing.config
        else:
            self.ax = None
            self.config = {}

    def at(self, x, y):
        self.start = (x, y)  # For State, there's only a start point (same as the end point)
        return self

    def dot(self, size=None, color='k', clip_on=False):
        self.dot_params = {'size': size, 'color': color, 'clip_on': clip_on}
        self.draw_dot = True
        return self

    def plot(self, ax, config):
        if self.start is None:
            raise ValueError("Start point not set for State.")

        x, y = self.start

        # Drawing the point
        if self.draw_dot:
            size = self.dot_params['size']
            if size is None:
                size = 6 if config['dot_size'] is None else config['dot_size']
            ax.plot(x, y, 'o', markersize=size,
                    color=self.dot_params['color'],
                    clip_on=self.dot_params.get('clip_on', False))

        ## If a label is provided, draw it
        self._add_labels(ax, config)
            
        return self

class Linear(Process):
    def __init__(self):
        super().__init__()
        self.type = 'linear'

    def _tangent(self, point):
        return np.subtract(self.end, self.start)

    def plot(self, ax, config):
        if self.start and self.end:
            V1, p1 = self.start
            V2, p2 = self.end
            self.x_values = np.linspace(V1, V2, 100)
            self.y_values = np.linspace(p1, p2, 100)
            super().plot(ax, config)

class Iso_t(Process):
    def __init__(self):
        super().__init__()
        self.type = 'iso_t'

    def _tangent(self, point):
        volume, pressure = point
        return volume, -pressure

    def plot(self, ax, config):
        #if self.start is None:
            #if self.drawing and self.drawing.last_point:
                #self.start = self.drawing.last_point
            #else:
                #raise ValueError("Start point must be set for 'Iso_t' process.")

        V1, p1 = self.start

        # If the end point is not defined, use parameters from the to() method
        if self.end is None:
            raise ValueError("End point must be set for 'Iso_t' process.")

        V2, p2 = self.end

        self.x_values = np.linspace(V1, V2, 100)
        self.y_values = p1 * V1 / self.x_values
        super().plot(ax, config)

    def to(self, end, end_type="pressure"):
        V1, p1 = self.start

        if end_type == "pressure":
            p2 = end
            V2 = p1 * V1 / p2
        elif end_type == "volume":
            V2 = end
            p2 = p1 * V1 / V2
        else:
            raise ValueError(f"Unknown end_type '{end_type}'")

        self.end = V2, p2
        return self

    def to_adiabat(self, through, *, gamma=5/3):
        """End this isotherm at the adiabat through a given (volume, pressure) point."""
        if self.start is None:
            raise ValueError("Set the isotherm's start with .at() or a previous curve.")
        if gamma == 1:
            raise ValueError("For gamma=1 the isotherm and adiabat have no unique intersection.")
        volume, pressure = through
        self.end = common_pv(volume, pressure, *self.start, gamma=gamma)
        return self

class Power(Process):
    def __init__(self, power=2, drawing=None):
        super().__init__()
        self.type = 'power'
        self.power = power

    def _coefficient(self):
        x1, y1 = self.start
        x2, y2 = self.end
        return (y2 - y1) / (x2**self.power - x1**self.power)

    def _tangent(self, point):
        x, _ = point
        if x == 0 and self.power < 1:
            return 0, 1
        return 1, self._coefficient() * self.power * x**(self.power - 1)

    def plot(self, ax, config):

        x1, y1 = self.start

        # If the end point is not defined, use parameters from the to() method
        if self.end is None:
            raise ValueError("End point must be set for 'Power' process.")

        x2, y2 = self.end

        # y = kx^n + b
        # Solving the system of equations to find k and b
        k = self._coefficient()
        b = y1 - k * x1**self.power
        self.x_values = np.linspace(x1, x2, 100)
        self.y_values = k * self.x_values**self.power + b

        super().plot(ax, config)

    def to(self, end, end_type='x'):
        x1, y1 = self.start

        if end_type == 'x':
            x2 = end
            y2 = y1 * (x2 / x1) ** self.power
        elif end_type == 'y':
            y2 = end
            x2 = (y2 / y1) ** (1 / self.power) * x1
        else:
            x2 = end
            y2 = end_type

        self.end = x2, y2

        return self

class Adiabatic(Process):
    def __init__(self, gamma=5/3):
        super().__init__()
        self.gamma = gamma
        self.type = 'adiabatic'

    def _tangent(self, point):
        volume, pressure = point
        return volume, -self.gamma * pressure

    def plot(self, ax, config):
        #if self.start is None:
            #if self.drawing and self.drawing.last_point:
                #self.start = self.drawing.last_point
            #else:
                #raise ValueError("Start point must be set for 'Adiabatic' process.")

        V1, p1 = self.start

        # If the end point is not defined, use parameters from the to() method
        if self.end is None:
            raise ValueError("End point must be set for 'Adiabatic' process.")

        V2, p2 = self.end

        self.x_values = np.linspace(V1, V2, 100)
        self.y_values = (p1 * V1 ** self.gamma) / self.x_values ** self.gamma
        super().plot(ax, config)

    def to(self, end, end_type="pressure"):
        V1, p1 = self.start

        if end_type == "pressure":
            p2 = end
            V2 = (p1 * V1 ** self.gamma / p2) ** (1 / self.gamma)
        elif end_type == "volume":
            V2 = end
            p2 = (p1 * V1 ** self.gamma) / V2 ** self.gamma
        else:
            raise ValueError(f"Unknown end_type '{end_type}'")

        self.end = V2, p2
        return self

class Bezier(Process):
    def __init__(self, x=0, y=0, x1=None, y1=None, x2=None, y2=None):
        super().__init__()
        self.type = 'bezier'
        self.x = x
        self.y = y
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        self.coordinates = []  # List to store the coordinates

    def connect(self, process1, process2, *, tangent=None):
        """Join two processes or continue a process to a point with a given tangent."""
        self.start = process1.end
        if self.start is None:
            raise ValueError("The first process needs an end point.")
        if isinstance(process2, Process):
            if tangent is not None:
                raise ValueError("The second process already defines the end tangent.")
            self.end = process2.start
            end_tangent = process2.tangent_at_start()
        else:
            x, y = process2
            self.end = (x, y)
            if tangent == 'horizontal':
                end_tangent = (1, 0)
            elif tangent == 'vertical':
                end_tangent = (0, 1)
            elif isinstance(tangent, (int, float)):
                end_tangent = (1, tangent)
            else:
                raise ValueError("Specify a 'horizontal' or 'vertical' tangent or a numeric slope.")

        self._set_controls(process1.tangent_at_end(), end_tangent)
        self._compute_xy()
        return self

    def _set_controls(self, start_tangent, end_tangent):
        # The control point of a quadratic Bezier is the intersection of its
        # two tangents. Use directions so vertical lines need no special case.
        if start_tangent is None or end_tangent is None:
            raise ValueError("Both endpoints need tangents.")
        directions = np.array([start_tangent, end_tangent], dtype=float)
        if directions.shape != (2, 2) or not np.isfinite(directions).all():
            raise ValueError("Both endpoints need finite tangents.")
        lengths = np.linalg.norm(directions, axis=1)
        if not lengths.all():
            raise ValueError("A zero-length process has no tangent.")
        u, v = directions / lengths[:, None]
        delta = np.subtract(self.end, self.start)
        if not np.any(delta):
            raise ValueError("A smooth continuation needs two distinct endpoints.")
        axis = 0 if delta[0] else 1
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) > 1e-12:
            distance = (delta[0] * v[1] - delta[1] * v[0]) / det
            control = self.start + distance * u
            fraction = (control[axis] - self.start[axis]) / delta[axis]
            if (0 <= fraction <= 1 and not np.array_equal(control, self.start)
                    and not np.array_equal(control, self.end)):
                self.x, self.y = control
                self.x1 = self.y1 = self.x2 = self.y2 = None
                return

        # Use a cubic when the tangents are parallel, intersect at an endpoint,
        # or would make the graph double back. Each handle spans at most a
        # third of the available range in either non-constant coordinate.
        def handle(direction):
            active = (direction != 0) & (delta != 0)
            if not active.any():
                return direction * np.linalg.norm(delta) / 3
            ratios = delta[active] / direction[active]
            return direction * np.copysign(min(abs(ratios)), ratios[0]) / 3

        self.x1, self.y1 = self.start + handle(u)
        self.x2, self.y2 = self.end - handle(v)

    def _tangent(self, point):
        if point is self.start:
            control = (self.x1, self.y1) if self.x1 is not None else (self.x, self.y)
            return np.subtract(control, self.start)
        control = (self.x2, self.y2) if self.x2 is not None else (self.x, self.y)
        return np.subtract(self.end, control)

    def _compute_xy(self):
        if not self.start or not self.end:
            return
        x1, y1 = self.start
        x2, y2 = self.end
        t = np.linspace(0, 1, 100)
        if self.x1 is not None and self.x2 is not None:
            self.x_values = (1-t)**3*x1 + 3*(1-t)**2*t*self.x1 + 3*(1-t)*t**2*self.x2 + t**3*x2
            self.y_values = (1-t)**3*y1 + 3*(1-t)**2*t*self.y1 + 3*(1-t)*t**2*self.y2 + t**3*y2
        else:
            self.x_values = (1-t)**2*x1 + 2*(1-t)*t*self.x + t**2*x2
            self.y_values = (1-t)**2*y1 + 2*(1-t)*t*self.y + t**2*y2

    def hide(self):
        self.linewidth = 0
        self._compute_xy()
        return self

    def plot(self, ax, config):
        if self.start and self.end:
            self._compute_xy()
            super().plot(ax, config)

    def get_point(self, n):
        if not hasattr(self, 'x_values'):
            self._compute_xy()
        self.coordinates = list(zip(self.x_values, self.y_values))
        if 0 <= n < len(self.coordinates):
            return self.coordinates[n][0], self.coordinates[n][1]
        else:
            raise IndexError("Index out of the range of Bezier curve points.")

    def get_coordinates(self):
        if not hasattr(self, 'x_values'):
            self._compute_xy()
        self.coordinates = list(zip(self.x_values, self.y_values))
        if self.coordinates:
            x_values, y_values = zip(*self.coordinates)
            return x_values, y_values
        else:
            return [], []


class Parabola(Process):
    def __init__(self):
        super().__init__()
        self.type = 'parabola'
        self.vertex_x = None
        self.vertex_y = None
        self.a = None
        self.b = None
        self.c = None

    def vertex(self, x0, y0):
        self.vertex_x = x0
        self.vertex_y = y0
        return self

    def _tangent(self, point):
        self.calculate_coefficients()
        return 1, 2 * self.a * point[0] + self.b

    def calculate_coefficients(self):
        # Убедитесь, что все точки заданы
        if self.vertex_x is None or self.vertex_y is None or self.start is None or self.end is None:
            raise ValueError("Vertex, start, and end points must be set for 'Parabola' process.")

        x0, y0 = self.vertex_x, self.vertex_y
        x1, y1 = self.start
        x2, y2 = self.end

        # Система уравнений для a, b, c, используя точку вершины и две другие точки
        A = np.array([[x1**2, x1, 1], [x2**2, x2, 1], [x0**2, x0, 1]])
        B = np.array([y1, y2, y0])
        self.a, self.b, self.c = np.linalg.solve(A, B)


    def plot(self, ax, config):
        self.calculate_coefficients()

        ## Ensure end_y_or_type is specified
        #if isinstance(self.end, tuple) and isinstance(self.end[1], str):
            #end_x, end_y_or_type = self.end
            #if end_y_or_type == 'x':
                #x2 = end_x
                #y2 = self.a * self.x2**2 + self.b * self.x2 + self.c
            #elif end_y_or_type == 'y':
                #y2 = end_y
                #x2 = (-self.b + np.sqrt(self.b**2-4*self.a*self.c)) / (2*self.a)
                ## x2=(-self.b - np.sqrt(self.b**2-4*self.a*self.c)) / (2*self.a)
            #self.end = (x2, y2)

        if self.start and self.end:
            x1, y1 = self.start
            x2, y2 = self.end
            self.x_values = np.linspace(x1, x2, 100)
            self.y_values = self.a * self.x_values**2 + self.b * self.x_values + self.c
            super().plot(ax, config)


#def end_x(process):
    #if process.type == 'power':
        #x1, y1 = process.start
        #_, y2 = process.end
        #return x1 * (y2 / y1)**0.5
#def end_y(process):
    #if process.type == 'power':
        #x1, y1 = process.start
        #x2, _ = process.end
        #return y1 * (x2 / x1)**2

# end_p, end_V are not needed:
# Use
# A1 = Adiabatic().to(v1,'volume')
# v1 = A1.end[0]
# p1 = A1.end[1]

#def end_v(process):
    #V1, p1 = process.start
    #if process.type == 'iso_t':
        #_, p2 = process.end
        #return V1 * p1 / p2
    #elif process.type == 'adiabatic':
        #_, p2 = process.end
        #return V1 * (p1 / p2) ** (1 / process.gamma)
    #return None
#def end_p(process):
    #V1, p1 = process.start
    #if process.type == 'iso_t':
        #V2, _ = process.end
        #return p1 * V1 / V2
    #elif process.type == 'adiabatic':
        #V2, _ = process.end
        #return (p1 * V1 ** process.gamma) / V2 ** process.gamma
    #return None

def common_pv(v1, p1, v3, p3, gamma=5/3):
    """Intersect the adiabat through (v1, p1) with the isotherm through (v3, p3)."""
    v2 = v1**(gamma/(gamma-1)) * (p1 / (p3 * v3))**(1/(gamma-1))
    p2 = p3*v3/v2
    return v2,p2

# Find intersection adiabatic and iso_t using process names
def common_QT(process1, process2, gamma=5/3):
    if process1.type == 'state':
        x1, y1 = process1.start
    else:
        x1, y1 = process1.end
    if process2.type == 'state':
        x2, y2 = process2.start
    else:
        x2, y2 = process2.end
    ### Calculate common x, y
    x = (y1*x1**gamma / (y2*x2))**(1/(gamma-1))
    y = y2*x2/x
    return x,y 

def interpolate_curve(x_values, y_values, num_points=100):
    """Sample a polyline evenly by distance in data coordinates."""
    steps = np.hypot(np.diff(x_values), np.diff(y_values))
    lengths = np.r_[0, np.cumsum(steps)]
    distance = np.linspace(0, lengths[-1], num_points)
    return np.interp(distance, lengths, x_values), np.interp(distance, lengths, y_values)
