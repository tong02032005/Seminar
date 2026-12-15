import { useEffect, useMemo, useState } from 'react';
import QRCode from 'qrcode';
import { Download, Search } from 'lucide-react';
import Skeleton from '../../components/common/Skeleton';
import ErrorState from '../../components/common/ErrorState';
import { useAsync } from '../../hooks/useAsync';
import { useLocalStorage } from '../../hooks/useLocalStorage';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { getAnimalsAdmin, getZonesAdmin } from '../../services/api';

const trimSlash = (url) => url.trim().replace(/\/+$/, '');
const slugify = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/gi, 'd')
  .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const toQr = (text) => QRCode.toDataURL(text, { width: 320, margin: 2 });

// ponytail: tối đa 100 con vật (giới hạn size của API); vượt quá thì lặp theo trang
const loadAnimals = () => getAnimalsAdmin({ size: 100, lang: 'vi' }).then((r) => r.items);

function useQr(text) {
  const [src, setSrc] = useState('');
  useEffect(() => {
    let alive = true;
    toQr(text).then((url) => alive && setSrc(url));
    return () => { alive = false; };
  }, [text]);
  return src;
}

function QrCard({ url, fileName, title, children }) {
  const src = useQr(url);
  return (
    <div className="qr-card">
      {src ? <img src={src} alt={`Mã QR ${title}`} width={160} height={160} /> : <Skeleton height={160} width={160} />}
      <div className="qr-card__body">
        <strong>{title}</strong>
        {children}
        <a className="qr-card__link" href={url} target="_blank" rel="noreferrer">{url}</a>
        <div className="tag-row">
          <a className="btn btn--outline btn--sm" href={src} download={fileName}><Download size={16} /> Tải PNG</a>
        </div>
      </div>
    </div>
  );
}

/** Tạo mã QR cổng vào và từng con vật (vẽ trên trình duyệt, không lưu CSDL), tải PNG */
export default function AdminQr() {
  useDocumentTitle('Mã QR');
  const [base, setBase] = useLocalStorage('qr-base-url', window.location.origin);
  const animals = useAsync(loadAnimals, []);
  const zones = useAsync(getZonesAdmin, []);
  const [zoneId, setZoneId] = useState('');
  const [query, setQuery] = useState('');

  const root = trimSlash(base) || window.location.origin;
  const shown = useMemo(() => (animals.data ?? []).filter((a) => (!zoneId || a.zone_id === Number(zoneId))
    && a.name.toLowerCase().includes(query.trim().toLowerCase())), [animals.data, zoneId, query]);

  return (
    <>
      <div className="stack-lg qr-screen">
        <section className="panel stack">
          <label className="field">
            <span>Địa chỉ trang khách</span>
            <input type="url" value={base} onChange={(e) => setBase(e.target.value)} onBlur={() => setBase(trimSlash(base))}
              placeholder="https://zoo.example.vn" />
          </label>
          <div className="admin-toolbar">
            <span className="field__hint">Địa chỉ khách sẽ mở khi quét mã. Đổi địa chỉ thì phải tải lại mã QR.</span>
            <button className="btn btn--outline btn--sm" onClick={() => setBase(window.location.origin)}>Dùng địa chỉ đang mở</button>
          </div>
        </section>

        <section className="panel">
          <h3>QR cổng vào</h3>
          <QrCard url={`${root}/`} fileName="qr-cong-vao.png" title="Cổng vào" />
        </section>

        <section className="stack">
          <div className="admin-toolbar">
            <div className="search-input search-input--sm">
              <Search size={16} />
              <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Tìm theo tên con vật" aria-label="Tìm theo tên" />
            </div>
            <select value={zoneId} onChange={(e) => setZoneId(e.target.value)} aria-label="Lọc theo khu">
              <option value="">Tất cả khu</option>
              {zones.data?.map((z) => <option key={z.id} value={z.id}>{z.name}</option>)}
            </select>
          </div>

          {animals.error ? <ErrorState error={animals.error} onRetry={animals.reload} /> : (
            <div className="qr-grid">
              {animals.loading
                ? Array.from({ length: 6 }, (_, i) => <Skeleton key={i} height={190} radius={14} />)
                : shown.map((a) => (
                  <QrCard key={a.id} url={`${root}/animals/${a.id}`} fileName={`qr-${a.id}-${slugify(a.name)}.png`}
                    title={a.name}>
                    <small>{a.zone_name}</small>
                    <span className="tag-row">
                      {!a.available && <span className="tag tag--off" title="Khách quét sẽ thấy “Không tìm thấy”">Đang ẩn – khách quét sẽ thấy Không tìm thấy</span>}
                      {!a.has_poi && <span className="tag tag--warn">Chưa có POI/thuyết minh</span>}
                    </span>
                  </QrCard>
                ))}
            </div>
          )}
        </section>
      </div>

    </>
  );
}
