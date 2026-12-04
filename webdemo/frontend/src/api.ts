export type DatasetId = 'beauty' | 'sports';
export type Method = 'icsrec' | 'srs';
export type AlphaMode = 'auto' | 'manual';
export interface DatasetInfo {
  id: DatasetId; label: string; users: number; items: number; interactions: number;
  epoch: number; model_status: 'ready' | 'error'; model_error: string | null; model_version: string | null;
  metadata_available?: boolean; metadata_error?: string | null;
}
export interface UserInfo { user_id: string; history_length: number }
export interface UserPage { items: UserInfo[]; next_cursor: number | null; total: number }
export interface Session {
  session_id: string; dataset: DatasetId; user_id: string | null; history_ids: number[];
  original_history_ids: number[]; added_item_ids: number[]; revision: number; history_length_used: number;
}
export interface RecommendationItem {
  item_id: number; rank: number; relevance: number; similarity_penalty: number | null; marginal_gain: number | null;
}
export interface Comparison {
  request_id: string; session_id: string; session_revision: number; dataset: DatasetId;
  model_version: string; mode: 'personalized' | 'popular'; k: number; history_length_used: number;
  candidate_count_after_filter: number; alpha_used: number | null;
  baseline_items: RecommendationItem[]; srs_items: RecommendationItem[];
  baseline_ild: number; srs_ild: number; shared_item_ids: number[]; slate_score: number | null;
  timing_ms: { retrieval: number; selection: number; total: number }; warnings: string[];
}
export interface Benchmark {
  dataset: DatasetId; label: string; epoch: number; source: 'kaggle_saved'; metrics: Record<string, unknown>;
}

export interface Product {
  item_id: number; title: string; asin: string | null; image_url: string | null;
  price: number | null; brand: string; category: string; metadata_available: boolean;
}
export interface ProductResults {
  request_id: string; session_id: string; session_revision: number; dataset: DatasetId;
  query: string; items: Product[]; total: number; cursor: number; next_cursor: number | null;
}

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); this.name = 'ApiError'; }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...options.headers },
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw new ApiError('Không kết nối được máy chủ. Hãy kiểm tra backend local và thử lại.', 0);
  }
  if (!response.ok) {
    let detail: unknown;
    try { detail = (await response.json()).detail; } catch { /* Keep a readable fallback. */ }
    if (Array.isArray(detail) && detail.some(entry => entry.type === 'extra_forbidden' && entry.loc?.includes('record_history'))) {
      throw new ApiError('Máy chủ đang chạy phiên bản cũ. Hãy dừng demo bằng Ctrl+C, chạy lại Start-Demo.ps1 rồi tải lại trang.', response.status);
    }
    const message = typeof detail === 'string' ? detail : Array.isArray(detail)
      ? detail.map((entry: { msg?: string }) => entry.msg || 'Dữ liệu chưa hợp lệ').join('; ')
      : `Yêu cầu không thành công (HTTP ${response.status}).`;
    throw new ApiError(message, response.status);
  }
  return response.json() as Promise<T>;
}

export function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : 'Đã có lỗi xảy ra. Vui lòng thử lại.';
}
export function isAborted(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError';
}
export function post<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  return api<T>(path, { method: 'POST', body: JSON.stringify(body), signal });
}
