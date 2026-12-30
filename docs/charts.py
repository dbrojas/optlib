"""Draws the charts in README.md, in a light and a dark version. Requires matplotlib.

Run this from the root of the repository after a change to the models:

    python docs/charts.py
"""
import os

import matplotlib
matplotlib.use("svg")
import matplotlib.pyplot as plt

from optlib.gbs import american, asian_76, black_76, black_scholes, kirks_76

FOLDER = os.path.dirname(os.path.abspath(__file__))

# steps is one hue from near to far expiration. The colors were checked for color blindness and contrast
THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", muted="#666666", grid="#e7e7e7", axis="#c2c2c2",
                  series=("#257de0", "#f47230"), steps=("#84b9f3", "#257de0", "#0e3d7e")),
    "dark": dict(surface="#0d1117", ink="#efefef", muted="#9c9c9c", grid="#303030", axis="#474747",
                 series=("#338ced", "#e76624"), steps=("#1757ac", "#519ced", "#cce3fd")),
}

LINE = dict(linewidth=1.5, solid_capstyle="round", solid_joinstyle="round")
REFERENCE = dict(linewidth=1.1, linestyle=(0, (5, 3.5)))


def grid(low, high, count=241):
    return [low + (high - low) * i / (count - 1) for i in range(count)]


def style(ax, theme, title, x_label, y_label=None):
    ax.set_facecolor(theme["surface"])
    ax.grid(True, axis="y", color=theme["grid"], linewidth=0.75)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(theme["axis"])
    ax.tick_params(colors=theme["muted"], length=0, pad=5)
    ax.set_title(title, loc="left", color=theme["ink"], pad=10)
    ax.set_xlabel(x_label, color=theme["muted"])
    if y_label:
        ax.set_ylabel(y_label, color=theme["muted"])


def note(ax, theme, text, point, offset, muted=False, **options):
    """Text next to a point, on a background that hides the grid"""
    ax.annotate(text, point, xytext=offset, textcoords="offset points", color=theme["muted" if muted else "ink"],
                bbox=dict(boxstyle="square,pad=0.15", facecolor=theme["surface"], edgecolor="none"), zorder=1.5,
                **options)


def dot(ax, theme, x, y, color):
    ax.plot([x], [y], "o", color=color, markersize=7.5, markeredgecolor=theme["surface"], markeredgewidth=1.5, zorder=5)


def greeks(theme):
    figure, axes = plt.subplots(2, 3, figsize=(8.6, 5.4))
    prices = grid(60, 140)
    for color, (t, name) in zip(theme["steps"], ((1 / 12, "1 month"), (0.5, "6 months"), (1, "1 year"))):
        results = [black_scholes("c", price, 100, t, 0.05, 0.25) for price in prices]
        for i, ax in enumerate(axes.flat):
            ax.plot(prices, [result[i] for result in results], color=color, label=name, **LINE)
    for ax, title in zip(axes.flat, ("Value", "Delta", "Gamma", "Theta, per year", "Vega", "Rho")):
        style(ax, theme, title, "")
        ax.set_xticks((60, 80, 100, 120, 140))
    for ax in axes[1]:
        ax.set_xlabel("Price of the underlying", color=theme["muted"])
    handles, labels = axes[0][0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper left", ncol=3, bbox_to_anchor=(0.03, 1.0), frameon=False,
                  labelcolor=theme["ink"], handlelength=1.6)
    figure.tight_layout(rect=(0, 0, 1, 0.94), h_pad=1.8, w_pad=1.6)
    return figure


def asian(theme):
    figure, ax = plt.subplots(figsize=(8.6, 3.7))
    starts = grid(0, 1)
    european = black_76("c", 100, 100, 1, 0.05, 0.25)[0]
    values = [asian_76("c", 100, 100, 1, start, 0.05, 0.25)[0] for start in starts]
    ax.axhline(european, color=theme["muted"], **REFERENCE)
    note(ax, theme, "Without averaging (black_76): {0:.2f}".format(european), (0, european), (2, 7), muted=True)
    ax.plot(starts, values, color=theme["series"][0], **LINE)
    dot(ax, theme, 0, values[0], theme["series"][0])
    note(ax, theme, "Averaging over the whole year: {0:.2f}".format(values[0]), (0, values[0]), (10, -14))
    style(ax, theme, "Value of an Asian call", "Start of the averaging period t_a, in years (expiration is at 1)")
    ax.set_ylim(0, 11.5)
    ax.set_xlim(-0.015, 1.015)
    figure.tight_layout()
    return figure


