module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Cache-Control", "no-store, no-cache, must-revalidate");
  const rawSym = (req.query.sym || "BTC").trim();
  const range = (req.query.range || "1D").trim();

  let sym = rawSym.includes("_") ? rawSym.split("_").pop() : rawSym;
  if (sym === "USDTUSD") sym = "USDT_IRT";
  else if (sym !== "USD") sym = sym.replace("USDT", "").replace("USD", "");

  if (sym === "TON") sym = "GRAM";
  if (sym === "SILVER") sym = "SLVON";
  if (sym === "HG1") sym = "COPXON";
  if (sym === "USOIL") sym = "USOON";
  if (sym === "USDIRR") sym = "USD";
  if (sym === "GOLD") sym = "Emami";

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
    "ALL": 0
  };
  const dur = durations[range] !== undefined ? durations[range] : 90000;
  const minTime = dur > 0 ? nowSec - dur : 0;

  const gateMap = {
    BTC: "BTC_USDT", ETH: "ETH_USDT", XRP: "XRP_USDT", SOL: "SOL_USDT",
    PAXG: "PAXG_USDT", DOGE: "DOGE_USDT", AVAX: "AVAX_USDT", SHIB: "SHIB_USDT",
    LINK: "LINK_USDT", BNB: "BNB_USDT", TRX: "TRX_USDT", ADA: "ADA_USDT",
    ZEC: "ZEC_USDT", SUI: "SUI_USDT", LTC: "LTC_USDT", NOT: "NOT_USDT"
  };

  const ccSymMap = {
    BTC: "BTC", ETH: "ETH", XRP: "XRP", SOL: "SOL", PAXG: "PAXG",
    GRAM: "TON", DOGE: "DOGE", AVAX: "AVAX", SHIB: "SHIB", LINK: "LINK",
    XMR: "XMR", BNB: "BNB", TRX: "TRX", ADA: "ADA", ZEC: "ZEC",
    SUI: "SUI", LTC: "LTC", NOT: "NOT"
  };

  const ccHost = "https" + "://min-api.cryptocompare" + ".com/data/v2/histoday";
  const gateHost = "https" + "://api.gateio" + ".ws/api/v4/spot/candlesticks";

  if (range === "ALL" && ccSymMap[sym]) {
    try {
      const fSym = ccSymMap[sym];
      const baseUrl = `${ccHost}?fsym=${fSym}&tsym=USD&limit=2000`;
      const r1 = await fetch(baseUrl);
      const d1 = await r1.json();
      let list1 = (d1?.Data?.Data || []).filter(c => c.close > 0);

      if (list1.length >= 1900) {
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

      if (gateMap[sym]) {
        try {
          const gr = await fetch(`${gateHost}?currency_pair=${gateMap[sym]}&interval=1d&limit=1000`);
          const grows = await gr.json();
          if (Array.isArray(grows) && grows.length > 0) {
            const lastHistTs = list1.length > 0 ? list1[list1.length - 1].time : 0;
            for (const c of grows) {
              const t = Number(c[0]);
              if (t > lastHistTs) {
                list1.push({ time: t, open: parseFloat(c[5]), high: parseFloat(c[3]), low: parseFloat(c[4]), close: parseFloat(c[2]) });
              }
            }
          }
        } catch (e) {}
      }

      if (list1.length > 0) {
        const step = list1.length > 1600 ? Math.ceil(list1.length / 1200) : 1;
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
    "1H": { tf: "1m", lim: 80 },
    "3H": { tf: "5m", lim: 45 },
    "1D": { tf: "15m", lim: 105 },
    "1W": { tf: "1h", lim: 180 },
    "1M": { tf: "4h", lim: 195 },
    "3M": { tf: "8h", lim: 290 },
    "6M": { tf: "1d", lim: 195 },
    "1Y": { tf: "1d", lim: 380 },
    "ALL": { tf: "1d", lim: 1000 }
  };

  if (gateMap[sym]) {
    try {
      const cfg = gateCfg[range] || gateCfg["1D"];
      const gr = await fetch(`${gateHost}?currency_pair=${gateMap[sym]}&interval=${cfg.tf}&limit=${cfg.lim}`);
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
          if (filtered.length >= 2) candles = filtered;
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

    let querySym = sym;
    let factor = 1.0;
    if (sym === "USD" || sym === "USDT_IRT" || sym === "IQD") {
      querySym = "EUR";
      if (sym === "USDT_IRT") factor = 0.922;
      else if (sym === "USD") factor = 0.913;
      else if (sym === "IQD") factor = 0.913 / 1310.0;
    }

    let timeFilter = minTime > 0 ? `&time=gte.${minTime}` : "";
    let queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.${dbTf}${timeFilter}&order=time.asc`;
    let r = await fetch(queryUrl, { headers: { apikey: sbKey, Range: "0-4999" } });
    let rows = await r.json();

    if ((!Array.isArray(rows) || rows.length < 30) && dbTf !== "1D") {
      const fbLim = range === "1M" ? 90 : (range === "1W" ? 45 : 30);
      const fallbackUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.1D&order=time.desc&limit=${fbLim}`;
      const fr = await fetch(fallbackUrl, { headers: { apikey: sbKey } });
      rows = await fr.json();
      if (Array.isArray(rows)) rows.reverse();
    }

    if (Array.isArray(rows) && rows.length > 0) {
      const activeRows = [];
      for (let i = 0; i < rows.length; i++) {
        const cur = rows[i];
        if (i === 0 || i === rows.length - 1) {
          activeRows.push(cur);
          continue;
        }
        const prev = rows[i - 1];
        const isFlat = cur.open === cur.close && cur.high === cur.low && cur.close === prev.close;
        if (!isFlat || dbTf === "1D") {
          activeRows.push(cur);
        }
      }

      const finalRows = activeRows.length >= 12 ? activeRows : rows;
      const candles = finalRows.map((c, idx) => {
        const prevClose = idx > 0 ? finalRows[idx - 1].close : c.open;
        const o = (c.open !== c.close ? c.open : prevClose) * factor;
        const cl = c.close * factor;
        const hi = Math.max(o, cl, c.high * factor);
        const lo = Math.min(o, cl, c.low * factor);
        return { time: c.time, open: o, high: hi, low: lo, close: cl };
      });
      return res.status(200).json({ symbol: sym, mode: "candle", candles });
    }
    return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });
  } catch (e) {
    return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });
  }
};
