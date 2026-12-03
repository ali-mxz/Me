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
      const ccUrl = `https://cryptocompare.com{ccSymMap[sym]}&tsym=USD&allData=true`;
      const cr = await fetch(ccUrl);
      const cd = await cr.json();
      const rawList = cd?.Data?.Data || [];
      const candles = rawList
        .filter(c => c.close > 0)
        .map(c => ({ time: c.time, open: c.open, high: c.high, low: c.low, close: c.close }));
      if (candles.length > 0) {
        return res.status(200).json({ symbol: sym, mode: "candle", candles });
      }
    } catch (e) {}
  }

  const rangeLimits = {
    "1D": { gateTf: "15m", gateLim: 97, dbTf: "15m", dbLim: 97 },
    "1W": { gateTf: "1h", gateLim: 169, dbTf: "1H", dbLim: 169 },
    "1M": { gateTf: "4h", gateLim: 180, dbTf: "1D", dbLim: 30 },
    "3M": { gateTf: "1d", gateLim: 90, dbTf: "1D", dbLim: 90 },
    "6M": { gateTf: "1d", gateLim: 180, dbTf: "1D", dbLim: 180 },
    "1Y": { gateTf: "1d", gateLim: 365, dbTf: "1D", dbLim: 365 },
    "ALL": { gateTf: "1d", gateLim: 1000, dbTf: "1D", dbLim: 5000 }
  };

  const cfg = rangeLimits[range] || rangeLimits["1D"];

  if (gateMap[sym]) {
    try {
      const gUrl = `https://gateio.ws{gateMap[sym]}&interval=${cfg.gateTf}&limit=${cfg.gateLim}`;
      const gr = await fetch(gUrl);
      const rows = await gr.json();
      if (Array.isArray(rows) && rows.length > 0) {
        const candles = rows.map(c => ({
          time: Number(c.at(0)),
          open: parseFloat(c.at(5)),
          high: parseFloat(c.at(3)),
          low: parseFloat(c.at(4)),
          close: parseFloat(c.at(2))
        }));
        return res.status(200).json({ symbol: sym, mode: "candle", candles });
      }
    } catch (e) {}
  }

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  try {
    if (!sbUrl || !sbKey) return res.status(200).json({ symbol: sym, mode: "area", candles: [] });

    let querySym = sym;
    let factor = 1.0;
    if (sym === "USD" || sym === "USDT_IRT") {
      querySym = "EUR";
      factor = sym === "USDT_IRT" ? 0.922 : 0.913;
    }

    let queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.${cfg.dbTf}&order=time.desc&limit=${cfg.dbLim}`;
    let r = await fetch(queryUrl, { headers: { apikey: sbKey } });
    let rows = await r.json();

    if ((!Array.isArray(rows) || rows.length < 10) && cfg.dbTf !== "1D") {
      const fallbackLim = range === "1D" ? 14 : 30;
      queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(querySym)}&timeframe=eq.1D&order=time.desc&limit=${fallbackLim}`;
      r = await fetch(queryUrl, { headers: { apikey: sbKey } });
      rows = await r.json();
    }

    if (Array.isArray(rows) && rows.length > 0) {
      rows.reverse();
      if (factor !== 1.0) {
        rows = rows.map(c => ({
          time: c.time,
          open: c.open * factor,
          high: c.high * factor,
          low: c.low * factor,
          close: c.close * factor
        }));
      }
      return res.status(200).json({ symbol: sym, mode: "area", candles: rows });
    }
    return res.status(200).json({ symbol: sym, mode: "area", candles: [] });
  } catch (e) {
    return res.status(200).json({ symbol: sym, mode: "area", candles: [] });
  }
};
