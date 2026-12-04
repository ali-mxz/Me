module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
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

  const gateMap = {
    BTC: "BTC_USDT", ETH: "ETH_USDT", XRP: "XRP_USDT", SOL: "SOL_USDT",
    PAXG: "PAXG_USDT", DOGE: "DOGE_USDT", LINK: "LINK_USDT", BNB: "BNB_USDT",
    TRX: "TRX_USDT", ADA: "ADA_USDT", ZEC: "ZEC_USDT", SUI: "SUI_USDT",
    LTC: "LTC_USDT", NOT: "NOT_USDT"
  };

  const ccSymMap = {
    BTC: "BTC", ETH: "ETH", XRP: "XRP", SOL: "SOL", PAXG: "PAXG",
    GRAM: "TON", DOGE: "DOGE", LINK: "LINK", XMR: "XMR", BNB: "BNB",
    TRX: "TRX", ADA: "ADA", ZEC: "ZEC", SUI: "SUI", LTC: "LTC", NOT: "NOT"
  };

  if (range === "ALL" && ccSymMap[sym]) {
    try {
      const fSym = ccSymMap[sym];
      const baseUrl = `https://cryptocompare.com{fSym}&tsym=USD&limit=2000`;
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
          const gUrl = `https://gateio.ws{gateMap[sym]}&interval=1d&limit=1000`;
          const gr = await fetch(gUrl);
          const grows = await gr.json();
          if (Array.isArray(grows) && grows.length > 0) {
            const lastHistTs = list1.length > 0 ? list1[list1.length - 1].time : 0;
            for (const c of grows) {
              const t = Number(c[0]);
              if (t > lastHistTs) {
                list1.push({
                  time: t,
                  open: parseFloat(c[5]),
                  high: parseFloat(c[3]),
                  low: parseFloat(c[4]),
                  close: parseFloat(c[2])
                });
              }
            }
          }
        } catch (e) {}
      }

      if (list1.length > 0) {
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

  const rangeLimits = {
    "1D": { gateTf: "15m", gateLim: 97, dbLim: 45 },
    "1W": { gateTf: "1h", gateLim: 169, dbLim: 60 },
    "1M": { gateTf: "4h", gateLim: 180, dbLim: 75 },
    "3M": { gateTf: "1d", gateLim: 90, dbLim: 90 },
    "6M": { gateTf: "1d", gateLim: 180, dbLim: 180 },
    "1Y": { gateTf: "1d", gateLim: 365, dbLim: 365 },
    "ALL": { gateTf: "1d", gateLim: 1000, dbLim: 5000 }
  };

  const cfg = rangeLimits[range] || rangeLimits["1D"];

  if (gateMap[sym]) {
    try {
      const gUrl = `https://gateio.ws{gateMap[sym]}&interval=${cfg.gateTf}&limit=${cfg.gateLim}`;
      const gr = await fetch(gUrl);
      const rows = await gr.json();
      if (Array.isArray(rows) && rows.length > 0) {
        const candles = rows.map(c => ({
          time: Number(c[0]),
          open: parseFloat(c[5]),
          high: parseFloat(c[3]),
          low: parseFloat(c[4]),
          close: parseFloat(c[2])
        }));
        return res.status(200).json({ symbol: sym, mode: "candle", candles });
      }
    } catch (e) {}
  }

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  try {
    if (!sbUrl || !sbKey) return res.status(200).json({ symbol: sym, mode: "candle", candles: [] });

    let querySym = sym;
    let factor = 1.0;
    if (sym === "USD" || sym === "USDT_IRT" || sym === "IQD") {
      querySym = "EUR";
      if (sym === "USDT_IRT") factor = 0.922;
      else if (sym === "USD") factor = 0.913;
      else if (sym === "IQD") factor = 0.913 / 1310.0;
    }

    const queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.1D&order=time.desc&limit=${cfg.dbLim}`;
    const r = await fetch(queryUrl, { headers: { apikey: sbKey } });
    let rows = await r.json();

    if (Array.isArray(rows) && rows.length > 0) {
      rows.reverse();
      const candles = rows.map((c, idx) => {
        const prevClose = idx > 0 ? rows[idx - 1].close : c.open;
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
