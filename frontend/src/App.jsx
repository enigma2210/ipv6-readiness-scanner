import { useMemo, useState } from "react";
import { BASE_URL } from "./config/api";

const STATUS_FOUND = "FOUND";

function isFinalIpv6Found(item) {
  return (item?.final_ipv6_status ?? item?.aaaa?.status) === STATUS_FOUND;
}

function parseDomains(inputText) {
  return Array.from(
    new Set(
      inputText
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter(Boolean)
    )
  );
}

function normalizeApiResults(payload) {
  if (!payload) {
    return [];
  }

  if (Array.isArray(payload)) {
    return payload;
  }

  if (Array.isArray(payload.structured_results)) {
    return payload.structured_results;
  }

  if (payload.result && typeof payload.result === "object") {
    return [payload.result];
  }

  if (payload.domain && payload.aaaa && payload.mx) {
    return [payload];
  }

  return [];
}

async function fetchJsonOrThrow(url, options = undefined) {
  const response = await fetch(url, options);

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  const contentType = response.headers.get("content-type") || "";
  if (!contentType.toLowerCase().includes("application/json")) {
    throw new Error("Invalid API response format.");
  }

  return response.json();
}

function buildCsv(results) {
  const header = ["Domain", "IPv6", "Mail", "Status"];
  const rows = results.map((item) => {
    const hasIpv6 = isFinalIpv6Found(item) ? "Yes" : "No";
    const hasMail = item?.mx?.status === STATUS_FOUND ? "Yes" : "No";
    return [item.domain ?? "", hasIpv6, hasMail, item.interpretation ?? ""];
  });

  return [header, ...rows]
    .map((cols) => cols.map((value) => `"${String(value).replace(/"/g, '""')}"`).join(","))
    .join("\n");
}

function downloadBlob(content, fileName, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  anchor.click();
  URL.revokeObjectURL(url);
}

function MetricCard({ label, value }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-5 py-4">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-slate-900">{value}</p>
    </div>
  );
}

function StatusPill({ ok }) {
  const base = "inline-flex h-7 w-7 items-center justify-center rounded-full text-sm font-semibold";
  const style = ok
    ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200"
    : "bg-rose-50 text-rose-700 ring-1 ring-rose-200";

  return <span className={`${base} ${style}`}>{ok ? "\u2713" : "\u2715"}</span>;
}

