# Plotnik

Plotnik helps you draw physics and maths graphs in a consistent textbook
style, with as little Python code and manual calculation as possible.

## 1. Draw a pressure–volume cycle

<img src="examples/cycle.svg" width="300" alt="Pressure versus volume. The gas expands from 1 to 2, returns to its initial volume at 3 and heats up at constant volume back to 1.">

```python
from plotnik import Adiabatic, Drawing, Iso_t, Linear

with Drawing() as d:
    d.set_config(xname='$V$', yname='$p$', arrows_all=True, dots_all=True)
    Adiabatic().at(3, 9).to(8, 'volume').label(1)
    Iso_t().to(3, 'volume').label(2)
    Linear().to(3, 9).label(3)
    d.show()
```

Each process takes one line. The gas starts at volume 3 and pressure 9,
expands adiabatically to volume 8, then returns to volume 3 at constant
temperature. Plotnik calculates the pressures at points 2 and 3. The
vertical line closes the cycle.

Try changing `.to(8, 'volume')` to `.to(6, 'volume')`. Both curves and the
vertical line adjust together.

## Getting started

Run these commands in the directory where you keep your graph scripts.
The last command opens [the cycle above](examples/cycle.py).

```sh
python3 -m pip install numpy matplotlib
git clone https://github.com/pozitron57/plotnik.git
python3 -m plotnik.examples.cycle
```

