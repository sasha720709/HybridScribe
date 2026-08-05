import os
import numpy as np
from typing import List
from openai import OpenAI
from dotenv import load_dotenv

from vector_processing import VectorSpace
from database import extract_chunks_for_semantics, get_session

load_dotenv()
storage = VectorSpace("embeddings_db")
vectors_matrix, vector_ids = storage.get_all_normalized()


def get_query_embedding(query: str) -> List[float]:
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

    response = client.embeddings.create(
        input=query, model="text-embedding-3-large", dimensions=1024
    )

    return response.data[0].embedding


def semantic_search_engine(query):
    query_vector = get_query_embedding(query)

    norm_query = query_vector / (np.linalg.norm(query_vector) + 1e-9)
    similarities = np.dot(vectors_matrix, norm_query)
    top_k_indices = np.argsort(similarities)[::-1]

    semantic_search_by_chunk_indexes = []
    for idx in top_k_indices:
        if similarities[idx] > 0.0001:
            semantic_search_by_chunk_indexes.append(
                tuple([vector_ids[idx], similarities[idx]])
            )

    with get_session() as session:
        rows = extract_chunks_for_semantics(
            session, vectors=semantic_search_by_chunk_indexes
        )

    idx_to_id_map = {row.vector_index: row.chunk_id for row in rows}
    final_results = []

    for v_index, score in semantic_search_by_chunk_indexes:
        c_id = idx_to_id_map.get(v_index)
        if c_id is not None:
            final_results.append((c_id, score))

    return final_results


if __name__ == "__main__":
    query = "Драматическое снижение числа зарегистрированных на обучение архитектуре"
    results = semantic_search_engine(query)
    print(results)
