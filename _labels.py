import re

from matplotlib.axes import Axes
from matplotlib.text import Text


# A speed can follow a coefficient (2v) and have a subscript (v_x).
# Keep words, TeX control sequences, literal text and indices such as C_v.
_VELOCITY = re.compile(
    r"\\(?:text|textrm|mathrm|operatorname)\s*\{[^{}]*\}|\\[A-Za-z]+"
    r"|(?<![^\W\d])(?<!_\{)(?P<speed>[v𝑣])(?![^\W\d_])"
)


def velocity_label(value):
    if not isinstance(value, str) or not ('v' in value or '𝑣' in value):
        return value
    return _VELOCITY.sub(lambda m: 'ʋ' if m['speed'] else m[0], value)


def _tick_labels(labels):
    if labels is None or not hasattr(labels, '__iter__'):
        return labels
    return [velocity_label(x.get_text() if isinstance(x, Text) else x) for x in labels]


class LabelAxes(Axes):
    """Apply Plotnik's notation when labels enter these axes."""

    def text(self, x, y, s, *args, **kwargs):
        return super().text(x, y, velocity_label(s), *args, **kwargs)

    def annotate(self, text, *args, **kwargs):
        return super().annotate(velocity_label(text), *args, **kwargs)

    def set_xlabel(self, xlabel, *args, **kwargs):
        return super().set_xlabel(velocity_label(xlabel), *args, **kwargs)

    def set_ylabel(self, ylabel, *args, **kwargs):
        return super().set_ylabel(velocity_label(ylabel), *args, **kwargs)

    def set_title(self, label, *args, **kwargs):
        return super().set_title(velocity_label(label), *args, **kwargs)

    def set_xticks(self, ticks, labels=None, **kwargs):
        return super().set_xticks(ticks, _tick_labels(labels), **kwargs)

    def set_yticks(self, ticks, labels=None, **kwargs):
        return super().set_yticks(ticks, _tick_labels(labels), **kwargs)

    def set_xticklabels(self, labels, *args, **kwargs):
        return super().set_xticklabels(_tick_labels(labels), *args, **kwargs)

    def set_yticklabels(self, labels, *args, **kwargs):
        return super().set_yticklabels(_tick_labels(labels), *args, **kwargs)

    def legend(self, *args, **kwargs):
        legend = super().legend(*args, **kwargs)
        for text in legend.get_texts():
            text.set_text(velocity_label(text.get_text()))
        return legend
