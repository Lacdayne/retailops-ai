/// <reference types="vite/client" />
import { useState, useEffect, useRef, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  ChartColumn,
  CodeXml,
  CirclePlay,
  Workflow,
  Trash2,
  Brain,
  Store,
  CalendarDays,
  FileCheck2,
  RefreshCw,
  KeyRound,
  ChevronRight,
  X,
  ClipboardList,
  ArrowUpRight,
  ShieldCheck,
  Search,
  CircleHelp,
  Boxes,
  ArrowRight,
  Layers,
  ScrollText,
  BookOpen,
  Clock3,
  Download,
  TriangleAlert,
  Wallet,
  ShoppingBag,
  HatGlasses,
  Package,
  MessagesSquare,
  Send,
  Activity,
  CheckCheck,
} from "lucide-react";
import { Finance } from "./Finance";
import archive from "../../evaluations/demo-gemini.json";
import repair from "../../evaluations/recovery.json";
import loop from "../../evaluations/loop-gemini.json";
import missing from "../../evaluations/missing.json";
import "@fontsource-variable/inter";
import "./style.css";

const publicDemo = import.meta.env.MODE === "pages";
const repoUrl = "https://github.com/Lacdayne/retailops-ai";
const walkthrough = "Video giới thiệu · 4:30";

type Row = {
  sku: string;
  sold_units: number | null;
  on_hand: number;
  reserved: number;
  available: number | null;
  days_cover: number | null;
  daily_rate?: number;
  at_risk: boolean | null;
  urgent: boolean;
  suggested_qty: number | null;
  reason: string;
  status: string;
  target_units: number;
  packs: number;
  shortfall: number;
};
type Evidence = {
  chunk_id: string;
  text: string;
  effective_from: string;
  path: string;
  section: string;
  version: string;
  document_id: string;
};
type Step = {
  event: string;
  sku?: string;
  selected?: string;
  reason?: string;
  ms?: number;
  tool?: string;
  rows?: number;
  available?: number;
  below?: number;
  met?: boolean;
};
type Trace = {
  steps?: Step[];
  memory_used?: string[];
  turn?: number;
  mode: string;
  model: string;
  ms: number;
  tokens_in: number | null;
  tokens_out: number | null;
  tokens_total?: number;
  proposed: { name: string }[];
  executed: {
    name: string;
    source?: string;
    arguments: object;
    ms: number;
    status: string;
  }[];
};
type Reply = {
  conversation_id?: string;
  turn?: number;
  status: string;
  request_id: string;
  intent: string;
  rows: Row[];
  sources: Evidence[];
  trace: Trace;
  answer: string;
};
type Item = { id: string; question: string; actual: Reply };
type Metrics = {
  delivery: "MOCK" | "LIVE";
  role: string;
  mode: string;
  requests: number;
  errors: number;
  p50: number;
  p95: number;
  tokens: number;
  tools_ok: number;
  tools: number;
};
type Report = {
  mode: "MOCK" | "LIVE";
  id: string;
  state: string;
  expires: number;
  payload: {
    message?: string;
    destination: string;
    source: string;
    as_of: string;
    rows: Row[];
  };
  fingerprint: string;
  message_id?: string;
  events: { actor: string; state: string }[];
};
const turns = loop.cases.filter((c) => c.passed) as unknown as Item[];
const recovery = repair as unknown as Item;
const samples = [...archive.cases, missing, ...turns] as unknown as Item[];
function reportStatus(r: Report, state: string) {
  return state === "sent" && r.mode === "LIVE"
    ? "Đã gửi qua Lark"
    : statusText[state];
}
const pages = [
  "Nhập hàng",
  "Hỏi đáp",
  "Duyệt báo cáo",
  "Giám sát",
  "Báo cáo tuần",
];
const glyphs = [Boxes, MessagesSquare, FileCheck2, Activity, ChartColumn];
const titles = [
  "Đề xuất nhập hàng",
  "Trợ lý cửa hàng",
  "Duyệt báo cáo",
  "Giám sát hoạt động",
  "Báo cáo kinh doanh",
];
const statusText: Record<string, string> = {
  ok: "Đã xác minh",
  denied: "Từ chối truy cập",
  unsupported: "Thiếu căn cứ",
  unavailable: "Không đủ dữ liệu",
  clarify: "Cần làm rõ",
  draft: "Bản nháp",
  pending: "Chờ duyệt",
  approved: "Đã duyệt",
  sent: "Đã gửi mô phỏng",
  rejected: "Đã từ chối",
  expired: "Hết hạn",
  failed: "Gửi lỗi",
  unknown: "Chưa xác định",
};
const names: Record<string, string> = {
  "BAG-BLK": "Túi đen",
  "BAG-WHT": "Túi trắng",
  "BAG-RED": "Túi đỏ",
  "WAL-GRN": "Ví xanh lá",
  "HAT-GRY": "Mũ xám",
  "SCARF-PNK": "Khăn hồng",
  "CAP-BLU": "Mũ xanh",
  "BELT-TAN": "Thắt lưng",
};
const tones: Record<string, string> = {
  "BAG-BLK": "#364752",
  "BAG-WHT": "#776d5b",
  "BAG-RED": "#bb5547",
  "WAL-GRN": "#168872",
  "HAT-GRY": "#757f86",
  "SCARF-PNK": "#bc6a91",
};
const explanation: Record<string, string> = {
  new_listing: "SKU mới lên kệ, chưa có đủ 14 ngày bán hàng.",
  possible_stockout:
    "Không có hàng và không có lượt bán. Chưa thể suy ra nhu cầu.",
  missing_days: "Chưa đồng bộ đủ 14 ngày.",
  invalid_quantities: "Tồn kho không hợp lệ.",
  missing_snapshot: "Thiếu tồn kho đúng thời điểm chốt.",
  no_sales: "Không phát sinh lượt bán trong kỳ, vẫn còn tồn kho.",
  out_of_stock: "Đã hết hàng trước khi lô mới có thể về.",
  seven_day_risk: "Có nguy cơ hết hàng trong 7 ngày.",
  before_delivery: "Có thể hết hàng trước khi giao.",
  below_target: "Còn hơn 7 ngày nhưng chưa đủ mức mục tiêu.",
  sufficient: "Đủ tồn kho.",
};
const roles: Record<string, string> = {
  manager: "Quản lý cửa hàng",
  analyst: "Phân tích",
  approver: "Người duyệt",
  support: "Hỗ trợ",
};
const format = (n: number | null | undefined) =>
  n == null ? "—" : n.toLocaleString("vi-VN", { maximumFractionDigits: 2 });
