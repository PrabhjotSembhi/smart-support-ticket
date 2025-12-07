from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

def embed(text: str):
    return model.encode(text)

if __name__ == "__main__":
    v = embed("I can't login after resetting my password.")
    print("Embedding shape:", v.shape)
