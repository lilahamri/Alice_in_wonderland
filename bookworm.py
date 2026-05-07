##IMPORTS

import json  
import re
import requests
import pickle     ##sauvegarde des objects python dans des fichiers binnaires
from pathlib import Path
from collections import Counter
import argparse
import math

import spacy  ##reconnaissance d'entités (personnages et lieux) bibliothèque de traitement du langage naturel 
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer       
from sumy.summarizers.text_rank import TextRankSummarizer

from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize
import nltk
nltk.download('punkt', quiet=True)
nltk.download('stopwords', quiet=True)
nltk.download('wordnet', quiet=True)

try:
    import enchant
    ENCHANT_AVAILABLE = True
except ImportError:                  ##optionnel le code peut continuer sans enchant
    ENCHANT_AVAILABLE = False
    print("enchant non installé, le filtrage des mots communs sera désactivé.")

try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Modèle spaCy manquant. Installe-le avec : python -m spacy download en_core_web_sm")
    exit(1)
    
## CACHE

class Cache:                                        ## stocke les résultats annalysées et les texts bruts télécharger
    def __init__(self):
        self.cache_dir = Path("cache")
        self.cache_dir.mkdir(exist_ok=True) 
        self.books_dir = Path("BOOKS")
        self.books_dir.mkdir(exist_ok=True)

    def get_book(self, book_id):
        fichier = self.books_dir / f"{book_id}.txt"
        if not fichier.exists():
            print(f"Téléchargement du livre {book_id}...")
            urls = [ 
                f"https://www.gutenberg.org/files/{book_id}/{book_id}-0.txt",               ## format possible
                f"https://www.gutenberg.org/files/{book_id}/{book_id}.txt",
            ]
            for url in urls:
                try:
                    r = requests.get(url, timeout=10) ##pour pas bloquer trop longtemps
                    if r.status_code == 200:
                        with open(fichier, 'w', encoding='utf-8') as f:
                            f.write(r.text)
                        print("Téléchargé.")
                        break
                except:
                    continue
            else:
                print("Impossible de télécharger le livre.")
                return None
        with open(fichier, 'r', encoding='utf-8') as f:
            return f.read()
## CLEAN TEXT
    def _clean_text(self, text):
        lignes = []
        dedans = False
        for ligne in text.split('\n'):     ##parcourt chaque ligne en coupznt sur les retours à laligne
            if "*** START OF THE PROJECT GUTENBERG" in ligne:     ##extraire uniquement le contenu 
                dedans = True
                continue
            if "*** END OF THE PROJECT GUTENBERG" in ligne:
                break
            if dedans:
                if not re.match(r'^\s*(chapter\s+[ivxlcdm\d]+\.?|[ivxlcdm]+|\d+)\s*$', ligne.strip(), re.I):   ##supprimer les qui sont que des titres ou des chapitres 
                    lignes.append(ligne)
        texte_propre = '\n'.join(lignes)
        texte_propre = re.sub(r'[^\w\s\.\,\!\?\'\-\"\n]', ' ', texte_propre)      ## garder lettres chiffres et poonctuation simple et remplacer les autres caractère par des espaces
        texte_propre = re.sub(r'\n\s*\n', '\n\n', texte_propre)
        return texte_propre

##MATADONNEES

    def get_metadata(self, book_id):                        ##récupère les métadonnées du livre à partir de l'API Gutendex 
        cache_file = self.cache_dir / f"metadata_{book_id}.json"
        if cache_file.exists():                                       ## cache des métadonnées pour éviter les appel réseau répétés
            with open(cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)

        try:
            r = requests.get(f"https://gutendex.com/books/{book_id}", timeout=5) ##gutendex = API pour Gutenberg et on filtre 
            if r.status_code == 200:
                data = r.json()
                auteurs = ", ".join(a.get('name', 'Inconnu') for a in data.get('authors', [])) or "Inconnu"          ##extrait nom auteur  
                sujets = data.get('subjects', [])                                                         ##recupere la liste des sujet
                etageres = ", ".join(s for s in sujets if not any(x in s.lower() for x in ['fiction', 'literature', 'story']))
                info = {
                    "title": data.get('title', f"Livre {book_id}"),
                    "authors": auteurs,
                    "bookshelves": etageres[:200] 
                }
                with open(cache_file, 'w', encoding='utf-8') as f:
                    json.dump(info, f)          ##sauvaugarde au format json
                return info
        except:
            pass

        info = {"title": f"Livre {book_id}", "authors": "Inconnu", "bookshelves": ""}
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(info, f)
        return info
    
