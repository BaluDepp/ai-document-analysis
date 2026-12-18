# StudyLens

Upload a PDF/DOCX/TXT, get a summary, key topics, practice questions, and a chat assistant that answers from your document.

## Run it (Windows)
1. Double-click `setup.bat` (first time only).
2. Open `backend\.env` in Notepad and set `AI_PROVIDER` and `AI_API_KEY`
   (free key: https://console.groq.com/keys, use `AI_PROVIDER=groq`).
3. Double-click `start.bat`. The site opens at http://localhost:8000.

Want it online? See `DEPLOY.md`.

Editing the frontend? Use `start-dev.bat` instead (site at http://localhost:5173, live reload).

## Login
Sign up with name, email and password, or sign in. There is no email verification:
the server checks the details and lets you straight in.

## Troubleshooting
- "Cannot reach the server": the backend is not running. Start it with `start.bat`.
- Analysis or chat fails: `AI_API_KEY` in `backend\.env` is empty or wrong. Restart after changing it.

## Retrieval evaluation (how well does the search find the right passage?)
The app answers questions by retrieving the most relevant chunks of the uploaded document (RAG).
`backend/evaluation/` measures how good that retrieval is, using the same cleaning, chunking and embedding code as the app.

- `sample_doc.txt`: a 25-section machine learning study guide (test document)
- `questions.json`: 30 questions written in different words from the document, each with the phrase that must be found
- `run_eval.py`: tests chunk sizes 500 / 1000 / 1500 and every available embedding backend

Run it (from `backend`, venv active):
```
python evaluation/run_eval.py
```
To also test neural embeddings, first run `pip install -r requirements-embeddings.txt`, then run the script again.
Metrics: **Hit@k** = share of questions where a correct chunk is in the top k results; **MRR** = mean reciprocal rank.

Results with the built-in hash embeddings (measured):

| Embeddings | Chunk size | Chunks | Hit@1 | Hit@3 | Hit@6 | MRR |
|---|---|---|---|---|---|---|
| hash | 500 | 29 | 87% | 93% | 93% | 0.90 |
| hash | 1000 | 12 | 83% | 100% | 100% | 0.91 |
| hash | 1500 | 7 | 80% | 97% | 100% | 0.88 |

Limitations: one test document and 30 questions, so treat the numbers as indicative. Add your own documents
and questions to `questions.json` for stronger evidence. Run the neural-embedding comparison on your own machine
and add its rows to this table.