Save your own script next to the `plotnik` folder. To match the lettering in
the examples, install [STIX Two Text and STIX Two Math](#fonts).

### Make your own graph

1. Inside `with Drawing() as d:`, call [`d.set_config()`](#drawing-options)
   once to create the axes and choose their labels and limits.
2. Pick a [curve](#curves-and-points). Give its starting point with `.at(x, y)`
   and its destination with `.to(...)`. Each new curve starts where the previous
   one ends. Use `.at()` again to start elsewhere.
3. Add [labels and arrows](#process-options). Use `.label(1, 2)` to name both
   ends or `.label(1)` to name just the start. Set `arrows_all=True` and
   `dots_all=True` once for the whole drawing.
4. Use `d.show()` for a preview or `d.save('cycle.svg')` to
   [export the drawing](#export) directly.

The first example imports the four classes it uses. The examples below use
`import plotnik as pl`, so `Drawing()` becomes `pl.Drawing()` and `Linear()`
becomes `pl.Linear()`. With `import plotnik`, use the full name `plotnik.Drawing()`.

## Examples

- **Gas processes** · [Pressure–volume cycle](#1-draw-a-pressurevolume-cycle) · [Carnot cycle](#3-close-a-carnot-cycle) · [Two isobars and two adiabats](#6-join-two-isobars-with-adiabats) · [Tangent isotherm](#12-draw-an-isotherm-tangent-to-a-line)
- **Curves** · [Points on a Bézier curve](#4-mark-points-on-a-bézier-curve) · [Inverse square root](#5-fit-an-inverse-square-root-to-two-points) · [Smooth finish](#7-make-a-curve-level-off) · [One continuous stroke](#8-draw-two-segments-in-one-stroke)
- **Axes and labels** · [Graph paper](#2-draw-a-line-on-graph-paper) · [Symbolic ticks](#9-label-a-calculated-coordinate) · [Label positions](#10-move-labels-and-arrows) · [Square cells](#11-draw-a-square-grid-for-measured-data)

### 2. Draw a line on graph paper

Set the axis limits, join two points and add a unit grid with `d.grid()`.

<img src="examples/line.svg" width="380" alt="Line with an arrow from (3, 2) to (6, 4) on a square grid.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(xname='$V$', yname='$U$', xlim=(0, 8), ylim=(0, 6))
    pl.Linear().at(3, 2).to(6, 4).arrow().dot('both').label(1, 2)
    d.grid(y_end=5)
    d.show()
```

</details>

### 3. Close a Carnot cycle

Draw the hot isotherm from 1 to 2 and the adiabatic expansion from 2 to 3.
Starting at 3, `.to_adiabat(through=hot.start)` follows the cold isotherm
until it meets the adiabat through 1. Plotnik finds point 4 for you.
The final adiabatic compression brings the gas back to 1.

<img src="examples/carnot.svg" width="390" alt="Carnot cycle with isotherms from 1 to 2 and 3 to 4, joined by adiabats from 2 to 3 and 4 to 1.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(xname='$V$', yname='$p$', dots_all=True, aspect=0.7, center_y=4.5)
    hot = pl.Iso_t().at(3, 10).to(6, 'volume').label(1, 2)
    pl.Adiabatic().to(10, 'volume')
    pl.Iso_t().to_adiabat(through=hot.start).label(3, 4)
    pl.Adiabatic().to(3, 'volume')
    d.show()
```

[Run this example](examples/carnot.py) with `python3 -m plotnik.examples.carnot`.

</details>

### 4. Mark points on a Bézier curve

Pick any of the 100 samples along the curve with `.get_point(i)`. Index 0 is
the start and 99 is the end. The `*` passes the returned pair to `.at(x, y)`.

<img src="examples/bezier.svg" width="320" alt="Position versus time with four points A, B, C and D marked on a cubic Bézier curve.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(xname='$t$', yname='$x$', xlim=(0, 12), center_x=5)
    curve = pl.Bezier(x1=5, y1=15, x2=6.8, y2=-4).at(1, 7).to(11, 3)
    pl.State().at(*curve.get_point(4)).dot().label('A')
    pl.State().at(*curve.get_point(18)).dot().label('B', dx=0)
    pl.State().at(*curve.get_point(48)).dot().label('C')
    pl.State().at(*curve.get_point(91)).dot().label('D')
    d.show()
```

</details>

### 5. Fit an inverse square root to two points

Give `pl.Power(-0.5)` both endpoints. Plotnik finds the scale and vertical
shift for the curve from 2 to 3.

<img src="examples/inverse.svg" width="330" alt="Pressure versus density cycle with a curved return from point 2 to point 3 and guides to both axes.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(
        xname=r'$\rho$', yname='$p$', xlim=(0, 7.5), ylim=(0, 7.5),
        fontsize=31, zero_x=0.4, arrows_all=True, dots_all=True,
    )
    base = pl.Linear().at(3, 2).to(6, 2).label(1, 2, dy=-0.65)
    base.tox().xtick(r'$\rho_0$', r'$2\rho_0$')
    pl.Power(-0.5).to(3, 6)
    pl.Linear().to(base.start).label(3).toy().ytick('$3p_0$', '$p_0$')
    d.show()
```

</details>

### 6. Join two isobars with adiabats

Specify the lower pressure just once. The two adiabats give you the endpoints
of the lower isobar. Reverse the left arrow to show the direction of the cycle.

<img src="examples/isobars.svg" width="320" alt="Two horizontal isobars joined by curved adiabats. Arrows trace a clockwise cycle.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

low = 3

with pl.Drawing() as d:
    d.set_config(
        xname='$V$', yname='$p$', ylim=(0, 10.7), center_x=4,
        fontsize=28, arrows_all=True, dots_all=True, arrow_size=22,
    )
    top = pl.Linear().at(2, 8).to(5, 8).label(1, 2)
    right = pl.Adiabatic().to(low, 'pressure')
    left = pl.Adiabatic().at(*top.start).to(low, 'pressure').arrow(reverse=True)
    pl.Linear().at(*right.end).to(left.end).label(3, 4, dy=-0.8)
    d.show()
```

</details>

### 7. Make a curve level off

Draw a parabola to (3, 60), then call `.smooth_to(5, 90)`. Plotnik matches
the slope at the join and makes the curve horizontal at the final point.
It calculates the Bézier control points for you.

<img src="examples/smooth.svg" width="410" alt="The curve rises through (3, 60) and becomes horizontal at (5, 90) on a square grid.">

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(
        xname=r'$T,\,10^3$ К', yname=r'$\alpha$, %',
        xlim=(0, 6.5), ylim=(0, 105),
        xticks=[2, 4], yticks=[40, 80],
        zero_x=0.3, process_lw=3,
    )
    d.grid(step_x=0.5, step_y=10, x_end=5, y_end=90, square=True)
    pl.Power(2).at(0, 0).to(3, 60).smooth_to(5, 90)
    d.show()
```

[Run this example](examples/smooth.py) with `python3 -m plotnik.examples.smooth`.
You can also finish vertically or at a [slope of your choice](#end-tangents).

### 8. Draw two segments in one stroke

For a thick continuous line, use `.hide()` to calculate a Bézier curve and
`.get_coordinates()` to pass its points to Matplotlib together with the
straight segment.

<img src="examples/stroke.svg" width="490" alt="A horizontal segment at 10 continues into a decreasing curve on a grid.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(
        xname=r'$\rho,\rm{г}/\rm{см}^3$', yname=r'$V_{\rm погр},\rm{см}^3$',
        xlim=(0, 5), ylim=(0, 12), fontsize=18,
        yticks=range(1, 11), tick_length=0,
    )
    curve = pl.Bezier(x=1.8, y=2.8).at(1, 10).to(4, 2.5).hide()
    x, y = curve.get_coordinates()
    d.ax.plot([0, *x], [10, *y], color='black', lw=2.5)
    d.add_xticks([0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4])
    d.grid(step_x=0.25, step_y=1, x_end=4, y_end=10, square=True)
    d.show()
```

</details>

### 9. Label a calculated coordinate

Specify only the final volume. `pl.Power(2)` calculates the corresponding
value of $U$ and `.ytick()` puts the label $U_2$ at that height.

<img src="examples/ticks.svg" width="395" alt="A parabola between two states, with dashed guides to symbolic tick labels and a dashed continuation to the origin.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(xname='$V$', yname='$U$', ylim=(0, 7.4), center=(10, 0), fontsize=31)
    curve = pl.Power(2).at(8, 6).to(3.5, 'x').arrow().dot('both').label(1, 2)
    curve.tox().xtick('$V_1$', '$V_2$')
    curve.toy().ytick('$U_1$', '$U_2$')
    pl.Power(2).to(0, 0).ls('--')
    d.show()
```

</details>

### 10. Move labels and arrows

Move the labels at the two ends of a line independently. On the last
segment, `.arrow(pos=0.7)` places the arrow 70% of the way along the line.

<img src="examples/labels.svg" width="400" alt="Volume versus temperature in three stages, with four numbered states and dashed guides to the temperature axis.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(
        xname='$T$', yname='$V$', xlim=(0, 10), ylim=(0, 7),
        zero_x=0.5, arrows_all=True, dots_all=True,
    )
    first = pl.Linear().at(4, 2).to(2, 2).tox()
    first.label(1, 2, start_ofst=(0.5, 0.2), end_ofst=(-0.8, 0.2))
    first.xtick('$2T_0$', '$T_0$')
    pl.Linear().to(6, 6).tozero('start')
    last = pl.Linear().to(8, 6).arrow(pos=0.7).tox()
    last.label(3, 4, start_dx=-0.5).xtick('$3T_0$', '$4T_0$')
    d.show()
```

</details>

### 11. Draw a square grid for measured data

Plot the samples with `d.ax.plot()`. Choose the grid step on each axis and
let `square=True` set the scale so each cell is square.

<img src="examples/grid.svg" width="390" alt="Magnetic field strength rises from zero to 0.2 at time 2 and returns to zero at time 4.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

with pl.Drawing() as d:
    d.set_config(
        xname='$t$, с', yname='$B$, Тл', xlim=(0, 6), ylim=(0, 0.27),
        xticks=[1, 2, 3, 4], zero_x=0.3,
    )
    d.ax.plot([0, 2, 4], [0, 0.2, 0], color='black', lw=2.5)
    d.add_yticks([0.1, 0.2])
    d.grid(step_x=1, step_y=0.05, x_end=4, y_end=0.2, square=True)
    d.show()
```

</details>

### 12. Draw an isotherm tangent to a line

Along the line $p = aV + b$, the product $pV$ reaches its maximum at
$V = -b/(2a)$. Use that point to draw both halves of the red isotherm.

<img src="examples/tangent.svg" width="390" alt="A red isotherm touches the black line between points 1 and 2 at the point of maximum temperature.">

<details>
<summary>Show Python code</summary>

```python
import plotnik as pl

v1, p1 = 1, 3
v2, p2 = 4, 1
a = (p1 - p2) / (v1 - v2)
b = p1 - a * v1
vm = -b / (2 * a)
pm = a * vm + b

with pl.Drawing() as d:
    d.set_config(
        xname='$V$', yname='$p$', xlim=(0, 5), ylim=(0, 4),
        fontsize=24, zero_ofst=(0.2, 0.38),
    )
    line = pl.Linear().at(v1, p1).to(v2, p2).arrow(pos=0.3).dot('both').label(1, 2)
    line.tox().xtick('$V_1$', '$V_2$')
    line.toy().ytick('$p_1$', '$p_2$')
    point = pl.State().at(vm, pm).dot()
    point.tox().xtick(r'$V_\mathrm{m}$')
    point.toy().ytick(r'$p_\mathrm{m}$')
    for volume in (1.35, 4.65):
        pl.Iso_t().at(vm, pm).to(volume, 'volume').lw(1.4).col('#EE3344')
    d.grid(step=0.5, x_end=4.5, y_end=3.5, color='#dddddd')
    d.show()
```

</details>

## Curves and points

| To draw | Use |
| --- | --- |
| A line between two points | `pl.Linear().at(1, 2).to(4, 5)`. You can also pass a pair to `.to((4, 5))`. |
| A power curve $y = k x^n + b$ | `pl.Power(2).at(0, 0).to(3, 60)`. Change the exponent with `pl.Power(n)`. |
| A parabola through three points | `pl.Parabola().at(1, 1).vertex(3, 5).to(5, 1)`. |
| An isotherm with constant $pV$ | `pl.Iso_t().at(3, 9).to(6, 'volume')`. |
| An adiabat with constant $pV^\gamma$ | `pl.Adiabatic(gamma=7/5).at(3, 9).to(4, 'pressure')`. The default exponent is $5/3$. |
| A quadratic Bézier curve | `pl.Bezier(x=2, y=2).at(1, 1).to(3, 1)`. For a cubic curve, supply `x1, y1, x2, y2`. |
| A point with a label | `pl.State().at(2, 3).dot().label('A')`. |

For `pl.Iso_t` and `pl.Adiabatic`, give either the final volume with
`.to(6, 'volume')` or the final pressure with `.to(4, 'pressure')`.
The shorthand `.to(4)` sets the pressure.

To end an isotherm at an adiabat, use `.to_adiabat(through=(3, 10))`.
The pair gives a point on the adiabat, as in the [Carnot cycle](#3-close-a-carnot-cycle).
For a different gas, use the same `gamma` in `.to_adiabat()` and `pl.Adiabatic()`.

For `pl.Power(n)`, giving only one coordinate with `.to(6, 'x')` or
`.to(4, 'y')` assumes $b = 0$.

Read the coordinates of a curve with `curve.start` and `curve.end` as soon as
you define it. For example, `volume, pressure = curve.end` gives you both
coordinates even if you supplied only one. Use `curve.tangent_at_start()`
or `curve.tangent_at_end()` to get a direction vector at either end.

For a series of straight segments, `pl.interpolate_curve(x, y, num_points=100)`
samples the path at equal distances in data coordinates. You can plot the
result with `d.ax.plot()`, which gives you access to Matplotlib.

### End tangents

Use `curve.smooth_to(x, y)` to continue a curve smoothly, as in
[example 7](#7-make-a-curve-level-off). The new Bézier segment inherits the
line's colour, width, style and clipping. You can chain another `.smooth_to()`.

| Argument | Direction at the endpoint |
| --- | --- |
| `tangent='horizontal'` | Horizontal, equivalent to `tangent=0`. The default for `.smooth_to()`. |
| `tangent='vertical'` | Vertical, parallel to the y axis. |
| `tangent=0.5` or `tangent=-2` | A finite integer or float gives the slope $dy/dx$ in data units. |

To set the Bézier segment's style independently, use
`pl.Bezier().connect(first, (5, 90), tangent='horizontal')`. When connecting
to a point this way, specify the tangent. To join two existing curves, use
`pl.Bezier().connect(first, second)`. Plotnik matches both tangents.

## Drawing options

To give a whole set of graphs the same appearance, define your style once,
for example `style = dict(fontsize=28, process_lw=3, dot_size=8)`. Reuse it
in each drawing with `d.set_config(**style, xname='$V$', yname='$p$')`.
Settings on an individual curve take precedence over the drawing defaults.

| Option | Effect |
| --- | --- |
| `xlim`, `ylim`, `aspect` | Set data limits and the relative scale of a y unit to an x unit. |
| `xname`, `yname`, `fontsize` | Label the axes. Names align with arrow tips by default. |
| `xaxis=False`, `yaxis=False` | Hide either axis line and its arrow. Control its name, ticks and origin label separately. |
| `zero=False`, `zero_x=0.3` | Hide the origin label or shift it to the left by 0.3 data units. |
| `xticks=[2, 4]`, `yticks=[40, 80]` | Set the tick positions. Use `d.ax.set_xticks(positions, labels)` for custom labels. |
| `lw=3.2`, `axes_arrow_scale=0.75` | The axis stroke is `0.8 * lw` points. Use `axes_arrow_scale` for the arrowheads. |
| `process_lw=2.5`, `arrow_size=27`, `dot_size=10` | Set the line width, arrow size and marker size in points. Without `dot_size`, process dots are 8 pt and state dots are 6 pt. |
| `arrows_all=True`, `dots_all=True` | Add arrows or both endpoint dots to visible processes. An explicit `.dot('end')` selects just the end. |

Use `d.grid(step=1)` for a unit grid. For different steps, try
`d.grid(step_x=0.5, step_y=10, square=True)` to keep the cells square.
Set `x_end` and `y_end` to stop the grid before the axis tips.

### Export

Use `d.save('graph.svg')` for a scalable drawing, `d.save('graph.pdf')`
for a PDF or `d.save('graph.png', dpi=300)` for a high-resolution image.
You can pass a `pathlib.Path` and save several formats from one drawing.
To trim extra space around an SVG, `d.save('graph.svg', crop=True)` uses Inkscape.

## Process options

- `.arrow()` centres the arrowhead halfway along the curve as drawn, accounting
  for unequal axis scales. `pos` ranges from 0 to 1 inclusive. Use
  `.arrow(pos=0.7, size=22, reverse=True)` to change position, size and
  direction. `filled=False` draws an open arrow.
- `.dot()` marks the end of a curve. Use `.dot('start')` or `.dot('both')` for other
  positions. `size`, `color`, `zorder` and
  [Matplotlib markers](https://matplotlib.org/stable/api/markers_api.html)
  such as `marker='s'` control the appearance.
- `.label('A', 'B')` labels both endpoints. A single argument labels the
  start. `dx`, `dy`, `start_ofst` and `end_ofst` let you adjust positions.
- `.xtick()` and `.ytick()` label the endpoint coordinates. Use
  `.xtick('A', 'B')` for named ticks or `.ytick(which='end')` for just one.
  You can add more ticks with `d.add_xticks([1, 2])` or `d.add_yticks([3, 4])`.
- `.tox()`, `.toy()` and `.tozero()` draw dashed guides to the horizontal
  axis, vertical axis and origin, respectively. Use `.tox('end', ls='-')`
  for a solid guide from the end only.
- `.col('red')`, `.lw(2)`, `.ls('--')` and `.zord(5)` set the line colour,
  width, style and drawing order.
- Curves are clipped to the configured limits. Strokes along a boundary keep
  their full width. Use `.clip(False)` to extend a curve beyond the limits.
  Endpoint markers remain whole by default. Use `.dot(clip_on=True)` to clip them.

## Fonts

Install STIX Two Text and STIX Two Math to match the examples. For a velocity
axis, write `xname='v, м/с'` or `xname='$v_x$, м/с'`. Plotnik uses the
mathematical italic 𝑣 for velocity. Use `r'$\mathrm{v}$'` for an upright v.

For Computer Modern Roman, use `d.set_config(font='serif')`. This requires
LaTeX with Russian language support. Install the `stix2-type1` package if
you want the same velocity glyph in LaTeX.

## Tests

With STIX Two Text and STIX Two Math installed, run the tests from the
directory containing the `plotnik` checkout.

```sh
MPLBACKEND=Agg python3 -m unittest discover -s plotnik -t .
```

## TODO

- Support coordinate transformations such as $(x, y) \mapsto (1/x, y^2)$
  for an entire drawing, including ticks, labels and guides.
- Prevent overlaps among point labels, tick labels and arrowheads automatically,
  especially for short processes and crowded axes.

## Acknowledgements

The syntax takes inspiration from [SchemDraw](https://github.com/cdelker/schemdraw).
Much of the original implementation was written with ChatGPT.
