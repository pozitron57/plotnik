import unittest
from unittest.mock import patch

import matplotlib
from matplotlib.figure import Figure
from matplotlib.mathtext import MathTextParser

from . import Drawing, Linear
from ._labels import velocity_label


class VelocityLabelTest(unittest.TestCase):
    def test_only_speed_symbols_change(self):
        examples = {
            'v, м/с': 'ʋ, м/с',
            r'$v_x(t)=2v_0$': r'$ʋ_x(t)=2ʋ_0$',
            r'$\vec{v}$, 𝑣, ʋ': r'$\vec{ʋ}$, ʋ, ʋ',
            r'$V$, eV, velocity, $C_v$, $C_{v}$': r'$V$, eV, velocity, $C_v$, $C_{v}$',
            r'$\nu+\varepsilon+\mathrm{v}$': r'$\nu+\varepsilon+\mathrm{v}$',
        }
        for label, expected in examples.items():
            with self.subTest(label=label):
                self.assertEqual(velocity_label(label), expected)
                self.assertEqual(velocity_label(expected), expected)

    def test_drawing_and_native_annotations(self):
        with matplotlib.rc_context(), patch('matplotlib.pyplot.show'), Drawing() as d:
            d.set_config(xname='$t$', yname='$v_x$, м/с', zero=False)
            annotation = d.ax.annotate('$v$', (1, 1))
            d.ax.plot([0, 1], [1, 2], label='$v_1$')
            legend = d.ax.legend()
            d.ax.set_xticks([1, 2], ['$v_0$', '$V$'])
            d.ax.set_yticks([1])
            d.ax.set_yticklabels(['$v_2$'])
            Linear().at(0, 0).to(1, 1).label('$v$')
            d.show()
            d.fig.canvas.draw()
            self.assertIn('$ʋ_x$, м/с', [t.get_text() for t in d.ax.texts])
            self.assertIn('$ʋ$', [t.get_text() for t in d.ax.texts if t is not annotation])
            self.assertEqual(annotation.get_text(), '$ʋ$')
            self.assertEqual(legend.get_texts()[0].get_text(), '$ʋ_1$')
            self.assertEqual([t.get_text() for t in d.ax.get_xticklabels()], ['$ʋ_0$', '$V$'])
            self.assertEqual(d.ax.get_yticklabels()[0].get_text(), '$ʋ_2$')
            glyphs = MathTextParser('path').parse(annotation.get_text()).glyphs
            self.assertEqual(glyphs[0][2], ord('ʋ'))
            self.assertEqual(Figure().subplots().text(0, 0, 'v').get_text(), 'v')
