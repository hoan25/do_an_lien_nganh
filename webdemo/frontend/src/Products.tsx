import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { api, post, isAborted, messageOf } from './api';
import type { DatasetId, Product, ProductResults, Session } from './api';

export function ProductImage({ product, id }: { product?: Product; id: number }) {
  const [failed, setFailed] = useState<string | null>(null);
  const [loaded, setLoaded] = useState<string | null>(null);
  const url = product?.image_url;
  return <div className="product-image">{url && failed !== url
    ? <>{loaded !== url && <small>Đang tải ảnh…</small>}<img src={url} alt={product?.title ?? `Item #${id}`} loading="lazy" referrerPolicy="no-referrer" onLoad={() => setLoaded(url)} onError={() => setFailed(url)} /></>
    : <span aria-label="Chưa có ảnh">◇<small>#{id}</small></span>}</div>;
}

export function ProductPrice({ product }: { product?: Product }) {
  if (!product?.metadata_available) return null;
  return <p className="product-price">{product.price === null ? 'Chưa có giá' : <>Giá trong dataset <b>{product.price.toLocaleString('en-US', { maximumFractionDigits: 2 })}</b></>}</p>;
}

export function ProductDetails({ product, id, children }: { product?: Product; id: number; children?: ReactNode }) {
  return <details className="product-details"><summary>Chi tiết</summary>
    <p className="full-product-title">{product?.title ?? `Item #${id}`}</p>
    <span>Item #{id}{product?.asin ? ` · ${product.asin}` : ''}</span>
    {product?.brand && product.brand !== 'Unknown' && <span>{product.brand}</span>}
    {product?.category && <span>{product.category}</span>}{children}
  </details>;
}

export function useProducts(dataset: DatasetId, ids: number[]) {
  const key = [...new Set(ids)].sort((a, b) => a - b).join(',');
  const [loaded, setLoaded] = useState<{ dataset: DatasetId; products: Record<number, Product> }>({ dataset, products: {} });
  const [error, setError] = useState('');
  useEffect(() => {
    const controller = new AbortController(); setError('');
    if (!key) return () => controller.abort();
    const values = key.split(',');
    const chunks: string[] = [];
    for (let i = 0; i < values.length; i += 100) chunks.push(values.slice(i, i + 100).join(','));
    Promise.all(chunks.map(chunk => api<{ items: Product[] }>(`/products?dataset=${dataset}&ids=${chunk}`, { signal: controller.signal })))
      .then(results => { if (!controller.signal.aborted) setLoaded({ dataset, products: Object.fromEntries(results.flatMap(r => r.items).map(p => [p.item_id, p])) }); })
      .catch(e => { if (!isAborted(e)) setError(messageOf(e)); });
    return () => controller.abort();
  }, [dataset, key]);
  return { products: loaded.dataset === dataset ? loaded.products : {}, error };
}

type SearchHistory = { request_id: string; query: string; created_at: string };
export function ProductSearch({ session, busy, add }: {
  session: Session; busy: boolean; add: (itemId: number, requestId: string) => void;
}) {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<ProductResults | null>(null);
  const [history, setHistory] = useState<SearchHistory[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [historyError, setHistoryError] = useState('');
  const [clearing, setClearing] = useState(false);
  const [showAllHistory, setShowAllHistory] = useState(false);
  const lastSearch = useRef({ text: '', cursor: 0, recordHistory: false });
  const browsePage = useRef({ cursor: 0, total: 0 });
  const active = useRef<AbortController | null>(null);
  const historyGeneration = useRef(0);
  const revision = useRef(session.revision);
  revision.current = session.revision;
  async function loadHistory(signal?: AbortSignal) {
    const generation = ++historyGeneration.current;
    try {
      const data = await api<{ items: SearchHistory[] }>(`/sessions/${session.session_id}/search-history`, { signal });
      if (!signal?.aborted && generation === historyGeneration.current) { setHistory(data.items); setHistoryError(''); }
    } catch (e) { if (!isAborted(e) && generation === historyGeneration.current) setHistoryError(messageOf(e)); }
  }
  useEffect(() => {
    // Refresh the visible page after a selection without recording a new query
    // or collapsing the product grid and moving the reader's scroll position.
    void search(lastSearch.current.text, lastSearch.current.cursor, false);
    return () => { active.current?.abort(); };
  }, [session.session_id, session.revision]);
  async function search(text: string, cursor = 0, recordHistory = true) {
    if (recordHistory && (busy || clearing)) return;
    active.current?.abort(); const controller = new AbortController(); active.current = controller;
    setLoading(true); setError('');
    if (recordHistory) setQuery(text);
    lastSearch.current = { text, cursor, recordHistory };
    try {
      const response = await post<ProductResults>('/products/search', { session_id: session.session_id, query: text, cursor, limit: 6, record_history: recordHistory }, controller.signal);
      if (!controller.signal.aborted && response.session_revision === revision.current) {
        setResult(response);
        if (!text.trim()) browsePage.current = { cursor: response.cursor, total: response.total };
      }
      await loadHistory(controller.signal);
    } catch (e) { if (!isAborted(e)) setError(messageOf(e)); }
    finally { if (!controller.signal.aborted) setLoading(false); }
  }
  async function clear() {
    ++historyGeneration.current;
    setClearing(true);
    try { await api(`/sessions/${session.session_id}/search-history`, { method: 'DELETE' }); setHistory([]); setHistoryError(''); }
    catch (e) { setHistoryError(messageOf(e)); }
    finally { setClearing(false); }
  }
  function refreshProducts() {
    if (busy || loading || clearing) return;
    const browse = browsePage.current;
    const next = browse.cursor + 6 < browse.total ? browse.cursor + 6 : 0;
    setQuery('');
    void search('', next, false);
  }
  const recent = history.filter((entry, index) => history.findIndex(other => other.query === entry.query) === index).slice(0, 5);
  return <section className="product-search" data-testid="product-search-panel" aria-label="Tìm sản phẩm">
    <h3>Tìm sản phẩm để thêm tương tác</h3>
    <form className="product-search-form" onSubmit={e => { e.preventDefault(); void search(query); }}>
      <label className="sr-only" htmlFor="product-query">Tìm tên sản phẩm hoặc ASIN</label>
      <input id="product-query" data-testid="product-query" value={query} maxLength={200} placeholder="Tìm tên sản phẩm hoặc ASIN" onChange={e => setQuery(e.target.value)} />
      <button className="button primary" data-testid="product-search-submit" disabled={busy || loading}>Tìm kiếm</button>
    </form>
    <div className="refresh-products"><button type="button" className="button secondary" data-testid="refresh-products" disabled={busy || loading || clearing} onClick={refreshProducts}>Đổi sản phẩm</button><span className="field-help">Xem nhóm khác trong dataset, bỏ lọc từ khóa.</span></div>
    {!!history.length && <div className="recent-searches"><span>Tìm gần đây</span>
      <div className="search-history-chips">{recent.map(entry => <button type="button" key={entry.request_id} disabled={busy || loading || clearing} onClick={() => void search(entry.query)}>{entry.query}</button>)}</div>
      <button className="text-button" data-testid="search-history-toggle" aria-expanded={showAllHistory} onClick={() => setShowAllHistory(!showAllHistory)}>{showAllHistory ? 'Thu gọn' : 'Xem tất cả'}</button>
    </div>}
    {showAllHistory && !!history.length && <section className="search-history-all" aria-label="Lịch sử tìm kiếm">
      <div className="heading-row"><h3>Lịch sử tìm kiếm</h3><button type="button" className="text-button" data-testid="clear-search-history" disabled={loading || clearing} onClick={() => void clear()}>Xóa lịch sử tìm kiếm</button></div>
      <ol>{history.map(entry => <li key={entry.request_id}><button className="text-button" disabled={busy || loading || clearing} onClick={() => void search(entry.query)}>{entry.query}</button><time>{new Date(entry.created_at.replace(' ', 'T') + 'Z').toLocaleString('vi-VN')}</time></li>)}</ol>
    </section>}
    {historyError && <p role="alert">{historyError} <button type="button" className="text-button" onClick={() => void loadHistory()}>Tải lại lịch sử tìm kiếm</button></p>}
    {error && <div className="error-banner" role="alert">{error}<button className="text-button" disabled={busy || loading} onClick={() => void search(lastSearch.current.text, lastSearch.current.cursor, lastSearch.current.recordHistory)}>Thử lại tìm kiếm</button></div>}
    <div className="search-status" role="status">{loading ? 'Đang tìm sản phẩm…' : ''}</div>
    {result && <><div className="heading-row results-heading"><p>{result.total.toLocaleString('vi-VN')} sản phẩm{result.query ? ` cho “${result.query}” · Kết quả khớp từ khóa` : ' trong dataset'}</p><div className="pagination">
      <button aria-label="Trang sản phẩm trước" disabled={busy || loading || result.cursor === 0} onClick={() => void search(result.query, Math.max(0, result.cursor - 6))}>←</button>
      <span>{Math.floor(result.cursor / 6) + 1} / {Math.max(1, Math.ceil(result.total / 6))}</span><button aria-label="Trang sản phẩm tiếp" disabled={busy || loading || result.next_cursor === null} onClick={() => void search(result.query, result.next_cursor!)}>→</button>
    </div></div><div className="product-grid" data-testid="product-results">{result.items.map(product => <article className="catalog-card" key={product.item_id}>
      <ProductImage product={product} id={product.item_id} /><h3 className="product-title">{product.title}</h3><ProductPrice product={product} /><ProductDetails product={product} id={product.item_id} />
      <button type="button" className="button secondary" data-testid={`add-search-${product.item_id}`} disabled={busy || loading || result.session_revision !== session.revision || session.history_ids.includes(product.item_id)} onClick={() => add(product.item_id, result.request_id)}>{session.history_ids.includes(product.item_id) ? 'Đã có trong lịch sử' : 'Thêm vào lịch sử và cập nhật gợi ý'}</button>
    </article>)}</div>{!result.items.length && <p className="empty-state">Không tìm thấy sản phẩm. Hãy thử tên khác hoặc ASIN.</p>}</>}
  </section>;
}
