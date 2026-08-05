from typing import List
from database import calculate_bm25, get_session
import spacy


def tokenize(text: str) -> List[str]:
    nlp = spacy.load("ru_core_news_sm", disable=["ner", "parser"])
    doc = nlp(text.lower())

    processed_query = [
        t.lemma_ for t in doc if not t.is_stop and not t.is_punct and t.is_alpha
    ]

    return processed_query


def bm25_engine(query: str):
    tokenized_query = tuple([tokenize(query)])
    with get_session() as session:
        scores = calculate_bm25(session, query=tokenized_query)

    return scores


if __name__ == "__main__":
    query = "Драматическое снижение числа зарегистрированных на обучение архитектуре"
    results = bm25_engine(query)

    print(results)