const Stamp = ({ r }: { r: Row }) => (
  <span
    className={
      "stamp " +
      (!r.at_risk
        ? r.status === "needs_review"
          ? "check"
          : "ok"
        : r.urgent
          ? "danger"
          : "warn")
    }
  >
    {r.status === "needs_review"
      ? "Kiểm tra"
      : r.urgent
        ? "Hết hàng"
        : r.at_risk
          ? "Sắp hết"
          : "Ổn định"}
  </span>
);
function Product({ sku }: { sku: string }) {
  const Icon = sku.startsWith("BAG")
    ? ShoppingBag
    : sku.includes("WAL")
      ? Wallet
      : sku.includes("HAT")
        ? HatGlasses
        : sku.includes("SCARF")
          ? ScrollText
          : Package;
  const color = tones[sku] || "#557478";
  return (
    <span className="product">
      <i style={{ color, background: color + "14" }}>
        <Icon size={19} />
      </i>
      <span>
        <strong>{sku}</strong>
        <small>{names[sku]}</small>
      </span>
    </span>
  );
}
function saveCSV(rows: Row[]) {
  const lines = rows.map((r) =>
    [
      r.sku,
      r.sold_units,
      r.on_hand,
      r.reserved,
      r.available,
      r.days_cover,
      r.suggested_qty,
      r.reason,
    ].join(","),
  );
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob(
      [
        "\uFEFFSKU,Sold,On_hand,Reserved,Available,Days_cover,Suggested,Reason\n" +
          lines.join("\n"),
      ],
      { type: "text/csv" },
    ),
  );
  link.download = "HN01-20260615.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}
