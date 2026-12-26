"""Run the archived analysis in a fresh IPython session and verify the study results."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent


def compare(run):
    import pandas as pd

    def load(file):
        return pd.read_csv(file, keep_default_na=False, float_precision="round_trip")

    tables = run / "tables"
    for name in ("energy_metrics", "energy_paired", "ctl_counts", "ctl_metrics",
                 "ctl_paired", "common_ctl_mae"):
        expected = load(ROOT / "benchmark" / f"{name}.csv")
        actual = load(tables / f"{name}.csv")
        pd.testing.assert_frame_equal(actual, expected, check_exact=False,
                                      rtol=1e-8, atol=1e-10, obj=name)

    # Cross-check the strict matches directly from the two lists of in-gap events.
    reference = load(tables / "dft_ctl_reference.csv")
    predicted = load(tables / "ctl_predictions_in_gap.csv")
    keys = ["cfg", "q_from", "q_to"]
    if len(reference) != 281 or not reference.ef_dft.between(0, 1.12).all():
        raise ValueError("Unexpected reference levels.")
    if not predicted.ef_pred.between(0, 1.12).all():
        raise ValueError("Prediction outside the gap in the in-gap event list.")
    pairs = {}
    for method, matched, extra, mae in [
        ("Supervised: LightGBM", 222, 56, 0.206), ("Hybrid", 221, 87, 0.161)
    ]:
        selected = predicted.loc[predicted.method == method]
        hits = reference.merge(selected, on=keys, validate="one_to_one").set_index(keys)
        pairs[method] = (hits.ef_dft - hits.ef_pred).abs()
        observed = len(hits), len(selected) - len(hits), round(pairs[method].mean(), 3)
        if observed != (matched, extra, mae):
            raise ValueError(f"Unexpected matching result for {method}: {observed}")
    overlap = pd.DataFrame(pairs).dropna()
    if len(overlap) != 182 or overlap.mean().round(3).tolist() != [0.215, 0.166]:
        raise ValueError("Common transition comparison differs from the benchmark.")

    figures = run / "latex" / "figures"
    for filename in ["workflow", "parity_formation_energy", "parity_training_mean",
                     "levels_supervised", "levels_hybrid", "hybrid_inner_cv"]:
        if not (figures / f"{filename}.pdf").is_file():
            raise FileNotFoundError(filename)
    if len(list(figures.glob("*.pdf"))) < 78:
        raise ValueError("Some study figures are missing.")
    print(f"Verified six benchmark tables, 281 reference transitions and {len(overlap)} shared matches.")
    print(f"Output directory: {run}")


def main():
    os.chdir(ROOT)
    os.environ["MPLBACKEND"] = "Agg"
    for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[variable] = "1"

    import nbformat
    from IPython.core.interactiveshell import InteractiveShell

    book = nbformat.read(ROOT / "CTL_study.ipynb", as_version=4)
    nbformat.validate(book)
    shell = InteractiveShell.instance()
    code = [cell.source for cell in book.cells if cell.cell_type == "code"]
    shell.run_cell(code[0]).raise_error()
    if shell.user_ns["MODE"] != "saved":
        raise ValueError("Set MODE to 'saved' for reproduction. Use the notebook to train models.")
    shell.user_ns["SHOW_MAIN"] = False
    for source in code[1:]:
        shell.run_cell(source).raise_error()
    compare(shell.user_ns["RUN"])


if __name__ == "__main__":
    main()
