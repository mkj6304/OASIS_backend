# OASIS — Ocean Analytics & Scientific Information System

OASIS is a marine-data demonstration platform for ingesting, exploring, and
integrating oceanographic, taxonomy, otolith, biodiversity, and eDNA data.

## Demonstration architecture

- `final_frontend`: React dashboard and HarborAI client (`http://localhost:3000`)
- `OASIS/Backend`: FastAPI core API and cross-domain integration (`:8000`)
- `cmlre_metadata_analyzer`: metadata-quality service (`:8001`)
- `final_frontend/app.py`: optional S3 dataset explorer (`:8002`)
- `otolith_analyzer_complete`: optional ML inference service (`:8003`)
- `pipeline-etl`: optional ingestion API (`:5001`)
- `crossdomain`: optional cross-domain source API (`:5000`)

## Fast interview demo

1. Copy `OASIS/Backend/.env.example` to `OASIS/Backend/.env` and provide the
   Supabase values. Set `OPENAI_API_KEY` only if demonstrating HarborAI.
2. Install the pinned backend dependencies and start the API:
   `uvicorn app.main:app --reload --port 8000` from `OASIS/Backend`.
3. Start the React app from `final_frontend`: `npm start`.
4. Verify `GET http://127.0.0.1:8000/health` before opening the dashboard.

## Quality gates

- Backend syntax: `py -3.12 -m compileall -q app`
- Backend unit tests: `py -3.12 -m unittest discover -s tests -v`
- Frontend production check: `npm run build`
- Frontend tests: `npm test -- --watchAll=false`

## Interview talking points

- Metadata standardization and domain-specific ingestion
- Supabase-backed persistence with structured domain models
- Data visualization and cross-domain spatial/temporal discovery
- Server-side HarborAI proxy: credentials never reach the browser
- Health endpoint, explicit configuration, upload limits, and repeatable checks

## Security

Never commit `.env`, cloud access keys, provider keys, generated builds,
`node_modules`, Python bytecode, or uploaded data. Rotate any credential that
has previously been committed.
