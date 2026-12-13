# Estimateur de prix de maisons (Ames, Iowa)

Projet pédagogique : analyse de ventes réelles, régression linéaire et site statique sans JavaScript.

## Utilisation (Windows)

```powershell
python build.py        # génère dist/ (aucun paquet nécessaire)
start dist\index.html
python test_site.py    # vérifications
```

Pour refaire l'analyse (Python 3.12+) :

```powershell
pip install -r requirements.txt
python analyse.py      # recrée results.json et les graphiques
```

## Publier 

Créez un dépôt vide `estimateur-maisons`, puis :

```powershell
git init -b main
git add .
git commit -m "Estimateur de prix de maisons"
git remote add origin https://github.com/KolyCamara/estimateur-maisons.git
git push -u origin main
```

Sur Vercel : **Add New > Project**, importez le dépôt, puis **Deploy** sans changer les réglages.

## Données

`data/ames.csv` : Dean De Cock, « Ames, Iowa: Alternative to the Boston Housing Data as an End of Semester
Regression Project », Journal of Statistics Education, vol. 19, n° 3, 2011. Copie utilisée :
https://github.com/wblakecannon/ames
