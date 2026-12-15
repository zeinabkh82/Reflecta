# Stage 1: RAG infrastructure

Model: intfloat/multilingual-e5-small (384 dimensions, CPU, 512-token limit).
Use query and passage prefixes and normalized embeddings. Embeddings are computed
locally after the model is downloaded. Long journal chunking and persistent
indexing belong to stage 2. The sample is entirely fictional.

From the repository root in PowerShell:

```powershell
.\venv\Scripts\python.exe -m pip install -r rag/requirements.txt
.\venv\Scripts\python.exe -X utf8 -m rag.demo
```

The demo reports Hit@3 (at least one expected result in the first three).
Scores rank similarity; they are not probabilities. The fixture contains two
fictional users, with caller-side filtering demonstrated. No real journal is
queried and no data leaves the machine during inference.

## PostgreSQL

The Python pgvector adapter and the PostgreSQL server extension are distinct.
Install the server extension for your PostgreSQL version using the official
Windows instructions: https://github.com/pgvector/pgvector#installation-notes---windows
Then, using an authorized PostgreSQL administrator connected to the reflecta
database, run:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Check the existing database using the same POSTGRES_* variables as Django:

```powershell
.\venv\Scripts\python.exe -m rag.check_database
```

Stage 1 does not create journal tables or embed real journal data. The demo is
independent of pgvector so its retrieval quality can be tested first.
