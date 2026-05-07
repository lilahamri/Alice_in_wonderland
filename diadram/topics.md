```mermaid
flowchart TD
    A["topics (book_id)"] --> B{Cache existe ?}
    B -- Oui --> C["Retourner pickle"]
    B -- Non --> D["get_book + _clean_text"]
    D --> E["stopwords anglais + WordNetLemmatizer"]
    E --> F["Tokeniser, ignorer mots (moins de 3 lettres), stopwords, non-alpha"]
    F --> G["Lemmatiser"]
    G --> H["Découper la liste en 4 parties égales"]
    H --> I["Pour chaque partie i = 1..4"]
    I --> I1["Counter des mots"]
    I --> I2["Prendre les 10 plus fréquents"]
    I --> I3["Stocker dans sujets[i]"]
    I3 --> J["Sauvegarder pickle"]
    J --> K["Retourner sujets"]
```