function Metric({
  label,
  value,
  info,
  icon,
  tone = "",
}: {
  label: string;
  value: ReactNode;
  info: string;
  icon: ReactNode;
  tone?: string;
}) {
  return (
    <section className={"metric box " + tone}>
      <i>{icon}</i>
      <div>
        {label}
        <strong>{value}</strong>
        <small>{info}</small>
      </div>
    </section>
  );
}
function Detail({ r, open }: { r: Row; open: () => void }) {
  const f = format;
  return (
    <section className="box detail">
      <div className="line heading">
        <h3>Chi tiết phép tính</h3>
        <span className="code">{r.sku}</span>
      </div>
      <div className="sum">
        <span>Đề xuất nhập</span>
        <div>
          <strong>{f(r.suggested_qty)}</strong> sản phẩm
        </div>
        <small>
          {r.packs != null
            ? r.packs + " lô × 4 sản phẩm"
            : explanation[r.reason]}
        </small>
      </div>
      {r.status === "ok" && (
        <div className="steps">
          {[
            [
              "Tốc độ bán",
              r.sold_units + " ÷ 14 ngày",
              f(r.daily_rate) + " sp/ngày",
            ],
            [
              "Tồn khả dụng",
              r.on_hand + " tồn − " + r.reserved + " giữ chỗ",
              f(r.available) + " sp",
            ],
            [
              "Số ngày còn đủ",
              f(r.available) + " ÷ (" + f(r.sold_units) + " / 14)",
              f(r.days_cover) + " ngày",
            ],
            [
              "Tồn mục tiêu",
              "Làm tròn lên (" + r.sold_units + " × 10 / 14) + 2",
              f(r.target_units) + " sp",
            ],
            [
              "Cần bổ sung",
              "Lấy số lớn hơn giữa 0 và " +
                r.target_units +
                " − " +
                r.available,
              f(r.shortfall) + " sp",
            ],
          ].map(([title, expr, value], i) => (
            <div className="step" key={title}>
              <b>{i + 1}</b>
              <div>
                {title}
                <small>{expr}</small>
              </div>
              <strong>{value}</strong>
            </div>
          ))}
        </div>
      )}
      {r.status !== "ok" && (
        <p>
          Đã bán trong kỳ <b>{f(r.sold_units)}</b> · Tồn tại kho{" "}
          <b>{f(r.on_hand)}</b> · Giữ chỗ <b>{f(r.reserved)}</b>
        </p>
      )}
      <button className="source" onClick={open}>
        <BookOpen /> SOP-INV-01 <span>v1 · Mục 3</span>
        <ArrowUpRight />
      </button>
    </section>
  );
}
const toolText: Record<string, string> = {
  get_sku_sales: "Số bán",
  get_product_inventory: "Tồn kho",
  search_internal_documents: "Chính sách",
};
const memoryText: Record<string, string> = {
  store: "cửa hàng",
  sku: "SKU",
  pair: "hai mã hàng",
  intent: "yêu cầu",
  threshold: "ngưỡng",
};
function Timeline({ trace }: { trace: Trace }) {
  const steps =
    trace.steps?.filter((s) => s.event !== "goal" && s.event !== "observe") ||
    [];
  if (!steps.length) return null;
  return (
    <section className="timeline">
      <div className="line">
        <strong>
          <Workflow /> Các bước xử lý
        </strong>
        <small>{trace.turn ? "Lượt " + trace.turn : "Chưa lưu"}</small>
      </div>
      {!!trace.memory_used?.length && (
        <div className="remember">
          <Brain />
          Đã nhớ {trace.memory_used.map((s) => memoryText[s]).join(" và ")} từ
          lượt trước
        </div>
      )}
      {steps.map((s, i) => {
        const action = s.selected ? toolText[s.selected] : "";
        const msg =
          s.event === "gap"
            ? "Thiếu dòng tồn kho"
            : s.event === "condition"
              ? s.met
                ? "Tiếp tục tính lượng nhập"
                : "Dừng theo điều kiện"
              : s.event === "replan"
                ? "Lập lại kế hoạch"
                : action || "Kiểm tra đề xuất";
        const note =
          s.event === "gap"
            ? s.sku
            : s.reason?.startsWith("missing_sku:")
              ? "Chỉ đọc lại mã bị thiếu"
              : s.event === "condition"
                ? format(s.available) +
                  (s.met ? " < " : " ≥ ") +
                  format(s.below) +
                  " sp"
                : s.event === "replan"
                  ? s.reason === "invalid_arguments"
                    ? "Sửa tham số"
                    : "Thử lại truy vấn đọc"
                  : format(s.ms) + " ms lập kế hoạch";
        return (
          <div className="stage" key={i}>
            <span>{i + 1}</span>
            <b>{msg}</b>
            <small>{note}</small>
          </div>
        );
      })}
    </section>
  );
}
function TraceView({ reply }: { reply: Reply }) {
  const t = reply.trace;
  return (
    <>
      <div className="line">
        <h3>{t.model}</h3>
        <span className="code">{format(t.ms)} ms</span>
      </div>
      <p className="mono">{reply.request_id}</p>
      <p>
        Token vào <b>{format(t.tokens_in)}</b> · Ra{" "}
        <b>{format(t.tokens_out)}</b> · Tổng <b>{format(t.tokens_total)}</b>
        <br />
        Chi phí ước tính N/A
      </p>
      <Timeline trace={t} />
      <h4>Đề xuất của mô hình</h4>
      {t.proposed.map((x, i) => (
        <div className="mono" key={i}>
          {i + 1}. {x.name}
        </div>
      ))}
      <h4>Backend thực thi</h4>
      {t.executed.length === 0
        ? "Không gọi công cụ."
        : t.executed.map((x, i) => (
            <article className="call" key={i}>
              <div className="line">
                <strong>{x.name}</strong>
                <b>{format(x.ms)} ms</b>
              </div>
              <small>
                {x.source} · {x.status}
              </small>
              <pre>{JSON.stringify(x.arguments, null, 2)}</pre>
            </article>
          ))}
    </>
  );
}
async function request(token: string, path: string, body?: unknown) {
  if (publicDemo) throw new Error("Bản demo chỉ đọc dữ liệu mẫu.");
  const resp = await fetch("/api/v1/" + path, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token,
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!resp.ok)
    throw new Error(
      (
        {
          401: "Mã phiên không đúng.",
          403: "Vai trò này không có quyền.",
          404: "Phiên đã hết. Hãy xóa bộ nhớ rồi hỏi lại.",
          409: "Báo cáo không còn hợp lệ.",
          429: "Vượt giới hạn. Vui lòng thử lại sau một phút.",
        } as Record<number, string>
      )[resp.status] || "Không thể truy vấn. Kiểm tra kết nối API.",
    );
  return resp.json();
}
const demo = samples[2].actual;
function App() {
  const [page, setPage] = useState(location.hash === "#agent" ? 1 : 0),
    [token, setToken] = useState(""),
    [session, setSession] = useState<Metrics>();
  const [thread, setThread] = useState<string | null>(null);
  const [history, setHistory] = useState<Item[]>([]),
    [item, setItem] = useState(turns[0] || samples[0]),
    [input, setInput] = useState(""),
    [busy, setBusy] = useState(false);
  const [report, setReport] = useState(demo),
    [sku, setSku] = useState("BAG-BLK"),
    [filter, setFilter] = useState(0),
    [search, setSearch] = useState("");
  const [reports, setReports] = useState<Report[]>([]),
    [error, setError] = useState(""),
    [modal, setModal] = useState(""),
    [secret, setSecret] = useState("");
  const [trace, setTrace] = useState(demo),
    [source, setSource] = useState(demo.sources[0]);
  const detail = useRef<HTMLDivElement>(null);
  const rows = report.rows,
    risk = rows.filter((r) => r.at_risk),
    review = rows.filter((r) => r.status === "needs_review");
  const qty = risk.reduce((v, r) => v + (r.suggested_qty || 0), 0);
  const filtered = (filter === 1 ? risk : filter === 2 ? review : rows).filter(
    (r) =>
      (r.sku + " " + names[r.sku]).toLowerCase().includes(search.toLowerCase()),
  );
  const chosen = filtered.find((r) => r.sku === sku) || filtered[0];
  function go(n: number) {
    setPage(n);
    setError("");
    setModal("");
    window.scrollTo(0, 0);
  }
  function showTrace(r: Reply) {
    setTrace(r);
    setModal("Nhật ký truy vấn");
  }
  function showDoc(d: Evidence) {
    setSource(d);
    setModal("Nguồn chính sách");
  }
  async function guard(fn: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(
        e instanceof TypeError
          ? "Không kết nối được API."
          : String((e as Error).message),
      );
    } finally {
      setBusy(false);
    }
  }
  async function refresh(key = token) {
    const s = await request(key, "session");
    const allowed = !["manager", "approver"].includes(s.role)
      ? []
      : await request(key, "reports");
    setSession(s);
    setReports(allowed);
    return s.role as string;
  }
  function login() {
    guard(async () => {
      const role = await refresh(secret);
      setThread(sessionStorage.getItem("retail:" + role));
      setToken(secret);
      setSecret("");
      setModal("");
      setHistory([]);
      setReport(demo);
      setItem(samples[0]);
      setSku("BAG-BLK");
      setInput("");
      setFilter(0);
      setSearch("");
    });
  }
  function forget() {
    if (!session || !thread) return;
    guard(async () => {
      try {
        await request(token, "conversations/forget", {
          conversation_id: thread,
        });
      } finally {
        sessionStorage.removeItem("retail:" + session.role);
        setThread(null);
        setHistory([]);
        setItem(samples[0]);
        setReport(demo);
        setInput("");
      }
    });
  }
  function ask(q: string) {
    if (!q.trim() || busy) return;
    guard(async () => {
      const hit = samples.find((s) => s.question === q);
      if (!token && !hit)
        throw new Error("Hãy chọn một câu hỏi trong danh sách để xem bản ghi.");
      const next: Item = token
        ? {
            question: q,
            id: crypto.randomUUID(),
            actual: await request(token, "chat", {
              question: q,
              conversation_id: thread,
            }),
          }
        : hit!;
      if (token && session && next.actual.conversation_id) {
        setThread(next.actual.conversation_id);
        sessionStorage.setItem(
          "retail:" + session.role,
          next.actual.conversation_id,
        );
      }
      setItem(next);
      setHistory((h) =>
        [next, ...h.filter((i) => i.id !== next.id)].slice(0, 20),
      );
      setInput("");
      if (token) await refresh();
    });
  }
  function viewReport(result: Reply) {
    setReport(result);
    setFilter(0);
    setSearch("");
    setSku("BAG-BLK");
    go(0);
  }
  function prepare() {
    guard(async () => {
      await request(token, "reports/" + report.request_id + "/prepare", {});
      await refresh();
      go(2);
    });
  }
  function action(r: Report, verb: string) {
    const confirm_live = verb === "deliver" && r.mode === "LIVE";
    if (
      confirm_live &&
      !window.confirm(
        "Gửi báo cáo thật qua Lark đến " +
          r.payload.destination +
          "?\n\n" +
          r.payload.message,
      )
    )
      return;
    guard(async () => {
      await request(token, "reports/" + r.id, {
        confirm_live,
        action: verb,
        fingerprint: r.fingerprint,
      });
      await refresh();
    });
  }
  useEffect(() => {
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setModal("");
        setSecret("");
        setError("");
      }
    };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);
  const live = ![...samples, recovery].some(
    (s) => s.actual.request_id === report.request_id,
  );
  const playback =
    page === 0
      ? !live
      : page === 1
        ? samples.some((s) => s.actual.request_id === item.actual.request_id)
        : !token;
  const result = item.actual;
  const recoveryView =
    (page === 1 && item.id === recovery.id) ||
    (page === 0 && report.request_id === recovery.actual.request_id);
  const records = samples.map((s) => s.actual.trace);
  const times = records.map((t) => t.ms).sort((a, b) => a - b);
  const tools = records.flatMap((t) => t.executed);
  const stats = session || {
    requests: records.length,
    errors: 0,
    p50: times[Math.ceil(times.length / 2) - 1],
    p95: times[Math.ceil(times.length * 0.95) - 1],
    tokens: records.reduce((n, t) => n + (t.tokens_total || 0), 0),
    tools_ok: tools.filter((t) => t.status === "ok").length,
    tools: tools.length,
  };
  const alert = error && (
    <div className="alert" role="alert">
      {error}
    </div>
  );
  return (
    <>
      <aside>
        <div className="brand">
          <i>
            <Layers />
          </i>
          RetailOps <em>AI</em>
        </div>
        <div className="store">
          <i>
            <Store />
          </i>
          <div>
            HN01<small>Hà Nội · UTC+7</small>
          </div>
        </div>
        <nav>
          {pages.map((p, i) => {
            const Icon = glyphs[i];
            return (
              <button
                key={p}
                className={page === i ? "active" : ""}
                onClick={() => go(i)}
              >
                <Icon />
                {p}
              </button>
            );
          })}
        </nav>
        <div className="asideBottom">
          <div className="scope">
            <ShieldCheck />
            Dữ liệu giả lập<small>Không tạo đơn mua hàng</small>
          </div>
          {publicDemo ? (
            <a
              className="login source-link"
              href={repoUrl}
              target="_blank"
              rel="noreferrer"
              aria-label="Mở mã nguồn trên GitHub"
              title="Mã nguồn GitHub"
            >
              <i>
                <CodeXml />
              </i>
              <div>
                Mã nguồn GitHub<small>RetailOps AI</small>
              </div>
            </a>
          ) : (
            <button
              disabled={busy}
              className="login"
              onClick={() => {
                setError("");
                setModal("Phiên làm việc");
              }}
            >
              <i>
                <KeyRound />
              </i>
              <div>
                {session ? roles[session.role] : "Bản ghi demo"}
                <small>
                  {session
                    ? session.mode + " · Đổi phiên"
                    : "Kết nối API cục bộ"}
                </small>
              </div>
              <ChevronRight />
            </button>
          )}
        </div>
      </aside>
      <main>
        <header>
          <span>
            <Store />
            HN01 <ChevronRight /> {pages[page]}
          </span>
          <div>
            {publicDemo ? (
              <button className="watch" onClick={() => setModal(walkthrough)}>
                <CirclePlay /> Video <span>4:30</span>
              </button>
            ) : (
              <button
                className="mobile"
                onClick={() => setModal("Phiên làm việc")}
              >
                <KeyRound />
              </button>
            )}
            <span className="mode">
              <span />{" "}
              {publicDemo && page === 2
                ? "Lark · Mô phỏng"
                : page === 4
                  ? token
                    ? "API · SQL"
                    : "Bản ghi SQL"
                  : recoveryView
                    ? "Lỗi mô phỏng"
                    : playback
                      ? "Bản ghi Gemini"
                      : "API · " + session?.mode}
            </span>
            <span>
              <CalendarDays />
              15/06/2026
            </span>
          </div>
        </header>
        <div className="body">
          <div className="line title">
            <div>
              <h1>{titles[page]}</h1>
              <div className="sub">
                {
                  [
                    "Kỳ bán 01–14/06/2026  ·  Chốt tồn lúc 00:00 ngày 15/06",
                    "Chọn một câu hỏi để xem bằng chứng và cách hệ thống trả lời.",
                    session?.delivery === "LIVE"
                      ? "Lark LIVE · Chỉ gửi khi người duyệt xác nhận nhóm nhận và nội dung."
                      : "Lark MOCK · Chỉ mô phỏng gửi báo cáo tới nhóm cung ứng.",
                    "Số liệu vận hành · Tách riêng với bộ kiểm thử có nhãn.",
                    "01–14/06/2026 · Doanh thu thuần và hàng hoàn tại HN01",
                  ][page]
                }
              </div>
            </div>
            {page === 0 ? (
              <div className="actions">
                <button className="btn" onClick={() => showTrace(report)}>
                  <Activity />
                  Nhật ký
                </button>
                <button
                  className="btn primary"
                  onClick={() => saveCSV(filtered)}
                  disabled={!filtered.length}
                >
                  <Download />
                  Xuất CSV
                </button>
              </div>
            ) : page > 1 && page < 4 && token ? (
              <button
                className="btn"
                disabled={busy}
                onClick={() => guard(() => refresh())}
              >
                <RefreshCw />
                Tải lại
              </button>
            ) : null}
          </div>
          {!modal && alert}
          {page === 0 && (
            <>
              <div className="metrics">
                <Metric
                  label="Có nguy cơ hết hàng"
                  value={risk.length + " SKU"}
                  info="Trong 7 ngày tới"
                  icon={<TriangleAlert />}
                  tone="orange"
                />
                <Metric
                  label="Đề xuất cho nhóm nguy cơ"
                  value={qty + " sp"}
                  info={qty / 4 + " lô · 4 sản phẩm mỗi lô"}
                  icon={<Boxes />}
                />
                <Metric
                  label="Cần kiểm tra"
                  value={review.length + " SKU"}
                  info="Chưa đủ căn cứ để nhập"
                  icon={<CircleHelp />}
                  tone="blue"
                />
              </div>
              <div className="split">
                <section className="box table">
                  <div className="line heading">
                    <h3>Danh sách SKU</h3>
                    <label className="find">
                      <Search />
                      <input
                        aria-label="Tìm SKU"
                        placeholder="Tìm SKU"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                      />
                    </label>
                  </div>
                  <div className="filters">
                    {["Tất cả", "Nguy cơ", "Kiểm tra"].map((k, i) => (
                      <button
                        className={i === filter ? "on" : ""}
                        key={k}
                        onClick={() => setFilter(i)}
                      >
                        {k} <b>{[rows, risk, review][i].length}</b>
                      </button>
                    ))}
                  </div>
                  <div className="scroller">
                    <table>
                      <thead>
                        <tr>
                          <th>Sản phẩm</th>
                          <th>Bán 14 ngày</th>
                          <th>Khả dụng</th>
                          <th>Đủ dùng</th>
                          <th>Trạng thái</th>
                          <th>Nhập</th>
                          <th />
                        </tr>
                      </thead>
                      <tbody>
                        {filtered.map((r) => (
                          <tr
                            key={r.sku}
                            tabIndex={0}
                            aria-selected={r === chosen}
                            onKeyDown={(e) => {
                              if (e.key === "Enter") setSku(r.sku);
                            }}
                            onClick={() => {
                              setSku(r.sku);
                              if (window.innerWidth < 1050)
                                detail.current?.scrollIntoView({
                                  behavior: "smooth",
                                });
                            }}
                          >
                            <td>
                              <Product sku={r.sku} />
                            </td>
                            <td>{format(r.sold_units)}</td>
                            <td>{format(r.available)}</td>
                            <td>
                              {r.days_cover == null ? (
                                "—"
                              ) : (
                                <div className="cover">
                                  {format(r.days_cover)} ngày
                                  <i>
                                    <b
                                      style={{
                                        width:
                                          Math.min(
                                            100,
                                            (100 * r.days_cover) / 7,
                                          ) + "%",
                                      }}
                                    />
                                  </i>
                                </div>
                              )}
                            </td>
                            <td>
                              <Stamp r={r} />
                            </td>
                            <td>
                              <strong>{format(r.suggested_qty)}</strong>
                            </td>
                            <td>
                              <ChevronRight />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {!filtered.length && (
                    <p className="empty">Không có SKU phù hợp.</p>
                  )}
                  <footer>
                    <span>
                      <ShieldCheck />
                      {live
                        ? "API · " + report.trace.mode
                        : recoveryView
                          ? "MOCK · Bản ghi"
                          : "Gemini · Bản ghi"}{" "}
                      · Chỉ đọc
                    </span>
                    {live &&
                    session?.role === "manager" &&
                    rows.some((r) => r.suggested_qty) ? (
                      <button
                        className="link"
                        onClick={prepare}
                        disabled={busy}
                      >
                        Tạo bản nháp <ArrowRight />
                      </button>
                    ) : (
                      <button className="link" onClick={() => go(1)}>
                        Hỏi trợ lý <ArrowRight />
                      </button>
                    )}
                  </footer>
                </section>
                <div ref={detail}>
                  {chosen && (
                    <Detail
                      r={chosen}
                      open={() => showDoc(report.sources[0])}
                    />
                  )}
                </div>
              </div>
            </>
          )}
          {page === 1 && (
            <div className="qa">
              <section className="box questions">
                <h3>Hội thoại nhiều lượt</h3>
                {turns.map((s, i) => (
                  <button
                    key={s.id}
                    disabled={busy}
                    data-case={s.id}
                    className={item.question === s.question ? "selected" : ""}
                    onClick={() => ask(s.question)}
                  >
                    <span>0{i + 1}</span>
                    {
                      [
                        "Tra cứu túi đen",
                        "Nếu còn dưới 10",
                        "Đổi ngưỡng lên 12",
                        "So sánh hai SKU",
                      ][i]
                    }
                    <ChevronRight />
                  </button>
                ))}
                {!token && (
                  <button
                    data-case="recovery"
                    className={item.id === recovery.id ? "selected" : ""}
                    onClick={() => {
                      setItem(recovery);
                      setError("");
                    }}
                  >
                    <RefreshCw />
                    Tự sửa lỗi · MOCK
                    <ChevronRight />
                  </button>
                )}
                <h4>Tra cứu độc lập</h4>
                {samples.slice(0, 4).map((s, i) => (
                  <button
                    disabled={busy}
                    data-case={s.id}
                    key={s.id}
                    className={item.question === s.question ? "selected" : ""}
                    onClick={() => ask(s.question)}
                  >
                    <span>0{i + 1}</span>
                    {
                      [
                        "Quy định nhập theo lô",
                        "Bán và tồn BAG-BLK",
                        "Nguy cơ hết hàng",
                        "Ngoài phạm vi SOP",
                      ][i]
                    }
                    <ChevronRight />
                  </button>
                ))}
                <h4>Lịch sử phiên</h4>
                {history.length ? (
                  history.map((s) => (
                    <button key={s.id} onClick={() => setItem(s)}>
                      <Clock3 />
                      {s.question.slice(0, 52)}…
                    </button>
                  ))
                ) : (
                  <small>Chưa có lượt hỏi mới.</small>
                )}
              </section>
              <section className="box conversation">
                {token && (
                  <div className="line statusMemory">
                    <span>
                      <Brain />
                      {thread ? "Đang nhớ ngữ cảnh · 7 ngày" : "Hội thoại mới"}
                    </span>
                    {thread && (
                      <button disabled={busy} onClick={forget}>
                        <Trash2 /> Xóa bộ nhớ
                      </button>
                    )}
                  </div>
                )}
                {recoveryView && (
                  <div className="alert">
                    Kiểm thử mô phỏng · Cố ý bỏ một dòng BAG-BLK sau lần đọc tồn
                    kho đầu tiên. Agent phải tự phát hiện và truy vấn riêng mã
                    này.
                  </div>
                )}
                <div className="bubble">{item.question}</div>
                {busy ? (
                  <p aria-live="polite">Đang kiểm tra bằng chứng…</p>
                ) : (
                  <>
                    <div className="line">
                      <h3>
                        <Layers /> RetailOps AI
                      </h3>
                      <span className="code">{statusText[result.status]}</span>
                    </div>
                    <p className="answer">{result.answer}</p>
                    <Timeline trace={result.trace} />
                    {result.intent === "facts" &&
                      result.rows.map((r) => (
                        <div key={r.sku} className="fact">
                          <Product sku={r.sku} />
                          <div>
                            Bán 14 ngày<strong>{format(r.sold_units)}</strong>
                          </div>
                          <div>
                            Tồn kho<strong>{format(r.on_hand)}</strong>
                          </div>
                          <div>
                            Giữ chỗ<strong>{format(r.reserved)}</strong>
                          </div>
                          <div>
                            Khả dụng<strong>{format(r.available)}</strong>
                          </div>
                        </div>
                      ))}
                    {result.sources.map((s) => (
                      <button
                        key={s.chunk_id}
                        className="source"
                        onClick={() => showDoc(s)}
                      >
                        <BookOpen />
                        {s.document_id} · {s.version} · Mục {s.section}
                        <ArrowUpRight />
                      </button>
                    ))}
                    {result.intent === "risk" && result.rows.length > 0 && (
                      <button
                        className="btn primary"
                        onClick={() => viewReport(result)}
                      >
                        Mở bảng đề xuất <ArrowRight />
                      </button>
                    )}
                    <p className="sub">
                      {result.trace.model} · {format(result.trace.ms)} ms
                    </p>
                    <button className="link" onClick={() => showTrace(result)}>
                      <Activity />
                      {result.trace.executed.length} lượt gọi MCP · Xem nhật ký{" "}
                      <ChevronRight />
                    </button>
                  </>
                )}
                {token ? (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      ask(input);
                    }}
                  >
                    <input
                      aria-label="Câu hỏi"
                      placeholder="Hỏi về HN01 hoặc SOP…"
                      value={input}
                      maxLength={500}
                      minLength={3}
                      onChange={(e) => setInput(e.target.value)}
                    />
                    <button disabled={busy} className="btn primary">
                      <Send />
                      Hỏi
                    </button>
                  </form>
                ) : (
                  <div className="note">
                    Dữ liệu giả lập. Chọn lần lượt các câu trong “Hội thoại
                    nhiều lượt” để xem agent nhớ mã hàng và đổi kế hoạch.
                  </div>
                )}
              </section>
            </div>
          )}
          {page === 2 && (
            <section className="box pad">
              <h3>
                <ClipboardList /> Báo cáo HN01 · {session?.delivery || "MOCK"}
              </h3>
              {!token ||
              !["manager", "approver"].includes(session?.role || "") ? (
                <>
                  <p>
                    Quản lý tạo bản nháp từ kết quả đã xác minh. Người duyệt có
                    thể từ chối hoặc phê duyệt rồi xác nhận gửi trong vòng 15
                    phút.
                  </p>
                  {publicDemo ? (
                    <>
                      <p>
                        Video minh họa hai quyết định duyệt và từ chối trên dữ
                        liệu giả lập. Không gửi tin nhắn thật.
                      </p>
                      <video
                        className="demo-video"
                        src="./approval.mp4"
                        controls
                        playsInline
                        preload="metadata"
                        aria-label="Minh họa phê duyệt báo cáo Lark"
                      />
                    </>
                  ) : (
                    <>
                      <p>
                        Cần phiên quản lý hoặc người duyệt trên API cục bộ để
                        thao tác.
                      </p>
                      <button
                        className="btn"
                        onClick={() => setModal("Phiên làm việc")}
                      >
                        <KeyRound />
                        Phiên làm việc
                      </button>
                    </>
                  )}
                </>
              ) : !reports.length ? (
                <p>
                  {session?.role === "manager"
                    ? "Chạy câu hỏi “Nguy cơ hết hàng”, mở bảng đề xuất rồi chọn “Tạo bản nháp”."
                    : "Chưa có báo cáo cần duyệt."}
                </p>
              ) : (
                reports.map((r) => (
                  <article className="approval" key={r.id}>
                    <div className="line">
                      <b>
                        {r.mode === "LIVE" ? "Lark LIVE · " : ""}
                        {r.payload.destination}
                      </b>
                      <span className="code">{reportStatus(r, r.state)}</span>
                    </div>
                    <p>
                      Chốt {r.payload.as_of.slice(0, 10)} · {r.payload.source} ·
                      Hạn {new Date(r.expires * 1000).toLocaleString("vi-VN")}
                    </p>
                    {r.payload.rows.map((x) => (
                      <div className="line reportRow" key={x.sku}>
                        <strong>{x.sku}</strong>
                        <span>{explanation[x.reason]}</span>
                        <b>{format(x.suggested_qty)} sp</b>
                      </div>
                    ))}
                    {r.mode === "LIVE" && (
                      <div className="alert">
                        <b>Nội dung sẽ gửi thật qua Lark</b>
                        <pre>{r.payload.message}</pre>
                      </div>
                    )}
                    <small className="mono">SHA-256 · {r.fingerprint}</small>
                    <p>
                      {r.events
                        .map((e) => reportStatus(r, e.state))
                        .join(" → ")}{" "}
                      {r.message_id && " · " + r.message_id}
                    </p>
                    <div className="actions">
                      {(session?.role === "manager" && r.state === "draft"
                        ? [["submit", "Trình phê duyệt"]]
                        : session?.role === "approver" && r.state === "pending"
                          ? [
                              ["reject", "Từ chối"],
                              ["approve", "Phê duyệt"],
                            ]
                          : session?.role === "approver" &&
                              r.state === "approved"
                            ? [
                                [
                                  "deliver",
                                  r.mode === "LIVE"
                                    ? "Xác nhận gửi Lark thật"
                                    : "Gửi mô phỏng",
                                ],
                              ]
                            : []
                      ).map(([verb, title]) => (
                        <button
                          disabled={busy}
                          className={
                            "btn " + (verb === "reject" ? "" : "primary")
                          }
                          key={verb}
                          onClick={() => action(r, verb)}
                        >
                          {title}
                        </button>
                      ))}
                    </div>
                  </article>
                ))
              )}
            </section>
          )}
          {page === 4 && (
            <Finance
              key={session?.role || "demo"}
              role={session?.role}
              token={token}
              read={request}
            />
          )}
          {page === 3 && (
            <>
              <div className="metrics">
                <Metric
                  label="Yêu cầu"
                  value={stats.requests}
                  info={stats.errors + " lỗi dịch vụ"}
                  icon={<Activity />}
                />
                <Metric
                  label="Độ trễ p50"
                  value={format(stats.p50) + " ms"}
                  info={"p95 · " + format(stats.p95) + " ms"}
                  icon={<Clock3 />}
                />
                <Metric
                  label="Công cụ thành công"
                  value={stats.tools_ok + "/" + stats.tools}
                  info={format(stats.tokens) + " token · Chi phí N/A"}
                  icon={<CheckCheck />}
                />
              </div>
              <section className="box pad">
                <h3>Nhật ký {token ? "phiên hiện tại" : "bản ghi Gemini"}</h3>
                <p>
                  {token
                    ? "Chỉ số theo vai trò trong 200 phản hồi gần nhất trên máy chủ. Danh sách dưới đây chỉ gồm các câu hỏi của phiên trình duyệt này."
                    : "Các lượt ghi từ Gemini, có tính cả lần khởi động đầu tiên."}
                </p>
                {(token ? history : samples).map((s) => (
                  <button
                    key={s.id}
                    className="history"
                    onClick={() => showTrace(s.actual)}
                  >
                    {s.question}
                    <b>{format(s.actual.trace.ms)} ms</b>
                    <ChevronRight />
                  </button>
                ))}
              </section>
            </>
          )}
        </div>
      </main>
      {modal && (
        <div
          className="backdrop"
          onClick={() => {
            setModal("");
            setSecret("");
            setError("");
          }}
        >
          <section
            className={modal === walkthrough ? "dialog film" : "dialog"}
            role="dialog"
            aria-label={modal}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="line">
              <h2>{modal}</h2>
              <button
                className="close"
                aria-label="Đóng"
                onClick={() => {
                  setModal("");
                  setSecret("");
                  setError("");
                }}
              >
                <X />
              </button>
            </div>
            {alert}
            {modal === "Nhật ký truy vấn" ? (
              <TraceView reply={trace} />
            ) : modal === "Nguồn chính sách" ? (
              <>
                <p className="code">{source.chunk_id}</p>
                <h3>{source.text.split("\n")[0].replace("## ", "")}</h3>
                <p>{source.text.split("\n")[1]}</p>
                <small>
                  Hiệu lực từ {source.effective_from} · {source.path}
                </small>
              </>
            ) : publicDemo ? (
              <>
                <video
                  className="demo-video"
                  src="./portfolio.mp4"
                  controls
                  playsInline
                  preload="metadata"
                  aria-label="Tổng quan RetailOps AI"
                />
                <p>
                  Video có phụ đề tiếng Việt, không có âm thanh. Dữ liệu cửa
                  hàng là giả lập. Mục Hỏi đáp phát lại các lượt gọi Gemini đã
                  lưu.
                </p>
                <a
                  className="link source-link"
                  href={repoUrl}
                  target="_blank"
                  rel="noreferrer"
                >
                  <CodeXml /> Mã nguồn GitHub
                </a>
              </>
            ) : (
              <>
                <p>Phiên demo luôn có thể xem lại các câu hỏi đã ghi.</p>
                {location.protocol === "file:" ? (
                  <p>
                    Tệp ngoại tuyến chỉ đọc. Để dùng API, hãy mở ứng dụng bằng
                    Docker Compose tại máy của bạn.
                  </p>
                ) : (
                  <>
                    <p>
                      Nhập mã vai trò cục bộ được tạo trong tệp .env của bạn.
                      Không nhập khóa Gemini hoặc Lark.
                    </p>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        login();
                      }}
                    >
                      <input
                        autoComplete="off"
                        aria-label="Mã phiên"
                        type="password"
                        required
                        placeholder="Mã phiên"
                        value={secret}
                        onChange={(e) => setSecret(e.target.value)}
                      />
                      <button className="btn primary" disabled={busy}>
                        Kết nối
                      </button>
                    </form>
                    {token && (
                      <button className="btn" onClick={() => location.reload()}>
                        Kết thúc phiên
                      </button>
                    )}
                  </>
                )}
              </>
            )}
          </section>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
