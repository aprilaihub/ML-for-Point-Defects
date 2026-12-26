"""Check composition and dopant descriptors, optionally rebuilding them from local MPContribs data."""
import argparse
import json
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
from matminer.featurizers.composition import ElementProperty
from matminer.featurizers.site import CrystalNNFingerprint
from matminer.featurizers.structure import DensityFeatures, SiteStatsFingerprint
from pymatgen.core import Composition, Element, Structure

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def dopant_properties(symbol):
    el = Element(symbol)
    row = int(el.row)
    shell = el.full_electronic_structure
    s = sum(c for n, orbital, c in shell if n == row and orbital == "s")
    p = sum(c for n, orbital, c in shell if n == row and orbital == "p")
    d = sum(c for n, orbital, c in shell if n == row - 1 and orbital == "d" and el.block == "d")
    ox = el.common_oxidation_states or []
    return {
        "dopant": symbol, "dopant_Z": el.Z, "dopant_row": row,
        "dopant_group": el.group, "dopant_mass": float(el.atomic_mass),
        "dopant_electronegativity": float(el.X),
        "dopant_valence_s": s, "dopant_valence_p": p, "dopant_valence_d": d,
        "dopant_n_valence": s + p + d, "dopant_max_oxidation": max(ox, default=0),
        "dopant_min_oxidation": min(ox, default=0),
    }


def corrected_energy(energy, charge):
    kappa = 2.8373 * 14.3996 / (2 * 12.7 * 16.4)
    return float(energy) + 5.40 * charge + kappa * charge**2


def compare(result, expected, name):
    expected = expected.loc[result.index, result.columns]
    np.testing.assert_allclose(result.to_numpy(float), expected.to_numpy(float),
                               rtol=1e-8, atol=1e-9, equal_nan=True, err_msg=name)
    print(f"{name} verified: {result.shape[0]} rows, {result.shape[1]} columns.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contributions", type=Path, help="Local JSON export of the contribution records")
    parser.add_argument("--structures", type=Path, help="Local JSON mapping structure IDs to Structure dictionaries")
    args = parser.parse_args()
    if args.structures and not args.contributions:
        parser.error("--structures also requires --contributions")

    records = pd.read_csv(DATA / "records.csv", keep_default_na=False).set_index("identifier")
    expected = pd.read_csv(DATA / "descriptors.csv").set_index("identifier")
    elements = pd.read_csv(DATA / "dopants.csv", keep_default_na=False).set_index("dopant")
    out = ROOT / "outputs" / ("features_" + uuid4().hex[:10])
    out.mkdir(parents=True, exist_ok=False)
    print("Feature output:", out)

    if args.contributions:
        source = json.loads(args.contributions.read_text(encoding="utf-8"))
        if isinstance(source, dict):
            source = source["data"]
        items = {item["identifier"]: item for item in source}
        if len(items) != len(source) or not set(records.index).issubset(items):
            raise ValueError("The export contains duplicate IDs or is missing study records.")
        for key, record in records.iterrows():
            item = items[key]
            data = item["data"]
            q = float(data["charge"]["value"])
            if (record.charge != q or record.defect_type != data["defect"]["type"]
                    or Composition(record.formula) != Composition(item["formula"])):
                raise ValueError(f"Metadata mismatch for {key}")
            records.at[key, "corrected_energy_eV"] = corrected_energy(
                data["energy|uncorrected"]["value"], q)
        records.to_csv(out / "records.csv")
        compare(records[["corrected_energy_eV"]], pd.read_csv(DATA / "records.csv").set_index("identifier"),
                "Corrected targets")

    dopants = pd.DataFrame([dopant_properties(d) for d in sorted(records.Dopant_Element.unique())])
    dopants.to_csv(out / "dopants.csv", index=False)
    compare(dopants.set_index("dopant"), elements, "Dopant descriptors")

    magpie = ElementProperty.from_preset("magpie")
    cache = {f: magpie.featurize(Composition(f)) for f in records.formula.unique()}
    features = pd.DataFrame([cache[f] for f in records.formula], columns=magpie.feature_labels(),
                            index=records.index)
    features.to_csv(out / "magpie.csv")
    compare(features, expected, "Composition descriptors")
    if args.structures:
        structures = json.loads(args.structures.read_text(encoding="utf-8"))
        density = DensityFeatures()
        site = SiteStatsFingerprint(CrystalNNFingerprint.from_preset("ops"), stats=["mean", "std_dev"])
        rows = []
        for key in records.index:
            sid = items[key]["structures"][0]["id"]
            structure = Structure.from_dict(structures[sid])
            rows.append(list(density.featurize(structure)) + list(site.featurize(structure)))
        cols = list(density.feature_labels()) + list(site.feature_labels())
        features = features.join(pd.DataFrame(rows, columns=cols, index=records.index))
        features.to_csv(out / "descriptors.csv")
        compare(features, expected, "Composition and structure descriptors")


if __name__ == "__main__":
    main()
