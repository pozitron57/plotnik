import unittest
from unittest.mock import patch

import matplotlib
from matplotlib.figure import Figure
from matplotlib.mathtext import MathTextParser

from . import Drawing, Linear
from ._labels import velocity_label


class VelocityLabelTest(unittest.TestCase):
    def test_only_speed_symbols_change(self):
        symbol = r'\mathrm{𝑣}'
        examples = {
            'v, м/с': f'${symbol}$, м/с',
            '$v_x(t)=2v_0$': f'${symbol}_x(t)=2{symbol}_0$',
            r'$\vec{v}$, 𝑣, ʋ': rf'$\vec{{{symbol}}}$, ${symbol}$, ${symbol}$',
            r'$ʋ_x$, 2v и $𝑣_0$': f'${symbol}_x$, 2${symbol}$ и ${symbol}_0$',
            r'\$5, $v$': rf'\$5, ${symbol}$',
            '$5, v': rf'\$5, ${symbol}$',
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
            self.assertIn(velocity_label('$v_x$, м/с'), [t.get_text() for t in d.ax.texts])
            self.assertIn(velocity_label('$v$'), [t.get_text() for t in d.ax.texts if t is not annotation])
            self.assertEqual(annotation.get_text(), velocity_label('$v$'))
            self.assertEqual(legend.get_texts()[0].get_text(), velocity_label('$v_1$'))
            self.assertEqual([t.get_text() for t in d.ax.get_xticklabels()], [velocity_label('$v_0$'), '$V$'])
            self.assertEqual(d.ax.get_yticklabels()[0].get_text(), velocity_label('$v_2$'))
            self.assertEqual(Figure().subplots().text(0, 0, 'v').get_text(), 'v')

    def test_font_face_and_codepoint(self):
        with matplotlib.rc_context(), Drawing() as drawing:
            drawing.set_config()
            matplotlib.rcParams['mathtext.fontset'] = 'stix'
            parser = MathTextParser('path')
            for label in ('v, м/с', '$ʋ_x$', '$𝑣$', '$v(t)$'):
                with self.subTest(label=label):
                    artist = drawing.ax.text(0, 0, label)
                    glyphs = parser.parse(artist.get_text(), prop=artist.get_fontproperties()).glyphs
                    font, _, code, _, _ = glyphs[0]
                    self.assertEqual((font.family_name, code), ('STIX Two Math', ord('𝑣')))

    def test_literal_labels_preserve_dollars(self):
        with matplotlib.rc_context(), Drawing() as drawing:
            drawing.set_config()
            artist = drawing.ax.text(0, 0, '$v$, м/с', parse_math=False)
            drawing.ax.set_xticks([1], labels=['$ʋ$'], parse_math=False)
            self.assertEqual(artist.get_text(), '$𝑣$, м/с')
            self.assertIn('STIX Two Math', artist.get_fontfamily())
            self.assertEqual(drawing.ax.get_xticklabels()[0].get_text(), '$𝑣$')
