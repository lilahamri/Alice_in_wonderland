```mermaid
flowchart TD
    A["entities(book_id)"] --> B{"Cache existe ?"}
    B -- Oui --> C["Retourner pickle"]
    B -- Non --> D["get_book + _clean_text"]
    D --> E["Garder les 500000 premiers caractères"]
    E --> F["nlp() avec modèle en_core_web_sm"]
    F --> G["Parcourir doc.ents"]
    G --> H{"Filtres sur entité"}
    H --> H1["Longueur >= 2, commence par majuscule"]
    H --> H2["Pas de saut de ligne, pas trop longue"]
    H --> H3["Si enchant disponible, ignorer mots communs"]
    H --> H4["Éviter faux positifs (n't, chiffres romains, etc.)"]
    H -- Accepté --> I{"Label == PERSON ?"}
    I -- Oui --> J["Ajouter à pers"]
    I -- Non --> K{"Label in GPE, LOC, FAC ?"}
    K -- Oui --> L["Ajouter à lieux"]
    J --> M
    L --> M
    K -- Non --> G
    H -- Rejeté --> G
    M["Compter occurrences réelles dans tout le texte"] --> N["Garder pers avec >= 3 occurrences, lieux avec >= 2"]
    N --> O["Supprimer les redondances (ex: 'Alice' vs 'Alice\\'s')"]
    O --> P["Limiter à 30 pers, 15 lieux"]
    P --> Q["Sauvegarder pickle"]
    Q --> R["Retourner dict"]
```