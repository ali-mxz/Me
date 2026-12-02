module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  const rawSym = (req.query.sym || "BTC").trim();
  const range = (req.query.range || "3M").trim();

  let sym = rawSym.includes("_") ? rawSym.split("_").pop() : rawSym;
  if (sym === "USDTUSD") sym = "USDT_IRT";
  else sym = sym.replace("USDT", "").replace("USD", "");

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

  const rangeLimits = {
    "1D": { gateTf: "15m", gateLim: 96, dbTf: "15m", dbLim: 96 },
    "1W": { gateTf: "1h", gateLim: 168, dbTf: "1H", dbLim: 168 },
    "1M": { gateTf: "4h", gateLim: 180, dbTf: "1D", dbLim: 30 },
    "3M": { gateTf: "1d", gateLim: 90, dbTf: "1D", dbLim: 90 },
    "6M": { gateTf: "1d", gateLim: 180, dbTf: "1D", dbLim: 180 },
    "1Y": { gateTf: "1d", gateLim: 365, dbTf: "1D", dbLim: 365 },
    "ALL": { gateTf: "1d", gateLim: 1000, dbTf: "1D", dbLim: 1000 }
  };

  const cfg = rangeLimits[range] || rangeLimits["3M"];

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
        return res.status(200).json({ symbol: sym, range, candles });
      }
    } catch (e) {}
  }

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  try {
    if (!sbUrl || !sbKey) return res.status(200).json({ symbol: sym, range, candles: [] });

    let queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(sym)}&timeframe=eq.${cfg.dbTf}&order=time.desc&limit=${cfg.dbLim}`;
    let r = await fetch(queryUrl, { headers: { apikey: sbKey } });
    let rows = await r.json();

    if ((!Array.isArray(rows) || rows.length < 5) && cfg.dbTf !== "1D") {
      queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(sym)}&timeframe=eq.1D&order=time.desc&limit=30`;
      r = await fetch(queryUrl, { headers: { apikey: sbKey } });
      rows = await r.json();
    }

    if (Array.isArray(rows) && rows.length > 0) {
      rows.reverse();
      return res.status(200).json({ symbol: sym, range, candles: rows });
    }
    return res.status(200).json({ symbol: sym, range, candles: [] });
  } catch (e) {
    return res.status(200).json({ symbol: sym, range, candles: [] });
  }
};
