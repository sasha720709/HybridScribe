import os
from openai import OpenAI
from dotenv import load_dotenv
import numpy as np

from schemas import MetaDataSchema
from .vector_space import VectorSpace

load_dotenv()

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


def embed_chunk(text: str, meta: MetaDataSchema):
    if text:
        prefixed_text = f"Название статьи: {meta.title}. Аннотация: {meta.annotation} Содержание части статьи: {text}"
        try:
            response = client.embeddings.create(
                input=prefixed_text, model="text-embedding-3-large", dimensions=1024
            )

            vector = np.array(response.data[0].embedding)
            db = VectorSpace("embeddings_db")
            index = db.add_embedding(vector)

            return int(index)
        except Exception as e:
            print(f"!!! Error in text embedding and database inserting: {e}")
    else:
        print("!!! No text found to embed !!!")
        return None
