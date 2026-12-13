"""Analyse des ventes d'Ames, entraînement des modèles, graphiques.

Utilisation : pip install -r requirements.txt  puis  python analyse.py
Produit results.json et assets/charts/*.svg (lus ensuite par build.py).
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, cross_val_predict, cross_val_score, train_test_split

ROOT = Path(__file__).resolve().parent
CHARTS = ROOT / "assets" / "charts"
SEED = 42
SQFT = 0.09290304  # 1 pied carré en m²

SURFACES, QUALITIES, YEARS, GARAGES = [80, 110, 150, 200, 250], [5, 6, 7, 8], [1950, 1980, 2005], [0, 1, 2]
MULTI = ["surface", "qualite", "annee", "sous_sol", "garage", "sdb", "terrain"]
SMALL = ["surface", "qualite", "annee", "garage"]  # variables du formulaire


def load() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(ROOT / "data" / "ames.csv")
    df = raw[raw["Sale Condition"] == "Normal"]
    normal = len(df)
    df = df[df["Gr Liv Area"] <= 4000]  # recommandation de l'auteur du jeu de données
    out = pd.DataFrame({
        "prix": df["SalePrice"],
        "surface": df["Gr Liv Area"] * SQFT,
        "qualite": df["Overall Qual"],
        "annee": df["Year Built"],
        "sous_sol": df["Total Bsmt SF"] * SQFT,
        "garage": df["Garage Cars"],
        "sdb": df["Full Bath"],
        "terrain": df["Lot Area"] * SQFT,
        "quartier": df["Neighborhood"],
        "vente": df["Yr Sold"],
    })
    before = len(out)
    out = out.dropna()
    info = {"total": len(raw), "non_normales": len(raw) - normal, "trop_grandes": normal - before,
            "incompletes": before - len(out), "utilisees": len(out),
            "annees": [int(out["vente"].min()), int(out["vente"].max())]}
    return out, info


def log_linear():
    return TransformedTargetRegressor(regressor=LinearRegression(), func=np.log, inverse_func=np.exp)


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(CHARTS / f"{name}.svg", metadata={"Date": None})
    plt.close(fig)


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"svg.hashsalt": "ames", "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25})
    df, info = load()
    train, test = train_test_split(df, test_size=.2, random_state=SEED)
    folds = KFold(5, shuffle=True, random_state=SEED)

    candidates = [("Référence : prix médian", DummyRegressor(strategy="median"), ["surface"]),
                  ("Régression linéaire simple (surface)", LinearRegression(), ["surface"]),
                  ("Régression linéaire multiple (7 variables)", LinearRegression(), MULTI),
                  ("Multiple sur le logarithme du prix", log_linear(), MULTI),
                  ("Modèle du formulaire (4 variables, log)", log_linear(), SMALL)]
    models = []
    for name, model, cols in candidates:
        cv = -cross_val_score(model, train[cols], train["prix"], cv=folds,
                              scoring="neg_mean_absolute_error")
        model.fit(train[cols], train["prix"])
        pred = model.predict(test[cols])
        models.append({"nom": name, "cv_mae": float(cv.mean()),
                       "mae": float(mean_absolute_error(test["prix"], pred)),
                       "rmse": float(root_mean_squared_error(test["prix"], pred)),
                       "r2": float(r2_score(test["prix"], pred))})

    # Intervalle à 80 % : erreurs relatives en validation croisée (entraînement seul),
    # puis contrôle de la couverture sur le jeu de test.
    form = log_linear()
    oof = cross_val_predict(form, train[SMALL], train["prix"], cv=folds)
    low, high = np.quantile(train["prix"] / oof, [.1, .9])
    form.fit(train[SMALL], train["prix"])
    test_pred = form.predict(test[SMALL])
    coverage = float(((test["prix"] >= test_pred * low) & (test["prix"] <= test_pred * high)).mean())

    grid = []
    for s in SURFACES:
        for q in QUALITIES:
            for y in YEARS:
                for g in GARAGES:
                    value = float(form.predict(pd.DataFrame([[s, q, y, g]], columns=SMALL))[0])
                    similar = int((df["surface"].between(s - 15, s + 15) & (df["qualite"] == q)
                                   & df["annee"].between(y - 15, y + 15) & (df["garage"] == g)).sum())
                    grid.append({"s": s, "q": q, "y": y, "g": g, "prix": round(value, -3),
                                 "bas": round(value * low, -3), "haut": round(value * high, -3),
                                 "comparables": similar})

    k = lambda v, _: f"{v / 1000:.0f} k$"
    money = matplotlib.ticker.FuncFormatter(k)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(df["prix"], bins=40, color="#1f6f5c")
    ax.axvline(df["prix"].median(), color="#c2571a", lw=2, label="Médiane")
    ax.xaxis.set_major_formatter(money)
    ax.set(xlabel="Prix de vente", ylabel="Nombre de ventes")
    ax.legend()
    save(fig, "distribution")

    simple = LinearRegression().fit(train[["surface"]], train["prix"])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.scatter(df["surface"], df["prix"], s=8, alpha=.35, color="#1f6f5c")
    xs = pd.DataFrame({"surface": np.linspace(df["surface"].min(), df["surface"].max(), 100)})
    ax.plot(xs, simple.predict(xs), color="#c2571a", lw=2, label="Régression simple")
    ax.yaxis.set_major_formatter(money)
    ax.set(xlabel="Surface habitable (m²)", ylabel="Prix de vente")
    ax.legend()
    save(fig, "surface")

    medians = df.groupby("quartier")["prix"].agg(["median", "size"])
    medians = medians[medians["size"] >= 30].sort_values("median")
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh([f"{i} ({n})" for i, n in zip(medians.index, medians["size"])], medians["median"], color="#1f6f5c")
    ax.xaxis.set_major_formatter(money)
    ax.set(xlabel="Prix médian (quartiers d’au moins 30 ventes)")
    save(fig, "quartiers")

    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.scatter(test["prix"], test_pred, s=10, alpha=.45, color="#1f6f5c")
    top = max(test["prix"].max(), test_pred.max())
    ax.plot([0, top], [0, top], color="#c2571a", lw=1.5, label="Prédiction parfaite")
    ax.xaxis.set_major_formatter(money)
    ax.yaxis.set_major_formatter(money)
    ax.set(xlabel="Prix réel (jeu de test)", ylabel="Prix estimé")
    ax.legend()
    save(fig, "predictions")

    results = {"donnees": info, "mediane": float(df["prix"].median()),
               "surface_mediane": float(df["surface"].median()),
               "train": len(train), "test": len(test), "modeles": models,
               "couverture": coverage, "grille": grid,
               "choix": {"surface": SURFACES, "qualite": QUALITIES, "annee": YEARS, "garage": GARAGES}}
    (ROOT / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in results.items() if k != "grille"}, ensure_ascii=False, indent=1))
    print("comparables < 10 :", sum(c["comparables"] < 10 for c in grid), "/", len(grid))


if __name__ == "__main__":
    main()
