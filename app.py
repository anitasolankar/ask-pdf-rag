import os
from dotenv import load_dotenv
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import chromadb
import time
from openai import OpenAI, RateLimitError

load_dotenv()

PDF_PATH = "wordpress_complete_guide.pdf"
DB_PATH = ""

# ---------- 1. Load models and database ----------
embed_model = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path=DB_PATH)
collection = client.get_or_create_collection("pdf_docs")


# ---------- 2. Chunking ----------
def chunk_text(text, chunk_size=800, overlap=150):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks


# ---------- 3. Build the database only once ----------
if collection.count() == 0:
    print("Building database from PDF (first run only)...")
    reader = PdfReader(PDF_PATH)
    text = ""
    for page in reader.pages:
        text += (page.extract_text() or "") + "\n"

    chunks = chunk_text(text)
    collection.add(
        documents=chunks,
        embeddings=embed_model.encode(chunks).tolist(),
        ids=[str(i) for i in range(len(chunks))],
    )
    print(f"Stored {len(chunks)} chunks.\n")
else:
    print(f"Database found with {collection.count()} chunks. Skipping PDF processing.\n")


# ---------- 4. Connect to the LLM ----------
llm = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.environ["GROQ_API_KEY"],
)


# ---------- 5. Ask function ----------
def ask(question, top_k=5):
    # 1. Retrieve
    q_emb = embed_model.encode([question]).tolist()
    hits = collection.query(query_embeddings=q_emb, n_results=top_k)
    chunks_used = hits["documents"][0]
    context = "\n\n".join(chunks_used)

    # 2. Build the prompt
    prompt = f"""Answer the question using ONLY the context below.
Include only the points that directly answer the question. Ignore context that is about a different topic.
If the answer is not in the context, say "I don't know."

Context:
{context}

Question: {question}"""

    # 3. Helper that calls the LLM once
    def generate(max_tokens):
        for attempt in range(5):
            try:
                reply = llm.chat.completions.create(
                    model="openai/gpt-oss-20b",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0,
                    max_tokens=max_tokens,
                )
                choice = reply.choices[0]
                return (choice.message.content or "").strip(), choice.finish_reason
            except RateLimitError:
                wait = 10 * (attempt + 1)
                print(f"[rate limit] waiting {wait}s (attempt {attempt + 1}/5)...")
                time.sleep(wait)
        raise RuntimeError("Still rate limited after 5 tries. Wait a minute and run again.")

    # 4. Try once, retry with a bigger budget, then fall back
    answer, reason = generate(4000)
    if not answer:
        answer, reason = generate(5000)
    if not answer:
        print(f"[warn] empty model reply (finish_reason={reason}), using fallback")
        answer = "I don't know."

    return answer, chunks_used


# ---------- 6. Chat loop ----------
if __name__ == "__main__":
    print("Ask questions about your PDF. Type 'exit' to quit.\n")
    
    while True:
        question = input("You: ").strip()
        if question.lower() in ("exit", "quit"):
            print("Goodbye!")
            break
        if not question:
            continue

        answer, sources = ask(question)
        print("\nBot:", answer)

        refused = answer.strip().lower().replace("\u2019", "'").startswith("i don't know")
        if not refused:
            print("\nSources used:")
            for i, chunk in enumerate(sources, start=1):
                print(f"  [{i}] {chunk[:150]}...")
        print()