const LAUNCH_TS = {
  BTC: 1279324800, LTC: 1318032000, XRP: 1375574400, DOGE: 1387065600,
  XMR: 1400630400, ETH: 1438905600, ZEC: 1477612800, BNB: 1500940800,
  TRX: 1505260800, LINK: 1505865600, ADA: 1506816000, PAXG: 1569456000,
  SOL: 1586476800, AVAX: 1600732800, SHIB: 1618012800, GRAM: 1630022400,
  SUI: 1683072000, NOT: 1715817600, SLVON: 1262304000, COPXON: 1262304000,
  USOON: 1262304000, USDT_IRT: 1605139200, USD: 1262304000, EUR: 1262304000,
  GBP: 1262304000, CHF: 1262304000, TRY: 1262304000, JPY: 1262304000,
  THB: 1262304000, RUB: 1262304000, CNY: 1262304000, AED: 1262304000,
  SGD: 1262304000, CAD: 1262304000, AUD: 1262304000, NZD: 1262304000,
  KWD: 1262304000, MYR: 1262304000, DKK: 1262304000, SEK: 1262304000,
  NOK: 1262304000, IQD: 1262304000, Emami: 1262304000, Bahar: 1262304000,
  Half: 1262304000, Qtr: 1262304000, Mithqal: 1262304000, Gold18: 1262304000
};

const GATE_MAP = {
  BTC: "BTC_USDT", ETH: "ETH_USDT", XRP: "XRP_USDT", SOL: "SOL_USDT",
  PAXG: "PAXG_USDT", DOGE: "DOGE_USDT", AVAX: "AVAX_USDT", SHIB: "SHIB_USDT",
  LINK: "LINK_USDT", BNB: "BNB_USDT", TRX: "TRX_USDT", ADA: "ADA_USDT",
  ZEC: "ZEC_USDT", SUI: "SUI_USDT", LTC: "LTC_USDT", NOT: "NOT_USDT",
  GRAM: "TON_USDT"
};

const KRAKEN_MAP = {
  XMR: "XXMRZUSD",
  GRAM: "TONUSD"
};

const YAHOO_MAP = {
  SLVON: "SI=F",
  COPXON: "HG=F",
  USOON: "CL=F"
};

const PROTO = "https" + "://";
const GATE_API = PROTO + "api.gateio" + ".ws/api/v4/spot/candlesticks";
const KR_API = PROTO + "api.kraken" + ".com/0/public/OHLC";
const YH_API = PROTO + "query2.finance.yahoo" + ".com/v8/finance/chart/";

function resolveSymbol(raw) {
  let s = String(raw || "BTC").trim();
  if (s === "CRYPTO_USDTUSD" || s === "USDT") return "USDT_IRT";
  if (s.startsWith("CRYPTO_")) s = s.replace("CRYPTO_", "").replace("USD", "");
  if (s.startsWith("COM_")) s = s.replace("COM_", "");
  if (s.startsWith("FX_")) s = s.replace("FX_", "");
  if (s.startsWith("COIN_")) s = s.replace("COIN_", "");
  if (s.startsWith("GOLD_")) s = s.replace("GOLD_", "");
  return s || "BTC";
}

function makeContinuous(candles) {
  if (!candles || candles.length === 0) return [];
  candles.sort((a, b) => a.time - b.time);
  const dedup = [];
  const seen = new Set();
  for (const c of candles) {
    if (!seen.has(c.time) && c.close > 0) {
      seen.add(c.time);
      dedup.push(c);
    }
  }
  for (let i = 1; i < dedup.length; i++) {
    const prevClose = dedup[i - 1].close;
    const cur = dedup[i];
    if (cur.open === cur.close && cur.high === cur.low && cur.open !== prevClose) {
      cur.open = prevClose;
      cur.high = Math.max(cur.open, cur.close, cur.high);
      cur.low = Math.min(cur.open, cur.close, cur.low);
    }
  }
  return dedup;
}

