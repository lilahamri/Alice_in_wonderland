```mermaid
flowchart TD
    A["similar(book_id)"] --> B{"Cache existe ?"}
    B -- Oui --> C["Retourner pickle"]
    B -- Non --> D["_get_word_set(book_id)"]
    D --> D1["get_book + _clean_text"]
    D1 --> D2["Extraire tous les mots >= 4 lettres"]
    D2 --> D3["Retourner set"]
    D3 --> E["Lister les autres IDs .txt dans BOOKS/"]
    E --> F["Pour chaque autre bid"]
    F --> F1["_get_word_set(bid)"]
    F1 --> F2["Intersection / Union"]
    F2 --> F3["Calculer similarité Jaccard"]
    F3 --> F4["Stocker (titre, score)"]
    F4 --> G["Trier par score décroissant"]
    G --> H["Garder les 5 premiers titres"]
    H --> I["Sauvegarder pickle"]
    I --> J["Retourner liste"]
```