import { useEffect, useMemo, useState } from 'react';
import { Settings2 } from 'lucide-react';
import type { ChartRecommendation } from '../types';

interface ManualChartBuilderProps {
  sessionId: string | null;
  columnTypes: Record<string, string>;
  isLoading: boolean;
  onGenerateCustomChart: (rec: ChartRecommendation) => Promise<void>;
}

const chartOptions = [
  { value: 'histogram', label: 'Histogram' },
  { value: 'bar_chart', label: 'Bar Chart (Count)' },
  { value: 'bar_chart_aggregated', label: 'Bar Chart (Aggregated)' },
  { value: 'pie_chart', label: 'Pie Chart' },
  { value: 'line_chart', label: 'Line Chart' },
  { value: 'scatter', label: 'Scatter Plot' },
  { value: 'scatter_colored', label: 'Scatter Plot (Colored)' },
  { value: 'line_chart_multi', label: 'Multi-Line Chart' },
  { value: 'area_chart', label: 'Area Chart' },
  { value: 'boxplot', label: 'Boxplot' },
  { value: 'boxplot_grouped', label: 'Grouped Boxplot' },
  { value: 'heatmap', label: 'Heatmap' },
];

export function ManualChartBuilder({
  sessionId,
  columnTypes,
  isLoading,
  onGenerateCustomChart,
}: ManualChartBuilderProps) {
  const [chartType, setChartType] = useState('bar_chart');
  const [xColumn, setXColumn] = useState('');
  const [yColumn, setYColumn] = useState('');
  const [colorColumn, setColorColumn] = useState('');
  const [agg, setAgg] = useState('mean');
  const [error, setError] = useState<string | null>(null);

  const allColumns = useMemo(() => Object.keys(columnTypes), [columnTypes]);
  const numericColumns = useMemo(
    () => allColumns.filter((col) => columnTypes[col] === 'numeric'),
    [allColumns, columnTypes]
  );
  const categoricalColumns = useMemo(
    () => allColumns.filter((col) => columnTypes[col] === 'categorical'),
    [allColumns, columnTypes]
  );
  const temporalColumns = useMemo(
    () => allColumns.filter((col) => columnTypes[col] === 'temporal'),
    [allColumns, columnTypes]
  );

  useEffect(() => {
    if (!allColumns.length) return;

    if (!xColumn) setXColumn(allColumns[0] || '');
    if (!yColumn) setYColumn(numericColumns[0] || '');
    if (!colorColumn) setColorColumn(categoricalColumns[0] || '');
  }, [allColumns, numericColumns, categoricalColumns, xColumn, yColumn, colorColumn]);

  const validate = () => {
    switch (chartType) {
      case 'histogram':
      case 'boxplot':
        if (!xColumn || !numericColumns.includes(xColumn)) {
          return 'This chart requires one numeric column.';
        }
        break;

      case 'bar_chart':
      case 'pie_chart':
        if (!xColumn || !categoricalColumns.includes(xColumn)) {
          return 'This chart requires one categorical column.';
        }
        break;

      case 'bar_chart_aggregated':
      case 'boxplot_grouped':
        if (!xColumn || !categoricalColumns.includes(xColumn) || !yColumn || !numericColumns.includes(yColumn)) {
          return 'This chart requires one categorical column and one numeric column.';
        }
        break;

      case 'line_chart':
      case 'area_chart':
        if (!xColumn || !(temporalColumns.includes(xColumn) || categoricalColumns.includes(xColumn)) || !yColumn || !numericColumns.includes(yColumn)) {
          return 'This chart requires an x column and one numeric y column.';
        }
        break;

      case 'scatter':
        if (!xColumn || !numericColumns.includes(xColumn) || !yColumn || !numericColumns.includes(yColumn)) {
          return 'Scatter plot requires two numeric columns.';
        }
        break;

      case 'scatter_colored':
        if (!xColumn || !numericColumns.includes(xColumn) || !yColumn || !numericColumns.includes(yColumn) || !colorColumn || !categoricalColumns.includes(colorColumn)) {
          return 'Colored scatter plot requires two numeric columns and one categorical column.';
        }
        break;

      case 'line_chart_multi':
        if (!xColumn || !temporalColumns.includes(xColumn) || !yColumn || !numericColumns.includes(yColumn) || !colorColumn || !categoricalColumns.includes(colorColumn)) {
          return 'Multi-line chart requires one temporal, one numeric, and one categorical column.';
        }
        break;

      case 'heatmap':
        if (!xColumn || !categoricalColumns.includes(xColumn) || !yColumn || !categoricalColumns.includes(yColumn)) {
          return 'Heatmap requires two categorical columns.';
        }
        break;

      default:
        break;
    }

    return null;
  };

  const buildColumns = (): Record<string, string> => {
    const result: Record<string, string> = {};

    switch (chartType) {
        case 'histogram':
        case 'boxplot':
        result.x = xColumn;
        break;

        case 'bar_chart':
        result.x = xColumn;
        break;

        case 'pie_chart':
        result.category = xColumn;
        break;

        case 'bar_chart_aggregated':
        result.x = xColumn;
        result.y = yColumn;
        result.agg = agg;
        break;

        case 'line_chart':
        case 'area_chart':
        result.x = xColumn;
        result.y = yColumn;
        break;

        case 'scatter':
        result.x = xColumn;
        result.y = yColumn;
        break;

        case 'scatter_colored':
        result.x = xColumn;
        result.y = yColumn;
        result.color = colorColumn;
        break;

        case 'line_chart_multi':
        result.x = xColumn;
        result.y = yColumn;
        result.color = colorColumn;
        break;

        case 'boxplot_grouped':
        result.x = xColumn;
        result.y = yColumn;
        break;

        case 'heatmap':
        result.x = xColumn;
        result.y = yColumn;
        break;

        default:
        result.x = xColumn;
        break;
    }

    return result;
    };

  const handleGenerate = async () => {
    setError(null);

    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }

    const customRecommendation: ChartRecommendation = {
      chart_type: chartType,
      columns: buildColumns(),
      title: `Custom ${chartType.replace(/_/g, ' ')}`,
      priority: 999,
      reason: 'Manually selected by user',
    };

    await onGenerateCustomChart(customRecommendation);
  };

  return (
    <div className="glass-card p-6 space-y-4">
      <h3 className="text-lg font-display font-semibold flex items-center gap-2">
        <Settings2 className="w-5 h-5 text-teal" />
        Manual Chart Builder
      </h3>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label className="block text-sm text-steel mb-2">Chart Type</label>
          <select
            value={chartType}
            onChange={(e) => setChartType(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-navy border border-steel/30 text-silver"
          >
            {chartOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm text-steel mb-2">X / Category Column</label>
          <select
            value={xColumn}
            onChange={(e) => setXColumn(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-navy border border-steel/30 text-silver"
          >
            <option value="">Select column</option>
            {allColumns.map((col) => (
              <option key={col} value={col}>
                {col}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm text-steel mb-2">Y Column</label>
          <select
            value={yColumn}
            onChange={(e) => setYColumn(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-navy border border-steel/30 text-silver"
          >
            <option value="">Select numeric column</option>
            {numericColumns.map((col) => (
              <option key={col} value={col}>
                {col}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm text-steel mb-2">Color / Group Column</label>
          <select
            value={colorColumn}
            onChange={(e) => setColorColumn(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-navy border border-steel/30 text-silver"
          >
            <option value="">Select categorical column</option>
            {categoricalColumns.map((col) => (
              <option key={col} value={col}>
                {col}
              </option>
            ))}
          </select>
        </div>
      </div>

      {chartType === 'bar_chart_aggregated' && (
        <div className="max-w-xs">
          <label className="block text-sm text-steel mb-2">Aggregation</label>
          <select
            value={agg}
            onChange={(e) => setAgg(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-navy border border-steel/30 text-silver"
          >
            <option value="mean">Mean</option>
            <option value="sum">Sum</option>
            <option value="median">Median</option>
            <option value="min">Min</option>
            <option value="max">Max</option>
          </select>
        </div>
      )}

      {error && (
        <div className="p-3 rounded-lg bg-coral/10 border border-coral/30 text-coral text-sm">
          {error}
        </div>
      )}

      <button
        onClick={handleGenerate}
        disabled={!sessionId || isLoading}
        className="px-5 py-3 rounded-xl bg-teal text-midnight font-semibold hover:shadow-glow transition-shadow disabled:opacity-50 disabled:cursor-not-allowed"
      >
        Generate Custom Chart
      </button>
    </div>
  );
}