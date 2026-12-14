import plotnik as pl

with pl.Drawing() as d:
    d.set_config(xname='$V$', yname='$p$', arrows_all=True, dots_all=True)
    pl.Adiabatic().at(3, 9).to(8, 'volume').label(1)
    pl.Iso_t().to(3, 'volume').label(2)
    pl.Linear().to(3, 9).label(3)
    d.show()
