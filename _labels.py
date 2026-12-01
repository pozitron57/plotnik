import re

from matplotlib import rcParams
from matplotlib.axes import Axes
from matplotlib.text import Text


# A speed can follow a coefficient (2v) and have a subscript (v_x).
# Keep words, TeX control sequences, literal text and indices such as C_v.
_VELOCITY = re.compile(
    r"\\(?:text|textrm|mathrm|operatorname)\s*\{[^{}]*\}|\\[A-Za-z]+"
    r"|(?<![^\W\d])(?<!_\{)(?P<speed>[vʋ𝑣])(?![^\W\d_])"
)
_MATH_DELIMITER = re.compile(r"(?<!\\)\$")
# The Unicode glyph is already italic. Select the upright STIX Two Math face
# that contains it, even when it occurs inside an italic math expression.
_MATH_SPEED = r"\mathrm{𝑣}"


def velocity_label(value, *, parse_math=True):
    if not isinstance(value, str) or not any(c in value for c in 'vʋ𝑣'):
        return value
    if not any(match['speed'] for match in _VELOCITY.finditer(value)):
        return value
    if not parse_math:
        return _VELOCITY.sub(lambda m: '𝑣' if m['speed'] else m[0], value)
    parts = _MATH_DELIMITER.split(value)
    if len(parts) % 2 == 0:
        # Matplotlib treats unmatched dollar signs as ordinary text.
        parts = [r'\$'.join(parts)]
    for i, part in enumerate(parts):
        symbol = _MATH_SPEED if i % 2 else f'${_MATH_SPEED}$'
        parts[i] = _VELOCITY.sub(lambda m: symbol if m['speed'] else m[0], part)
    return '$'.join(parts)


def _style_text(artist):
    parse_math = artist.get_usetex() or artist.get_parse_math()
    value = velocity_label(artist.get_text(), parse_math=parse_math)
    if value != artist.get_text():
        artist.set_text(value)
    if _MATH_SPEED in value and parse_math and not artist.get_usetex():
        artist.set_math_fontfamily('custom')
    if not parse_math and '𝑣' in value:
        families = artist.get_fontfamily()
        if 'STIX Two Math' not in families:
            artist.set_fontfamily([*families, 'STIX Two Math'])
    return artist


def _tick_labels(labels, props):
    if labels is None or not hasattr(labels, '__iter__'):
        return labels
    parse_math = (props.get('usetex', rcParams['text.usetex'])
                  or props.get('parse_math', rcParams['text.parse_math']))
    return [velocity_label(x.get_text() if isinstance(x, Text) else x, parse_math=parse_math)
            for x in labels]


def _style_ticks(ticks, labels):
    if labels is not None:
        for tick in ticks:
            _style_text(tick.label1)
            _style_text(tick.label2)
    return ticks


class LabelAxes(Axes):
    """Apply Plotnik's notation when labels enter these axes."""

    def text(self, x, y, s, *args, **kwargs):
        return _style_text(super().text(x, y, s, *args, **kwargs))

    def annotate(self, text, *args, **kwargs):
        return _style_text(super().annotate(text, *args, **kwargs))

    def set_xlabel(self, xlabel, *args, **kwargs):
        return _style_text(super().set_xlabel(xlabel, *args, **kwargs))

    def set_ylabel(self, ylabel, *args, **kwargs):
        return _style_text(super().set_ylabel(ylabel, *args, **kwargs))

    def set_title(self, label, *args, **kwargs):
        return _style_text(super().set_title(label, *args, **kwargs))

    def set_xticks(self, ticks, labels=None, **kwargs):
        ticks = super().set_xticks(ticks, _tick_labels(labels, kwargs), **kwargs)
        return _style_ticks(ticks, labels)

    def set_yticks(self, ticks, labels=None, **kwargs):
        ticks = super().set_yticks(ticks, _tick_labels(labels, kwargs), **kwargs)
        return _style_ticks(ticks, labels)

    def set_xticklabels(self, labels, *args, **kwargs):
        texts = super().set_xticklabels(_tick_labels(labels, kwargs), *args, **kwargs)
        return [_style_text(text) for text in texts]

    def set_yticklabels(self, labels, *args, **kwargs):
        texts = super().set_yticklabels(_tick_labels(labels, kwargs), *args, **kwargs)
        return [_style_text(text) for text in texts]

    def legend(self, *args, **kwargs):
        legend = super().legend(*args, **kwargs)
        for text in legend.get_texts():
            _style_text(text)
        return legend
