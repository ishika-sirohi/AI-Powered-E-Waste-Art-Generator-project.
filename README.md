## AI-Powered E-Waste Art Generator

An end-to-end major project that converts **text descriptions of e-waste based art concepts** into **procedural digital artworks**, using:

- **Backend**: FastAPI, SQLite (via `sqlmodel`), Pillow-based offline artwork generator
- **Frontend**: React + TypeScript (Vite) with a modern cyberpunk UI

The system is designed to be **fully functional without any external AI APIs or GPU**, by using a custom offline image generator that mimics AI-style e‑waste collages. You can later plug in Stable Diffusion, OpenAI images, etc., by adding extra providers.

---

### 1. Project structure

- **`backend/`**
  - `requirements.txt` – Python dependencies
  - `app/main.py` – FastAPI application with REST endpoints
  - `app/models.py` – `Generation` SQLModel for SQLite
  - `app/schemas.py` – Pydantic request/response models
  - `app/db.py` – SQLite engine + session helpers
  - `app/settings.py` – central configuration (DB path, media dir, CORS)
  - `app/generator/` – image generation pipeline
    - `base.py` – abstract interface + dataclasses
    - `offline.py` – **OfflineEwasteGenerator** (procedural artwork)
    - `service.py` – multi-provider routing

- **`frontend/`**
  - Vite React TypeScript app
  - `src/App.tsx` – main UI: prompt builder, generator, gallery
  - `src/App.css` – custom dark “e‑waste lab” theme

Generated images and thumbnails are stored under `backend/data/media/`.

---

### 2. How to run (Windows / PowerShell)

From the project root:

1. **Install backend dependencies** (done once):

   ```powershell
   cd "C:\Users\ishik\OneDrive\Documents\AI-Powered E-Waste Art Generator project"
   pip install -r backend/requirements.txt
   ```

2. **Start the backend API** (FastAPI + uvicorn):

   ```powershell
   cd "C:\Users\ishik\OneDrive\Documents\AI-Powered E-Waste Art Generator project\backend"
   uvicorn app.main:app --reload --port 8000
   ```

   - API docs: open `http://localhost:8000/docs`

3. **Install and start the frontend**:

   ```powershell
   cd "C:\Users\ishik\OneDrive\Documents\AI-Powered E-Waste Art Generator project\frontend"
   npm install        # if not already done
   npm run dev        # Vite dev server
   ```

   - Frontend app: open the URL printed by Vite (typically `http://localhost:5173`)

The frontend is preconfigured (via CORS in the backend) to talk to `http://localhost:8000`.

---

### 3. Features implemented

- **Concept prompt designer**
  - Long-form **creative prompt** + optional **negative prompt**
  - Style presets: *Circuit Collage*, *Cyberpunk Scrap*, *Retro PCB Poster*, etc.
  - Color palettes: *Neon*, *Copper Rust*, *Monochrome Noir*, *Bio-Green*
  - Clickable “material chips” for real e‑waste components:
    - motherboards, copper wires, capacitors, resistors, IC chips, keyboard keys, LEDs, screws, etc.
  - Controllable **resolution** and **random seed**

- **Offline AI-style artwork generator**
  - Implemented in `backend/app/generator/offline.py`
  - Uses Pillow to:
    - Draw **gradients, scanlines, circuit traces, electronic components, glitches**
    - Blend colors from the chosen palette
    - Stamp key prompt tokens as subtle overlay text
  - Deterministic outputs: same prompt + seed → same artwork
  - Returns PNG bytes, which are stored on disk and exposed via `/media/...`

