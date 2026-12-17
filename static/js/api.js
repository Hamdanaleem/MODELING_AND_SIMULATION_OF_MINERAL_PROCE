/* API communication layer with in-flight request cancellation */

const ApiClient = (() => {
  const controllers = new Map();

  async function fetchHealth() {
    const res = await fetch("/api/health");
    if (!res.ok) throw new Error(`Health check failed (${res.status})`);
    return res.json();
  }

  async function simulate(machineId, payload) {
    if (controllers.has(machineId)) {
      controllers.get(machineId).abort();
    }
    const ctrl = new AbortController();
    controllers.set(machineId, ctrl);

    const res = await fetch(`/api/simulate/${machineId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: ctrl.signal,
    });

    if (!res.ok) {
      let detail = `Simulation error (${res.status})`;
      try {
        const err = await res.json();
        if (err && err.detail) {
          detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
        }
      } catch (_) {
        /* ignore JSON parse failure */
      }
      throw new Error(detail);
    }
    return res.json();
  }

  return { fetchHealth, simulate };
})();
