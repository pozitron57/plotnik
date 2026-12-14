from plotnik import Adiabatic, Drawing, Iso_t, Linear

with Drawing() as d:
    d.set_config(xname='$V$', yname='$p$', arrows_all=True, dots_all=True)
    Adiabatic().at(3, 9).to(8, 'volume').label(1)
    Iso_t().to(3, 'volume').label(2)
    Linear().to(3, 9).label(3)
    d.show()
