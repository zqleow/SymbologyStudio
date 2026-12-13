/**
 * Reads a numeric field's range from the feature service, to suggest stops.
 *
 * The upper bound uses the 95th percentile when the service supports it, so a
 * few extreme values (e.g. one huge tree) don't squash everything else into
 * the bottom of the scale.
 */
import type FeatureLayer from "@arcgis/core/layers/FeatureLayer";
import StatisticDefinition from "@arcgis/core/rest/support/StatisticDefinition";
import type { FieldRange } from "../config/stops";

async function statistics(
  layer: FeatureLayer,
  definitions: StatisticDefinition[],
): Promise<Record<string, unknown>> {
  const query = layer.createQuery();
  query.outStatistics = definitions;
  const result = await layer.queryFeatures(query);
  return result.features[0]?.attributes ?? {};
}

export async function queryFieldRange(layer: FeatureLayer, field: string): Promise<FieldRange> {
  const stats = await statistics(layer, [
    new StatisticDefinition({ statisticType: "min", onStatisticField: field, outStatisticFieldName: "lo" }),
    new StatisticDefinition({ statisticType: "max", onStatisticField: field, outStatisticFieldName: "hi" }),
  ]);
  const min = Number(stats.lo ?? 0);
  let max = Number(stats.hi ?? min + 1);

  try {
    const p95 = await statistics(layer, [
      new StatisticDefinition({
        statisticType: "percentile-continuous",
        onStatisticField: field,
        outStatisticFieldName: "p95",
        statisticParameters: { value: 0.95 },
      }),
    ]);
    const value = Number(p95.p95);
    if (Number.isFinite(value) && value > min) max = value;
  } catch {
    // Percentiles are not supported by every service; min/max is a fine fallback.
  }
  return { min, max };
}
