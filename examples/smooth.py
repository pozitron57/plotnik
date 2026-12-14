from plotnik import Drawing, Power

with Drawing() as d:
    d.set_config(
        xname=r'$T,\,10^3$ К', yname=r'$\alpha$, %',
        xlim=(0, 6.5), ylim=(0, 105),
        xticks=[2, 4], yticks=[40, 80],
        zero_x=0.3, process_lw=3,
    )
    d.grid(step_x=0.5, step_y=10, x_end=5, y_end=90, square=True)
    Power(2).at(0, 0).to(3, 60).smooth_to(5, 90)
    d.show()