- **Monetization / rewards flow (Stripe + PayPal ready)**
  - Agencies provide a **reward code** (e.g., `DEMO-PAYPAL`, `DEMO-STRIPE`).
  - Users enter `agency_code` + `user_email` while generating artwork.
  - The backend creates a **pending redemption** tied to that artwork and email.
  - When the agency approves the redemption, the system attempts to initiate a **sandbox reward**:
    - PayPal: creates a PayPal Payouts batch
    - Stripe: creates a Connect transfer (configurable; full bank payouts require onboarding)
  - Generated images automatically include a visible **watermark**: `RECYCLE CODE: <agency_code>`
  - Agency approval uses `X-Agency-Token: <AGENCY_ADMIN_TOKEN>`
  - Environment variables you can set (optional for sandbox testing):
    - `AGENCY_ADMIN_TOKEN`
    - `PAYPAL_CLIENT_ID`, `PAYPAL_CLIENT_SECRET`, `PAYPAL_MODE=sandbox`
    - `STRIPE_SECRET_KEY`, `STRIPE_TRANSFER_ENABLED=true`, `STRIPE_CURRENCY=usd`

- **Persistent storage & dataset**
  - SQLite database (`backend/data/app.db`) with `Generation` table:
    - stores prompt, negative prompt, style, palette, materials, size, seed, provider
    - file paths for full image and thumbnail
  - You can use this as a dataset for further research (e.g., training, evaluation).

- **REST API endpoints**
  - `GET /health` – quick health check
  - `GET /meta` – returns supported providers, styles, palettes, materials
  - `POST /generate` – generate artwork and persist it
  - `GET /generations` – list gallery items (with thumbnails)
  - `GET /generations/{id}` – full details for one generation
  - `GET /media/{subpath}` – serve stored images / thumbnails
  - `GET /agency/{agency_code}` – lookup agency reward settings
  - `GET /redemptions?email=...` – list your redemption status
  - `POST /agency/redemptions/{id}/approve` – agency approves and triggers payout attempt
  - `POST /agency/redemptions/{id}/reject` – agency rejects redemption

- **Frontend experience**
  - Two-panel layout:
    - Left: **Concept Designer** (form)
    - Right: **Latest Render** + **Gallery**
  - Shows:
    - Generated image
    - Prompt, style, palette, seed, provider, size
  - Gallery:
    - Grid of thumbnails, newest first
    - Click to inspect details
    - Refresh button
  - Designed as a **“major project” demo UI** with custom cyberpunk styling.

---

### 4. API details (for viva / documentation)

- **Generate artwork**

  - **Endpoint**: `POST /generate`
  - **Body** (JSON):

    ```json
    {
      "prompt": "Surreal skyline built from broken smartphones...",
      "negative_prompt": "blur, low quality",
      "style": "Circuit Collage",
      "palette": "Neon",
      "materials": ["Motherboard", "Copper wires", "LEDs"],
      "width": 768,
      "height": 768,
      "seed": 0,
      "provider": "offline",
      "agency_code": "DEMO-PAYPAL",
      "user_email": "user@example.com",
      "stripe_connected_account_id": ""
    }
    ```

  - **Response** (simplified):

    ```json
    {
      "id": 1,
      "prompt": "...",
      "style": "Circuit Collage",
      "palette": "Neon",
      "materials": ["Motherboard", "Copper wires", "LEDs"],
      "width": 768,
      "height": 768,
      "seed": 123456,
      "provider": "offline",
      "image_url": "/media/images/....png",
      "thumb_url": "/media/thumbs/....png"
    }
    ```

- **List previous generations**
  - `GET /generations?limit=30`
  - Returns an array of lightweight list items used in the gallery.

---

### 5. How to extend (for future work section)

You can extend this project in several directions for more depth:

- **Add real diffusion / external AI providers**
  - Implement a new generator (e.g., `StableDiffusionGenerator`) inside `app/generator/`
  - Register it in `GeneratorService` (`service.py`)
  - Switch providers from the dropdown in the UI

- **User accounts and sharing**
  - Add auth and a `User` table
  - Allow users to “like” artworks, add descriptions, and export JPEGs for social media

- **Analytics & explainability**
  - Log how prompt changes affect style / composition
  - Add a simple “timeline” chart of generations per day

- **Sustainability narrative**
  - Store annotations about real-world e-waste items used in each artwork
  - Generate downloadable “art + awareness poster” PDFs

This gives you a solid, demonstrable system for a **final year major project**: complete architecture, clear separation of concerns, persistent storage, a polished UI, and an extensible AI generation pipeline.

