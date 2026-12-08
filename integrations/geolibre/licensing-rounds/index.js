// GeoLibre plugin for Licensing Rounds.
// Load it from GeoLibre's plugin manager by pointing at this folder (plugin.json + index.js),
// a .zip of it, or the raw HTTPS URL of plugin.json. Not exercised by CI.
const LAYERS = [{"id": "licensing_rounds", "title": "Oil and gas licensing rounds"}, {"id": "licensing_blocks", "title": "Blocks offered or bid in licensing rounds"}];
const DEFAULT_URL = "http://127.0.0.1:8080/ogc";
const KINDS = ["licences", "wells", "pipelines", "facilities", "fields"];

// The service's collections that match a choice: "rounds" (rounds, blocks, countries), "all",
// a kind (licences, wells, ...) or an ISO3 country code (e.g. HRV). Falls back to LAYERS.
async function listCollections(root, choice, auth) {
  const headers = auth ? { Authorization: "Basic " + btoa(auth) } : {};
  try {
    const body = await (await fetch(`${root.replace(/\/$/, "")}/collections`, { headers })).json();
    const c = (choice || "rounds").trim();
    return (body.collections || []).filter((col) => {
      const kw = col.keywords || [];
      if (c === "all") return true;
      if (c === "rounds") return col.id.startsWith("licensing_");
      return kw.includes(c) || kw.includes(c.toUpperCase());
    }).map((col) => ({ id: col.id, title: col.title || col.id }));
  } catch (e) {
    return LAYERS;
  }
}

async function fetchAll(root, id, auth) {
  const features = [];
  const headers = auth ? { Authorization: "Basic " + btoa(auth) } : {};
  let next = `${root.replace(/\/$/, "")}/collections/${id}/items?limit=10000`;
  while (next) {
    const page = await (await fetch(next, { headers })).json();
    features.push(...(page.features || []));
    const link = (page.links || []).find((l) => l.rel === "next");
    next = link ? link.href : null;
  }
  return { type: "FeatureCollection", features };
}

let unregister = null;

const plugin = {
  id: "licensing-rounds",
  name: "Licensing Rounds",
  version: "0.2.0",
  activate(app) {
    unregister = app.registerToolbarMenu?.({
      id: "licensing-rounds-menu",
      label: "Licensing Rounds",
      items: [
        {
          id: "licensing-rounds-service",
          label: "Load from OGC API service...",
          onSelect: async () => {
            const root = window.prompt("bidrounds OGC API - Features URL", DEFAULT_URL);
            if (!root) return;
            const user = window.prompt("Username (leave empty if the service is open)", "");
            const auth = user ? `${user}:${window.prompt("Password", "") || ""}` : null;
            const choice = window.prompt(
              `Layers: "rounds" (rounds, blocks, countries), "all", a kind (${KINDS.join(", ")}) or a country code such as HRV. Wells layers are large.`,
              "rounds");
            if (!choice) return;
            for (const layer of await listCollections(root, choice, auth)) {
              const data = await fetchAll(root, layer.id, auth);
              app.addGeoJsonLayer?.(layer.title, data, `${root}/collections/${layer.id}`);
            }
          },
        },
        {
          id: "licensing-rounds-geojson",
          label: "Load GeoJSON from URL...",
          onSelect: async () => {
            const url = window.prompt("GeoJSON URL (WGS 84)");
            if (!url) return;
            const data = await (await fetch(url)).json();
            app.addGeoJsonLayer?.(url.split("/").pop(), data, url);
          },
        },
      ],
    });
  },
  deactivate() {
    if (typeof unregister === "function") unregister();
    unregister = null;
  },
};

export default plugin;
export { plugin };
