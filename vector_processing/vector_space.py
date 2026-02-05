"""Complitely generated with gemini. I don't have a clue of how it works"""

import lmdb
import numpy as np
import struct


class VectorSpace:
    def __init__(self, db_path, dimension=1024):
        self.dimension = dimension
        # Map size is 1GB by default; adjust based on your needs
        self.env = lmdb.open(db_path, map_size=10**9)

    def _get_next_index(self):
        """Calculates the next available index by checking the database size."""
        with self.env.begin() as txn:
            return txn.stat()["entries"]

    def add_embedding(self, vector):
        """
        Stores a 1024-d vector and returns its index.
        """
        if list(vector.shape) != [self.dimension]:
            raise ValueError(f"Vector must be {self.dimension} dimensions")

        # Get next index and convert to bytes (Big-endian for sorting)
        idx = self._get_next_index()
        key = struct.pack(">Q", idx)

        # Convert numpy array to raw bytes
        value = vector.astype(np.float32).tobytes()

        with self.env.begin(write=True) as txn:
            txn.put(key, value)

        return idx

    def get_all_normalized(self):
        """
        Retrieves all vectors from LMDB, stacks them into a matrix,
        and returns the L2-normalized version.
        """
        vectors = []
        keys = []

        with self.env.begin() as txn:
            cursor = txn.cursor()
            for key, buf in cursor:
                # 1. Convert raw bytes to numpy array
                vec = np.frombuffer(buf, dtype=np.float32)
                vectors.append(vec)
                # Decode key back to int if needed for metadata matching
                keys.append(struct.unpack(">Q", key)[0])

        if not vectors:
            return None, None

        # 2. Stack into a 2D matrix (N, 1024)
        X = np.vstack(vectors)

        # 3. L2 Normalization: divide each vector by its Euclidean length
        # We add a tiny epsilon (1e-9) to avoid division by zero
        norms = np.linalg.norm(X, axis=1, keepdims=True)
        X_normalized = X / (norms + 1e-9)

        return X_normalized, keys


if __name__ == "__main__":
    db = VectorSpace("embeddings_db")
    sample_vector = np.random.rand(1024).astype(np.float32)

    # stored_idx = db.add_embedding(sample_vector)
    # print(f"Stored vector at index: {stored_idx}")

    vectors = db.get_all_normalized()
    print(vectors)
