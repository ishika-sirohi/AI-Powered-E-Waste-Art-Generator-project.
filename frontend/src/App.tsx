import { useEffect, useMemo, useState } from 'react'
import './App.css'

type Meta = {
  providers: string[]
  styles: string[]
  palettes: string[]
  materials: string[]
}

type GenerateRequest = {
  prompt: string
  negative_prompt: string
  style: string
  palette: string
  materials: string[]
  width: number
  height: number
  seed: number
  provider: string
  agency_code: string
  user_email: string
  stripe_connected_account_id: string
}

type Generation = {
  id: number
  created_at: string
  prompt: string
  style: string
  palette: string
  width: number
  height: number
  provider: string
  thumb_url: string
}

type GenerationDetail = {
  id: number
  created_at: string
  prompt: string
  negative_prompt: string
  style: string
  palette: string
  materials: string[]
  width: number
  height: number
  seed: number
  provider: string
  image_url: string
  thumb_url: string
  redemption_id: number | null
  redemption_status: string | null
  reward_cents: number | null
  payout_provider: string | null
}

type RedemptionItem = {
  id: number
  created_at: string
  agency_code: string
  generation_id: number | null
  status: string
  reward_cents: number
  payout_provider: string
  payout_provider_ref: string | null
}

type RedemptionListResponse = {
  items: RedemptionItem[]
}

const API_BASE = 'http://localhost:8000'

function useMeta() {
  const [meta, setMeta] = useState<Meta | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true)
        const res = await fetch(`${API_BASE}/meta`)
        if (!res.ok) throw new Error(`Meta error: ${res.status}`)
        const data = (await res.json()) as Meta
        setMeta(data)
      } catch (err) {
        setError((err as Error).message)
      } finally {
        setLoading(false)
      }
    }
    void load()
  }, [])

  return { meta, loading, error }
}

