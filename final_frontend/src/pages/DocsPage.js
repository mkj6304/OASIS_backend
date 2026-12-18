// src/pages/DocsPage.js
import "./DocsPage.css";

const DocsPage = () => {
  const scrollTo = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: "smooth" });
    }
  };

  return (
    <main className="docs-root">
      {/* LEFT SIDEBAR NAV */}
      <aside className="docs-sidebar">
        <div className="docs-logo">CMLRE Marine Analytics</div>

        <div className="docs-side-section">
          <p className="side-section-title">GET STARTED</p>
          <button
            type="button"
            className="side-item side-item-active"
            onClick={() => scrollTo("overview")}
          >
            Overview
          </button>
        </div>

        <div className="docs-side-section">
          <p className="side-section-title">CORE</p>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("auth")}
          >
            Authentication
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("upload")}
          >
            Dataset Upload
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("metadata")}
          >
            Metadata Service
          </button>
        </div>

        <div className="docs-side-section">
          <p className="side-section-title">SERVICES</p>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("ocean")}
          >
            Ocean Visualization
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("taxonomy")}
          >
            Taxonomy
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("otolith")}
          >
            Otolith
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("edna")}
          >
            eDNA / BLAST
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("data-info")}
          >
            Data Info
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("test")}
          >
            Test / Utility
          </button>
        </div>

        <div className="docs-side-section">
          <p className="side-section-title">INTEGRATION</p>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("pipelines")}
          >
            Pipelines
          </button>
          <button
            type="button"
            className="side-item"
            onClick={() => scrollTo("frontend-notes")}
          >
            Frontend Notes & Guides
          </button>
        </div>
      </aside>

      {/* CENTER CONTENT */}
      <section className="docs-main">
        {/* PAGE HEADER */}
        <header className="docs-header" id="overview">
          <p className="docs-kicker">Ministry of Earth Sciences · CMLRE · Kochi</p>
          <h1 className="docs-title">
            CMLRE Marine Analytics – API &amp; Pipeline Documentation
          </h1>
          <p className="docs-intro">
            Backend API Reference for Ocean, Taxonomy, Otolith, eDNA Services and
            the AI-driven CMLRE Ocean Data Ingestion Pipeline. This document
            covers: authentication &amp; role-based login, dataset upload,
            metadata extraction, visualization services, otolith and eDNA
            services, data-info APIs, and the full 13+ stage ETL pipeline with
            cloud, QC, standardization, enrichment and registration.
          </p>

          <div className="docs-pills-row">
            <span className="docs-pill">Version 1.0</span>
            <span className="docs-pill">FastAPI</span>
            <span className="docs-pill">Supabase / S3</span>
          </div>
        </header>

        {/* ============ AUTH ============ */}
        <article className="docs-section" id="auth">
          <h2>1. Authentication APIs</h2>
          <p className="section-lead">
            Base prefix: <code>/auth</code> — Login and registration endpoints
            that return JWT access tokens for role-based access control.
          </p>

          {/* /auth/register */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/auth/register</span>
              <span className="tag">Register User</span>
            </div>

            <p className="endpoint-about">
              Register a new user into the system (used by admin/back-office, not
              public signup).
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Request Body (JSON)</h3>
                <pre className="code">
                  <code>{`{
  "username": "raj",
  "email": "raj@example.com",
  "password": "raj123",
  "contact_no": "9876543210",
  "full_name": "Raj Kumar",
  "role": "SC",
  "drive_link": "https://drive.google.com/..."
}`}</code>
                </pre>
                <p className="note">
                  <strong>role</strong> can be: SC (Scientist), DM (Data Manager),
                  DC (Data Collector), DE (Domain Expert), DA (Admin).
                </p>
              </div>

              <div className="endpoint-col">
                <h3>Response (JSON)</h3>
                <pre className="code">
                  <code>{`{
  "status": "ok",
  "user": {
    "id": "uuid-here",
    "username": "raj",
    "email": "raj@example.com",
    "contact_no": "9876543210",
    "full_name": "Raj Kumar",
    "role": "SC",
    "drive_link": "https://drive.google.com/..."
  }
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* /auth/login */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/auth/login</span>
              <span className="tag">Login</span>
            </div>

            <p className="endpoint-about">
              Authenticate user and issue JWT token. Frontend must send it in
              <code>Authorization: Bearer &lt;token&gt;</code>.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Request Body (JSON)</h3>
                <pre className="code">
                  <code>{`{
  "username": "raj",
  "password": "raj123"
}`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response (JSON)</h3>
                <pre className="code">
                  <code>{`{
  "status": "ok",
  "access_token": "JWT_TOKEN_STRING",
  "token_type": "bearer",
  "user": {
    "id": "uuid-here",
    "username": "raj",
    "email": "raj@example.com",
    "contact_no": "9876543210",
    "full_name": "Raj Kumar",
    "role": "SC",
    "drive_link": "https://drive.google.com/..."
  }
}`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        {/* ============ UPLOAD ============ */}
        <article className="docs-section" id="upload">
          <h2>2. Dataset Upload API</h2>
          <p className="section-lead">
            Base prefix: <code>/upload</code> — Accept CSV/XLSX, standardize
            columns and insert rows into ocean, taxonomy or otolith tables.
          </p>

          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">
                /upload?dtype=ocean|taxonomy|otolith
              </span>
              <span className="tag">Upload Dataset</span>
            </div>

            <p className="endpoint-about">
              Accepts a CSV/XLSX file, cleans column names and writes to the
              appropriate Supabase table based on <code>dtype</code>.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Query Parameter</h3>
                <pre className="code">
                  <code>{`dtype = "ocean" | "taxonomy" | "otolith"`}</code>
                </pre>

                <h3>Request</h3>
                <pre className="code">
                  <code>{`Content-Type: multipart/form-data

file: <uploaded .csv or .xlsx file>`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`{
  "status": "ok",
  "saved_rows": 10342
}`}</code>
                </pre>
                <p className="note">
                  Upload also triggers automatic metadata insertion into{" "}
                  <code>dataset_metadata</code>.
                </p>
              </div>
            </div>
          </section>
        </article>

        {/* ============ METADATA ============ */}
        <article className="docs-section" id="metadata">
          <h2>3. Metadata Service</h2>
          <p className="section-lead">
            Table: <code>dataset_metadata</code> — Automatically populated from
            the upload endpoint to track dataset structure, records and
            timestamps.
          </p>

          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Auto-populated</span>
            </div>

            <p className="endpoint-about">
              No direct public API. Metadata is written internally when
              <code>/upload</code> is called.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Example Record</h3>
                <pre className="code">
                  <code>{`{
  "dataset_type": "ocean",
  "file_path": null,
  "metadata": {
    "columns": ["datetime","lon","lat","dic","mld","sst"],
    "records": 10342,
    "created_at": "2025-12-03T10:15:30.123456"
  },
  "version": 1
}`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Usage</h3>
                <p className="note">
                  Used by OASIS to show dataset history, structure, versions and
                  row counts.
                </p>
              </div>
            </div>
          </section>
        </article>

        {/* ============ OCEAN ============ */}
        <article className="docs-section" id="ocean">
          <h2>4. Ocean Visualization APIs</h2>
          <p className="section-lead">
            Base prefix: <code>/ocean</code> — Generate line/scatter plots of
            ocean parameters vs latitude, longitude, or datetime. Returns PNG
            images.
          </p>

          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-get">GET</span>
              <span className="path">/ocean/plot</span>
              <span className="tag">Ocean Plot (PNG)</span>
            </div>

            <p className="endpoint-about">
              Generate a line/scatter plot of one or multiple ocean parameters.
              Response is <code>image/png</code>.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Query Parameters</h3>
                <pre className="code">
                  <code>{`plot_type: "line" | "scatter"
x: "lat" | "lon" | "datetime"
y: parameter name(s)
start_date: optional YYYY-MM-DD
end_date: optional YYYY-MM-DD`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`Content-Type: image/png

<binary PNG data>`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        {/* ============ TAXONOMY ============ */}
        <article className="docs-section" id="taxonomy">
          <h2>5. Taxonomy APIs</h2>
          <p className="section-lead">
            Base prefix: <code>/taxonomy</code> — Taxonomy table access for
            species lists and queries.
          </p>

          {/* /taxonomy/list */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-get">GET</span>
              <span className="path">/taxonomy/list</span>
              <span className="tag">List Taxonomy Rows</span>
            </div>

            <p className="endpoint-about">
              Paginated list of taxonomy records from the DB for table views.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Query Params</h3>
                <pre className="code">
                  <code>{`limit: default 1000
offset: default 0`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`{
  "count": 1000,
  "data": [
    {
      "id": "uuid",
      "family": "Carangidae",
      "genus": "Caranx",
      "scientific_name": "Caranx ignobilis",
      "decimalLatitude": 12.34,
      "decimalLongitude": 73.45
    }
  ]
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* /taxonomy/species/{name} */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-get">GET</span>
              <span className="path">/taxonomy/species/{"{name}"}</span>
              <span className="tag">Species by Scientific Name</span>
            </div>

            <p className="endpoint-about">
              Fetch a full taxonomy record by scientific name (case-insensitive).
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Example</h3>
                <pre className="code">
                  <code>{`GET /taxonomy/species/Thunnus albacares`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`{
  "family": "Scombridae",
  "genus": "Thunnus",
  "species": "albacares",
  "scientific_name": "Thunnus albacares",
  "decimalLatitude": 12.34,
  "decimalLongitude": 73.45
}`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        {/* ============ OTOLITH ============ */}
        <article className="docs-section" id="otolith">
          <h2>6. Otolith APIs</h2>
          <p className="section-lead">
            Base prefix: <code>/otolith</code> — Otolith image metadata and
            ML-training utilities.
          </p>

          {/* /otolith/list */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-get">GET</span>
              <span className="path">/otolith/list</span>
              <span className="tag">List Otolith Records</span>
            </div>

            <p className="endpoint-about">
              Paginated otolith records including Supabase storage paths for
              images.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Query Params</h3>
                <pre className="code">
                  <code>{`limit: e.g., 100
offset: default 0`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Example Response</h3>
                <pre className="code">
                  <code>{`{
  "count": 37,
  "data": [
    {
      "id": "uuid",
      "otolith_id": "CMLRE/OTL/00027",
      "family": "Nomeidae",
      "scientific_name": "Cubiceps baxteri",
      "locality": "Off South Andaman",
      "water_body": "Andaman Sea",
      "original_image_url": "https://indobis.in/...",
      "storage_path": "https://<supabase-url>/storage/.../CMLRE_OTL_00027.jpg"
    }
  ]
}`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        {/* ============ EDNA ============ */}
        <article className="docs-section" id="edna">
          <h2>7. eDNA / BLAST APIs</h2>
          <p className="section-lead">
            Base prefix: <code>/edna</code> — BLAST-based sequence identification
            and taxonomy retrieval.
          </p>

          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/edna/analyze</span>
              <span className="tag">Analyze Sequence (BLAST)</span>
            </div>

            <p className="endpoint-about">
              Send raw DNA sequence to NCBI BLAST, poll for results, parse top
              hit, fetch taxonomy, save to DB and return best match with metrics.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`GCCCTCGTCCATAAACCCATATCACAGGACTGAACACTAAAGGAGACCTGATC...`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Example Response</h3>
                <pre className="code">
                  <code>{`{
  "species": "Neoglyphidodon melas",
  "score": 372.297,
  "identity": 100.0,
  "taxonomy": {
    "kingdom": "Metazoa",
    "phylum": "Chordata",
    "class": "Actinopteri"
  }
}`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        {/* ============ DATA INFO ============ */}
        <article className="docs-section" id="data-info">
          <h2>8. Data Info API (Pipeline Integration &amp; Registration)</h2>
          <p className="section-lead">
            Base prefix: <code>/data-info</code> — store metadata about datasets
            from pipeline and register cloud-hosted virtual datasets.
          </p>

          {/* /data-info/add */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/data-info/add</span>
              <span className="tag">Add Data Info Record</span>
            </div>

            <p className="endpoint-about">
              Register external or pipeline-generated datasets and attach
              metadata + sample row.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "dataset_name": "Oceanography Master v2",
  "dataset_domain": "Ocean",
  "dataset_link": "s3://bucket/path/to/ocean.csv",
  "meta_data": { "source": "Airflow pipeline", "rows": 120000 },
  "curated_data": { "cleaned_columns": ["datetime","lat","lon","dic"] },
  "raw_data": {
    "sample_row": {
      "datetime": "2019-01-29",
      "lat": 12.34,
      "lon": 73.45
    }
  }
}`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`{
  "status": "ok",
  "inserted_id": "uuid-here",
  "dataset_name": "Oceanography Master v2"
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* /data-info/register */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/data-info/register</span>
              <span className="tag">Dataset Registration with Presigned URLs</span>
            </div>

            <p className="endpoint-about">
              Called after S3 upload is finished. Scans bucket, classifies files
              into raw, curated, metadata, analysis and generates presigned URLs
              for external access.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "dataset_name": "Arabian Sea Survey 2024",
  "dataset_domain": "Oceanographic",
  "dataset_link": "s3://spaark-databucket/processed/oceanographic/"
}`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`{
  "dataset_id": "DATASET_20241201_001",
  "success": true,
  "files_processed": 12,
  "urls_generated": 12,
  "registration_timestamp": "2025-12-01T10:55:12Z"
}`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        {/* ============ TEST ============ */}
        <article className="docs-section" id="test">
          <h2>9. Test / Utility Endpoint</h2>
          <p className="section-lead">
            Simple endpoint for testing API connectivity and image handling.
          </p>

          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-get">GET</span>
              <span className="path">/test/image</span>
              <span className="tag">Test Image</span>
            </div>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Usage</h3>
                <pre className="code">
                  <code>{`GET /test/image`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`Content-Type: image/png

<binary PNG data>`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        {/* ============ PIPELINES ============ */}
        <article className="docs-section" id="pipelines">
          <h2>10. ETL Pipeline Orchestration APIs &amp; Workflow</h2>
          <p className="section-lead">
            Base prefix: <code>/pipeline</code> — internal ETL services used by
            OASIS to accept raw files, validate, classify, run QC, standardize,
            enrich, transform, store and register datasets in a 13+ stage
            workflow.
          </p>

          {/* FEATURE 2: Enhanced Accept Input */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/pipeline/accept-input</span>
              <span className="tag">Enhanced Accept Input</span>
            </div>

            <p className="endpoint-about">
              Domain-agnostic secure input acceptance layer that validates file
              existence, generates unique job IDs, prevents collisions, computes
              SHA-256 hashes and creates a complete audit trail.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "source_path": "/path/to/source/file.csv",
  "job_id": "optional-custom-id"
}`}</code>
                </pre>
                <h3>Key Checks</h3>
                <pre className="code">
                  <code>{`• File existence & readability
• Input path safety
• Unique job_id generation
• Staging file creation
• SHA-256 hash computation`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Example Response</h3>
                <pre className="code">
                  <code>{`{
  "job_id": "uuid-or-custom-id",
  "original_path": "/path/to/source/file.csv",
  "staging_path": "/staging/unique_name.csv",
  "file_hash": "sha256-...",
  "file_size": 1024,
  "file_extension": ".csv",
  "processing_stage": "accepted",
  "processing_status": "success"
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* FEATURE 3: Validate Format */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/pipeline/validate-format</span>
              <span className="tag">Domain-Specific Validation</span>
            </div>

            <p className="endpoint-about">
              Validates file format and structure (CSV, TSV, XLSX, NetCDF,
              FASTA, images). Returns <code>is_valid</code>, errors, warnings,
              and structural metadata.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "job_id": "CMLRE_OCEAN_2025_001",
  "staging_path": "/staging/file.csv",
  "data_type": "auto"
}`}</code>
                </pre>
                <h3>Checks Performed</h3>
                <pre className="code">
                  <code>{`• File extension vs content
• Delimiter consistency
• Header presence
• Row length consistency
• Charset issues`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`{
  "is_valid": true,
  "errors": [],
  "warnings": [
    "Missing optional chlorophyll column"
  ],
  "metadata": {
    "columns": ["date","latitude","longitude","temperature","salinity"],
    "total_rows": 15234
  }
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* FEATURE 4: Intelligent Classification */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/pipeline/classify</span>
              <span className="tag">Intelligent Dataset Classification</span>
            </div>

            <p className="endpoint-about">
              Automatically classifies the dataset into oceanographic,
              biodiversity, taxonomy, eDNA, or otolith using header tokens,
              sample rows and numeric ranges.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "job_id": "uuid-here",
  "staged_file": "/staging/file.csv"
}`}</code>
                </pre>
                <h3>Signals Used</h3>
                <pre className="code">
                  <code>{`• Header keywords
• Value ranges (temp, salinity, depth)
• Coordinate presence
• Sequence alphabet (A/C/G/T)
• Image MIME type`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response</h3>
                <pre className="code">
                  <code>{`{
  "primary_domain": "oceanographic",
  "domain_tags": ["oceanographic","biodiversity"],
  "confidence_level": "HIGH",
  "confidence_score": 0.85,
  "reasoning": [
    "Temperature & salinity columns present",
    "Valid lat/lon ranges detected"
  ]
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* FEATURE 5: Raw Metadata Extraction */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/pipeline/extract-raw-metadata</span>
              <span className="tag">Raw Metadata Extraction</span>
            </div>

            <p className="endpoint-about">
              Extracts domain-agnostic raw metadata: file stats, columns,
              spatial and temporal coverage, and quality indicators.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "job_id": "uuid-here",
  "staging_path": "/staging/file.csv",
  "domain_hint": "oceanographic"
}`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response (snippet)</h3>
                <pre className="code">
                  <code>{`{
  "raw_metadata": {
    "file_name": "oceanographic_survey.csv",
    "column_names": ["date","latitude","longitude","temperature","salinity"],
    "spatial_coverage": { "lat_min": 8.0, "lat_max": 24.0 },
    "temporal_coverage": {
      "start_date": "2019-01-01",
      "end_date": "2019-12-31"
    }
  }
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* FEATURE 6: Domain-specific QC */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/pipeline/run-qc</span>
              <span className="tag">Domain-Specific QC</span>
            </div>

            <p className="endpoint-about">
              Runs automated quality control rules for each domain (ocean,
              taxonomy, eDNA, otolith). Produces error and warning flags and an
              overall status PASS/WARN/FAIL.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>QC Result Structure</h3>
                <pre className="code">
                  <code>{`{
  "qc_result": {
    "domain": "oceanographic",
    "overall_status": "WARN",
    "error_flags": [],
    "warning_flags": ["temp_out_of_range"],
    "metrics": { "rows_with_missing": 12 },
    "recommendations": ["Check sensor calibration"],
    "qc_timestamp": "2025-12-01T10:00:00Z"
  }
}`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Domain Coverage</h3>
                <pre className="code">
                  <code>{`Ocean:
  • Valid lat/lon ranges
  • Physical limits for temp, salinity, depth

Taxonomy:
  • Scientific name format
  • Required fields check

eDNA:
  • Sequence length
  • Allowed characters

Otolith:
  • File size range
  • Minimum resolution`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* FEATURE 7: Domain Standardization */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/pipeline/standardize</span>
              <span className="tag">Domain-Specific Standardization</span>
            </div>

            <p className="endpoint-about">
              Applies domain-specific standardization: unit conversions, naming
              conventions, datetime normalization, coordinate rounding,
              taxonomy normalization, etc.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "job_id": "uuid-here",
  "primary_domain": "oceanographic",
  "staging_path": "/staging/file.csv"
}`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Response (snippet)</h3>
                <pre className="code">
                  <code>{`{
  "standardization_result": {
    "domain": "oceanographic",
    "output_file": "/curated/ocean_curated.csv",
    "transformations": [
      "Temp -> temperature_c",
      "Sal -> salinity_psu",
      "Datetime -> ISO 8601 UTC"
    ],
    "statistics": {
      "rows_processed": 15234,
      "columns_standardized": 7
    }
  }
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* PATCH: Otolith Standardization Fix */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">
                Otolith Image Standardization – Detail Preservation Fix
              </span>
            </div>

            <p className="endpoint-about">
              Patch to reduce over-aggressive brightness/contrast and preserve
              fine otolith groove details critical for morphometric analysis.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Previous Behaviour</h3>
                <pre className="code">
                  <code>{`Contrast: 1.2x
Brightness: 1.1x
Result: Loss of fine grooves`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>New Behaviour</h3>
                <pre className="code">
                  <code>{`Brightness:
  < 30   → +3%
  > 240  → -3%
Normal → unchanged
JPEG quality: 98%`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* FEATURE 8: Metadata Enrichment */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="method method-post">POST</span>
              <span className="path">/pipeline/enrich-metadata</span>
              <span className="tag">Comprehensive Metadata Enrichment</span>
            </div>

            <p className="endpoint-about">
              Enriches dataset metadata with spatial, taxonomic, environmental
              and standards-compliance context (CF, DarwinCore, MIxS, OBIS) and
              writes it back into the central metadata repository.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Body</h3>
                <pre className="code">
                  <code>{`{
  "dataset_id": "uuid-here",
  "domain": "ocean | taxonomy | otolith | edna"
}`}</code>
                </pre>
                <h3>Enrichment Types</h3>
                <pre className="code">
                  <code>{`• Spatial (station, EEZ, bathymetry)
• Taxonomic (AphiaID, IUCN status)
• Standards (CF, DarwinCore, MIxS)
• Environmental context (season, water mass)
• Provenance & lineage`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Example Response (snippet)</h3>
                <pre className="code">
                  <code>{`{
  "domain": "ocean",
  "enrichments_applied": [
    "spatial",
    "taxonomic",
    "standards",
    "environmental",
    "provenance"
  ]
}`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* FEATURES 9–11: Transform, Final Validate, Store */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">
                Stages 9–11: Transform → Final Validate → Store
              </span>
            </div>

            <p className="endpoint-about">
              Converts curated datasets into analysis-ready products, validates
              for publication, then stores raw, curated, analysis and metadata
              files in buckets and registry.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Transform Outputs</h3>
                <pre className="code">
                  <code>{`Ocean:
  • daily_means.csv
  • depth_profiles.csv

Taxonomy:
  • abundance_matrix.csv
  • diversity_indices.csv

eDNA:
  • asv_table.csv
  • sequence_summary.csv`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Storage Buckets</h3>
                <pre className="code">
                  <code>{`raw_bucket/
curated_bucket/
analysis_bucket/
metadata_bucket/
dataset_registry.json`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* 13-Stage Workflow Overview */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">13-Stage Pipeline Workflow</span>
            </div>

            <p className="endpoint-about">
              Unified workflow used for CSV/TSV/XLSX, NetCDF, FASTA and image
              data types.
            </p>

            <pre className="code">
              <code>{`1. Input Acceptance
2. Format Validation
3. Domain Classification
4. Raw Metadata Extraction
5. Domain QC
6. Domain Standardization
7. Metadata Enrichment
8. Analysis Transformation
9. Final Validation
10. Data Storage
11. Indexing & Registration
12. Report Generation
13. Notification / Triggers`}</code>
            </pre>
          </section>
        </article>

        {/* ============ FRONTEND NOTES ============ */}
        <article className="docs-section" id="frontend-notes">
          <h2>11. Frontend Integration &amp; System Guides</h2>
          <p className="section-lead">
            Best practices and summaries for frontend integration, pipeline
            usage, cloud, Docker, Airflow, storage layout, analytics and
            deliverables.
          </p>

          {/* Integration Guide */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Frontend Integration Guide</span>
            </div>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Authentication Flow</h3>
                <pre className="code">
                  <code>{`1. POST /auth/login
2. Save access_token in localStorage
3. For protected APIs:
   Authorization: Bearer <token>`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Using Ocean Plot API</h3>
                <pre className="code">
                  <code>{`<img
  src={\`\${API_BASE}/ocean/plot?plot_type=line&x=datetime&y=sst\`}
  alt="SST Plot"
/>`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* Pipeline System Overview */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Pipeline System Overview</span>
            </div>

            <p className="endpoint-about">
              13-stage, multi-domain CMLRE pipeline supporting oceanographic,
              taxonomy, eDNA and otolith data with Web UI, APIs, Docker,
              Airflow and S3 integration.
            </p>
          </section>

          {/* Cloud Storage & S3 Integration */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Cloud Integration (S3 Upload)</span>
            </div>

            <p className="endpoint-about">
              All processed datasets are uploaded to an S3-compatible cloud
              bucket as raw, curated, metadata and analysis products.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>S3 Layout</h3>
                <pre className="code">
                  <code>{`s3://spaark-databucket/processed/
├── oceanographic/
├── taxonomy/
├── edna/
└── otolith/`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Monitoring</h3>
                <pre className="code">
                  <code>{`data_storage/upload_logs/{dataset_id}_upload.json
data_storage/batch_upload_results.json`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* Docker & Airflow */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Docker &amp; Airflow Orchestration</span>
            </div>

            <p className="endpoint-about">
              Docker ensures reproducible environments; Airflow orchestrates the
              entire 13-stage workflow with scheduling, retry and monitoring.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Airflow DAG Flow</h3>
                <pre className="code">
                  <code>{`accept → validate → classify → extract → qc →
standardize → enrich → transform →
final_validate → store → index → report`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Web Consoles</h3>
                <pre className="code">
                  <code>{`Airflow UI: http://localhost:8081
MinIO UI:   http://localhost:9001`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* Marine Data Analytics Summary */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Marine Data Analytics Summary</span>
            </div>

            <p className="endpoint-about">
              National marine data backbone analytics summary across 64 datasets
              (49 otolith, 8 oceanographic, 5 taxonomy, 2 eDNA) with spatial
              and temporal coverage.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Dataset Inventory</h3>
                <pre className="code">
                  <code>{`Total: 64
Otolith: 49
Oceanographic: 8
Taxonomy: 5
eDNA: 2`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Spatial Coverage</h3>
                <pre className="code">
                  <code>{`Latitude: 5.27° – 25.25°
Longitude: 65.83° – 91.17°`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* Final System Status */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Final System Status – Production Ready</span>
            </div>

            <p className="endpoint-about">
              All core pipeline modules (validation, classification, QC,
              standardization, enrichment, storage) have been tested on real
              CMLRE data and are production-ready.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Integration Tests</h3>
                <pre className="code">
                  <code>{`✅ Metadata Enrichment: Working
✅ Pipeline Integration: Working
✅ CMLRE Extensions: Working
✅ WoRMS AphiaID Integration: Success
✅ Quality Control: PASS`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Performance</h3>
                <pre className="code">
                  <code>{`Throughput: <5s for 4 datasets
Classification accuracy:
  • eDNA: 90%
  • Oceanographic: 74.5%
  • Biodiversity: 63.2%`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* Storage Layout */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">
                Data Storage &amp; S3 Directory Structure
              </span>
            </div>

            <p className="endpoint-about">
              Standardized local and S3 folder layout for raw, curated, metadata
              and analysis buckets.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Local Layout</h3>
                <pre className="code">
                  <code>{`data_storage/
├── raw_bucket/
├── curated_bucket/
├── metadata_bucket/
└── analysis_bucket/`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>S3 Layout</h3>
                <pre className="code">
                  <code>{`s3://spaark-databucket/processed/
├── oceanographic/
├── taxonomy/
├── edna/
└── otolith/`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* Deliverables Access Guide */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">Processed Dataset Deliverables – Access</span>
            </div>

            <p className="endpoint-about">
              Explains how users can access raw, curated, analysis and metadata
              products via Web UI and APIs once pipeline execution is complete.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Web UI</h3>
                <pre className="code">
                  <code>{`Dashboard → Browse Data
Select dataset → Download:
  • Raw
  • Curated
  • Analysis
  • Metadata`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>API</h3>
                <pre className="code">
                  <code>{`GET /api/datasets/{id}
GET /api/datasets/{id}/raw
GET /api/datasets/{id}/curated
GET /api/datasets/{id}/analysis
GET /api/datasets/{id}/metadata`}</code>
                </pre>
              </div>
            </div>
          </section>

          {/* User Manual Summary */}
          <section className="endpoint-card">
            <div className="endpoint-top">
              <span className="tag">User Manual – Summary</span>
            </div>

            <p className="endpoint-about">
              Short operational guide for using the pipeline through Web UI, CLI
              and REST API, including supported formats and main stages.
            </p>

            <div className="endpoint-grid">
              <div className="endpoint-col">
                <h3>Upload Methods</h3>
                <pre className="code">
                  <code>{`Web:
  • Use Upload form

CLI:
  • python upload_dataset.py file.csv

API:
  • POST /api/upload`}</code>
                </pre>
              </div>

              <div className="endpoint-col">
                <h3>Support</h3>
                <pre className="code">
                  <code>{`Technical: support@cmlre.gov.in
Bugs:      bugs@cmlre.gov.in
Features:  features@cmlre.gov.in`}</code>
                </pre>
              </div>
            </div>
          </section>
        </article>

        <footer className="docs-footer">
          CMLRE Marine Analytics ·API &amp; Pipeline Docs v1.0
        </footer>
      </section>
    </main>
  );
};

export default DocsPage;
