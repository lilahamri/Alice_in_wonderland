```mermaid
flowchart TD
    A["summarize(book_id)"] --> B{Cache existe ?}
    B -- Oui --> C["Retourner pickle"]
    B -- Non --> D["get_book + _clean_text"]
    D --> E["Limiter à 50000 caractères"]
    E --> F["PlaintextParser avec Tokenizer anglais"]
    F --> G["GTextRankSummarizer"]
    G --> H["summarizer(document, 3) -> 3 phrases"]
    H --> I["Concatener en une chaine"]
    I --> J["Sauvegarder pickle"]
    J --> K["Retourner résumé"]
```