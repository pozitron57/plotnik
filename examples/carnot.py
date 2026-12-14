import plotnik as pl

with pl.Drawing() as d:
    d.set_config(xname='$V$', yname='$p$', dots_all=True, aspect=0.7, center_y=4.5)
    hot = pl.Iso_t().at(3, 10).to(6, 'volume').label(1, 2)
    pl.Adiabatic().to(10, 'volume')
    pl.Iso_t().to_adiabat(through=hot.start).label(3, 4)
    pl.Adiabatic().to(3, 'volume')
    d.show()
