import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { ProductImage, ProductDetails, ProductPrice, ProductSearch, useProducts } from './Products';
import { api, post, isAborted, messageOf, ApiError } from './api';
import type { AlphaMode, Benchmark, Comparison, DatasetId, DatasetInfo, Method, RecommendationItem, Session, UserPage, Product } from './api';

type Page = 'overview' | 'playground' | 'benchmarks' | 'methodology';
const integer = new Intl.NumberFormat('vi-VN');
const number = (value: number, digits = 3) => value.toLocaleString('vi-VN', { maximumFractionDigits: digits, minimumFractionDigits: digits });
const pages: { id: Page; title: string; icon: string; subtitle: string }[] = [
  { id: 'overview', title: 'Tổng quan', icon: '◫', subtitle: 'Từ lịch sử tương tác đến một danh sách phù hợp hơn.' },
  { id: 'playground', title: 'Khám phá sản phẩm', icon: '⌘', subtitle: 'Từ lịch sử tương tác đến hai danh sách gợi ý.' },
  { id: 'benchmarks', title: 'Kết quả đánh giá', icon: '▥', subtitle: 'Kết quả toàn tập được lưu từ lần huấn luyện trên Kaggle.' },
  { id: 'methodology', title: 'Phương pháp', icon: '◇', subtitle: 'Hiểu những gì diễn ra phía sau mỗi gợi ý.' },
];

function Button({ children, onClick, disabled = false, testId, secondary = false }: {
  children: ReactNode; onClick?: () => void; disabled?: boolean; testId?: string; secondary?: boolean;
}) {
  return <button type="button" className={`button ${secondary ? 'secondary' : 'primary'}`} onClick={onClick} disabled={disabled} data-testid={testId}>{children}</button>;
}

function Pipeline() {
  return <div className="pipeline" aria-label="Lịch sử qua ICSRec, policy và chọn danh sách">
    {[['01', 'Lịch sử', '20 item gần nhất'], ['02', 'ICSRec + FAISS', 'Truy xuất ứng viên'], ['03', 'Policy + greedy', 'Cân bằng & lựa chọn'], ['04', 'Danh sách', 'Tối đa k item']].map(([n, label, text]) =>
      <div className="pipeline-node" key={n}><span>{n}</span><strong>{label}</strong><small>{text}</small></div>)}
  </div>;
}

function Overview({ datasets, go }: { datasets: DatasetInfo[]; go: () => void }) {
  return <>
    <section className="hero">
      <div className="hero-copy"><span className="hero-kicker">SEQUENTIAL RECOMMENDATION · LIVE LAB</span>
        <h2>Gợi ý phù hợp.<br /><em>Khám phá đa dạng.</em></h2>
        <p>Quan sát cách SRS kết hợp học tăng cường và lựa chọn submodular để tạo danh sách gợi ý từ lịch sử tương tác.</p>
        <Button onClick={go}>Bắt đầu trải nghiệm <span aria-hidden="true">↗</span></Button>
        <div className="hero-metric"><span className="status-dot" /> Mô hình đã huấn luyện · Suy luận trực tiếp trên CPU</div>
      </div>
      <div className="hero-visual" aria-label="Sơ đồ khái niệm đánh đổi độ liên quan và độ đa dạng">
        <div className="visual-label">MỘT DANH SÁCH, NHIỀU KHẢ NĂNG</div>
        <div className="visual-orbit"><div className="orbit-ring" /><div className="orbit-center">SRS<small>α</small></div>
          {[0, 1, 2, 3, 4, 5].map(i => <span key={i} className={`orbit-item orbit-item-${i}`}>{['◇', '○', '□', '△', '○', '◇'][i]}</span>)}</div>
        <div className="visual-axis"><span>Độ liên quan</span><span>Độ đa dạng</span></div>
        <small>Minh họa nguyên lý · Không phải kết quả thực nghiệm</small>
      </div>
    </section>
    <div className="section-title"><div><span className="eyebrow">DỮ LIỆU & MÔ HÌNH</span><h2>Hai bộ dữ liệu. Một không gian thử nghiệm.</h2></div><span className="badge">Dữ liệu local</span></div>
    <div className="dataset-grid">{datasets.map(ds => <article className="dataset-card" key={ds.id}>
      <div className="heading-row"><div className="dataset-icon">{ds.id === 'beauty' ? '✧' : '△'}</div><span className={`badge ${ds.model_status === 'ready' ? 'success' : 'warning'}`}>{ds.model_status === 'ready' ? 'Sẵn sàng' : 'Chưa sẵn sàng'}</span></div>
      <h3>{ds.label}</h3><p>{ds.id === 'beauty' ? 'Chuỗi tương tác Amazon Beauty' : 'Chuỗi tương tác Amazon Sports & Outdoors'}</p>
      <div className="stat-grid"><div className="stat"><strong>{integer.format(ds.users)}</strong><span>người dùng</span></div><div className="stat"><strong>{integer.format(ds.items)}</strong><span>item</span></div><div className="stat"><strong>{integer.format(ds.interactions)}</strong><span>tương tác</span></div></div>
      <div className="result-caption">ICSRec-SAS + SRS · Checkpoint epoch {ds.epoch}</div>{ds.model_error && <p className="error-banner">{ds.model_error}</p>}
    </article>)}</div>
    <section className="panel"><div className="panel-title"><h2>Một lượt gợi ý diễn ra thế nào?</h2><span className="eyebrow">QUY TRÌNH</span></div><Pipeline /></section>
    <p className="footer-note">Beauty và Sports hiển thị tên gốc từ dataset khi có metadata. Xem nguồn dữ liệu và giới hạn tại Phương pháp.</p>
  </>;
}

