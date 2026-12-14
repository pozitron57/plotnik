# Plotnik

Plotnik draws school-style Cartesian graphs with Matplotlib. You can describe
a thermodynamic cycle by its processes, join curves smoothly or draw a grid
with square cells without working out intermediate points or scale factors.
The syntax takes inspiration from [SchemDraw](https://github.com/cdelker/schemdraw).
Much of the original implementation was written with ChatGPT.

## What's new

- **Smooth curves.** [Example 7](examples/smooth.py) uses `.smooth_to(x, y)` to
  continue a curve. Both `.smooth_to()` and `Bezier().connect(first, (x, y), tangent=...)`
  accept `'horizontal'`, `'vertical'` or a numeric slope. See [end tangents](#end-tangents).
- **Square cells.** `d.grid(square=True)` calculates the aspect ratio from the grid steps.
- **Drawing defaults.** `d.set_config()` accepts `process_lw`, `dot_size`, `arrow_size`,
  `dots_all`, `arrows_all`, `xticks` and `yticks`. See [drawing options](#drawing-options).
- **Arrows and ticks.** `.arrow()` now centres the head by distance on the page.
  `.xtick()` and `.ytick()` share Matplotlib ticks with `d.add_xticks()` and `d.add_yticks()`.
- **Velocity labels.** A standalone `v` becomes 𝑣 in STIX Two Math. See [fonts](#fonts).
- **Export.** `d.save()` works without `d.show()`. Repeated calls and `d += process`
  no longer duplicate drawing elements. SVG cropping accepts `pathlib.Path`.
- **Dependencies.** `interpolate_curve()` now uses NumPy. Plotnik no longer requires SciPy.

## Getting started

The checkout itself is the Python package. Run these commands in the directory
where you want to keep your graph scripts, alongside the `plotnik` folder.

```sh
python3 -m pip install numpy matplotlib
git clone https://github.com/pozitron57/plotnik.git
python3 -m plotnik.examples.smooth
```

[Example 7](examples/smooth.py) draws a parabola and smoothly levels it off.
In your own script, start with `with Drawing() as d:` and call `d.set_config()`
once to create the axes. Each new process automatically joins the previous
one unless you specify a new start with `.at(x, y)`.

Use `d.show()` to open a window or `d.save('graph.svg')` to export directly.
You can do both in either order. For an extra crop of an SVG file,
`d.save('graph.svg', crop=True)` uses Inkscape. PNG and PDF export work
through Matplotlib.

## Fonts

Install STIX Two Text and STIX Two Math for the default appearance.
To switch to Computer Modern Roman, use `d.set_config(font='serif')`.
This requires LaTeX with Russian language support.

Plotnik draws velocity with the mathematical italic 𝑣 (U+1D463) from
STIX Two Math. Write `'$v_x$, м/с'` for an indexed axis label or
`'v, м/с'` for a plain one. Annotations, tick labels and legends also accept
the older spelling ʋ. Use `$\mathrm{v}$` for a literal upright v.
For the same velocity glyph in LaTeX, install the `stix2-type1` package.

## Curves and points

| Expression | Result |
| --- | --- |
| `Linear().at(1, 2).to(4, 5)` | A line segment. You can also pass a pair to `.to((4, 5))`. |
| `Power(2).at(0, 0).to(3, 60)` | A curve $y = k x^2 + b$ through both points. Set a different exponent with `Power(n)`. |
| `Iso_t().at(3, 9).to(6, 'volume')` | An isotherm with constant $pV$. |
| `Adiabatic(gamma=7/5).at(3, 9).to(4, 'pressure')` | An adiabat with constant $pV^\gamma$. The default exponent is $5/3$. |
| `Bezier(x=2, y=2).at(1, 1).to(3, 1)` | A quadratic Bézier curve with control point (2, 2). For a cubic curve, supply `x1, y1, x2, y2`. |
| `State().at(2, 3).dot().label('A')` | A single point with a label. |

For `Iso_t` and `Adiabatic`, `.to(value)` sets the final pressure. Use
`.to(value, 'volume')` to set the final volume. Read the resulting pair as
`volume, pressure = process.end` immediately, even before rendering.
For `Power(n)`, passing `.to(value, 'x')` or `.to(value, 'y')` assumes $b = 0$.

Inside a drawing, `d += process` is optional. You can mix Plotnik processes and
Matplotlib commands such as `d.ax.plot(x, y)` and `d.ax.text(x, y, 'A')`.

## Drawing options

Pass these options to `d.set_config()`. Settings on an individual process take
precedence over the drawing defaults.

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

For a square grid, use `d.grid(step_x=0.5, step_y=10, square=True)`. Plotnik
sets the aspect ratio from the two steps. The optional `x_end` and `y_end`
stop the grid before the axis tips. Set up the grid and ticks before the first
`show()` or `save()`. In older scripts, replace the unused `axes_arrow_width`
and `axes_arrow_length` options with `axes_arrow_scale` to resize axis arrows.

## Examples
### 1. V=const, adiabatic, isothermal
This example illustrates the purpose behind the creation of the library.
It is necessary to draw a cycle in pV-coordinates, consisting of an isochore,
adiabat, and isotherm. The goal was to free the user from the need to perform
calculations and to provide a simple interface for constructing such graphs.

``` python
from plotnik import *

v1 = 3
v2 = 9
v3 = v1

p1 = 9

with Drawing() as d:
    d.set_config(
        xname='$V$',
        yname='$p$',
        zero_x=0.5,
    )

    A1 = Adiabatic().at(v1,p1).to(v2, 'volume').arrow().dot()
    # Now you can access p2 like so: p2 = A1.end[1]
    # A1.end returns coordinates (x,y) for the last point of A1 process

    # Process T1 has no .at(), so it takes the last point from the previous
    # process A1 as an initial point
    T1 = Iso_t().to(v1, 'volume').arrow().dot().label(2, dy=0)
    # Now you can access p3 like so: p3 = T1.end[1]

    Linear().to(v1,p1).arrow().dot().label(3,1)

    d.save('filename.svg')
    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/04720dfd-a606-4039-86be-5c3a46e6f1b1">

### 2. Linear() and grid()
``` python
from plotnik import *

u1 = 2
u2 = 4

v1 = 3
v2 = 6

with Drawing() as d:
    d.set_config(
        yname='$U$',
        xname='$V$',
        zero_x=0.4,
        ylim=[0,6],
        xlim=[0,8],
    )

    Linear().at(v1,u1).to(v2,u2).arrow().dot('both').label(1,2)
    d.grid(y_end=5)
    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/673919fa-3dd1-4c92-997e-acf23d9e8c40">

### 3. Carnot cycle in PV coordinates. Adiabatic(), Iso_t().
``` python
from plotnik import *

p1 = 10
v1 = 3
v2 = 6
v3 = 10

with Drawing() as d:
    d.set_config(
        fontsize=30,
        yname='$p$',
        xname='$V$',
        aspect=0.7,
        xlim=[0,11],
        center=[5.5, 4.5],
    )

    # Give the final volume and read the calculated pressure from T1.end.
    T1 = Iso_t().at(v1, p1).to(v2, 'volume').dot('both').label(1,2)
    p2 = T1.end[1]

    A1 = Adiabatic().to(v3, 'volume')
    p3 = A1.end[1]

    # Intersect the adiabat through (v1, p1) and the isotherm through (v3, p3).
    v4, p4 = common_pv(v1,p1, v3,p3)
    Iso_t().to(v4, 'volume').dot('both').label(3,4)

    Adiabatic().to(v1,'volume')
    Power(15).at(v2, p2).to(v4,p4)

    d.ax.text(4.75, 4.8, '$A_1$', fontsize=24)
    d.ax.text(5.65, 3.9, '$A_2$', fontsize=24)

    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/cf1f0a52-f2e7-4e6a-9006-947515c56170">

### 4. Cubic Bezier curve with dots on it
``` python
from plotnik import *

with Drawing() as d:
    d.set_config(yname=r'$x$',
                 xname=r'$t$',
                 xlim=[0,12],
                 center_x=5,
                 )

    B = Bezier(x1=5,y1=15, x2=6.8,y2=-4).at(1,7).to(11,3).lw(2.4)

    # B.get_point(index) returns a tuple (x, y).
    # Use an asterisk to unpack this tuple into x and y.
    # The 100 samples have indices 0 through 99, including both endpoints.
    State().at(*B.get_point( 4)).dot().label('A')
    State().at(*B.get_point(18)).dot().label('B', dx=0)
    State().at(*B.get_point(48)).dot().label('C')
    State().at(*B.get_point(91)).dot().label('D')

    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/b08c31dd-6b02-460d-ae2b-830bc6cfa392">

### 5. A shifted inverse square root with `Power(-0.5)`
```python
from plotnik import *

x1 = 3
y1 = 2

x2 = 2*x1
y2 = y1

x3 = x1
y3 = 3*y1

with Drawing() as d:
    d.set_config(
        fontsize=31,
        yname='$p$',
        xname=r'$\rho$',
        xlim=[0,7.5],
        ylim=[0,7.5],
        zero_x=0.4, # add zero as a xtick label shifted to x=-0.4
        )

    Linear().at(x1, y1).to(x2,y2).arrow().dot().tox().label(1,2, dy=-0.65)
    Power(power=-0.5).at(x2, y2).to(x3, y3).arrow().label('',3)
    Linear().to(x1,y1).arrow().dot('both').toy()

    d.ax.set_yticks([y1, y3], ['$p_0$', '$3p_0$'])
    d.ax.set_xticks([x1, x2], [r'$\rho_0$', r'$2\rho_0$'])

    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/d59e376e-0ef6-4f9e-a02a-cda4878efd36">

### 6. Two Adiabatic() & two Linear()
``` python
from plotnik import *

v1  = 2
v2  = 5
p12 = 8
p34 = 3

with Drawing() as d:
    d.set_config(
         yname='$p$',
         xname='$V$',
         zero_x=0.5,
         fontsize=28,
         ylim=[0,10.7],
         axes_arrow_scale=0.7,
         center_x=4,
     )

    a=22
    Linear().at(v1,p12).to(v2,p12).dot('both').arrow(size=a,pos=0.61).label(1,2)
    Q1 = Adiabatic().at(v1,p12).to(p34, 'pressure').arrow(size=a,reverse=True)
    Q2 = Adiabatic().at(v2,p12).to(p34, 'pressure').arrow(size=a)
    v3 = Q1.end[0]
    v4 = Q2.end[0]
    Linear().at(v4,p34).to(v3,p34).dot('both').arrow(size=a).label(3,4, dy=-0.8)

    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/bcaacd65-30f0-411d-96f7-f1f0989c0fa1">

### 7. A smooth finish with `.smooth_to()` and `Bezier().connect()`

Draw a parabola from (0, 0) to (3, 60). Continue with the same tangent,
then level off at (5, 90). The last point and its tangent determine the
continuation, so there is no need to calculate a control point or draw a
hidden line.

```python
from plotnik import Drawing, Power

with Drawing() as d:
    d.set_config(
        xname=r'$T,\,10^3$ К', yname=r'$\alpha$, %',
        xlim=(0, 6.5), ylim=(0, 105),
        xticks=[2, 4], yticks=[40, 80],
        zero_x=0.3, process_lw=3,
    )
    d.grid(step_x=0.5, step_y=10, x_end=5, y_end=90, square=True)
    Power(2).at(0, 0).to(3, 60).smooth_to(5, 90)
    d.show()
```
<img width="500" src="examples/smooth.svg" alt="The curve rises through (3, 60) and becomes horizontal at (5, 90).">

`.smooth_to()` returns a Bézier segment that inherits the previous line's
width, colour, style and clipping. You can chain another `.smooth_to()` or
read its coordinates before displaying the drawing.

#### End tangents

| Argument | Direction at the endpoint |
| --- | --- |
| `tangent='horizontal'` | Horizontal, equivalent to `tangent=0`. The default for `.smooth_to()`. |
| `tangent='vertical'` | Vertical, parallel to the y axis. |
| `tangent=0.5` or `tangent=-2` | Any finite integer or float gives the slope $dy/dx$ in data units. |

When connecting to a point, specify the tangent explicitly, as in
`Bezier().connect(first, (5, 90), tangent='horizontal')`. When joining two
processes, use `Bezier().connect(first, second)` without `tangent`. Plotnik
matches the end of `first` to the start of `second` using their own tangents.

### 8. Bezier().get_coordinates()
When plotting a complex curve as two separate processes (thus requiring two calls to `ax.plot()`),
using a large linewidth may result in poor connections between the segments.
To resolve this, you can use `Bezier()` to calculate the coordinates without plotting them.
Then, append these coordinates to the other process.
Matplotlib will seamlessly join these segments when plotting them in a single `ax.plot()` call.

``` python
from plotnik import *

with Drawing() as d:
    d.set_config(
        yname=r'$V_{\rm погр},\rm{см}^3$',
        xname=r'$\rho,\rm{г}/\rm{см}^3$',
        ylim=[0,12],
        xlim=[0,4.8],
        aspect=1/4,
        fontsize=18,
        )

    B1 = Bezier(x=1.8,y=2.8).at(1, 10).to(4, 2.5).hide()
    x,y = B1.get_coordinates()
    # Append straight line to x,y
    x = np.append([0,1],x)
    y = np.append([10,10],y)

    d.ax.plot(x, y, lw=2.5, color='k')

    d.ax.tick_params(length=0)
    d.ax.set_yticks(np.arange(1,11,1))
    d.ax.set_xticks(np.arange(0.5,4.5,0.5),
                    ['0,5','1,0','1,5','2,0','2,5','3,0','3,5','4,0'])
    d.grid(step_x=0.25, step_y=1, y_end=10, x_end=4)

    d.show()
```
<img width="500" src="https://github.com/pozitron57/plotnik/assets/9392655/2ea4db27-f302-46bf-8e78-2f568297990e">

### 9. Power()
``` python
from plotnik import *

v1 = 8
u1 = 6
v2 = 3.5

with Drawing() as d:
    d.set_config(
        fontsize=31,
        yname='$U$', 
        xname='$V$',
        ylim=[0,7.4],
        center=[10,0],
    )

    P1 = Power().at(v1, u1).to(v2, 'x').arrow().label(1,2).dot('both').tox().toy()
    y2 = P1.end[1]

    Power().to(0, 0).ls('--')

    d.ax.set_xticks([v1, v2], ['$V_1$', '$V_2$'])
    d.ax.set_yticks([u1, y2], ['$U_1$', '$U_2$'])

    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/6f3aa682-4f9e-4b08-b426-9cba5448a094">

### 10. Arrows and labels positioning
``` python
from plotnik import *

v1 = 2
v2 = v1
v3 = 6
v4 = v3

t1 = 4
t2 = 2
t3 = 6
t4 = 8

with Drawing() as d:
    d.set_config(
        yname='$V$',
        lw=3.2,
        xname='$T$',
        ylim=[0,7],
        xlim=[0,10],
        zero_x=0.5,
        axes_arrow_scale=1.5,
    )

    Linear().at(t1, v1).to(t2, v2).arrow().dot('both').tox()\
       .label(1,2, start_ofst=[0.5,0.2], end_ofst=[-0.8, 0.2])
    Linear().to(t3, v3).arrow().tozero('start')
    Linear().to(t4, v4).arrow(pos=0.7).tox().dot('both')\
       .label(3,4, start_dx=-0.5)

    d.ax.set_xticks([2,4,6,8], ['$T_0$','$2T_0$','$3T_0$','$4T_0$'])

    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/4811a843-8bc3-48b1-947f-01900578dd3d">

### 11. Customize grid()
``` python
from plotnik import *

B = [0, 0.2, 0]
t = [0, 2,   4]

with Drawing() as d:
    d.set_config(yname='$B,$Тл', xname='$t,$с',
                 xlim=[0,6.3],
                 xname_x=5,
                 yname_y=0.26,
                 ylim=[0,0.27],
                 zero_x=0.3,
                 axes_arrow_scale=1.5,
                 aspect=20,
                 )

    d.ax.plot(t,B,'k-', lw=2.5)

    d.ax.set_yticks([0.1,0.2], ['0,1','0,2'])
    d.ax.set_xticks([1,2,3,4])

    d.grid(step_x=1, step_y=0.05, x_end=4.2, y_end=0.21, lw=2, color='#333333')

    d.show()
```
<img width="400" src="https://github.com/pozitron57/plotnik/assets/9392655/6d77acc6-2835-4116-8c9a-dc019ee9b72a">

### 12. Tangent red isotherm
``` python
from plotnik import *

p1=3
v1=1
p2=1
v2=4
a = (p1-p2) / (v1-v2)
b = p1 - a*v1
vm = -b/(2*a)
pm = a*vm + b

with Drawing() as d:
    d.set_config(
        fontsize=24,
        yname='$p$',
        xname='$V$',
        xlim=[0,5],
        ylim=[0,4],
        zero_ofst=[0.2, 0.38],
    )

    Linear().at(v1,p1).to(v2,p2).arrow(pos=0.3).dot('both').label(1,2).toy().tox()
    State().at(vm,pm).dot().tox().toy()
    Iso_t().at(vm,pm).to(v1*1.35,'volume').lw(1.4).col('#EE3344')
    Iso_t().at(vm,pm).to(v2*1.16,'volume').lw(1.4).col('#EE3344')

    d.ax.set_yticks([p1, p2, pm], ['$p_1$', '$p_2$', r'$p_\text{м}$'])
    d.ax.set_xticks([v1, v2, vm], ['$V_1$', '$V_2$', r'$V\!_\text{м}$'])

    d.grid(step=.5, y_end=3.5, x_end=4.5, color='#dddddd')

    d.show()
```
<img width=450 src=https://github.com/pozitron57/plotnik/assets/9392655/169d68fa-bcef-417d-ba43-a009e3cb907d>

## Process options

- `.arrow()` centres the arrowhead halfway along the curve as drawn, accounting
  for unequal axis scales. `pos` ranges from 0 to 1 inclusive. Use
  `.arrow(pos=0.7, size=22, reverse=True)` to change position, size and
  direction. `filled=False` draws an open arrow. The previous default was
  `pos=0.54` and used distances in data coordinates.
- `.dot()` marks the end. Use `.dot('start')` or `.dot('both')` for other
  positions. `size`, `color`, `zorder` and
  [Matplotlib markers](https://matplotlib.org/stable/api/markers_api.html)
  such as `marker='s'` control the appearance.
- `.label('A', 'B')` labels both endpoints. A single argument labels the
  start. `dx`, `dy`, `start_ofst` and `end_ofst` let you adjust positions.
- `.xtick()` and `.ytick()` label the endpoint coordinates. Use
  `.xtick('A', 'B')` for named ticks or `.ytick(which='end')` for just one.
  These merge with `d.add_xticks(...)` and `d.add_yticks(...)` on the same
  Matplotlib axes. Adding another label at the same coordinate replaces it.
- `.tox()`, `.toy()` and `.tozero()` draw dashed guides to the horizontal
  axis, vertical axis and origin, respectively. Use `.tox('end', ls='-')`
  for a solid guide from the end only.
- `.col('red')`, `.lw(2)`, `.ls('--')` and `.zord(5)` set the line colour,
  width, style and drawing order.
- Curves are clipped to the configured limits. Strokes along a boundary keep
  their full width. Use `.clip(False)` to extend a curve beyond the limits.
  Endpoint markers remain whole by default. Use `.dot(clip_on=True)` to clip them.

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
