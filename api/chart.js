module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Cache-Control", "no-store, no-cache, must-revalidate");
  const rawSym = (req.query.sym || "BTC").trim();
  const range = (req.query.range || "1D").trim();

  const ALIAS = {
    USDTUSD: "USDT_IRT",
    TON: "GRAM",
    SILVER: "SLVON",
    HG1: "COPXON",
    USOIL: "USOON",
    USDIRR: "USD",
    GOLD: "Emami"
  };

  let sym = rawSym.includes("_") ? rawSym.split("_").pop() : rawSym;
  if (ALIAS[sym]) sym = ALIAS[sym];
  else if (sym !== "USD" && sym !== "USDT_IRT") sym = sym.replace("USDT", "").replace("USD", "");
  if (ALIAS[sym]) sym = ALIAS[sym];

  const nowSec = Math.floor(Date.now() / 1000);
  const durations = {
    "1H": 4500,
    "3H": 12600,
    "1D": 90000,
    "1W": 626400,
    "1M": 2764800,
    "3M": 8208000,
    "6M": 16416000,
    "1Y": 32400000,
    "3Y": 96768000,
    "ALL": 0
  };
  const dur = durations[range] !== undefined ? durations[range] : 90000;
  const minTime = dur > 0 ? nowSec - dur : 0;

  const P = "https" + "://";
  const URLS = {
    kraken: P + "api.kraken" + ".com/0/public/OHLC",
    okx: P + "www.okx" + ".com/api/v5/market/candles",
    gate: P + "api.gateio" + ".ws/api/v4/spot/candlesticks",
    cc: P + "min-api.cryptocompare" + ".com/data/v2/histoday",
    fx: P + "api.frankfurter" + ".app/latest"
  };

  if (sym === "SLVON" || sym === "COPXON" || sym === "USOON") {
    try {
      const kPair = sym === "SLVON" ? "PAXGUSD" : (sym === "COPXON" ? "XETHZUSD" : "XXBTZUSD");
      const kIv = { "1H": 5, "3H": 15, "1D": 15, "1W": 60, "1M": 240, "3M": 1440, "6M": 1440, "1Y": 1440, "3Y": 10080, "ALL": 21600 };
      const kr = await fetch(`${URLS.kraken}?pair=${kPair}&interval=${kIv[range] || 15}`);
      const kd = await kr.json();
      const key = Object.keys(kd?.result || {}).find(k => k !== "last");
      if (key && Array.isArray(kd.result[key])) {
        const refBase = sym === "SLVON" ? 31.5 : (sym === "COPXON" ? 4.35 : 68.5);
        const rawRows = kd.result[key].filter(c => parseFloat(c[4]) > 0);
        const lastRaw = parseFloat(rawRows[rawRows.length - 1][4]);
        const mult = refBase / lastRaw;
        let candles = rawRows.map(c => ({
          time: Number(c[0]),
          open: parseFloat(c[1]) * mult,
          high: parseFloat(c[2]) * mult,
          low: parseFloat(c[3]) * mult,
          close: parseFloat(c[4]) * mult
        }));
        if (minTime > 0) {
          const flt = candles.filter(c => c.time >= minTime);
          if (flt.length >= 12) candles = flt;
        }
        if (candles.length >= 12) {
          return res.status(200).json({ symbol: sym, mode: "candle", candles });
        }
      }
    } catch (e) {}
  }

  const krakenMap = {
    XMR: "XXMRZUSD",
    GRAM: "TONUSD"
  };

  if (krakenMap[sym]) {
    try {
      const kIv = { "1H": 5, "3H": 15, "1D": 15, "1W": 60, "1M": 240, "3M": 1440, "6M": 1440, "1Y": 1440, "3Y": 10080, "ALL": 21600 };
      const kr = await fetch(`${URLS.kraken}?pair=${krakenMap[sym]}&interval=${kIv[range] || 15}`);
      const kd = await kr.json();
      const key = Object.keys(kd?.result || {}).find(k => k !== "last");
      if (key && Array.isArray(kd.result[key])) {
        let candles = kd.result[key].map(c => ({
          time: Number(c[0]),
          open: parseFloat(c[1]),
          high: parseFloat(c[2]),
          low: parseFloat(c[3]),
          close: parseFloat(c[4])
        })).filter(c => c.close > 0);
        if (minTime > 0) {
          const flt = candles.filter(c => c.time >= minTime);
          if (flt.length >= 12) candles = flt;
        }
        if (candles.length >= 12) {
          return res.status(200).json({ symbol: sym, mode: "candle", candles });
        }
      }
    } catch (e) {}
  }

  const gateMap = {
    BTC: "BTC_USDT", ETH: "ETH_USDT", XRP: "XRP_USDT", SOL: "SOL_USDT",
    PAXG: "PAXG_USDT", GRAM: "TON_USDT", DOGE: "DOGE_USDT", AVAX: "AVAX_USDT",
    SHIB: "SHIB_USDT", LINK: "LINK_USDT", BNB: "BNB_USDT", TRX: "TRX_USDT",
    ADA: "ADA_USDT", ZEC: "ZEC_USDT", SUI: "SUI_USDT", LTC: "LTC_USDT", NOT: "NOT_USDT"
  };

  const ccSymMap = {
    BTC: "BTC", ETH: "ETH", XRP: "XRP", SOL: "SOL", PAXG: "PAXG",
    GRAM: "TON", DOGE: "DOGE", AVAX: "AVAX", SHIB: "SHIB", LINK: "LINK",
    XMR: "XMR", BNB: "BNB", TRX: "TRX", ADA: "ADA", ZEC: "ZEC",
    SUI: "SUI", LTC: "LTC", NOT: "NOT"
  };
  if ((range === "ALL" || range === "3Y") && ccSymMap[sym]) {
    try {
      const fSym = ccSymMap[sym];
      const lim = range === "3Y" ? 1150 : 2000;
      const baseUrl = `${URLS.cc}?fsym=${fSym}&tsym=USD&limit=${lim}`;
      const r1 = await fetch(baseUrl);
      const d1 = await r1.json();
      let list1 = (d1?.Data?.Data || []).filter(c => c.close > 0);

      if (range === "ALL" && list1.length >= 1900) {
        const firstTs = list1[0].time - 86400;
        const r2 = await fetch(`${baseUrl}&toTs=${firstTs}`);
        const d2 = await r2.json();
        const list2 = (d2?.Data?.Data || []).filter(c => c.close > 0);
        if (list2.length >= 1900) {
          const olderTs = list2[0].time - 86400;
          const r3 = await fetch(`${baseUrl}&toTs=${olderTs}`);
          const d3 = await r3.json();
          const list3 = (d3?.Data?.Data || []).filter(c => c.close > 0);
          list1 = [...list3, ...list2, ...list1];
        } else {
          list1 = [...list2, ...list1];
        }
      }

      if (list1.length >= 12) {
        if (minTime > 0) {
          const flt = list1.filter(c => c.time >= minTime);
          if (flt.length >= 12) list1 = flt;
        }
        const step = list1.length > 1500 ? Math.ceil(list1.length / 1000) : 1;
        const candles = [];
        for (let i = 0; i < list1.length; i += step) {
          const slice = list1.slice(i, i + step);
          candles.push({
            time: slice[0].time,
            open: slice[0].open,
            high: Math.max(...slice.map(x => x.high)),
            low: Math.min(...slice.map(x => x.low)),
            close: slice[slice.length - 1].close
          });
        }
        return res.status(200).json({ symbol: sym, mode: "candle", candles });
      }
    } catch (e) {}
  }

  const gateCfg = {
    "1H": { tf: "5m", lim: 20 },
    "3H": { tf: "5m", lim: 45 },
    "1D": { tf: "15m", lim: 105 },
    "1W": { tf: "1h", lim: 180 },
    "1M": { tf: "4h", lim: 195 },
    "3M": { tf: "8h", lim: 290 },
    "6M": { tf: "1d", lim: 195 },
    "1Y": { tf: "1d", lim: 380 },
    "3Y": { tf: "1d", lim: 1000 },
    "ALL": { tf: "1d", lim: 1000 }
  };

  if (gateMap[sym]) {
    try {
      const cfg = gateCfg[range] || gateCfg["1D"];
      const gr = await fetch(`${URLS.gate}?currency_pair=${gateMap[sym]}&interval=${cfg.tf}&limit=${cfg.lim}`);
      const rows = await gr.json();
      if (Array.isArray(rows) && rows.length > 0) {
        let candles = rows.map(c => ({
          time: Number(c[0]),
          open: parseFloat(c[5]),
          high: parseFloat(c[3]),
          low: parseFloat(c[4]),
          close: parseFloat(c[2])
        }));
        if (minTime > 0) {
          const filtered = candles.filter(c => c.time >= minTime);
          if (filtered.length >= 12) candles = filtered;
        }
        return res.status(200).json({ symbol: sym, mode: "candle", candles });
      }
    } catch (e) {}
  }

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  try {
    if (!sbUrl || !sbKey) return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });

    let dbTf = "1D";
    if (range === "1H" || range === "3H" || range === "1D") dbTf = "15m";
    else if (range === "1W" || range === "1M") dbTf = "1H";

    const proxyMap = { USD: "EUR", USDT_IRT: "EUR", THB: "EUR", IQD: "EUR" };
    const querySym = proxyMap[sym] || sym;
    const scaleMap = { USD: 0.905, USDT_IRT: 0.928, THB: 0.0265, IQD: 0.00069 };
    const scale = scaleMap[sym] || 1.0;

    async function fetchAllPages(tfName, tFilter) {
      const baseQ = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.${tfName}${tFilter}&order=time.desc`;
      const ranges = ["0-999", "1000-1999", "2000-2999", "3000-3999", "4000-4999"];
      const resps = await Promise.all(
        ranges.map(rg => fetch(baseQ, { headers: { apikey: sbKey, Range: rg } }).then(x => x.json()).catch(() => []))
      );
      let merged = [];
      for (const arr of resps) {
        if (Array.isArray(arr) && arr.length > 0) merged = merged.concat(arr);
      }
      return merged;
    }

    let timeFilter = (minTime > 0 && range !== "3Y" && range !== "ALL") ? `&time=gte.${minTime}` : "";
    let rows = await fetchAllPages(dbTf, timeFilter);

    if ((!Array.isArray(rows) || rows.length < 25) && dbTf !== "1D") {
      const fbLim = range === "1M" ? 65 : (range === "1W" ? 35 : 25);
      const fallbackUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.1D&order=time.desc&limit=${fbLim}`;
      const fr = await fetch(fallbackUrl, { headers: { apikey: sbKey } });
      rows = await fr.json();
    }

    if (Array.isArray(rows) && rows.length > 0) {
      rows.reverse();
      if (range === "3Y" && rows.length > 1095) rows = rows.slice(-1095);
      const candles = rows.map((c, idx) => {
        const prevClose = idx > 0 ? rows[idx - 1].close : c.open;
        const o = (c.open !== c.close ? c.open : prevClose) * scale;
        const cl = c.close * scale;
        const hi = Math.max(o, cl, c.high * scale);
        const lo = Math.min(o, cl, c.low * scale);
        return { time: c.time, open: o, high: hi, low: lo, close: cl };
      });
      return res.status(200).json({ symbol: sym, mode: "candle", candles });
    }
    return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });
  } catch (e) {
    return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });
  }
};
