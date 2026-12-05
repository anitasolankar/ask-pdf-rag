# Ask My PDF: a RAG chatbot over a PDF

A command-line chatbot that answers questions from a PDF document using Retrieval-Augmented Generation (RAG). It only answers from the document, and says "I don't know" when the answer is not there.

I built it as my first Gen AI project. It was tested on a WordPress guide, but it works with any text-based PDF.

## How it works

PDF -> extract text -> split into chunks -> embeddings -> Chroma vector database   (built once)

Question -> embedding -> top-K closest chunks -> prompt ("answer ONLY from this context")
         -> LLM (Groq) -> answer + the source chunks it used


| Step | Tool |
|---|---|
| PDF text extraction | `pypdf` |
| Chunking | Fixed-size chunks of 800 characters with 150 overlap |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`), runs locally |
| Vector database | Chroma (saved on disk in `db/`) |
| LLM | `openai/gpt-oss-20b` on Groq's free tier, called through the `openai` Python library |
| Retrieval | Top 5 chunks (`top_k=5`) |

## Features

- Terminal chat loop
- Shows the source chunks used for every answer
- Persistent vector database, so the PDF is processed only on the first run
- Refuses to answer when the context does not contain the answer
- Retries and a safe fallback when the model returns an empty reply
- Automatic retry with waiting when Groq's rate limit is hit
- Evaluation script with 25 test questions

## Setup (Windows PowerShell)

1. Clone the repository and open the folder.
2. Create and activate a virtual environment:

powershell

python -m venv venv
.\venv\Scripts\Activate.ps1


3. Install the packages:

powershell

python -m pip install -r requirements.txt


4. Get a free API key from https://console.groq.com/keys
5. Create a file named `.env` in the project folder with one line:

```
GROQ_API_KEY=your_key_here
```

6. Put your PDF in the project folder and set `PDF_PATH` at the top of `app.py`.
7. Run it:

```powershell
python app.py
```

The first run builds the database, which takes a little while. Later runs start almost instantly.

**Important:** delete the `db/` folder whenever you change the PDF, the chunk size, the overlap, or the embedding model. Otherwise the app keeps using the old chunks.

```powershell
Remove-Item -Recurse -Force db
```

## Evaluation

`eval.py` runs 25 fixed questions and scores three things separately:

- **Retrieval hit rate:** did the retrieved chunks contain the expected keywords?
- **Answer correctness:** does the answer contain at least half of the expected keywords?
- **Correct refusals:** for questions that are not in the PDF, does the bot say "I don't know"?

Run it with `python eval.py`. It pauses between questions to stay under the free-tier rate limit, so a full run takes several minutes.

**Results on my test set (19 questions from the PDF, 6 that are not):**

| Check | Result |
|---|---|
| Answer correctness | 19 / 19 |
| Correct refusals | 6 / 6 |

These scores are on a test set I wrote and tuned against myself, so they show the system works but are not a guarantee of accuracy on new questions. Keyword scoring is also a rough measure.

## Problems I hit and how I fixed them

| Problem | Cause | Fix |
|---|---|---|
| Bot said "I don't know" for a question that was in the PDF | The right chunk ranked 4th, outside the top 3 | Raised `top_k` to 5 and printed the retrieved chunks to confirm |
| First eval scored 2/9 | My test lowercased the answers but not my keywords, so capitalised keywords could never match | Lowercased the keywords and re-ran |
| Blank answers | The reasoning model sometimes returned no text | Retry with a larger token limit, then fall back to "I don't know" and print a warning |
| Correct answer marked as a failure | The model used a non-breaking hyphen in `wp-content`, which did not match my keyword | Normalised special hyphens and quotes before comparing |
| Test failed on a good answer | Keywords copied from the question instead of from the expected answer | Picked keywords from the source section, using word stems |
| Crash with a 429 error during the eval | Groq free tier limit of 8,000 tokens per minute | Retry with increasing waits, and a pause between eval questions |
| Poor answers after changing the PDF or chunk size | The saved database still held the old chunks | Delete `db/` and rebuild |

## Limitations

- Chunks are cut at a fixed number of characters, so they can start or end in the middle of a sentence
- Questions that mix two topics retrieve less well than single-topic questions
- Scanned PDFs (images) are not supported, because there is no OCR step
- The small embedding model is fast but not the most precise
- The free Groq tier has token and daily limits

## Ideas for improvement

- Chunk at sentence or paragraph boundaries
- Compare other embedding models using the eval
- Re-rank retrieved chunks before sending them to the LLM
- Split multi-topic questions into separate searches
- Use an LLM as a judge for evaluation instead of keyword matching
- Wrap the bot in a FastAPI service with a simple web chat page

## Project files

```
app.py            the chatbot (indexing, retrieval, answering, chat loop)
eval.py           the evaluation script
requirements.txt  Python packages
.env              your API key (not committed)
db/               the saved vector database (not committed)
```

## Tech used

Python, pypdf, sentence-transformers, ChromaDB, Groq API (OpenAI-compatible), python-dotenv


## Run as an API

python -m uvicorn api:api --reload

- GET /health returns the service status
- POST /ask takes {"question": "..."} and returns the answer and source previews
- Open http://127.0.0.1:8000/docs to test it in the browser


### Example request

`POST /ask`

```json
{
  "question": "What is a page builder?"
}
```

### Example response

```json
{
  "answer": "A page builder is a visual page builder plugin that lets you create and edit pages using widgets, containers, responsive controls and templates.",
  "sources": [
    "\nClassic themes and block themes\n  Classic themes commonly use PHP template files, the Customizer, menus and widgets.\n Block themes use block templates and the Site Editor for areas such as headers, ",
    "rectly because updates can overwrite changes.\n6. Page builders and Elementor\nElementor is a visual page builder plugin. It provides widgets, containers, responsive controls and templates.\nElementor Pr",
    " and content\nPosts vs pages\nPosts are time-based entries, commonly used for blogs and news. They can use categories and tags. Pages are\ntypically evergreen content such as About, Contact, Services and",
    "and permissions.\nTools\nImport/export and site-health utilities.\nSettings\nGeneral, writing, reading, discussion, media, permalinks and privacy.\nSettings worth checking\n General: site title, tagline, s",
    "he editor.\n Use Theme Builder templates carefully for headers, footers, single posts and archives.\nTroubleshooting Elementor\n If the editor fails, check plugin/theme conflicts, PHP memory, browser c"
  ]
}
```