import { useState } from 'react'
import type { FormEvent } from 'react'

type Source = {
  source_id: string
  passage: {
    chunk_id: string
    ticker: string
    fiscal_year: number
    section_name: string
    content: string
    source_url: string
  }
}

type FinancialAnswer = {
  question: string
  status: string
  answer: string
  sources: Source[]
  total_ms: number
  retrieved_chunks: number
  model: string | null
  generation_attempts: number
  quality: {
    approved: boolean
    citation_validation: {
      valid: boolean
    }
    numerical_validation: {
      status: string
      total_checks: number
      passed_checks: number
    }
  }
}

const companies = [
  { ticker: 'AAPL', name: 'Apple' },
  { ticker: 'MSFT', name: 'Microsoft' },
  { ticker: 'NVDA', name: 'NVIDIA' },
  { ticker: 'AMZN', name: 'Amazon' },
  { ticker: 'GOOGL', name: 'Alphabet' },
]

function getSafeSourceUrl(value: string): string | null {
  try {
    const url = new URL(value)

    if (
      url.protocol === 'https:' &&
      ['www.sec.gov', 'sec.gov'].includes(url.hostname)
    ) {
      return url.href
    }
  } catch {
    return null
  }

  return null
}

function App() {
  const [ticker, setTicker] = useState('GOOGL')
  const [year, setYear] = useState(2025)
  const [section, setSection] = useState('')
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<FinancialAnswer | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!query.trim() || loading) return

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await fetch('/api/v1/financial/ask', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: query.trim(),
          filters: {
            ticker,
            fiscal_year: year,
            section: section || null,
          },
          top_k: 5,
        }),
      })

      if (!response.ok) {
        throw new Error(`Request failed (HTTP ${response.status})`)
      }

      const data: FinancialAnswer = await response.json()
      setResult(data)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to complete analysis.',
      )
    } finally {
      setLoading(false)
    }
  }

  function loadExample() {
    setTicker('GOOGL')
    setYear(2025)
    setSection('')
    setQuery(
      'What antitrust and regulatory risks does Alphabet disclose?',
    )
  }

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <div className="brand-icon">DC</div>
          <div>
            <h1>Document Copilot</h1>
            <p>Financial Research Workspace</p>
          </div>
        </div>

        <span className="header-label">SEC 10-K Analysis</span>
      </header>

      <main className="workspace">
        <aside className="panel">
          <h2>Research parameters</h2>

          <form onSubmit={handleSubmit}>
            <fieldset disabled={loading}>
              <label htmlFor="company">Company</label>
              <select
                id="company"
                value={ticker}
                onChange={e => setTicker(e.target.value)}
              >
                {companies.map(company => (
                  <option
                    key={company.ticker}
                    value={company.ticker}
                  >
                    {company.name} ({company.ticker})
                  </option>
                ))}
              </select>

              <label htmlFor="year">Fiscal year</label>
              <select
                id="year"
                value={year}
                onChange={e => setYear(Number(e.target.value))}
              >
                {[2025, 2024, 2023, 2022, 2021].map(value => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>

              <label htmlFor="section">Filing section</label>
              <select
                id="section"
                value={section}
                onChange={e => setSection(e.target.value)}
              >
                <option value="">All indexed sections</option>
                <option value="1">Business</option>
                <option value="1A">Risk Factors</option>
                <option value="7">MD&A</option>
                <option value="7A">Market Risk</option>
              </select>

              <label htmlFor="question">Research question</label>
              <textarea
                id="question"
                value={query}
                onChange={e => setQuery(e.target.value)}
                placeholder="Ask a question about the company's filing..."
                rows={6}
                required
              />

              <button
                className="primary"
                type="submit"
                disabled={loading || !query.trim()}
              >
                {loading ? 'Analyzing filing...' : 'Analyze filing'}
              </button>

              <button
                className="secondary"
                type="button"
                onClick={loadExample}
              >
                Load example question
              </button>
            </fieldset>
          </form>
        </aside>

        <section
          className="panel results"
          aria-busy={loading}
          aria-live="polite"
        >
          <h2>Research findings</h2>

          {!loading && !result && !error && (
            <div className="empty-state">
              <h3>Explore company disclosures</h3>
              <p>
                Select a company and submit a question to receive
                an evidence-grounded financial analysis.
              </p>
            </div>
          )}

          {loading && (
            <div className="loading-state">
              <div className="spinner" />
              <p>Retrieving evidence and generating your answer...</p>
            </div>
          )}

          {error && (
            <div className="error-message" role="alert">
              {error}
            </div>
          )}

          {result && (
            <>
              <div className="result-heading">
                <h3>{result.question}</h3>
                <span
                  className={
                    result.status === 'PASSED'
                      ? 'badge success'
                      : 'badge warning'
                  }
                >
                  {result.status}
                </span>
              </div>

              <div className="metrics">
                <div>
                  <small>Response time</small>
                  <strong>
                    {(result.total_ms / 1000).toFixed(2)}s
                  </strong>
                </div>

                <div>
                  <small>Cited sources</small>
                  <strong>{result.sources.length}</strong>
                </div>

                <div>
                  <small>Retrieved chunks</small>
                  <strong>{result.retrieved_chunks}</strong>
                </div>
              </div>

              <div className="answer">
                {result.answer}
              </div>

              {result.sources.length > 0 && (
                <div className="sources">
                  <h3>Supporting evidence</h3>

                  {result.sources.map(source => {
                    const url = getSafeSourceUrl(
                      source.passage.source_url,
                    )

                    return (
                      <details key={source.source_id}>
                        <summary>
                          <span className="source-id">
                            {source.source_id}
                          </span>

                          {source.passage.section_name}

                          <span className="source-meta">
                            {source.passage.ticker} ·{' '}
                            {source.passage.fiscal_year}
                          </span>
                        </summary>

                        <div className="passage">
                          {source.passage.content}
                        </div>

                        {url && (
                          <a
                            href={url}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            View original SEC filing ↗
                          </a>
                        )}
                      </details>
                    )
                  })}
                </div>
              )}

              <div className="validation">
                Answer approved:{' '}
                <strong>
                  {result.quality.approved ? 'Yes' : 'No'}
                </strong>
                {' · '}
                Model: {result.model ?? 'Not used'}
              </div>
            </>
          )}
        </section>
      </main>
    </div>
  )
}

export default App