from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import matplotlib
import numpy as np
from matplotlib.image import imread

from . import Drawing, Linear, State


def saved_image(drawing):
    output = BytesIO()
    drawing.save(output, format='png', dpi=90)
    output.seek(0)
    return imread(output, format='png')


class DrawingTest(unittest.TestCase):
    def test_save_and_show_in_any_order(self):
        def make_drawing(show_first):
            with Drawing() as d:
                d.set_config(xname='t', yname='s', zero_x=0.4,
                             xlim=(0, 7), ylim=(0, 5), aspect=0.8)
                d.grid(step=1)
                d.ax.set_xticks([1, 3])
                Linear().at(1, 2).to(4, 3).dot().label('A', 'B')
                if show_first:
                    d.show()
                before = saved_image(d)
                self.assertIn('A', [t.get_text() for t in d.ax.texts])
                self.assertIn('s', [t.get_text() for t in d.ax.texts])
                self.assertTrue(any(line.get_zorder() == -9 for line in d.ax.lines))
                d.show()
                d.show()
            np.testing.assert_array_equal(saved_image(d), before)
            self.assertEqual([t.get_text() for t in d.ax.texts].count('s'), 1)
            return before

        with matplotlib.rc_context(), patch('matplotlib.pyplot.show') as show:
            direct = make_drawing(False)
            self.assertEqual(show.call_count, 2)
            np.testing.assert_array_equal(direct, make_drawing(True))
            self.assertEqual(show.call_count, 5)

    def test_save_after_exit_and_mixed_additions(self):
        with matplotlib.rc_context(), patch('matplotlib.pyplot.show') as show:
            with Drawing() as d:
                d.set_config(xname='x', zero=False)
                d += Linear().at(1, 2).to(3, 4).label('first')
                second = Linear().to(5, 6)
            self.assertEqual(second.start, (3, 4))
            saved_image(d)
            show.assert_not_called()
            self.assertEqual(len(d.ax.lines), 2)
            self.assertEqual([t.get_text() for t in d.ax.texts].count('first'), 1)
            self.assertIn('x', [t.get_text() for t in d.ax.texts])

    def test_new_process_after_save(self):
        with matplotlib.rc_context(), Drawing() as d:
            d.set_config()
            Linear().at(1, 2).to(3, 4)
            saved_image(d)
            Linear().to(6, 6)
            saved_image(d)
            self.assertEqual(len(d.ax.lines), 2)
            self.assertEqual(d.ax.lines[-1].get_xdata()[0], 3)

    def test_crop_accepts_path(self):
        with matplotlib.rc_context(), TemporaryDirectory() as folder, Drawing() as d:
            d.set_config()
            filename = Path(folder) / 'graph.svg'
            with patch('shutil.which', return_value='inkscape'), patch('subprocess.run') as run:
                run.return_value.returncode = 0
                d.save(filename, crop=True)
            self.assertTrue(filename.exists())
            self.assertEqual(run.call_args.args[0][-1], str(filename))

    def test_error_does_not_break_next_drawing_or_mask_original_exception(self):
        with matplotlib.rc_context():
            with self.assertRaisesRegex(ValueError, 'Start point'):
                with Drawing() as d:
                    d.set_config()
                    State()
            with self.assertRaisesRegex(RuntimeError, 'original'):
                with Drawing() as d:
                    d.set_config()
                    State()
                    raise RuntimeError('original')
            with Drawing() as d:
                d.set_config()
                Linear().at(0, 0).to(1, 1)
            self.assertEqual(len(d.ax.lines), 1)
