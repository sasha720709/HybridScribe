import spacy
from collections import Counter

from schemas import InvertedIndexSchema

nlp = spacy.load("ru_core_news_sm", disable=["ner", "parser"])


def lemming_text(text_chunk: str, index: int):

    doc = nlp(text_chunk.lower())
    lemmas = [t.lemma_ for t in doc if not t.is_stop and not t.is_punct and t.is_alpha]

    word_counts = Counter(lemmas)
    index_models = [
        InvertedIndexSchema(term=word, chunk_index=index, tf=count)
        for word, count in word_counts.items()
    ]
    return index_models