export default function App() {
  const [domainInput, setDomainInput] = useState("");
  const [results, setResults] = useState([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [isDownloadingPdf, setIsDownloadingPdf] = useState(false);

  const metrics = useMemo(() => {
    const total = results.length;
    const ipv6Ready = results.filter((item) => isFinalIpv6Found(item)).length;
    const missingIpv6 = total - ipv6Ready;
    return { total, ipv6Ready, missingIpv6 };
  }, [results]);

  async function analyzeDomains() {
    const domains = parseDomains(domainInput);

    if (domains.length === 0) {
      setErrorMessage("Please enter at least one valid domain line.");
      setResults([]);
      return;
    }

    setErrorMessage("");
    setIsAnalyzing(true);

    try {
      let payload;
      if (domains.length === 1) {
        payload = await fetchJsonOrThrow(
          `${BASE_URL}/analyze?domain=${encodeURIComponent(domains[0])}`
        );
      } else {
        payload = await fetchJsonOrThrow(`${BASE_URL}/analyze-bulk`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(domains)
        });
      }
      const normalizedResults = normalizeApiResults(payload);
      setResults(normalizedResults);

      if (normalizedResults.length === 0) {
        setErrorMessage("No analyzable results were returned by the server.");
      }
    } catch (_error) {
      setResults([]);
      setErrorMessage("Unable to fetch results. Please check backend connection.");
    } finally {
      setIsAnalyzing(false);
    }
  }

  async function downloadPdf() {
    if (results.length === 0 || isDownloadingPdf) {
      return;
    }

    setIsDownloadingPdf(true);
    setErrorMessage("");

    try {
      window.open(`${BASE_URL}/download/pdf`, "_blank", "noopener,noreferrer");
    } catch (_error) {
      setErrorMessage("Unable to fetch results. Please check backend connection.");
    } finally {
      setIsDownloadingPdf(false);
    }
  }

  function exportCsv() {
    if (results.length === 0) {
      return;
    }
    downloadBlob(buildCsv(results), "ipv6-readiness-results.csv", "text/csv;charset=utf-8");
  }

  return (
    <main className="min-h-screen px-6 py-12 md:px-10">
      <div className="mx-auto w-full max-w-5xl">
        <header className="mb-14 text-center">
          <h1 className="text-4xl font-semibold tracking-tight text-slate-900 md:text-5xl">
            IPv6 Readiness Analyzer
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-lg text-slate-600">
            Assess IPv6 readiness with precision.
          </p>
        </header>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 md:p-8">
          <h2 className="text-lg font-medium text-slate-900">Domains</h2>
          <p className="mt-2 text-sm text-slate-500">
            Enter one domain per line for accurate AAAA and MX analysis.
          </p>

          <textarea
            value={domainInput}
            onChange={(event) => setDomainInput(event.target.value)}
            disabled={isAnalyzing}
            placeholder="Enter a domain or paste multiple domains (one per line)"
            className="mt-5 h-44 w-full resize-y rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 shadow-sm transition focus:border-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-200 disabled:cursor-not-allowed disabled:bg-slate-100"
          />

          <div className="mt-5 flex items-center justify-between gap-4">
            <button
              type="button"
              onClick={analyzeDomains}
              disabled={isAnalyzing}
              className="inline-flex min-w-28 items-center justify-center rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-400"
            >
              Analyze
            </button>

            {isAnalyzing ? (
              <div className="flex items-center gap-3 text-sm text-slate-600">
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-slate-700" />
                <span>Analyzing DNS records...</span>
              </div>
            ) : null}
          </div>
        </section>

        {errorMessage ? (
          <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
            {errorMessage}
          </div>
        ) : null}

        {results.length > 0 ? (
          <section className="mt-10 space-y-6">
            <div className="grid gap-4 sm:grid-cols-3">
              <MetricCard label="Total domains" value={metrics.total} />
              <MetricCard label="IPv6 Ready" value={metrics.ipv6Ready} />
              <MetricCard label="Missing IPv6" value={metrics.missingIpv6} />
            </div>

            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50">
                  <tr>
                    <th className="px-6 py-4 text-left font-medium text-slate-600">Domain</th>
                    <th className="px-6 py-4 text-center font-medium text-slate-600">IPv6</th>
                    <th className="px-6 py-4 text-center font-medium text-slate-600">Mail</th>
                    <th className="px-6 py-4 text-left font-medium text-slate-600">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {results.map((item) => {
                    const hasIpv6 = isFinalIpv6Found(item);
                    const hasMail = item?.mx?.status === STATUS_FOUND;
                    return (
                      <tr key={item.domain} className="transition hover:bg-slate-50">
                        <td className="px-6 py-4 text-slate-900">{item.domain}</td>
                        <td className="px-6 py-4 text-center">
                          <StatusPill ok={hasIpv6} />
                        </td>
                        <td className="px-6 py-4 text-center">
                          <StatusPill ok={hasMail} />
                        </td>
                        <td className="px-6 py-4 text-slate-600">{item.interpretation}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="flex flex-wrap items-center justify-end gap-3">
              <button
                type="button"
                onClick={downloadPdf}
                disabled={isDownloadingPdf}
                className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isDownloadingPdf ? "Preparing PDF..." : "Download PDF"}
              </button>
              <button
                type="button"
                onClick={exportCsv}
                className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
              >
                Export CSV
              </button>
            </div>
          </section>
        ) : null}
      </div>
    </main>
  );
}
