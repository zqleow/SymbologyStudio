import { useCallback, useEffect, useMemo, useState } from "react";
import FeatureLayer from "@arcgis/core/layers/FeatureLayer";
import "@arcgis/map-components/components/arcgis-map";
import "@arcgis/map-components/components/arcgis-legend";
import "@arcgis/map-components/components/arcgis-feature-table";
import "@arcgis/map-components/components/arcgis-expand";
import type { ArcgisMapCustomEvent } from "@arcgis/map-components";
import { ConfigPanel } from "./components/ConfigPanel";
import { aliasLookup, type DatasetField, toDatasetFields } from "./config/fields";
import { DEMO_USERS, useCurrentUser } from "./hooks/useCurrentUser";
import { useConfigurations } from "./hooks/useConfigurations";
import { applyConfiguration } from "./map/applyConfiguration";
import { queryFieldRange } from "./map/fieldRange";

// Must match a dataset id registered in the backend (backend/app/datasets.py).
// Extension point: load the dataset list from GET /api/v1/datasets and let the
// user pick one; everything below is already keyed by dataset id.
const DATASET_ID = "landscape-trees";
const FEATURE_LAYER_URL =
  "https://services.arcgis.com/V6ZHFr6zdgNZuVG0/arcgis/rest/services/Landscape_Trees/FeatureServer/0";

export default function App() {
  const [layer, setLayer] = useState<FeatureLayer | null>(null);
  const [table, setTable] = useState<HTMLArcgisFeatureTableElement | null>(null);
  const [fields, setFields] = useState<DatasetField[]>([]);
  const { userId, setUserId } = useCurrentUser();
  const state = useConfigurations(DATASET_ID, userId);
  const labelFor = useMemo(() => aliasLookup(fields), [fields]);

  const handleReady = useCallback((event: ArcgisMapCustomEvent<void>) => {
    const view = event.target.view;
    const treeLayer = new FeatureLayer({
      url: FEATURE_LAYER_URL,
      outFields: ["*"],
      popupTemplate: {
        title: "{Cmn_Name} (Tree {Tree_ID})",
        content: [
          {
            type: "fields",
            fieldInfos: [
              { fieldName: "Sci_Name", label: "Scientific name" },
              { fieldName: "Status", label: "Status" },
              { fieldName: "Condition", label: "Condition" },
              { fieldName: "Height", label: "Height (ft)" },
              { fieldName: "Native", label: "Native" },
              { fieldName: "Land_Use", label: "Land use" },
            ],
          },
        ],
      },
    });
    view?.map?.add(treeLayer);
    treeLayer.when(() => {
      if (treeLayer.fullExtent) view?.goTo(treeLayer.fullExtent).catch(() => {});
      setFields(toDatasetFields(treeLayer.fields));
      setLayer(treeLayer);
    });
  }, []);

  // The draft is the single source of truth for what the map and table show.
  useEffect(() => {
    if (layer && table && state.draft) applyConfiguration(layer, table, state.draft, labelFor);
  }, [layer, table, state.draft, labelFor]);

  const getRange = useCallback(
    (field: string) => {
      if (!layer) return Promise.reject(new Error("Layer not loaded"));
      return queryFieldRange(layer, field);
    },
    [layer],
  );

  return (
    <div className="app">
      <header className="topbar">
        <h1>Symbology Studio</h1>
        <label className="user">
          <span className="muted">Signed in as</span>
          <select value={userId} onChange={(e) => setUserId(e.target.value)} aria-label="Simulated user">
            {DEMO_USERS.map((u) => (
              <option key={u}>{u}</option>
            ))}
          </select>
          <span className="muted small">(simulated)</span>
        </label>
      </header>
      <div className="workspace">
        <main className="map-area">
          <arcgis-map
            id="map"
            basemap="topo-vector"
            onarcgisViewReadyChange={handleReady}
            style={{ flex: 1, minHeight: 0 }}
          >
            <arcgis-expand slot="bottom-left" expanded>
              <arcgis-legend />
            </arcgis-expand>
          </arcgis-map>
          {layer && (
            <arcgis-feature-table
              ref={setTable}
              referenceElement="map"
              layer={layer}
              style={{ height: "38vh" }}
            />
          )}
        </main>
        <ConfigPanel state={state} userId={userId} fields={fields} getRange={getRange} />
      </div>
    </div>
  );
}
