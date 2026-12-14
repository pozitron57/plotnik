import unittest
from unittest.mock import patch

import matplotlib
from matplotlib.patches import FancyArrowPatch
import numpy as np

from . import Adiabatic, Bezier, Drawing, Iso_t, Linear, Power, State, interpolate_curve


class ProcessTest(unittest.TestCase):
    def test_isotherm_closes_carnot_cycle(self):
        with matplotlib.rc_context(), Drawing() as d:
            d.set_config()
            hot = Iso_t().at(3, 10).to(6, 'volume')
            expansion = Adiabatic().to(10, 'volume')
            cold = Iso_t().to_adiabat(through=hot.start).label(3, 4)
            compression = Adiabatic().to(3, 'volume')

            self.assertEqual(cold.start, expansion.end)
            self.assertAlmostEqual(cold.end[0], 5)
            self.assertAlmostEqual(np.prod(cold.start), np.prod(cold.end))
            self.assertEqual(compression.start, cold.end)
            np.testing.assert_allclose(compression.end, hot.start)

    def test_isotherm_to_adiabat_with_custom_gamma(self):
        curve = Iso_t().at(3, 4).to_adiabat(through=(1, 24), gamma=1.5)
        np.testing.assert_allclose(curve.end, (4, 3))

    def test_isotherm_to_adiabat_requires_a_unique_intersection(self):
        with self.assertRaisesRegex(ValueError, 'start'):
            Iso_t().to_adiabat(through=(1, 2))
        with self.assertRaisesRegex(ValueError, 'gamma'):
            Iso_t().at(2, 1).to_adiabat(through=(1, 2), gamma=1)

    def test_interpolation_by_distance(self):
        x, y = interpolate_curve([1, 1, 1, 5], [2, 2, 4, 4], num_points=4)
        np.testing.assert_allclose(x, [1, 1, 3, 5])
        np.testing.assert_allclose(y, [2, 4, 4, 4])

    def test_default_styles_and_overrides(self):
        with matplotlib.rc_context(), patch('matplotlib.pyplot.show'), Drawing() as d:
            d.set_config(lw=1, process_lw=4, dot_size=10, arrow_size=21,
                         dots_all=True, arrows_all=True)
            Linear().at(1, 2).to(3, 4)
            Linear().to(5, 6).lw(2).dot('end', size=5).arrow(size=14)
            Bezier(x=6, y=8).to(7, 7).hide()
            State().at(3, 3).dot()
            d.show()
            self.assertEqual([line.get_linewidth() for line in d.ax.lines
                              if line.get_marker() == 'None'], [4, 2, 0])
            self.assertEqual([line.get_markersize() for line in d.ax.lines
                              if line.get_marker() == 'o'], [10, 10, 5, 10])
            self.assertEqual([p.get_mutation_scale() for p in d.ax.patches
                              if isinstance(p, FancyArrowPatch)], [21, 14])

    def test_arrow_positions(self):
        with matplotlib.rc_context(), patch('matplotlib.pyplot.show'), Drawing() as d:
            d.set_config(xlim=(0, 10), ylim=(0, 100), aspect=0.1)
            curve = Power(2).at(1, 1).to(9, 81).arrow()
            Linear().at(2, 30).to(5, 30).arrow(pos=0, filled=False)
            Linear().at(2, 50).to(5, 50).arrow(pos=1, reverse=True)
            Linear().at(3, 3).to(3, 3).arrow()
            d.show()
            d.fig.canvas.draw()
            path = d.ax.transData.transform(np.column_stack((curve.x_values, curve.y_values)))
            distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
            midpoint = [np.interp(distance[-1] / 2, distance, axis) for axis in path.T]
            arrows = [p for p in d.ax.patches if isinstance(p, FancyArrowPatch)]
            for arrow, expected in zip(arrows, [midpoint, d.ax.transData.transform((2, 30)),
                                                d.ax.transData.transform((5, 50))]):
                base1, tip, base2 = d.ax.transData.transform(arrow.get_path().vertices[:3])
                np.testing.assert_allclose((base1 + base2 + 2 * tip) / 4, expected)
            self.assertLess(tip[0], base1[0])
            self.assertEqual(len(arrows[-1].get_path().vertices), 0)
        for pos in (-0.1, 1.1):
            with self.assertRaisesRegex(ValueError, 'pos'):
                Linear().arrow(pos=pos)

    def test_tick_sources_share_one_axis(self):
        with matplotlib.rc_context(), patch('matplotlib.pyplot.show'), Drawing() as d:
            d.set_config(xticks=[8], zero_x=0.25)
            d.ax.set_yticks([7], ['seven'])
            d.add_xticks([1], ['one'], bg=True, direction=0)
            d.add_yticks([2.5])
            Linear().at(1.5, 4).to(4, 4).xtick().ytick()
            Linear().to(5, 6).xtick('four', 'five').ytick(which='end')
            d.show()
            d.fig.canvas.draw()
            self.assertEqual(list(d.ax.get_xticks()), [8, 1, 1.5, 4, 5, -0.25])
            self.assertEqual([t.get_text() for t in d.ax.get_xticklabels()],
                             ['8', 'one', '$1{,}5$', 'four', 'five', '$0$'])
            self.assertEqual(list(d.ax.get_yticks()), [7, 2.5, 4, 6])
            self.assertEqual([t.get_text() for t in d.ax.get_yticklabels()],
                             ['seven', '$2{,}5$', '$4$', '$6$'])
            tick = d.ax.xaxis.get_major_ticks()[1]
            self.assertIsNotNone(tick.label1.get_bbox_patch())
            self.assertEqual(tick.tick1line.get_markersize(), 0)

    def test_label_offsets_respect_shifted_limits_and_zero_center(self):
        with matplotlib.rc_context(), Drawing() as d:
            d.set_config(xlim=(10, 20), ylim=(-2, 10), center_y=0)
            point = State().at(12, 1).label('A')
        dx, dy = point.calculate_ofst(point.start)
        self.assertLess(dx, 0)
        self.assertGreater(dy, 0)

    def test_tick_background_covers_a_crossing_line(self):
        with matplotlib.rc_context(), patch('matplotlib.pyplot.show'), Drawing() as d:
            d.set_config(xlim=(0, 10), ylim=(-5, 5), zero=False)
            line, = d.ax.plot([5, 5], [-5, 5], color='black', linewidth=4)
            d.add_xticks([5], ['15'], bg=True)
            d.show()
            self.assertGreater(d.ax.xaxis.get_zorder(), line.get_zorder())
