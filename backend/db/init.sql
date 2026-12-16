--create
-- Turns on pgvector
--pgvector is a PostgreSQL extension

--which are often used in machine learning and natural language processing applications.

--create extension if not exists pgcrypto; -- for gen_random_uuid()
-- One row per uploaded file
CREATE TABLE documents (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  filename    text NOT NULL,
  file_type   text NOT NULL CHECK (file_type IN ('pdf','docx','txt')),
  size_bytes  bigint NOT NULL,
  tags        text[] NOT NULL DEFAULT '{}',
  uploaded_at timestamptz NOT NULL DEFAULT now()
);

-- One row per piece of text. Page and character positions
-- are what make the frontend's highlighted citations possible.
CREATE TABLE chunks (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  chunk_index int  NOT NULL,
  page_number int,
  char_start  int  NOT NULL,
  char_end    int  NOT NULL,
  content     text NOT NULL,
  -- auto-maintained keyword index data
  tsv         tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
  -- the meaning fingerprint; 384 must match your embedding model
  embedding   vector(384),
  UNIQUE (document_id, chunk_index)
);

-- Summaries and key findings (kind says which; content is the JSON)
CREATE TABLE summaries (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  kind        text NOT NULL CHECK (kind IN ('summary','key_findings')),
  content     jsonb NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);

-- Every question asked and the structured answer returned
CREATE TABLE query_history (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  question   text NOT NULL,
  answer     jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- Indexes (these make searches fast)
CREATE INDEX chunks_tsv_idx   ON chunks USING gin (tsv);
CREATE INDEX chunks_vec_idx   ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX chunks_doc_idx   ON chunks (document_id);
CREATE INDEX documents_tag_idx ON documents USING gin (tags);


--adds support for vector data types and similarity search. 
--It allows you to store and query high-dimensional vectors


-- Hybrid search combining semantic similarity and keyword matching.
CREATE OR REPLACE FUNCTION hybrid_search(
  query_text text,                    -- Search keywords
  query_embedding vector(384),        -- Query embedding
  match_count int DEFAULT 5           -- Number of results
)
RETURNS TABLE (
  chunk_id uuid,
  document_id uuid,
  page_number int,
  char_start int,
  char_end int,
  content text,
  score float8
)
LANGUAGE sql STABLE AS $$
  -- Find the top 20 semantically similar chunks.
  WITH semantic AS (
    SELECT id,
      ROW_NUMBER() OVER (ORDER BY embedding <=> query_embedding) AS rnk
    FROM chunks
    ORDER BY embedding <=> query_embedding
    LIMIT 20
  ),

  -- Find the top 20 keyword matches.
  keyword AS (
    SELECT c.id,
      ROW_NUMBER() OVER (ORDER BY ts_rank_cd(c.tsv, q) DESC) AS rnk
    FROM chunks c, websearch_to_tsquery('english', query_text) q
    WHERE c.tsv @@ q
    ORDER BY ts_rank_cd(c.tsv, q) DESC
    LIMIT 20
  )

  -- Combine both result sets and calculate the RRF score.
  SELECT
    c.id, c.document_id, c.page_number,
    c.char_start, c.char_end, c.content,

    -- Reciprocal Rank Fusion: combines both rankings.
    (COALESCE(1.0/(60 + s.rnk), 0) +
     COALESCE(1.0/(60 + k.rnk), 0))::float8 AS score

  FROM semantic s
  FULL OUTER JOIN keyword k ON s.id = k.id
  JOIN chunks c ON c.id = COALESCE(s.id, k.id)

  -- Return the highest-scoring matches.
  ORDER BY score DESC
  LIMIT match_count;
$$;

-- How it works: both searches run, then Reciprocal Rank Fusion (RRF) merges
-- the rankings. A chunk that ranks well in both lists scores best.

  --purpose of this code is
  --This runs both searches, then merges the rankings with Reciprocal Rank Fusion (RRF). 
  --A chunk that ranks well in either list scores well, and one that ranks well in both scores best.