def spread(theme):
    figure, ax = plt.subplots(figsize=(8.6, 3.7))

    def value(correlation):
        return kirks_76("c", 35, 34, 3, 1, 0.05, 0.35, 0.35, correlation)[0]

    # Without the end at 1, where the volatility gets lower than the library accepts
    correlations = grid(-1, 0.995, 400)
    ax.plot(correlations, [value(correlation) for correlation in correlations], color=theme["series"][0], **LINE)
    dot(ax, theme, 0.9, value(0.9), theme["series"][0])
    note(ax, theme, "Example 1, correlation 90%: {0:.2f}".format(value(0.9)), (0.9, value(0.9)), (-14, -4), ha="right")
    style(ax, theme, "Value of the heat rate call option, USD/MWH", "Correlation between electricity and natural gas")
    ax.set_xticks((-1, -0.5, 0, 0.5, 1), ("-100%", "-50%", "0%", "50%", "100%"))
    ax.set_yticks((0, 2, 4, 6, 8))
    ax.set_ylim(0, 9)
    ax.set_xlim(-1.03, 1.03)
    figure.tight_layout()
    return figure


def exercise_price(strike, *args):
    """Highest price of the underlying where an American put is worth no more than exercising it"""
    low, high = 1, strike
    for _ in range(60):
        middle = (low + high) / 2
        if american("p", middle, strike, *args)[0] - (strike - middle) < 1e-9:
            low = middle
        else:
            high = middle
    return low


def early_exercise(theme):
    figure, ax = plt.subplots(figsize=(8.6, 4.2))
    prices = grid(60, 130)
    boundary = exercise_price(100, 1, 0.05, 0, 0.25)

    def european(price):
        return black_scholes("p", price, 100, 1, 0.05, 0.25)[0]

    ax.plot(prices, [max(100 - price, 0) for price in prices], color=theme["muted"], **REFERENCE)
    ax.plot(prices, [european(price) for price in prices], color=theme["series"][1], **LINE)
    ax.plot(prices, [american("p", price, 100, 1, 0.05, 0, 0.25)[0] for price in prices], color=theme["series"][0], **LINE)
    dot(ax, theme, boundary, 100 - boundary, theme["series"][0])
    note(ax, theme, "American put", (65, 35), (9, 3))
    note(ax, theme, "European put", (69, european(69)), (-9, -10), ha="right")
    note(ax, theme, "Value of exercising now", (93, 7), (-9, -9), muted=True, ha="right")
    note(ax, theme, "Below {0:.0f}, exercise immediately".format(boundary), (boundary, 100 - boundary), (12, 4))
    style(ax, theme, "Value of a put with a strike of 100", "Price of the underlying")
    ax.set_yticks((0, 10, 20, 30, 40))
    ax.set_ylim(0, 42)
    ax.set_xlim(59.5, 130.5)
    figure.tight_layout()
    return figure


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Inter", "Arial", "DejaVu Sans"], "font.size": 9.5,
                         "axes.titlesize": 10.5, "axes.titleweight": "medium", "svg.hashsalt": "optlib",
                         "axes.unicode_minus": True, "path.simplify_threshold": 0.2})
    for mode, theme in THEMES.items():
        for chart in (greeks, asian, spread, early_exercise):
            figure = chart(theme)
            path = os.path.join(FOLDER, "{0}-{1}.svg".format(chart.__name__.replace("_", "-"), mode))
            figure.savefig(path, facecolor=theme["surface"], metadata={"Date": None})
            plt.close(figure)


if __name__ == "__main__":
    main()
