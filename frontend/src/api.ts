import type {
  UploadResponse,
  ProfileResponse,
  ChartRecommendation,
  ChartResponse,
  NarrativeResponse,
  PIIReport,
} from './types';

const API_BASE = '/api';

export async function uploadFile(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to upload file');
  }

  return response.json();
}

export async function getProfile(sessionId: string): Promise<ProfileResponse> {
  const response = await fetch(`${API_BASE}/profile/${sessionId}`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to get profile');
  }

  return response.json();
}

export async function getChartRecommendations(
  sessionId: string,
  maxCharts: number = 5
): Promise<{ recommendations: ChartRecommendation[] }> {
  const response = await fetch(
    `${API_BASE}/charts/recommend/${sessionId}?max_charts=${maxCharts}`
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to get recommendations');
  }

  return response.json();
}

export async function generateChart(
  sessionId: string,
  chartType: string,
  columns: Record<string, string>,
  title?: string
): Promise<ChartResponse> {
  const response = await fetch(`${API_BASE}/charts/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      chart_type: chartType,
      columns,
      title,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to generate chart');
  }

  return response.json();
}

export async function generateNarrative(
  sessionId: string,
  chartType: string,
  columns: Record<string, string>,
  title?: string,
  refinement?: string,
  customPrompt?: string
): Promise<NarrativeResponse> {
  const response = await fetch(`${API_BASE}/narrative/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      chart_type: chartType,
      columns,
      title,
      refinement,
      custom_prompt: customPrompt,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to generate narrative');
  }

  return response.json();
}

export async function refineNarrative(
  sessionId: string,
  originalNarrative: string,
  chartType: string,
  columns: Record<string, string>,
  userInstruction: string
): Promise<NarrativeResponse> {
  const response = await fetch(`${API_BASE}/narrative/refine`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      original_narrative: originalNarrative,
      chart_type: chartType,
      columns,
      user_instruction: userInstruction,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to refine narrative');
  }

  return response.json();
}

export async function detectPII(sessionId: string): Promise<PIIReport> {
  const response = await fetch(`${API_BASE}/pii/${sessionId}`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to detect PII');
  }

  return response.json();
}

export async function maskPII(
  sessionId: string,
  columns?: string[],
  method: string = 'hash'
): Promise<{ message: string; masked_columns: string[] }> {
  const response = await fetch(`${API_BASE}/mask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      columns,
      method,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to mask PII');
  }

  return response.json();
}

export async function cleanData(
  sessionId: string,
  options?: Record<string, unknown>
): Promise<{
  message: string;
  cleaning_log: unknown[];
  rows_before: number;
  rows_after: number;
  columns_before: number;
  columns_after: number;
}> {
  const response = await fetch(`${API_BASE}/clean`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      options,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to clean data');
  }

  return response.json();
}

export async function getDataPreview(
  sessionId: string,
  rows: number = 20
): Promise<{
  columns: string[];
  data: Record<string, unknown>[];
  total_rows: number;
  preview_rows: number;
}> {
  const response = await fetch(`${API_BASE}/data/${sessionId}?rows=${rows}`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to get data preview');
  }

  return response.json();
}

export async function getColumnTypes(sessionId: string): Promise<{
  column_types: Record<string, string>;
  summary: Record<string, unknown>;
}> {
  const response = await fetch(`${API_BASE}/types/${sessionId}`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to get column types');
  }

  return response.json();
}