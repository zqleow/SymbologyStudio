/** Applies a configuration to the ArcGIS layer (symbology) and feature table (columns). */
import type FeatureLayer from "@arcgis/core/layers/FeatureLayer";
import SimpleRenderer from "@arcgis/core/renderers/SimpleRenderer";
import FieldColumnTemplate from "@arcgis/core/widgets/FeatureTable/support/FieldColumnTemplate";
import TableTemplate from "@arcgis/core/widgets/FeatureTable/support/TableTemplate";
import type { ConfigurationBody } from "../api/client";
import { buildRendererSpec } from "../config/renderer";

type RendererProperties = ConstructorParameters<typeof SimpleRenderer>[0];

export function applyConfiguration(
  layer: FeatureLayer,
  table: HTMLArcgisFeatureTableElement,
  body: ConfigurationBody,
  labelFor: (field: string) => string,
): void {
  const spec = buildRendererSpec(body.symbolConfig, labelFor);
  layer.renderer = new SimpleRenderer(spec as unknown as RendererProperties);

  table.tableTemplate = new TableTemplate({
    columnTemplates: body.tableConfig.columns.map(
      (fieldName) => new FieldColumnTemplate({ fieldName, label: labelFor(fieldName) }),
    ),
  });
}
