```mermaid
flowchart TD
    A["lexdiv(book_id)"] --> B["Cache existe ?"]
    B -- Oui --> C["Retourner pickle"]
    B -- Non --> D["get_book: télécharger ou lire .txt"]
    D --> E["_clean_text: supprimer Gutenberg, chapitres, nettoyer caractères"]
    E --> F["Passer en minuscules"]
    F --> G["word_tokenize + garder .isalpha"]
    G --> H["Calculer:"]
    H --> H1["tok = nombre total de mots"]
    H --> H2["typ = nombre de mots uniques"]
    H --> H3["hap = mots apparaissant 1 fois"]
    H --> H4["ttr = typ/tok"]
    H --> H5["mwl = longueur moyenne des mots"]
    H --> H6["mwf = tok/typ"]
    H6 --> I["Sauvegarder pickle"]
    I --> J["Retourner dict"]
```