function useGallery() {
  const [items, setItems] = useState<Generation[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [selected, setSelected] = useState<GenerationDetail | null>(null)
  const [loading, setLoading] = useState(false)

  const refresh = async () => {
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE}/generations?limit=40`)
      if (!res.ok) throw new Error('Failed to load gallery')
      const data = (await res.json()) as Generation[]
      setItems(data)
    } finally {
      setLoading(false)
    }
  }

  const loadDetail = async (id: number) => {
    setSelectedId(id)
    const res = await fetch(`${API_BASE}/generations/${id}`)
    if (!res.ok) return
    const data = (await res.json()) as GenerationDetail
    setSelected(data)
  }

  useEffect(() => {
    void refresh()
  }, [])

  return { items, selectedId, selected, setSelectedId, refresh, loadDetail, loading }
}

function App() {
  const { meta, loading: metaLoading, error: metaError } = useMeta()
  const gallery = useGallery()

  const [form, setForm] = useState<GenerateRequest>({
    prompt: '',
    negative_prompt: '',
    style: meta?.styles[0] ?? 'Circuit Collage',
    palette: meta?.palettes[0] ?? 'Neon',
    materials: [],
    width: 768,
    height: 768,
    seed: 0,
    provider: meta?.providers[0] ?? 'offline',
    agency_code: '',
    user_email: '',
    stripe_connected_account_id: '',
  })

  useEffect(() => {
    if (meta) {
      setForm((prev) => ({
        ...prev,
        style: prev.style || meta.styles[0],
        palette: prev.palette || meta.palettes[0],
        provider: prev.provider || meta.providers[0] || 'offline',
      }))
    }
  }, [meta])

  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [last, setLast] = useState<GenerationDetail | null>(null)
  const [rewards, setRewards] = useState<RedemptionItem[]>([])
  const [rewardsLoading, setRewardsLoading] = useState(false)

  const refreshRewards = async (email: string) => {
    const emailNorm = email.trim()
    if (!emailNorm) {
      setRewards([])
      return
    }
    setRewardsLoading(true)
    try {
      const res = await fetch(`${API_BASE}/redemptions?email=${encodeURIComponent(emailNorm)}`)
      if (!res.ok) throw new Error('Failed to load rewards')
      const data = (await res.json()) as RedemptionListResponse
      setRewards(data.items)
    } catch {
      setRewards([])
    } finally {
      setRewardsLoading(false)
    }
  }

  useEffect(() => {
    const email = form.user_email
    const t = window.setTimeout(() => {
      void refreshRewards(email)
    }, 600)
    return () => window.clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form.user_email])

  const promptWords = useMemo(
    () => (form.prompt ? form.prompt.trim().split(/\s+/).length : 0),
    [form.prompt],
  )

  const onChange = (patch: Partial<GenerateRequest>) => {
    setForm((prev) => ({ ...prev, ...patch }))
  }

  const toggleMaterial = (m: string) => {
    setForm((prev) => {
      const exists = prev.materials.includes(m)
      return {
        ...prev,
        materials: exists ? prev.materials.filter((x) => x !== m) : [...prev.materials, m],
      }
    })
  }

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      if (form.agency_code.trim() && !form.user_email.trim()) {
        throw new Error('Enter your email to redeem rewards for this agency code.')
      }

      const res = await fetch(`${API_BASE}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      if (!res.ok) {
        const text = await res.text()
        throw new Error(text || `Generate failed: ${res.status}`)
      }
      const data = (await res.json()) as GenerationDetail
      setLast(data)
      void gallery.refresh()
      if (data.redemption_id && form.user_email.trim()) {
        void refreshRewards(form.user_email)
      }
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="app-root">
      <header className="app-header">
        <div>
          <h1>AI-Powered E-Waste Art Generator</h1>
          <p className="subtitle">
            Turn discarded electronics into concept art using procedural AI visuals.
          </p>
        </div>
        <div className="badge">Major Project · Final Year</div>
      </header>

      <main className="layout">
        <section className="panel left">
          <h2>Concept Designer</h2>
          <p className="section-help">
            Describe the artwork and select real e-waste materials. The AI generator will
            synthesize a unique visual collage.
          </p>

          <form className="form" onSubmit={onSubmit}>
            <label className="field">
              <span>Creative prompt</span>
              <textarea
                rows={4}
                value={form.prompt}
                onChange={(e) => onChange({ prompt: e.target.value })}
                placeholder="Example: Surreal city skyline built from broken smartphones and glowing circuit boards..."
                required
              />
              <small>{promptWords} words</small>
            </label>

            <label className="field">
              <span>Negative prompt (avoid)</span>
              <input
                type="text"
                value={form.negative_prompt}
                onChange={(e) => onChange({ negative_prompt: e.target.value })}
                placeholder="Example: blur, low quality, text artifacts"
              />
            </label>

            <div className="field-row">
              <label className="field">
                <span>Style</span>
                <select
                  value={form.style}
                  onChange={(e) => onChange({ style: e.target.value })}
                  disabled={metaLoading}
                >
                  {(meta?.styles ?? [form.style]).map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>

              <label className="field">
                <span>Palette</span>
                <select
                  value={form.palette}
                  onChange={(e) => onChange({ palette: e.target.value })}
                  disabled={metaLoading}
                >
                  {(meta?.palettes ?? [form.palette]).map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div className="field">
              <span>Materials</span>
              <div className="chips">
                {(meta?.materials ?? []).map((m) => {
                  const active = form.materials.includes(m)
                  return (
                    <button
                      type="button"
                      key={m}
                      className={active ? 'chip active' : 'chip'}
                      onClick={() => toggleMaterial(m)}
                    >
                      {m}
                    </button>
                  )
                })}
              </div>
            </div>

            <div className="field-row">
              <label className="field">
                <span>Size</span>
                <div className="size-row">
                  <input
                    type="number"
                    min={256}
                    max={1024}
                    step={64}
                    value={form.width}
                    onChange={(e) => onChange({ width: Number(e.target.value) })}
                  />
                  <span>×</span>
                  <input
                    type="number"
                    min={256}
                    max={1024}
                    step={64}
                    value={form.height}
                    onChange={(e) => onChange({ height: Number(e.target.value) })}
                  />
                </div>
              </label>

              <label className="field">
                <span>Seed (0 = auto)</span>
                <input
                  type="number"
                  min={0}
                  value={form.seed}
                  onChange={(e) => onChange({ seed: Number(e.target.value) || 0 })}
                />
              </label>
            </div>

            <label className="field">
              <span>Generator</span>
              <select
                value={form.provider}
                onChange={(e) => onChange({ provider: e.target.value })}
                disabled={metaLoading}
              >
                {(meta?.providers ?? ['offline']).map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
              <small>Offline provider works without internet or external APIs.</small>
            </label>

            <div className="field-row">
              <label className="field">
                <span>Agency Code (optional)</span>
                <input
                  type="text"
                  value={form.agency_code}
                  onChange={(e) => onChange({ agency_code: e.target.value })}
                  placeholder="e.g. DEMO-PAYPAL or DEMO-STRIPE"
                />
                <small>
                  If provided with your email, the system creates a pending redemption.
                </small>
              </label>

              <label className="field">
                <span>Your Email (required for rewards)</span>
                <input
                  type="email"
                  value={form.user_email}
                  onChange={(e) => onChange({ user_email: e.target.value })}
                  placeholder="name@example.com"
                />
                <small>Used to list your “My Rewards” and receive payouts.</small>
              </label>
            </div>

            <label className="field">
              <span>Stripe Connected Account ID (optional)</span>
              <input
                type="text"
                value={form.stripe_connected_account_id}
                onChange={(e) => onChange({ stripe_connected_account_id: e.target.value })}
                placeholder="Only needed if the agency uses Stripe payouts"
              />
              <small>
                For real payouts you must configure Stripe keys + connected accounts in the backend.
              </small>
            </label>

            {metaError && <div className="error-box">Meta error: {metaError}</div>}
            {error && <div className="error-box">Generation error: {error}</div>}

            <button className="primary-btn" type="submit" disabled={busy || !form.prompt}>
              {busy ? 'Generating artwork…' : 'Generate artwork'}
            </button>
          </form>
        </section>

        <section className="panel right">
          <div className="right-top">
            <h2>Latest Render</h2>
            {!last && <p className="placeholder">No artwork yet. Generate one to begin.</p>}
            {last && (
              <div className="preview-card">
                <img
                  src={`${API_BASE}${last.image_url}`}
                  alt={last.prompt}
                  className="preview-image"
                />
                <div className="preview-meta">
                  <div>
                    <h3>{last.style}</h3>
                    <p className="prompt">{last.prompt}</p>
                  </div>
                  <div className="meta-row">
                    <span>{last.palette}</span>
                    <span>
                      {last.width}×{last.height}
                    </span>
                    <span>seed {last.seed}</span>
                    <span>{last.provider}</span>
                  </div>
                  {last.redemption_id && (
                    <div className="reward-status">
                      Redemption #{last.redemption_id}: <strong>{last.redemption_status}</strong>
                      {last.reward_cents ? (
                        <> · Reward: {(last.reward_cents / 100).toFixed(2)} credits</>
                      ) : null}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          <div className="rewards-box">
            <div className="gallery-header">
              <h2>My Rewards</h2>
              <button
                className="ghost-btn"
                type="button"
                disabled={!form.user_email.trim()}
                onClick={() => void refreshRewards(form.user_email)}
              >
                Refresh
              </button>
            </div>

            {!form.user_email.trim() ? (
              <p className="placeholder">Enter your email to view reward status.</p>
            ) : rewardsLoading ? (
              <p className="placeholder">Loading rewards…</p>
            ) : rewards.length === 0 ? (
              <p className="placeholder">No rewards yet. Enter an agency code and generate an artwork.</p>
            ) : (
              <div className="rewards-list">
                {rewards.slice(0, 12).map((r) => (
                  <div key={r.id} className="reward-item">
                    <div className="reward-main">
                      <strong>{r.status}</strong>
                      <span className="reward-amount">
                        {(r.reward_cents / 100).toFixed(2)} credits
                      </span>
                    </div>
                    <div className="reward-sub">
                      Agency: {r.agency_code} · Provider: {r.payout_provider}
                      {r.payout_provider_ref ? ` · Ref: ${r.payout_provider_ref}` : ''}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="right-bottom">
            <div className="gallery-header">
              <h2>Generation Gallery</h2>
              <button className="ghost-btn" type="button" onClick={() => void gallery.refresh()}>
                Refresh
              </button>
            </div>
            {gallery.loading && <p className="placeholder">Loading gallery…</p>}
            <div className="gallery-grid">
              {gallery.items.map((g) => (
                <button
                  type="button"
                  key={g.id}
                  className={
                    gallery.selectedId === g.id ? 'gallery-item selected' : 'gallery-item'
                  }
                  onClick={() => {
                    void gallery.loadDetail(g.id)
                  }}
                >
                  <img src={`${API_BASE}${g.thumb_url}`} alt={g.prompt} />
                  <div className="gallery-caption">
                    <strong>{g.style}</strong>
                    <span>{new Date(g.created_at).toLocaleTimeString()}</span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </section>
      </main>

      <footer className="app-footer">
        <span>Offline-friendly procedural generator · Built with FastAPI + React</span>
      </footer>
    </div>
  )
}

export default App
