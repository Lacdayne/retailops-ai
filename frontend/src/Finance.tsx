import { useEffect, useState } from "react";
import {
  BadgeCheck,
  ChartColumn,
  ChevronDown,
  ReceiptText,
  ShoppingBag,
} from "lucide-react";
import snapshot from "../../evaluations/finance.json";

type Overview = typeof snapshot;
type Basis = "net_vnd" | "units";
const number = (v: number) => v.toLocaleString("vi-VN");
const money = (v: number) => number(v) + " ₫";
export function Finance({
  token,
  role,
  read,
}: {
  token: string;
  role?: string;
  read: (token: string, path: string) => Promise<Overview>;
}) {
  const [data, setData] = useState<Overview | null>(token ? null : snapshot);
  const [error, setError] = useState("");
  const [tick, reload] = useState(0);
  const [basis, setBasis] = useState<Basis>("net_vnd");
  const [expanded, expand] = useState("");
  const allowed = !token || role === "manager" || role === "analyst";
  useEffect(() => {
    let active = true;
    setError("");
    setData(token ? null : snapshot);
    if (token && allowed)
      read(token, "finance/weekly")
        .then((r) => {
          if (active) setData(r);
        })
        .catch((e) => {
          if (active)
            setError(
              e instanceof TypeError ? "Không kết nối được API." : e.message,
            );
        });
    return () => {
      active = false;
    };
  }, [token, allowed, read, tick]);
  if (!allowed)
    return (
      <section className="box pad">
        <h3>Báo cáo giới hạn quyền</h3>
        <p>
          Chỉ quản lý và chuyên viên phân tích được xem số liệu doanh thu trong
          phiên API.
        </p>
      </section>
    );
  if (error)
    return (
      <div className="alert" role="alert">
        {error} <button onClick={() => reload(tick + 1)}>Thử lại</button>
      </div>
    );
  if (!data)
    return <div role="status">Đang đối chiếu doanh thu từng mã hàng…</div>;
  const { totals, weeks, products, returns, change_vnd } = data;
  const rows = [...products].sort(
    (a, b) => b[basis] - a[basis] || a.sku.localeCompare(b.sku),
  );
  const peak = Math.max(1, ...rows.map((r) => Math.abs(r[basis])));
  const weekNames = ["01–07/06", "08–14/06"];
  const list = [
    [
      "Doanh thu thuần",
      money(totals.net_vnd),
      "Đã trừ " + money(totals.refund_vnd) + " hoàn tiền",
      <ChartColumn />,
    ],
    [
      "Đơn hoàn tất",
      number(totals.orders),
      number(totals.units) + " sản phẩm đã bán",
      <ShoppingBag />,
    ],
    [
      "Tỷ lệ hoàn theo kỳ",
      returns.percent == null
        ? "—"
        : String(returns.percent).replace(".", ",") + "%",
      returns.numerator + " sản phẩm hoàn / " + returns.denominator + " đã bán",
      <ReceiptText />,
    ],
  ] as const;
  return (
    <div className="finance">
      <div className="metrics">
        {list.map(([label, value, note, icon], i) => (
          <section
            className={"metric box " + ["", "blue", "orange"][i]}
            key={label}
          >
            <i>{icon}</i>
            <div>
              {label}
              <strong>{value}</strong>
              <small>{note}</small>
            </div>
          </section>
        ))}
      </div>
      <div className="financeGrid">
        <section className="box pad">
          <div className="line finHead">
            <h3>Doanh thu theo mã hàng</h3>
            <div className="basis">
              {(["net_vnd", "units"] as const).map((k) => (
                <button
                  key={k}
                  aria-pressed={k === basis}
                  onClick={() => setBasis(k)}
                >
                  {k === "net_vnd" ? "Thuần" : "Số bán"}
                </button>
              ))}
            </div>
          </div>
          <p>Chọn một mã để xem doanh số và khoản hoàn.</p>
          {rows.map((row) => (
            <div key={row.sku} className="rankItem">
              <button
                aria-expanded={expanded === row.sku}
                onClick={() => expand(expanded === row.sku ? "" : row.sku)}
              >
                <span>{row.sku}</span>
                <span className="barTrack">
                  <span
                    style={{ width: (Math.abs(row[basis]) * 100) / peak + "%" }}
                  />
                </span>
                <b>
                  {basis === "net_vnd" ? money(row.net_vnd) : row.units + " sp"}
                </b>
                <ChevronDown />
              </button>
              {expanded === row.sku && (
                <div className="finDetail">
                  {row.units} sản phẩm bán · {row.refunded_units} hoàn
                  <br />
                  {money(row.sales_vnd)} − {money(row.refund_vnd)} ={" "}
                  <b>{money(row.net_vnd)}</b>
                </div>
              )}
            </div>
          ))}
          <div className="finOK">
            <BadgeCheck /> Khớp tổng hai tuần · {money(totals.net_vnd)}
          </div>
        </section>
        <section className="box pad">
          <h3>So sánh hai tuần</h3>
          <div className="weekRow muted">
            <span>Kỳ bán</span>
            {weekNames.map((s) => (
              <span key={s}>{s}</span>
            ))}
          </div>
          {(
            [
              ["Đơn hàng", "orders"],
              ["Số bán", "units"],
              ["Sau giảm giá", "sales_vnd"],
              ["Hoàn tiền", "refund_vnd"],
              ["Thuần", "net_vnd"],
              ["TB mỗi đơn", "aov_vnd"],
            ] as const
          ).map(([label, k]) => (
            <div
              key={k}
              className={"weekRow " + (k === "net_vnd" ? "finTotal" : "")}
            >
              <span>{label}</span>
              {weeks.map((w) => (
                <span key={w.week_of}>{w[k] == null ? "—" : number(w[k])}</span>
              ))}
            </div>
          ))}
          <p>
            Tuần hai{" "}
            {change_vnd < 0 ? "giảm" : change_vnd > 0 ? "tăng" : "không đổi"}{" "}
            {change_vnd ? money(Math.abs(change_vnd)) : ""} so với tuần đầu.
          </p>
        </section>
      </div>
      <details className="box methods">
        <summary>Cách tính và nguồn dữ liệu</summary>
        <p>
          Đơn vị tiền là đồng. Doanh thu thuần bằng tiền bán sau giảm giá trừ
          tiền hoàn theo ngày hoàn. Giá trị trung bình mỗi đơn bằng tiền bán sau
          giảm giá chia số đơn hoàn tất. Tỷ lệ hoàn có thể tính cả hàng đã bán ở
          kỳ trước.
        </p>
        <p>
          Nguồn PostgreSQL · HN01 · 01–14/06/2026, giờ Việt Nam. Hai truy vấn
          độc lập tổng hợp theo tuần và mã hàng.{" "}
          {token
            ? "Phiên đang dùng dữ liệu từ API."
            : "Đang xem bản ghi đã đối chiếu."}
        </p>
      </details>
      {token && (
        <button className="btn" onClick={() => reload(tick + 1)}>
          Đối chiếu lại
        </button>
      )}
    </div>
  );
}