##LEXDIV

    def lexdiv(self, book_id):
        cache_file = self.cache_dir / f"lexdiv_{book_id}.pkl"
        if cache_file.exists():
            return pickle.load(open(cache_file, 'rb'))         

        text = self.get_book(book_id)
        if not text:
            return {"error": "Livre non trouvé"}

        text = self._clean_text(text).lower()
        mots = [mot for mot in word_tokenize(text) if mot.isalpha()] ## découpe en mots   ##isalpha = grade que les vrai mot supprime chiffre et ponctuation
        tok = len(mots)   
        unique = set(mots) 
        typ = len(unique)   
        freq = Counter(mots)  
        hap = sum(1 for v in freq.values() if v == 1) 

        result = {
            "tok": tok,     ##nombre total mots
            "typ": typ,      ##compte nombre mot unique
            "hap": hap,     ##compte nombre mot qui apparait une seule fois
            "ttr": round(typ / tok, 4) if tok else 0,          ## rapport entre mots unique et total
            "mwl": round(sum(len(m) for m in mots) / tok, 2) if tok else 0,  ## longueur moyenne des mots
            "mwf": round(tok / typ, 2) if typ else 0           ## fréquence moyenne des mots
        }
        pickle.dump(result, open(cache_file, 'wb'))
        return result

##TOPICS

    def topics(self, book_id):
        cache_file = self.cache_dir / f"topics_{book_id}.pkl"
        if cache_file.exists():
            return pickle.load(open(cache_file, 'rb'))

        text = self.get_book(book_id)
        if not text:
            return {}

        text = self._clean_text(text)
        stop = set(stopwords.words('english'))   ## supprime les mots vide (the, and..)
        lemm = WordNetLemmatizer()   ## ramène les mots a leur racine (running -> run)

        mots = word_tokenize(text.lower())
        mots_propres = []
        for m in mots:
            if m.isalpha() and len(m) >= 3 and m not in stop:   ## filtre les mots trop court 
                mots_propres.append(lemm.lemmatize(m))

        if len(mots_propres) < 4:
            return {1: [], 2: [], 3: [], 4: []}

        taille = len(mots_propres) // 4        ##divise le livre en 4 partie permet de récupérer les mots les plus récurrent pour voir l'évolution du livre
        sujets = {}
        for i in range(4):                  
            debut = i * taille
            fin = (i + 1) * taille if i < 3 else len(mots_propres)
            partie = mots_propres[debut:fin]
            compteur = Counter(partie)
            sujets[i+1] = [mot for mot, _ in compteur.most_common(10)]

        pickle.dump(sujets, open(cache_file, 'wb'))
        return sujets
    
##ENTITIES

    def entities(self, book_id):
        cache_file = self.cache_dir / f"entities_{book_id}.pkl"
        if cache_file.exists():
            return pickle.load(open(cache_file, 'rb'))

        text = self.get_book(book_id)
        if not text:
            return {"characters": [], "locations": []}

        text = self._clean_text(text)
        doc = nlp(text[:500000])         ##analyse les 500 000 premiers caractère avec spacy

        if ENCHANT_AVAILABLE:                   ## filtre les mots communs pour éviter les faux positifs 
            try:
                dictionary = enchant.Dict("en_US")
                def is_common_word(word):
                    return dictionary.check(word.lower())
            except:
                def is_common_word(word):
                    return False
        else:
            def is_common_word(word):
                return False

        pers = set()
        lieux = set()
        for ent in doc.ents:
            e = ent.text.strip()
            if (len(e) < 2
                    or '\n' in e or '\r' in e
                    or not e[0].isupper()
                    or re.search(r"n['\u2019]t", e.lower()) ## filtrage mot trop court, sans majuscules, nombre romains, phrase entière, mots très long, mot commun pour éviter les fauc positifs
                    or re.match(r'^[ivxlcdm\s]+$', e.lower(), re.I)
                    or re.match(r'^[A-Z]\s', e)
                    or re.match(r'^[A-Z]\.\s', e)
                    or re.search(r"\s's?$", e.lower())
                    or len(e.split()) > 4
                    or (len(e.split()) == 1 and is_common_word(e))):
                continue

            if ent.label_ == "PERSON":   ##personnage 
                pers.add(e)
            elif ent.label_ in {"GPE", "LOC", "FAC"}: ##GPE = entité géopolitique, LOC= lieux non politique, FAC= batîment et infrastructure
                lieux.add(e)

        texte_complet = text.lower()
    
        def compter(entite):   ##compter les occurences en incluant les formes possessives 
            base = entite.lower()
            return texte_complet.count(base) + texte_complet.count(base + "'s") + texte_complet.count(base + "’s")

        pers_final = {p for p in pers if compter(p) >= 3}   ##garder les entités qui apparaissent suffisamment
        lieux_final = {l for l in lieux if compter(l) >= 2}

        pers_list = sorted(pers_final)
        for i, p1 in enumerate(pers_list):
            for p2 in pers_list[i+1:]:
                if p1 in p2:
                    pers_final.discard(p1)
                elif p2 in p1:
                    pers_final.discard(p2)

        result = {
            "characters": sorted(pers_final)[:30],
            "locations": sorted(lieux_final)[:15]
        }
        pickle.dump(result, open(cache_file, 'wb'))
        return result