function aggregateCandles(candles, targetStepSec) {
  if (!candles || candles.length === 0) return [];
  const buckets = new Map();
  for (const c of candles) {
    const bTime = Math.floor(c.time / targetStepSec) * targetStepSec;
    if (!buckets.has(bTime)) {
      buckets.set(bTime, {
        time: bTime,
        open: c.open,
        high: c.high,
        low: c.low,
        close: c.close
      });
    } else {
      const b = buckets.get(bTime);
      b.high = Math.max(b.high, c.high);
      b.low = Math.min(b.low, c.low);
      b.close = c.close;
    }
  }
  return makeContinuous(Array.from(buckets.values()));
}

async function fetchSupabasePaged(sbUrl, sbKey, symbol, dbTf, minTs, maxCount) {
  const allRows = [];
  const pageSize = 1000;
  let offset = 0;

  while (allRows.length < maxCount) {
    const q = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(symbol)}&timeframe=eq.${dbTf}&time=gte.${minTs}&select=time,open,high,low,close&order=time.desc&limit=${pageSize}&offset=${offset}`;
    const r = await fetch(q, {
      headers: {
        apikey: sbKey,
        Authorization: `Bearer ${sbKey}`
      }
    });
    if (!r.ok) break;
    const chunk = await r.json();
    if (!Array.isArray(chunk) || chunk.length === 0) break;
    for (const row of chunk) {
      allRows.push({
        time: Number(row.time),
        open: Number(row.open),
        high: Number(row.high),
        low: Number(row.low),
        close: Number(row.close)
      });
    }
    if (chunk.length < pageSize) break;
    offset += pageSize;
  }

  return makeContinuous(allRows.reverse());
}

async function fetchGateLive(pair, interval, limit) {
  const url = `${GATE_API}?currency_pair=${pair}&interval=${interval}&limit=${limit}`;
  const r = await fetch(url);
  if (!r.ok) return [];
  const raw = await r.json();
  if (!Array.isArray(raw)) return [];
  return raw.map(c => {
    const cl = Number(c[2]);
    const op = Number(c[5]) || cl;
    return {
      time: Number(c[0]),
      open: op,
      high: Math.max(Number(c[3]), op, cl),
      low: Math.min(Number(c[4]), op, cl),
      close: cl
    };
  }).filter(x => x.close > 0);
}

async function fetchKrakenLive(pair, intervalMin) {
  const url = `${KR_API}?pair=${pair}&interval=${intervalMin}`;
  const r = await fetch(url);
  if (!r.ok) return [];
  const d = await r.json();
  const key = Object.keys(d.result || {}).find(k => k !== "last");
  if (!key) return [];
  return d.result[key].map(c => {
    const cl = Number(c[4]);
    const op = Number(c[1]) || cl;
    return {
      time: Number(c[0]),
      open: op,
      high: Math.max(Number(c[2]), op, cl),
      low: Math.min(Number(c[3]), op, cl),
      close: cl
    };
  }).filter(x => x.close > 0);
}

async function fetchYahooIntraday(ticker, interval, range) {
  const url = `${YH_API}${encodeURIComponent(ticker)}?interval=${interval}&range=${range}`;
  const r = await fetch(url, {
    headers: { "User-Agent": "Mozilla/5.0" }
  });
  if (!r.ok) return [];
  const d = await r.json();
  const res = d?.chart?.result?.[0];
  if (!res || !res.timestamp) return [];
  const ts = res.timestamp;
  const q = res.indicators?.quote?.[0] || {};
  const out = [];
  for (let i = 0; i < ts.length; i++) {
    const cl = q.close?.[i];
    if (cl != null && Number(cl) > 0) {
      const cVal = Number(cl);
      const oVal = (q.open?.[i] != null && Number(q.open[i]) > 0) ? Number(q.open[i]) : cVal;
      const hVal = (q.high?.[i] != null && Number(q.high[i]) > 0) ? Number(q.high[i]) : cVal;
      const lVal = (q.low?.[i] != null && Number(q.low[i]) > 0) ? Number(q.low[i]) : cVal;
      out.push({
        time: Number(ts[i]),
        open: oVal,
        high: Math.max(hVal, oVal, cVal),
        low: Math.min(lVal, oVal, cVal),
        close: cVal
      });
    }
  }
  return out;
}

module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Cache-Control", "s-maxage=15, stale-while-revalidate=30");

  const symbol = resolveSymbol(req.query.symbol);
  const tf = String(req.query.tf || "1D").toUpperCase();
  const nowSec = Math.floor(Date.now() / 1000);
  const launchTs = LAUNCH_TS[symbol] || 1262304000;

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  const rangeSecMap = {
    "1H": 3600 * 3,
    "3H": 3600 * 9,
    "1D": 86400 * 2,
    "1W": 86400 * 7,
    "1M": 86400 * 30,
    "3M": 86400 * 90,
    "6M": 86400 * 180,
    "1Y": 86400 * 365,
    "3Y": 86400 * 1095,
    "ALL": nowSec - launchTs + 86400
  };

  const lookbackSec = rangeSecMap[tf] || 86400 * 30;
  const minTs = tf === "ALL" ? launchTs : Math.max(launchTs, nowSec - lookbackSec);
  let candles = [];
  let sourceName = "db";

  try {
    if (GATE_MAP[symbol] && ["1H", "3H", "1D", "1W"].includes(tf)) {
      const gateCfg = {
        "1H": { iv: "1m", lim: 180 },
        "3H": { iv: "5m", lim: 120 },
        "1D": { iv: "15m", lim: 192 },
        "1W": { iv: "1h", lim: 168 }
      }[tf];
      candles = await fetchGateLive(GATE_MAP[symbol], gateCfg.iv, gateCfg.lim);
      sourceName = "gate";
      if (candles.length < 10 && KRAKEN_MAP[symbol]) {
        const kIv = { "1H": 1, "3H": 5, "1D": 15, "1W": 60 }[tf];
        candles = await fetchKrakenLive(KRAKEN_MAP[symbol], kIv);
        sourceName = "kraken";
      }
      candles = makeContinuous(candles);
    } else if (YAHOO_MAP[symbol] && ["1H", "3H", "1D", "1W"].includes(tf)) {
      const yCfg = {
        "1H": { iv: "2m", rng: "1d" },
        "3H": { iv: "5m", rng: "1d" },
        "1D": { iv: "15m", rng: "5d" },
        "1W": { iv: "1h", rng: "1mo" }
      }[tf];
      candles = makeContinuous(await fetchYahooIntraday(YAHOO_MAP[symbol], yCfg.iv, yCfg.rng));
      sourceName = "yahoo";
    }

    if (candles.length < 12 && sbUrl && sbKey) {
      sourceName = "supabase";
      if (["1H", "3H"].includes(tf)) {
        const raw15m = await fetchSupabasePaged(sbUrl, sbKey, symbol, "15m", nowSec - 86400 * 4, 400);
        candles = tf === "1H" ? raw15m.slice(-24) : raw15m.slice(-60);
      } else if (tf === "1D") {
        const raw15m = await fetchSupabasePaged(sbUrl, sbKey, symbol, "15m", nowSec - 86400 * 5, 500);
        candles = raw15m.length >= 24 ? aggregateCandles(raw15m, 1800).slice(-96) : raw15m;
      } else if (tf === "1W") {
        const raw1h = await fetchSupabasePaged(sbUrl, sbKey, symbol, "1H", nowSec - 86400 * 14, 400);
        candles = raw1h.length >= 24 ? raw1h.slice(-168) : await fetchSupabasePaged(sbUrl, sbKey, symbol, "1D", nowSec - 86400 * 30, 30);
      } else {
        const maxRows = tf === "ALL" ? 10000 : 1200;
        const raw1d = await fetchSupabasePaged(sbUrl, sbKey, symbol, "1D", minTs, maxRows);
        if (tf === "ALL" && raw1d.length > 900) {
          candles = aggregateCandles(raw1d, 86400 * 7);
        } else if (tf === "3Y" && raw1d.length > 600) {
          candles = aggregateCandles(raw1d, 86400 * 3);
        } else {
          candles = raw1d;
        }
      }
    }

    if (candles.length === 0 && GATE_MAP[symbol]) {
      candles = makeContinuous(await fetchGateLive(GATE_MAP[symbol], "1d", 1000));
      sourceName = "gate_fallback";
    }

    return res.status(200).json({
      sym: symbol,
      tf: tf,
      s: sourceName,
      f: candles.length > 0 ? candles[0].time : 0,
      c: candles
    });
  } catch (err) {
    return res.status(200).json({
      sym: symbol,
      tf: tf,
      s: "err",
      error: String(err.message || err),
      c: []
    });
  }
};
