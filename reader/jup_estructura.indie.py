# indie:lang_version = 5
from indie import indicator, param, plot, color, format
from indie.algorithms import Highest, Lowest, SinceHighest, SinceLowest


@indicator('JUP Estructura', overlay_main_pane=True, format=format.PRICE)
@param.int('lookback', default=96, min=10, max=500)
@plot.line(color=color.RED, title='Max estructural')
@plot.line(color=color.GREEN, title='Min estructural')
@plot.line(color=color.GRAY, title='Punto medio')
@plot.data(title='Barras desde max')
@plot.data(title='Barras desde min')
@plot.data(title='Rango pct')
def Main(self, lookback):
    hh = Highest.new(self.high, lookback)[0]
    ll = Lowest.new(self.low, lookback)[0]
    mid = (hh + ll) / 2
    bh = SinceHighest.new(self.high, lookback)[0]
    bl = SinceLowest.new(self.low, lookback)[0]
    rng = (hh - ll) / ll * 100
    return hh, ll, mid, bh, bl, rng
