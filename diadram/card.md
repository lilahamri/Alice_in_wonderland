```mermaid
flowchart TD
    A["card(book_id)"] --> B["get_metadata"]
    B --> B1["Appel Gutenex / cache JSON"]
    B1 --> B2["extraire title, authors, bookshelves"]
    B2 --> C["Appeler lexdiv"]
    C --> C1["résultat"]
    D["Appeler topics"] --> D1["résultat"]
    E["Appeler entities"] --> E1["résultat"]
    F["Appeler summarize"] --> F1["résultat"]
    G["Appeler similar"] --> G1["résultat"]
    C1 --> H["Aggréger dans un dict"]
    D1 --> H
    E1 --> H
    F1 --> H
    G1 --> H
    H --> I["Retourner JSON complet"]
```