##SUMMARIZE

    def summarize(self, book_id):
        cache_file = self.cache_dir / f"summarize_{book_id}.pkl"
        if cache_file.exists():
            return pickle.load(open(cache_file, 'rb'))

        text = self.get_book(book_id)
        if not text:
            return ""

        text = self._clean_text(text)
        if len(text) > 50000:
            text = text[:50000]

        parser = PlaintextParser.from_string(text, Tokenizer("english")) ##utilise sumy pour faire un résumé du livre en se basant sur la similarité des phrases et l'importance des mots dans le texte
        summarizer = TextRankSummarizer()        ##algorithme basée sur la similaritée des phrases
        resume = summarizer(parser.document, 3) 
        texte_resume = " ".join(str(s) for s in resume)

        pickle.dump(texte_resume, open(cache_file, 'wb'))
        return texte_resume

##SIMILAR

    def similar(self, book_id):
        cache_file = self.cache_dir / f"similar_{book_id}.pkl"
        if cache_file.exists():
            return pickle.load(open(cache_file, 'rb'))

        mots_actuels = self._get_word_set(book_id)  
        if not mots_actuels:
            return []

        vec_actuel = Counter(mots_actuels)

        autres = [f.stem for f in self.books_dir.glob("*.txt") if f.stem != book_id]
        scores = []

        for bid in autres:
            mots_autres = self._get_word_set(bid)  
            if mots_autres:
                vec_autre = Counter(mots_autres)

            
                communs = set(vec_actuel.keys()) & set(vec_autre.keys())
                dot = sum(vec_actuel[m] * vec_autre[m] for m in communs)  ## vectoriser et faire la similarité cosinus entre les deux livres en utilisant les fréquences des mots

                norm_a = math.sqrt(sum(v*v for v in vec_actuel.values()))  ## norme du vecteur actuel
                norm_b = math.sqrt(sum(v*v for v in vec_autre.values())) ## norme du vecteur autre
                print(vec_autre)
                print(vec_actuel)
    
                if norm_a > 0 and norm_b > 0: ## éviter division par zéro
                    sim = dot / (norm_a * norm_b) ##similarité cosinus entre les deux livres

                    meta = self.get_metadata(bid)
                    scores.append((meta['title'], sim))

        scores.sort(key=lambda x: x[1], reverse=True)
        result = [titre for titre, _ in scores[:5]]

        pickle.dump(result, open(cache_file, 'wb'))
        return result

## GET WORDS

    def _get_word_set(self, book_id):          ## récupère l'ensemble des mots uniques du livre pour la similarité
        cache_file = self.cache_dir / f"wordset_{book_id}.pkl"
        if cache_file.exists():
            return pickle.load(open(cache_file, 'rb'))
        text = self.get_book(book_id)
        if not text:
            return set()
        text = self._clean_text(text).lower()
        mots = set(re.findall(r'\b[a-z]{4,}\b', text))    ##récupère tous les mots de plus de 4 lettres
        pickle.dump(mots, open(cache_file, 'wb'))
        return mots
    
## CARD

    def card(self, book_id):
        meta = self.get_metadata(book_id)
        return {
            "info": {
                "id": book_id,
                "authors": meta['authors'],
                "bookshelves": meta['bookshelves']
            },
            "lexdiv": self.lexdiv(book_id),
            "topics": self.topics(book_id),
            "entities": self.entities(book_id),
            "summary": self.summarize(book_id),
            "similar": self.similar(book_id)
        }


def main():
    parser = argparse.ArgumentParser(description="BookWorm - analyse de livres Gutenberg") ##interface en ligne de commande pour accéder aux différentes fonctionnalités du cache
    parser.add_argument("--lexdiv", help="ID du livre")
    parser.add_argument("--topics", help="ID du livre")
    parser.add_argument("--entities", help="ID du livre")
    parser.add_argument("--summarize", help="ID du livre")
    parser.add_argument("--similar", help="ID du livre")
    parser.add_argument("--card", help="ID du livre")
    args = parser.parse_args()

    cache = Cache()

    try:
        if args.lexdiv:
            print(json.dumps(cache.lexdiv(args.lexdiv), indent=2))
        elif args.topics:
            print(json.dumps(cache.topics(args.topics), indent=2))
        elif args.entities:
            print(json.dumps(cache.entities(args.entities), indent=2))
        elif args.summarize:
            print(cache.summarize(args.summarize))
        elif args.similar:
            print(json.dumps(cache.similar(args.similar), indent=2))
        elif args.card:
            print(json.dumps(cache.card(args.card), indent=2, ensure_ascii=False))
        else:
            parser.print_help()
    except Exception as e:
        print(f"Erreur : {e}")


if __name__ == "__main__":
    main()