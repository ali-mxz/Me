module.exports = async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  const rawSym = (req.query.sym || "BTC").trim();
  const tf = (req.query.tf || "1D").trim();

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

  const gateTfMap = {
    "1m": "1m", "5m": "5m", "15m": "15m",
    "1H": "1h", "4H": "4h", "1D": "1d", "1W": "7d"
  };

  if (gateMap[sym] && gateTfMap[tf]) {
    try {
      const gUrl = `https://gateio.ws{gateMap[sym]}&interval=${gateTfMap[tf]}&limit=300`;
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
        return res.status(200).json({ symbol: sym, timeframe: tf, candles });
      }
    } catch (e) {}
  }

  let sbUrl = (process.env.SUPABASE_URL || "").trim().replace(/\/+$/, "");
  if (sbUrl.endsWith("/rest/v1")) sbUrl = sbUrl.slice(0, -8);
  const sbKey = (process.env.SUPABASE_KEY || "").trim();

  try {
    if (!sbUrl || !sbKey) return res.status(200).json({ symbol: sym, timeframe: tf, candles: [] });

    let dbTf = tf;
    if (tf === "1m" || tf === "5m") dbTf = "15m";
    if (tf === "4H") dbTf = "1H";
    if (tf === "1W") dbTf = "1D";

    const queryUrl = `${sbUrl}/rest/v1/candles?symbol=eq.${encodeURIComponent(sym)}&timeframe=eq.${encodeURIComponent(dbTf)}&order=time.desc&limit=1000`;
    const r = await fetch(queryUrl, { headers: { apikey: sbKey } });
    const rows = await r.json();

    if (Array.isArray(rows) && rows.length > 0) {
      rows.reverse();
      return res.status(200).json({ symbol: sym, timeframe: tf, candles: rows });
    }
    return res.status(200).json({ symbol: sym, timeframe: tf, candles: [] });
  } catch (e) {
    return res.status(200).json({ symbol: sym, timeframe: tf, candles: [] });
  }
};
