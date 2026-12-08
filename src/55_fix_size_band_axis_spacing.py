# I used this script to adjust the spacing of the size-group
# labels on the chart axis so people can read each group and
# follow the comparison more easily.

import ast
from datetime import datetime
from pathlib import Path
import shutil
import textwrap


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "app" / "progress_page.py"

text = path.read_text(encoding="utf-8")
marker = "# SIZE_BAND_AXIS_SPACING_55"

if marker in text:
    raise SystemExit(
        "Stage 55 is already applied. Restart Streamlit."
    )

if "PROGRESS_POLISH_54" not in text:
    raise SystemExit(
        "Run Stage 54 first. No files changed."
    )


addition = textwrap.dedent(
    '''
    # SIZE_BAND_AXIS_SPACING_55

    def band_axis_spacing55(fig):
        import math

        bars = next(
            (
                trace
                for trace in fig.data
                if trace.type == "bar"
            ),
            None,
        )

        if (
            bars is None
            or bars.x is None
            or len(bars.x) == 0
        ):
            return fig

        maximum = max(
            float(value)
            for value in bars.x
        )

        limit = max(1.2, maximum * 1.18)
        target = limit / 5

        magnitude = 10 ** math.floor(
            math.log10(target)
        )

        step = max(
            1,
            next(
                value * magnitude
                for value in (1, 2, 2.5, 5, 10)
                if value * magnitude >= target
            ),
        )

        ticks = [
            index * step
            for index in range(
                int(limit / step) + 1
            )
        ]

        fig.update_layout(
            height=390,
            margin={
                "l": 175,
                "r": 45,
                "t": 20,
                "b": 105,
            },
        )

        # Position the labels ourselves instead of using native ticks.
        fig.update_yaxes(
            showticklabels=False,
            ticks="",
            showline=False,
            title_text=None,
            showgrid=False,
            automargin=True,
        )

        fig.update_xaxes(
            showticklabels=False,
            ticks="",
            showline=False,
            title_text=None,
            tickmode="array",
            tickvals=ticks,
            range=[0, limit],
            gridcolor="#dcded5",
            automargin=True,
        )

        # Keep a fixed gap between each band label and the plot.
        for label in bars.y:
            fig.add_annotation(
                x=0,
                xref="paper",
                xshift=-22,
                y=label,
                yref="y",
                xanchor="right",
                yanchor="middle",
                text=str(label),
                showarrow=False,
                font={
                    "family": "Arial, Helvetica, sans-serif",
                    "size": 14,
                    "color": "#506354",
                },
            )

        # Put project-count numbers clearly below the plot.
        for value in ticks:
            fig.add_annotation(
                x=value,
                xref="x",
                y=0,
                yref="paper",
                yshift=-23,
                xanchor="center",
                yanchor="top",
                text=f"{value:,.0f}",
                showarrow=False,
                font={
                    "family": "Arial, Helvetica, sans-serif",
                    "size": 14,
                    "color": "#506354",
                },
            )

        # Give the axis title its own line beneath the numbers.
        fig.add_annotation(
            x=.5,
            xref="paper",
            y=0,
            yref="paper",
            yshift=-66,
            xanchor="center",
            yanchor="top",
            text="Projects",
            showarrow=False,
            font={
                "family": "Arial, Helvetica, sans-serif",
                "size": 14,
                "color": "#153d32",
            },
        )

        return fig


    _plot_before_spacing55 = polished_plot54


    def polished_plot54(fig, **kwargs):
        if kwargs.get("key") == "pg_size_bands51":
            band_axis_spacing55(fig)

        return _plot_before_spacing55(fig, **kwargs)
    '''
)

updated = text + "\n" + addition

ast.parse(updated)

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup = (
    ROOT
    / "app"
    / "backups"
    / f"progress_before_55_{timestamp}.py"
)

backup.parent.mkdir(
    parents=True,
    exist_ok=True,
)

shutil.copy2(path, backup)

path.write_text(
    updated,
    encoding="utf-8",
)

print("Updated:", path)
print("Backup:", backup)

print(
    "Size-band labels now have a fixed gap from the plot."
)

print(
    "The project-count ticks and title have "
    "their own space below it."
)

print(
    "All source data, band boundaries and counts "
    "are unchanged."
)