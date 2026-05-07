# BookWorm

## Objectif

BookWorm est un outil CLI qui analyse des livres issus de Project Gutenberg pour en extraire des informations structurées :

* diversité lexicale,
* thèmes,
* entités (personnages / lieux),
* résumé,
* similarité entre livres.

L’objectif est de transformer un texte brut en **informations exploitables rapidement**, avec un pipeline léger et performant.

---

# Architecture

Le projet repose sur une seule classe centrale :

```python
class Cache
```

Cette classe gère :

* téléchargement des livres,
* nettoyage du texte,
* traitements NLP,
* mise en cache des résultats.

👉 Toute la logique métier est centralisée ici.

---

# Principe clé : le cache

Chaque traitement est sauvegardé dans `cache/` :

* évite les recalculs coûteux,
* améliore fortement les performances,
* rend le système déterministe.

Formats utilisés :

* `.pkl` → résultats NLP
* `.json` → métadonnées

---

# Pipeline global

1. Appel CLI
2. Vérification du cache
3. Si absent :

   * téléchargement du livre
   * nettoyage du texte
   * traitement NLP
   * sauvegarde
4. Retour du résultat

Ce pipeline est identique pour toutes les fonctionnalités.

---

# Traitements principaux

## 1. Nettoyage du texte

Méthode : `_clean_text`

Rôle :

* supprimer les headers/footers Gutenberg,
* supprimer les titres de chapitres,
* normaliser le texte.

👉 Étape critique : conditionne la qualité de toutes les analyses.

---

## 2. Diversité lexicale (`lexdiv`)

Traitement :

* tokenisation,
* filtrage (mots alphabétiques),
* calcul de métriques :

| métrique | rôle                 |
| -------- | -------------------- |
| tok      | volume du texte      |
| typ      | richesse vocabulaire |
| hap      | rareté               |
| ttr      | diversité            |
| mwl      | complexité           |
| mwf      | répétition           |

👉 Permet de caractériser le style et la complexité d’un texte.

---

## 3. Extraction de thèmes (`topics`)

Pipeline :

* suppression des stopwords,
* lemmatisation,
* filtrage des mots,
* découpage du texte en 4 segments,
* extraction des mots les plus fréquents par segment.

👉 Le découpage permet d’observer l’évolution du contenu dans le livre.

---

## 4. Entités nommées (`entities`)

Pipeline :

* analyse spaCy (NER),
* filtrage agressif (bruit, mots communs, formats invalides),
* comptage des occurrences,
* suppression des entités peu fréquentes,
* déduplication.

Choix importants :

* limitation à 500k caractères → performance,
* seuils d’occurrence → réduction des faux positifs.

👉 Résultat : liste fiable de personnages et lieux principaux.

---

## 5. Résumé (`summarize`)

Méthode :

* TextRank (non supervisé),
* extraction des phrases les plus importantes.

Contraintes :

* texte limité à 50k caractères → rapidité.

👉 Compromis volontaire entre vitesse et qualité.

---

## 6. Similarité (`similar`)

Méthode :

* extraction d’un ensemble de mots (≥ 4 lettres),
* calcul de similarité de Jaccard :

```
similarité = intersection / union
```

* comparaison avec les autres livres disponibles.

👉 Choix simple mais rapide et suffisant sans modèles lourds.

---

## 7. Book Card (`card`)

Agrège toutes les analyses :

* métadonnées,
* lexdiv,
* topics,
* entities,
* résumé,
* similarité.

👉 C’est la sortie principale du projet.

---

# Choix techniques

## NLP léger

* spaCy → NER
* NLTK → preprocessing
* TextRank → résumé

👉 Pas de modèles lourds → rapidité et simplicité.

---

## Robustesse

* gestion multi-URL pour Gutenberg,
* fallback en cas d’erreur API,
* dépendances optionnelles (enchant).

---

## Performance

* cache systématique,
* limitation des tailles de texte,
* pré-calcul des ensembles de mots.

---

# Limites

* NER dépend du modèle spaCy small → précision limitée.
* Similarité basée uniquement sur des mots → approche naïve.
* Résumé extractif → pas de compréhension sémantique.
* Pas de gestion multi-langue.

---

# Conclusion

Le projet repose sur une logique simple mais efficace :

* pipeline clair,
* cache optimisé,
* traitements NLP ciblés.

Il privilégie :

* la performance,
* la robustesse,
* la lisibilité.

Plutôt que la complexité algorithmique.