function ItemCard({ item, product, method, common, popular, busy, comparing, add }: {
  comparing: boolean; product?: Product; item: RecommendationItem; method: Method; common: boolean; popular: boolean; busy: boolean; add: (method: Method, item: number) => void;
}) {
  return <article className="catalog-card recommendation-card" data-testid="item-card">
    <ProductImage product={product} id={item.item_id} />
    <h3 className="product-title">{product?.title ?? `Item #${item.item_id}`}</h3>
    <ProductPrice product={product} />
    {comparing && <span className={`common-badge ${common ? '' : 'unique-badge'}`}>#{item.rank} · {common ? 'Có ở cả hai' : `Chỉ có ở ${method === 'srs' ? 'SRS' : 'ICSRec'}`}</span>}
    <ProductDetails product={product} id={item.item_id}>
      <details className="trace-detail"><summary>Chi tiết điểm gợi ý</summary><dl className="trace-grid"><dt>Thứ tự</dt><dd>{item.rank}</dd><dt>{popular ? 'Tần suất train' : 'Điểm liên quan'}</dt><dd>{number(item.relevance, 5)}</dd>
        {item.marginal_gain !== null && <><dt>Tổng kernel tương đồng</dt><dd>{number(item.similarity_penalty ?? 0, 5)}</dd><dt>Marginal gain</dt><dd>{number(item.marginal_gain, 5)}</dd></>}
      </dl><p>Điểm số tại bước chọn; không phải xác suất thích hay giải thích nội dung sản phẩm.</p></details>
    </ProductDetails>
    <button type="button" className="button secondary" disabled={busy} onClick={() => add(method, item.item_id)} data-testid={`add-item-${method}-${item.item_id}`}>Thêm vào lịch sử và cập nhật gợi ý</button>
  </article>;
}

type InteractionComparison = { before: Comparison; after: Comparison; itemId: number; beforeCount: number; afterCount: number };

function BeforeAfter({ value }: { value: InteractionComparison }) {
  const { products, error } = useProducts(value.before.dataset, [value.itemId, ...[value.before, value.after].flatMap(r => [...r.baseline_items, ...r.srs_items].map(i => i.item_id))]);
  return <details className="panel before-after" data-testid="before-after">
    <summary>Xem gợi ý trước và sau tương tác</summary>
    <p>Đã thêm: <strong>{products[value.itemId]?.title ?? `Item #${value.itemId}`}</strong></p>
    <p className="field-help">Lượt thêm sản phẩm gần nhất · {value.beforeCount} → {value.afterCount} tương tác. Hai kết quả được lưu tại thời điểm chạy, không tính lại khi mở mục này.</p>
    {error && <p role="alert">{error}</p>}
    {(['icsrec', 'srs'] as const).map(method => {
      const key = method === 'icsrec' ? 'baseline_items' : 'srs_items';
      const oldIds = value.before[key].map(i => i.item_id);
      const newIds = value.after[key].map(i => i.item_id);
      return <section key={method}><h3>{method === 'icsrec' ? 'ICSRec top-k' : 'SRS'}</h3><div className="before-after-columns">
        {(['before', 'after'] as const).map(side => <div key={side} data-testid={`${method}-${side}`}><h4>{side === 'before' ? 'Trước khi thêm' : 'Sau khi thêm'}</h4>
          <ol>{value[side][key].map(item => <li key={item.item_id} data-item-id={item.item_id}>
            <span>{products[item.item_id]?.title ?? `Item #${item.item_id}`}</span>
            <small>Item #{item.item_id} · {side === 'before' ? (newIds.includes(item.item_id) ? 'Còn trong danh sách sau' : 'Không còn trong danh sách sau') : (oldIds.includes(item.item_id) ? `Trước: #${oldIds.indexOf(item.item_id) + 1}` : 'Mới trong danh sách')}</small>
          </li>)}</ol>
        </div>)}
      </div></section>;
    })}
    <details data-testid="before-after-metrics"><summary>Xem số liệu trước / sau</summary>
      <div className="metrics-table-wrap"><table className="metrics-table"><thead><tr><th>Chỉ số</th><th>Trước</th><th>Sau</th></tr></thead><tbody>
        <tr><th>ILD ICSRec</th><td>{number(value.before.baseline_ild, 4)}</td><td>{number(value.after.baseline_ild, 4)}</td></tr>
        <tr><th>ILD SRS</th><td>{number(value.before.srs_ild, 4)}</td><td>{number(value.after.srs_ild, 4)}</td></tr>
        <tr><th>Alpha</th><td>{value.before.alpha_used === null ? '—' : number(value.before.alpha_used, 4)}</td><td>{value.after.alpha_used === null ? '—' : number(value.after.alpha_used, 4)}</td></tr>
        <tr><th>Phiên bản lịch sử</th><td>{value.before.session_revision}</td><td>{value.after.session_revision}</td></tr>
        <tr><th>Request</th><td>{value.before.request_id}</td><td>{value.after.request_id}</td></tr>
      </tbody></table></div>
    </details>
  </details>;
}

function Playground({ datasets }: { datasets: DatasetInfo[] }) {
  const [datasetId, setDatasetId] = useState<DatasetId>('beauty');
  const [query, setQuery] = useState('');
  const [cursor, setCursor] = useState(0);
  const [userPage, setUserPage] = useState<UserPage>({ items: [], total: 0, next_cursor: null });
  const [usersLoading, setUsersLoading] = useState(false);
  const [usersError, setUsersError] = useState('');
  const [usersRetry, setUsersRetry] = useState(0);
  const [selectedUser, setSelectedUser] = useState<string>('1');
  const [session, setSession] = useState<Session | null>(null);
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [interactionComparison, setInteractionComparison] = useState<InteractionComparison | null>(null);
  const [k, setK] = useState(10);
  const [alphaMode, setAlphaMode] = useState<AlphaMode>('auto');
  const [alpha, setAlpha] = useState(0.9);
  const [candidateCount, setCandidateCount] = useState(200);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notification, setNotification] = useState('');
  const [showHistory, setShowHistory] = useState(false);
  const [showComparison, setShowComparison] = useState(true);
  const [showMetrics, setShowMetrics] = useState(false);
  const active = useRef<{ generation: number; controller: AbortController | null }>({ generation: 0, controller: null });
  const sessionRef = useRef<Session | null>(null);
  const userGeneration = useRef(0);
  const dataset = datasets.find(ds => ds.id === datasetId);

  useEffect(() => {
    if (!notification) return;
    const timer = window.setTimeout(() => setNotification(''), 6000);
    return () => window.clearTimeout(timer);
  }, [notification]);

  function begin() {
    setInteractionComparison(null);
    active.current.controller?.abort();
    const controller = new AbortController();
    const generation = ++active.current.generation;
    active.current.controller = controller;
    setError(''); setNotification(''); setShowMetrics(false);
    return { generation, controller };
  }
  function current(generation: number) { return active.current.generation === generation; }
  function saveSession(value: Session | null) {
    sessionRef.current = value; setSession(value);
    if (value?.user_id) {
      try { localStorage.setItem(`srs.session.${value.dataset}.${value.user_id}`, value.session_id); } catch { /* Browser storage may be unavailable. */ }
    }
  }
  function changeOptions(change: () => void) {
    begin(); change(); setComparison(null); setBusy(false);
  }
  async function activate(userId: string | null, datasetValue: DatasetId = datasetId) {
    const { generation, controller } = begin();
    setBusy(true); setComparison(null); saveSession(null); setSelectedUser(userId ?? '');
    try {
      let value: Session | null = null;
      let saved: string | null = null;
      try { if (userId) saved = localStorage.getItem(`srs.session.${datasetValue}.${userId}`); } catch { /* Optional persistence. */ }
      if (saved) {
        try {
          const existing = await api<Session>(`/sessions/${encodeURIComponent(saved)}`, { signal: controller.signal });
          if (existing.dataset === datasetValue && existing.user_id === userId) value = existing;
        } catch (e) { if (!(e instanceof ApiError && e.status === 404)) throw e; }
      }
      if (!value) value = await post<Session>('/sessions', { dataset: datasetValue, user_id: userId }, controller.signal);
      if (current(generation)) saveSession(value);
    } catch (e) { if (current(generation) && !isAborted(e)) setError(messageOf(e)); }
    finally { if (current(generation)) setBusy(false); }
  }

  useEffect(() => {
    void activate('1', datasetId);
    return () => { active.current.controller?.abort(); active.current.generation++; };
    // Dataset changes intentionally start an independent session.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [datasetId]);

  useEffect(() => {
    const controller = new AbortController();
    const generation = ++userGeneration.current;
    setUsersLoading(true); setUsersError('');
    const timer = window.setTimeout(() => {
      api<UserPage>(`/users?dataset=${datasetId}&cursor=${cursor}&limit=20&q=${encodeURIComponent(query)}`, { signal: controller.signal })
        .then(value => { if (userGeneration.current === generation) setUserPage(value); })
        .catch(e => { if (userGeneration.current === generation && !isAborted(e)) setUsersError(messageOf(e)); })
        .finally(() => { if (userGeneration.current === generation) setUsersLoading(false); });
    }, query ? 200 : 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [datasetId, query, cursor, usersRetry]);

  function changeDataset(value: DatasetId) {
    if (value === datasetId) return;
    begin(); saveSession(null); setComparison(null); setUserPage({ items: [], total: 0, next_cursor: null });
    setQuery(''); setCursor(0); setSelectedUser('1'); setShowHistory(false); setDatasetId(value);
  }
  async function randomUser() {
    const { generation, controller } = begin(); setBusy(true); setComparison(null); saveSession(null);
    try {
      const list = await api<UserPage>(`/users?dataset=${datasetId}&random=true`, { signal: controller.signal });
      if (!current(generation)) return;
      const id = list.items[0]?.user_id;
      if (!id) throw new Error('Dataset chưa có người dùng để chọn.');
      const value = await post<Session>('/sessions', { dataset: datasetId, user_id: id }, controller.signal);
      if (current(generation)) { setSelectedUser(id); saveSession(value); }
    } catch (e) { if (current(generation) && !isAborted(e)) setError(messageOf(e)); }
    finally { if (current(generation)) setBusy(false); }
  }
  async function requestComparison(value: Session, generation: number, signal: AbortSignal) {
    const payload = {
      session_id: value.session_id, k, alpha_mode: alphaMode,
      ...(alphaMode === 'manual' ? { alpha } : {}), candidate_count: candidateCount,
    };
    let result: Comparison;
    for (let attempt = 0; ; attempt++) {
      try { result = await post<Comparison>('/recommendations/compare', payload, signal); break; }
      catch (e) {
        if (!(e instanceof ApiError && e.status === 429) || attempt >= 2 || signal.aborted) throw e;
        // A cancelled browser request may still be finishing CPU inference.
        await new Promise(resolve => window.setTimeout(resolve, 1000));
        if (signal.aborted || !current(generation)) return;
      }
    }
    if (current(generation) && sessionRef.current?.session_id === result.session_id && sessionRef.current.revision === result.session_revision) {
      setComparison(result);
      return result;
    }
  }
  async function run() {
    if (!session) return;
    const { generation, controller } = begin(); setBusy(true); setComparison(null);
    try { await requestComparison(session, generation, controller.signal); }
    catch (e) { if (current(generation) && !isAborted(e)) setError(messageOf(e)); }
    finally { if (current(generation)) setBusy(false); }
  }
  async function add(method: Method | 'search', itemId: number, searchRequestId?: string) {
    if (!session || (!comparison && !searchRequestId) || busy) return;
    const original = session;
    const requestId = searchRequestId ?? comparison!.request_id;
    const prior = comparison;
    const { generation, controller } = begin(); setBusy(true); setComparison(null);
    try {
      const before = prior ?? await requestComparison(original, generation, controller.signal);
      if (!before || !current(generation)) return;
      setComparison(null);
      const result = await post<{ duplicate: boolean; session: Session }>('/events', {
        event_id: crypto.randomUUID(), session_id: original.session_id, request_id: requestId,
        method, item_id: itemId, type: 'click',
      }, controller.signal);
      if (!current(generation)) return;
      saveSession(result.session); setNotification('Đã chọn sản phẩm. Đang cập nhật gợi ý…');
      const after = await requestComparison(result.session, generation, controller.signal);
      if (current(generation) && after) setInteractionComparison({ before, after, itemId, beforeCount: original.history_ids.length, afterCount: result.session.history_ids.length });
      if (current(generation)) setNotification('Đã chọn sản phẩm. Gợi ý đã được cập nhật.');
    } catch (e) {
      if (current(generation) && !isAborted(e)) {
        setNotification('');
        setError(messageOf(e));
        // A connection can fail after the server committed a click. Reconcile
        // history before permitting another comparison, never repeat the click.
        try { const value = await api<Session>(`/sessions/${original.session_id}`, { signal: controller.signal }); if (current(generation)) saveSession(value); } catch { /* Original error remains visible. */ }
      }
    } finally { if (current(generation)) setBusy(false); }
  }
  async function reset() {
    if (!session) return;
    const { generation, controller } = begin(); setBusy(true); setComparison(null);
    try {
      const value = await post<Session>(`/sessions/${session.session_id}/reset`, {}, controller.signal);
      if (current(generation)) { saveSession(value); setNotification('Đã khôi phục lịch sử ban đầu.'); }
    } catch (e) { if (current(generation) && !isAborted(e)) setError(messageOf(e)); }
    finally { if (current(generation)) setBusy(false); }
  }
  const history = session?.history_ids ?? [];
  const historyStart = showHistory ? 0 : Math.max(0, history.length - 20);
  const { products, error: productError } = useProducts(datasetId, [
    ...history.slice(historyStart), ...(comparison?.baseline_items ?? []).map(i => i.item_id),
    ...(comparison?.srs_items ?? []).map(i => i.item_id),
  ]);
  const popular = comparison?.mode === 'popular';

  return <div className="discovery">
    <h2 className="workflow-heading">1. Chọn người dùng mẫu</h2>
    <div className="discovery-toolbar">
      <label className="dataset-control"><span className="sr-only">Bộ dữ liệu</span><select data-testid="dataset-select" value={datasetId} onChange={e => changeDataset(e.target.value as DatasetId)}>{datasets.map(ds => <option key={ds.id} value={ds.id}>{ds.label}</option>)}</select></label>
      <details className="profile-picker">
        <summary data-testid="user-picker-toggle" aria-label="Chọn người dùng mẫu">{selectedUser ? `Hồ sơ mẫu #${selectedUser}` : 'Lịch sử trống'} <span aria-hidden="true">⌄</span></summary>
        <div className="profile-popover">
          <label htmlFor="user-search">Chọn người dùng mẫu</label>
          <input id="user-search" data-testid="user-search" inputMode="numeric" placeholder="Tìm ID người dùng" value={query} onChange={e => { setQuery(e.target.value); setCursor(0); }} />
          <label className="sr-only" htmlFor="user-select">Chọn người dùng mẫu</label>
          <select id="user-select" data-testid="user-select" value={selectedUser} disabled={usersLoading} onChange={e => { void activate(e.target.value || null); e.currentTarget.closest('details')!.open = false; }}>
            <option value="">Lịch sử trống</option>
            {selectedUser && !userPage.items.some(u => u.user_id === selectedUser) && <option value={selectedUser}>Hồ sơ mẫu #{selectedUser}</option>}
            {userPage.items.map(u => <option value={u.user_id} key={u.user_id}>#{u.user_id} · {u.history_length} tương tác</option>)}
          </select>
          <div className="pagination"><button onClick={() => setCursor(Math.max(0, cursor - 20))} disabled={cursor === 0 || usersLoading} aria-label="Trang người dùng trước">←</button><span>{usersLoading ? 'Đang tải…' : `${integer.format(userPage.total)} hồ sơ`}</span><button onClick={() => setCursor(userPage.next_cursor ?? 0)} disabled={userPage.next_cursor === null || usersLoading} aria-label="Trang người dùng tiếp">→</button></div>
          <button className="text-button" data-testid="random-user" disabled={busy} onClick={e => { void randomUser(); e.currentTarget.closest('details')!.open = false; }}>Chọn ngẫu nhiên</button>
        </div>
      </details>
      <details className="session-menu">
        <summary aria-label="Thao tác lịch sử" data-testid="session-menu-toggle">⋯</summary>
        <div className="profile-popover">
          <button className="text-button" data-testid="reset-session" disabled={!session || busy} onClick={e => { void reset(); e.currentTarget.closest('details')!.open = false; }}>Khôi phục lịch sử ban đầu</button>
          <button className="text-button" data-testid="cold-start" disabled={busy} onClick={e => { void activate(null); e.currentTarget.closest('details')!.open = false; }}>Bắt đầu với lịch sử trống</button>
        </div>
      </details>
    </div>
    {dataset?.model_error && <div role="alert" className="error-banner">{dataset.model_error}</div>}
    {usersError && <div role="alert" className="error-banner">{usersError}<button className="text-button" onClick={() => setUsersRetry(usersRetry + 1)}>Thử tải người dùng</button></div>}
    {error && <div role="alert" className="error-banner">{error}<button className="text-button" disabled={busy} onClick={() => { if (session) void run(); else void activate(selectedUser || null); }}>Thử lại</button></div>}
    {notification && <div role="status" className="selection-notice">{notification}{comparison && <a href="#recommendations">Xem gợi ý mới ↓</a>}</div>}
    {dataset?.metadata_error && <p role="alert" className="notice">{dataset.metadata_error}</p>}
    {dataset && !dataset.metadata_available && <p className="field-help">Dataset chưa có metadata; sản phẩm hiển thị bằng ID.</p>}
    {productError && <p role="alert" className="notice">Chưa tải được thông tin sản phẩm: {productError}</p>}

    <section className={`interaction-history ${showHistory ? 'expanded' : ''}`} data-testid="history" aria-label="Lịch sử tương tác">
      <div className="section-heading"><h2>Lịch sử tương tác <span>{history.length}</span></h2><button className="text-button" data-testid="history-toggle" aria-expanded={showHistory} onClick={() => setShowHistory(!showHistory)}>{showHistory ? 'Thu gọn' : 'Xem đầy đủ'}</button></div>
      {history.length > 0 ? <><div className="history-strip">{history.slice(historyStart).map((id, offset) => {
        const index = historyStart + offset; const added = index >= (session?.original_history_ids.length ?? Infinity);
        return <div className={`history-thumb ${added ? 'added' : ''}`} key={`${index}-${id}`}>
          <ProductImage product={products[id]} id={id} />
          {added && <span className="new-marker">Mới</span>}
          {showHistory && <div><small>{index + 1} · Item #{id}</small><strong>{products[id]?.title ?? `Item #${id}`}</strong></div>}
        </div>;
      })}</div>{showHistory && <p className="field-help">Theo thứ tự cũ → mới. Mô hình mã hóa {Math.min(20, history.length)} sản phẩm gần nhất; toàn bộ lịch sử dùng để lọc sản phẩm đã tương tác.</p>}</> : <p className="field-help">Chọn một sản phẩm để bắt đầu, hoặc xem gợi ý phổ biến.</p>}
    </section>

    <section id="recommendations" className="recommendation-region" aria-label="Danh sách gợi ý" aria-busy={busy}>
      <div className="section-heading"><h2>2. So sánh danh sách gợi ý</h2><Button testId="compare" onClick={() => void run()} disabled={!session || busy || dataset?.model_status !== 'ready'}>{busy ? 'Đang cập nhật…' : 'Tạo gợi ý'}</Button></div>
      <p className="field-help">Cùng lịch sử người dùng và tập ứng viên: ICSRec chọn top-k theo điểm liên quan, SRS cân bằng liên quan và đa dạng.</p>
      <div className="recommendation-controls">
        <details className="recommendation-settings" data-testid="recommendation-settings">
          <summary>Tùy chỉnh gợi ý</summary>
          <div className="settings-content">
            <div className="control"><label htmlFor="slate-size">Số sản phẩm</label><select id="slate-size" data-testid="slate-size" value={k} disabled={busy} onChange={e => changeOptions(() => setK(Number(e.target.value)))}>{[5, 10, 20].map(n => <option key={n} value={n}>{n} sản phẩm</option>)}</select></div>
            <div className="control"><label>Ưu tiên độ liên quan · α</label><div className="segmented" role="group" aria-label="Chế độ alpha"><button data-testid="alpha-auto" aria-pressed={alphaMode === 'auto'} className={alphaMode === 'auto' ? 'active' : ''} disabled={busy} onClick={() => changeOptions(() => setAlphaMode('auto'))}>Tự động</button><button data-testid="alpha-manual" aria-pressed={alphaMode === 'manual'} className={alphaMode === 'manual' ? 'active' : ''} disabled={busy} onClick={() => changeOptions(() => setAlphaMode('manual'))}>Tự điều chỉnh</button></div>
              <div className="slider-row"><input type="range" aria-label="Giá trị alpha" data-testid="alpha-slider" min="0" max="1" step="0.01" value={alpha} disabled={alphaMode === 'auto' || busy} onChange={e => changeOptions(() => setAlpha(Number(e.target.value)))} /><output>{alphaMode === 'auto' ? 'Tự động' : number(alpha, 2)}</output></div>
            </div>
            <p className="field-help">Alpha cao ưu tiên độ liên quan; alpha thấp tăng phạt tương đồng. ILD và độ chính xác không nhất thiết thay đổi đều theo slider.</p>
            <details className="advanced"><summary>Nâng cao</summary><label htmlFor="candidate-count">Số ứng viên</label><select id="candidate-count" value={candidateCount} disabled={busy} onChange={e => changeOptions(() => setCandidateCount(Number(e.target.value)))}>{[50, 100, 200, 500].map(n => <option key={n} value={n}>{n}</option>)}</select><p className="field-help">Cả hai phương pháp dùng cùng tập ứng viên.</p></details>
          </div>
        </details>
        <button className="text-button comparison-toggle" data-testid="comparison-toggle" aria-expanded={showComparison} onClick={() => setShowComparison(!showComparison)}>{showComparison ? 'Chỉ xem SRS' : 'So sánh ICSRec và SRS'}</button>
      </div>
      {busy && <div role="status" className="recommendation-loading"><span className="spinner" />Đang cập nhật danh sách gợi ý…</div>}
      {!comparison && !busy && <p className="recommendation-empty">Bấm “Tạo gợi ý” để chạy mô hình với lịch sử hiện tại.</p>}
      {comparison && <div className="recommendation-result" data-testid="recommendation-result">
        <button className="button secondary" data-testid="metrics-toggle" aria-expanded={showMetrics} onClick={() => setShowMetrics(!showMetrics)}>{showMetrics ? 'Ẩn số liệu' : 'Xem số liệu'}</button>
        {showMetrics && <div className="metrics-table-wrap"><table className="metrics-table"><caption>Số liệu của lượt gợi ý hiện tại</caption><thead><tr><th>Chỉ số</th><th>ICSRec</th><th>SRS</th></tr></thead><tbody><tr><th>Số sản phẩm</th><td>{comparison.baseline_items.length}</td><td>{comparison.srs_items.length}</td></tr><tr><th>Độ đa dạng (ILD)</th><td>{number(comparison.baseline_ild, 4)}</td><td>{number(comparison.srs_ild, 4)}</td></tr></tbody></table><p className="field-help">ILD cao hơn biểu thị danh sách đa dạng hơn theo embedding. HR, NDCG và MRR toàn tập nằm ở trang Kết quả đánh giá.</p></div>}
        {popular && <p className="field-help">Chưa cá nhân hóa · dựa trên mức phổ biến trong phần train.</p>}
        {!popular && comparison.warnings.map(w => <p className="field-help" key={w}>{w}</p>)}
        {showMetrics && <div className="comparison-metrics" data-testid="comparison-metrics"><span>α <b>{comparison.alpha_used === null ? '—' : number(comparison.alpha_used, 4)}</b></span><span><b>{comparison.candidate_count_after_filter}</b> ứng viên</span><span><b>{comparison.shared_item_ids.length}</b> sản phẩm chung</span><span><b>{number(comparison.timing_ms.total, 1)} ms</b></span></div>}
        <div className={showComparison ? 'comparison-columns' : 'single-slate'}>
          {(showComparison ? ['icsrec', 'srs'] as const : ['srs'] as const).map(method => {
            const items = method === 'icsrec' ? comparison.baseline_items : comparison.srs_items;
            return <section className="recommendation-slate" key={method}>
              {showComparison && <div className="slate-label"><h3>{popular ? (method === 'icsrec' ? 'Phổ biến' : 'Chưa cá nhân hóa') : method === 'icsrec' ? 'ICSRec' : 'SRS'}</h3>{showMetrics && <span>ILD <b>{number(method === 'icsrec' ? comparison.baseline_ild : comparison.srs_ild, 4)}</b></span>}</div>}
              <div className="product-grid recommendation-grid" data-testid={method === 'icsrec' ? 'baseline-list' : 'srs-list'}>{items.map(item => <ItemCard key={item.item_id} item={item} product={products[item.item_id]} method={method} common={comparison.shared_item_ids.includes(item.item_id)} popular={popular} busy={busy} comparing={showComparison} add={(m, id) => void add(m, id)} />)}{!items.length && <p>Không còn ứng viên sau khi lọc lịch sử.</p>}</div>
            </section>;
          })}
        </div>
        {showMetrics && <details className="inference-details"><summary>Thông tin lượt gợi ý</summary><dl className="trace-grid"><dt>Model</dt><dd>{comparison.model_version}</dd><dt>Request</dt><dd>{comparison.request_id}</dd><dt>Truy xuất</dt><dd>{number(comparison.timing_ms.retrieval, 2)} ms</dd><dt>Chọn danh sách & ILD</dt><dd>{number(comparison.timing_ms.selection, 2)} ms</dd><dt>Điểm toàn danh sách SRS</dt><dd>{comparison.slate_score === null ? '—' : number(comparison.slate_score, 4)}</dd></dl><p className="field-help">ILD dùng cùng embedding ICSRec. Relevance là inner product, không phải xác suất. Click chỉ đổi lịch sử, không huấn luyện lại; κ = 0.</p></details>}
      </div>}
    </section>
    {interactionComparison && <BeforeAfter value={interactionComparison} />}
    {session && dataset?.metadata_available && <details className="interaction-search panel" data-testid="interaction-search">
      <summary>Thêm tương tác thử nghiệm</summary>
      <p className="field-help">Tìm kiếm chỉ giúp chọn sản phẩm. Thêm sản phẩm vào lịch sử sẽ tính lại gợi ý, không huấn luyện lại mô hình.</p>
      <ProductSearch key={session.session_id} session={session} busy={busy} add={(id, requestId) => void add('search', id, requestId)} />
    </details>}
  </div>;
}


const metricDefinitions = [
  ['test_hit_k', 'HR@10', 'Tỷ lệ người dùng có target trong top 10.'],
  ['test_ndcg_k', 'NDCG@10', 'Ưu tiên target xuất hiện ở vị trí cao.'],
  ['test_mrr_k', 'MRR@10', 'Trung bình nghịch đảo thứ hạng target.'],
  ['test_ild', 'ILD', 'Khoảng cách cosine trung bình giữa các item.'],
  ['test_coverage', 'Coverage', 'Tỷ lệ catalog từng được gợi ý trên tập đánh giá.'],
];

function Benchmarks() {
  const [records, setRecords] = useState<Benchmark[]>([]);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  useEffect(() => { const controller = new AbortController(); setError('');
    api<{ benchmarks: Benchmark[] }>('/benchmarks', { signal: controller.signal }).then(r => setRecords(r.benchmarks)).catch(e => { if (!isAborted(e)) setError(messageOf(e)); });
    return () => controller.abort();
  }, [retry]);
  return <><div className="notice">Kết quả Kaggle đã lưu · Đánh giá toàn tập test. Các số này không phải phép đo lại từ phiên đang thao tác trên web.</div>
    {error && <div role="alert" className="error-banner">{error}<Button secondary onClick={() => setRetry(retry + 1)}>Thử lại</Button></div>}
    {!records.length && !error && <div className="loading" role="status"><span className="spinner" />Đang đọc kết quả gốc…</div>}
    <div className="benchmark-grid">{records.map(record => <article className="benchmark-card" key={record.dataset}><div className="heading-row"><div><span className="eyebrow">SRS · CHECKPOINT EPOCH {record.epoch}</span><h2>{record.label}</h2></div><span className="badge success">Kaggle đã lưu</span></div><p>{integer.format(Number(record.metrics.n_samples))} mẫu test · Top {Number(record.metrics.slate_size)} · {Number(record.metrics.n_retrieve)} ứng viên</p><div className="benchmark-metrics">{metricDefinitions.map(([key, label, description]) => <div key={key}><div className="heading-row"><strong>{label}</strong><b>{number(Number(record.metrics[key]), 4)}</b></div><div className="metric-bar"><span style={{ width: `${Math.min(100, Number(record.metrics[key]) * 100)}%` }} /></div><small>{description}</small></div>)}</div><a className="button secondary" href={`/api/benchmarks/${record.dataset}/download`} download>Tải JSON gốc ↓</a></article>)}</div>
    <details className="panel reading-notes"><summary>Cách đọc kết quả</summary><p>Leave-last-2-out: train bỏ hai item cuối; validation dự đoán item áp chót; test dự đoán item cuối. Demo không đưa target vào lịch sử đầu vào.</p><p>Local tắt exploration và dropout. Kết quả Kaggle được giữ nguyên; hai quy trình không được coi là trùng nhau tuyệt đối. Baseline chưa xác minh không xuất hiện trong bảng.</p><p className="field-help">Một ví dụ tương tác không đại diện cho chất lượng toàn hệ thống.</p></details></>;
}

function Methodology() {
  return <><section className="panel"><span className="eyebrow">TỪ CHUỖI ĐẾN DANH SÁCH</span><h2>Một pipeline, hai cách lựa chọn</h2><Pipeline /><p>ICSRec mã hóa lịch sử và truy xuất ứng viên theo inner product. Baseline lấy top-k theo điểm liên quan. SRS dùng policy dự đoán alpha rồi chọn danh sách bằng submodular greedy trên chính pool đó.</p></section>
    <div className="method-grid">{[['01', 'Lịch sử có thứ tự', 'Toàn bộ lịch sử đã biết được dùng để loại item đã xem; 20 item gần nhất dùng để mã hóa. Target cuối chuỗi được giữ lại, không chèn vào pool ứng viên.'], ['02', 'Alpha từ policy', 'Alpha nằm trong [0,1]. Giá trị cao tăng trọng số độ liên quan; giá trị thấp tăng mức phạt tương đồng. Chế độ thủ công chỉ thay alpha của request hiện tại.'], ['03', 'Chọn từng item', 'Mỗi bước chọn ứng viên khả thi có marginal gain lớn nhất. Cost mặc định bằng 1, budget bằng k; đây là ràng buộc số lượng, không phải ngân sách tiền.'], ['04', 'Một phiên tương tác', 'Click thêm item vào lịch sử phiên và tính lại gợi ý. Trọng số được giữ nguyên. Với lịch sử rỗng, dùng item phổ biến tính từ phần train.']].map(([n, title, text]) => <article className="method-card" key={n}><span className="eyebrow">{n}</span><h3>{title}</h3><p>{text}</p></article>)}</div>
    <section className="panel"><h2>Marginal gain tại một bước chọn</h2><div className="formula">Δ(i | S) = α · r(i) − (1 − α) · ∑<sub>j ∈ S</sub> K(i, j)</div><p><strong>r(i)</strong> là điểm liên quan từ ICSRec, tính bằng inner product và không phải xác suất thích; <strong>K(i,j)</strong> là kernel RBF trên embedding submodular. Một item tương đồng với nhiều item đã chọn sẽ chịu mức phạt lớn hơn.</p><p>Bảng giải thích trên thẻ item dùng các giá trị được tính thật. Đây là giải thích theo điểm số, không phải suy đoán ý nghĩa hoặc thuộc tính của sản phẩm.</p></section>
    <section className="panel"><h2>Thước đo cần biết</h2><dl className="glossary">{metricDefinitions.map(([, label, description]) => <div key={label}><dt>{label}</dt><dd>{description}</dd></div>)}</dl></section>
    <div className="notice">Beauty và Sports dùng metadata đã đối chiếu ID–ASIN với dữ liệu local. Tên sản phẩm giữ nguyên từ dataset; sản phẩm thiếu tên hiển thị Item #ID. Từ khóa tìm kiếm được lưu riêng; chọn sản phẩm mới cập nhật lịch sử đầu vào mô hình. Checkpoint nạp khớp dữ liệu local, nhưng chưa có hash bản input Kaggle gốc. Kernel RBF và kiến trúc theo source local đã kiểm tra.</div></>;
}

export default function App() {
  const [page, setPage] = useState<Page>('playground');
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController(); setLoading(true); setError('');
    api<{ datasets: DatasetInfo[] }>('/datasets', { signal: controller.signal }).then(value => setDatasets(value.datasets))
      .catch(e => { if (!isAborted(e)) setError(messageOf(e)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [retry]);
  const currentPage = pages.find(p => p.id === page)!;
  const ready = datasets.filter(ds => ds.model_status === 'ready').length;
  function go(value: Page) { setPage(value); window.scrollTo({ top: 0, behavior: 'instant' }); }
  return <div className="app-shell"><a className="skip-link" href="#main">Đến nội dung chính</a><aside className="sidebar"><a className="brand" href="#" onClick={e => { e.preventDefault(); go('overview'); }}><span className="brand-mark">s</span><span>SRS<span className="brand-subtitle">Recommendation Lab</span></span></a><span className="nav-caption">KHÔNG GIAN NGHIÊN CỨU</span><nav aria-label="Điều hướng chính">{pages.map(p => <button key={p.id} className={`nav-button ${page === p.id ? 'active' : ''}`} aria-current={page === p.id ? 'page' : undefined} data-testid={`nav-${p.id}`} onClick={() => go(p.id)}><span aria-hidden="true">{p.icon}</span>{p.title}{page === p.id && <span className="nav-indicator">•</span>}</button>)}</nav><div className="sidebar-note"><span className="badge success">LOCAL DEMO</span><p>Mô hình thật.<br />Dữ liệu tại máy.</p><small>Submodularity-aided<br />Reinforcement Learning</small></div></aside>
    <main id="main" className={`main-content page-${page}`}><header className="topbar"><span>RESEARCH / <b>{currentPage.title}</b></span><span className="status-label"><span className={`status-dot ${ready < 2 ? 'pending' : ''}`} />{loading ? 'Đang kết nối' : `${ready}/2 mô hình sẵn sàng`}</span></header><div className="page-head"><span className="eyebrow">SRS RECOMMENDATION LAB</span><h1>{currentPage.title}</h1><p>{currentPage.subtitle}</p></div>
      {error && <div className="error-banner" role="alert">{error}<Button secondary onClick={() => setRetry(retry + 1)}>Kết nối lại</Button></div>}
      {loading && <div className="loading" role="status"><span className="spinner" />Đang kết nối dữ liệu và mô hình…</div>}
      {!loading && <><div hidden={page !== 'overview'}><Overview datasets={datasets} go={() => go('playground')} /></div><div hidden={page !== 'playground'}>{datasets.length > 0 ? <Playground datasets={datasets} /> : <div className="empty-state">Kết nối backend để bắt đầu thử nghiệm.</div>}</div>{page === 'benchmarks' && <Benchmarks />}{page === 'methodology' && <Methodology />}</>}
      <footer className="app-footer"><span>SRS Lab · Demo phục vụ nghiên cứu & trình diễn</span><span>ICSRec-SAS / Submodular / RL</span></footer>
    </main></div>;
}
