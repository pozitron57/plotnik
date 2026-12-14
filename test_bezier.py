import unittest
from unittest.mock import patch

import matplotlib
import numpy as np

from . import Adiabatic, Bezier, Drawing, Iso_t, Linear, Power


class SmoothJoinTest(unittest.TestCase):
    def test_example_seven(self):
        with matplotlib.rc_context(), patch('matplotlib.pyplot.show'), Drawing() as d:
            d.set_config(xlim=(0, 6.5), ylim=(0, 105))
            d.grid(step_x=0.5, step_y=10, x_end=5, y_end=90, square=True)
            first = Power(2).at(0, 0).to(3, 60).lw(3).col('navy')
            last = first.smooth_to(5, 90)
            # Geometry is also available for annotations before rendering.
            self.assertEqual(last.get_point(0), (3, 60))
            self.assertEqual(last.get_point(99), (5, 90))
            self.assertEqual((last.x, last.y), (3.75, 90))
            self.assertEqual(first.tangent_at_end(), (1, 40))
            self.assertEqual(last.tangent_at_end()[1], 0)
            d.show()
            curves = [line for line in d.ax.lines if line.get_zorder() == 1]
            self.assertEqual(len(curves), 2)
            for line in curves:
                self.assertEqual(line.get_linewidth(), 3)
                self.assertEqual(line.get_color(), 'navy')
            origin, step = d.ax.transData.transform([(0, 0), (0.5, 10)])
            dx, dy = step - origin
            self.assertAlmostEqual(dx, dy)

    def test_old_and_new_syntax_match(self):
        first = Power(2).at(0, 0).to(3, 60)
        line = Linear().at(5, 90).to(6, 90)
        old = Bezier().connect(first, line).get_coordinates()
        new = first.smooth_to(5, 90, tangent='horizontal').get_coordinates()
        np.testing.assert_allclose(new, old)

    def test_vertical_and_parallel_tangents(self):
        up = Linear().at(1, 0).to(1, 1)
        arc = up.smooth_to(2, 2).smooth_to(3, 3, tangent='vertical')
        self.assertEqual((arc.x, arc.y), (3, 2))
        flat = Linear().at(0, 1).to(1, 1)
        rise = flat.smooth_to(3, 2)
        x, y = rise.get_coordinates()
        self.assertTrue(np.all(np.diff(x) > 0) and np.all(np.diff(y) > 0))
        self.assertEqual(rise.tangent_at_start()[1], 0)
        self.assertEqual(rise.tangent_at_end()[1], 0)

    def test_continuation_does_not_double_back(self):
        first = Power(2).at(0, 0).to(3, 60)
        for height in (170, 50):
            with self.subTest(height=height):
                curve = first.smooth_to(5, height)
                self.assertTrue(np.all(np.diff(curve.get_coordinates()[0]) > 0))
                dx, dy = curve.tangent_at_start()
                self.assertAlmostEqual(dy / dx, 40)
                self.assertEqual(curve.tangent_at_end()[1], 0)

    def test_thermodynamic_processes_and_numeric_slope(self):
        for process in [Iso_t(), Adiabatic(gamma=1.4)]:
            with self.subTest(process=process.type):
                process.at(1, 8).to(2, 'volume')
                curve = process.smooth_to(4, 2, tangent=0.5)
                dx, dy = curve.tangent_at_start()
                self.assertAlmostEqual(dy / dx, -getattr(process, 'gamma', 1) * process.end[1] / 2)
                dx, dy = curve.tangent_at_end()
                self.assertAlmostEqual(dy / dx, 0.5)

    def test_invalid_tangents(self):
        with self.assertRaisesRegex(ValueError, 'tangent'):
            Linear().at(1, 2).to(2, 3).smooth_to(3, 4, tangent='diagonal')
        with self.assertRaisesRegex(ValueError, 'zero-length'):
            Linear().at(1, 2).to(1, 2).smooth_to(2, 3)
