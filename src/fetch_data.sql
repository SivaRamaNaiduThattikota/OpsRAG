-- OpsRAG — Week 1 data pull
-- Run at https://data.stackexchange.com/stackoverflow/query/new
-- then download the result as CSV to  data/raw/stackoverflow_devops.csv
--
-- Scope: 4 container/orchestration tags (kubernetes, docker, linux, nginx),
-- cloud-agnostic. Quality is filtered here with community signals only
-- (scores + acceptance) so no domain expertise is baked into the corpus.
-- Note: SEDE caps exports at 50,000 rows; this query returns the full
-- filtered set (~49,261 rows, which is BELOW the cap — see PROJECT-MEMORY.md).

SELECT TOP 50000
    q.Id            AS QuestionId,
    q.Title         AS QuestionTitle,
    q.Body          AS QuestionBody,
    q.Tags          AS Tags,
    q.Score         AS QuestionScore,
    q.ViewCount     AS QuestionViews,
    a.Id            AS AnswerId,
    a.Body          AS AnswerBody,
    a.Score         AS AnswerScore,
    CASE WHEN q.AcceptedAnswerId = a.Id THEN 1 ELSE 0 END AS IsAccepted
FROM Posts q
INNER JOIN Posts a ON a.ParentId = q.Id
WHERE q.PostTypeId = 1 AND a.PostTypeId = 2      -- question joined to its answers
  AND q.Score >= 5 AND a.Score >= 3              -- community-validated content only
  AND q.ClosedDate IS NULL                       -- drop closed/duplicate junk
  AND (q.Tags LIKE '%<kubernetes>%' OR q.Tags LIKE '%<docker>%'
    OR q.Tags LIKE '%<linux>%'      OR q.Tags LIKE '%<nginx>%')
  AND (q.AcceptedAnswerId = a.Id OR a.Score >= 10)  -- accepted, or a strong answer
ORDER BY q.Score DESC;

-- Multiple rows per question are expected (several answers can qualify).
-- src/parse_data.py collapses them to one best answer per question.
